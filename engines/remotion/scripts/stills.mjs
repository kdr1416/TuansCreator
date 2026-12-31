// node scripts/stills.mjs <spec.json>: spec = {bundle, props, shots: [[frame, outFile], ...]}. One browser and one server for
// every frame: renderStill starts a server per frame, and each server copies the whole source video into the temp directory.
// Run from engines/remotion, so Remotion finds the browser it already downloaded there.
import {readFileSync} from 'node:fs';
import {openBrowser, RenderInternals, selectComposition} from '@remotion/renderer';

const {bundle, props, shots} = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const inputProps = JSON.parse(readFileSync(props, 'utf8'));
const common = {indent: false, logLevel: 'info', port: null, binariesDirectory: null, offthreadVideoCacheSizeInBytes: null};
const server = await RenderInternals.prepareServer({...common, webpackConfigOrServeUrl: bundle, remotionRoot: process.cwd(), concurrency: 3, forceIPv4: false});
const puppeteerInstance = await openBrowser('chrome');
try {
  const shared = {serveUrl: server.serveUrl, puppeteerInstance, timeoutInMilliseconds: 90000};
  const composition = await selectComposition({...shared, inputProps, id: 'Episode'});
  const still = {
    ...common, ...shared, server, composition, imageFormat: 'jpeg', jpegQuality: 80, scale: 0.3, overwrite: true,
    serializedInputPropsWithCustomSchema: JSON.stringify(inputProps), serializedResolvedPropsWithCustomSchema: JSON.stringify(composition.props),
    browserExecutable: null, cancelSignal: null, chromiumOptions: {}, envVariables: {},
    onBrowserLog: null, onDownload: null, onBrowserDownload: () => ({version: null, onProgress: () => undefined}), onArtifact: null,
  };
  const queue = [...shots];
  await Promise.all(
    [1, 2, 3].map(async () => {
      for (let shot = queue.shift(); shot; shot = queue.shift()) {
        await RenderInternals.internalRenderStill({...still, frame: shot[0], output: shot[1]});
      }
    }),
  );
} finally {
  await puppeteerInstance.close({silent: true});
  await server.closeServer(true);
}

// node scripts/stills.mjs <spec.json>: spec = {bundle, props, shots: [[frame, outFile], ...]}. One browser for every frame.
// Run from engines/remotion, so Remotion finds the browser it already downloaded there.
import {readFileSync} from 'node:fs';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';

const {bundle, props, shots} = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const inputProps = JSON.parse(readFileSync(props, 'utf8'));
const puppeteerInstance = await openBrowser('chrome');
try {
  const shared = {serveUrl: bundle, inputProps, puppeteerInstance, timeoutInMilliseconds: 90000};
  const composition = await selectComposition({...shared, id: 'Episode'});
  const queue = [...shots];
  await Promise.all(
    [1, 2, 3].map(async () => {
      for (let shot = queue.shift(); shot; shot = queue.shift()) {
        await renderStill({...shared, composition, frame: shot[0], output: shot[1], imageFormat: 'jpeg', jpegQuality: 80, scale: 0.3, overwrite: true});
      }
    }),
  );
} finally {
  await puppeteerInstance.close({silent: true});
}

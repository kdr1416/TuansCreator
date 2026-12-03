// Copy the shared Kit styles, Barlow and the episode's approved media into public/.
// Usage (from engines/remotion): npm run sync -- --episode <id>
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, "../../..");
const pub = resolve(here, "../public");
const i = process.argv.indexOf("--episode");
const episode = i > 0 ? process.argv[i + 1] : null;
if (!episode) {
  console.error("Usage: npm run sync -- --episode <id>");
  process.exit(1);
}
const episodeDir = join(repo, "episodes", episode);
const propsPath = join(episodeDir, "build", "props.json");
if (!existsSync(propsPath)) {
  console.error(`Missing ${propsPath}: run python -B -m tools.build_edit --episode ${episode} first.`);
  process.exit(1);
}

rmSync(pub, { recursive: true, force: true });
mkdirSync(join(pub, "brand", "components"), { recursive: true });
cpSync(join(repo, "brand", "components", "edopi-tokens.css"), join(pub, "brand", "components", "edopi-tokens.css"));
cpSync(join(repo, "brand", "fonts"), join(pub, "brand", "fonts"), { recursive: true });

const props = JSON.parse(readFileSync(propsPath, "utf8"));
let copied = 0;
for (const [publicPath, rel] of Object.entries(props.media ?? {})) {
  const from = join(episodeDir, rel);
  if (!existsSync(from)) {
    console.error(`Missing media ${rel}`);
    process.exit(1);
  }
  mkdirSync(dirname(join(pub, publicPath)), { recursive: true });
  cpSync(from, join(pub, publicPath));
  copied += 1;
}
console.log(`public/ ready: Kit tokens, Barlow, ${copied} media file(s) for ${episode}.`);

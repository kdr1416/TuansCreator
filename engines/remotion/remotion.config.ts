import fs from "node:fs";
import path from "node:path";
import { Config } from "@remotion/cli/config";

// Keep Remotion's large temp asset/webpack copies off C: — same folder as tools/machine.py temp.
const machineFile = path.join(process.cwd(), "..", "..", "local", "machine.json");
const machineTemp: string | undefined = fs.existsSync(machineFile)
  ? JSON.parse(fs.readFileSync(machineFile, "utf-8")).temp
  : undefined;
const remotionTempDir = machineTemp || (fs.existsSync("D:\\") ? path.join("D:\\", "Temp", "remotion") : "");
if (remotionTempDir) {
  fs.mkdirSync(remotionTempDir, { recursive: true });
  process.env.TEMP = remotionTempDir;
  process.env.TMP = remotionTempDir;
  process.env.TMPDIR = remotionTempDir;
}

// H.264 + AAC for social platforms; JPEG frames are faster and fine for footage.
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
// Tag BT.709 limited range: the default yuvj420p/bt470bg made players clip near-white B-roll into a glow.
Config.setPixelFormat("yuv420p");
Config.setColorSpace("bt709");
Config.setOverwriteOutput(true);

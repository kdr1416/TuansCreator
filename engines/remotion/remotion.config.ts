import { Config } from "@remotion/cli/config";

// H.264 + AAC for social platforms; JPEG frames are faster and fine for footage.
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
// Tag BT.709 limited range: the default yuvj420p/bt470bg made players clip near-white B-roll into a glow.
Config.setPixelFormat("yuv420p");
Config.setColorSpace("bt709");
Config.setOverwriteOutput(true);

/**
 * Note: When using the Node.JS APIs, the config file
 * doesn't apply. Instead, pass options directly to the APIs.
 *
 * All configuration options: https://remotion.dev/docs/config
 */

import { existsSync } from "node:fs";
import { Config } from "@remotion/cli/config";

Config.setRspack(true);
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setDefaultPremountInSeconds(2);

// three.js needs WebGL. SwiftShader renders it on the CPU, so no GPU is required.
Config.setChromiumOpenGlRenderer("swangle");

// Use the pre-installed browser in Claude Code cloud sessions; elsewhere Remotion downloads its own.
const cloudChromium = "/opt/pw-browsers/chromium";
if (existsSync(cloudChromium)) {
  Config.setBrowserExecutable(cloudChromium);
  Config.setChromeMode("chrome-for-testing");
}

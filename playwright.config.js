import { defineConfig } from "@playwright/test";
import chromium from "@sparticuz/chromium";
import fs from "node:fs";
import path from "node:path";
import { brotliDecompressSync } from "node:zlib";
import { execFileSync } from "node:child_process";

// A registry.npmjs.org-distributed browser makes tests runnable in restricted CI.
// Use the platform's normal Playwright browser outside Linux.
let launchOptions = {};
if (process.platform === "linux") {
  const folder = path.resolve(".cache/chromium-libs");
  fs.mkdirSync(folder, { recursive: true });
  const tarball = path.join(folder, "libs.tar");
  fs.writeFileSync(
    tarball,
    brotliDecompressSync(
      fs.readFileSync("node_modules/@sparticuz/chromium/bin/al2023.tar.br"),
    ),
  );
  execFileSync("tar", ["xf", tarball, "-C", folder]);
  launchOptions = {
    executablePath: await chromium.executablePath(),
    args: chromium.args,
    env: {
      ...process.env,
      LD_LIBRARY_PATH:
        path.join(folder, "lib") + ":" + (process.env.LD_LIBRARY_PATH || ""),
    },
  };
}
export default defineConfig({
  testDir: "./tests/browser",
  workers: 1,
  timeout: 45_000,
  expect: { timeout: 25_000 },
  use: {
    baseURL: "http://127.0.0.1:8000",
    viewport: { width: 1440, height: 1000 },
    launchOptions,
    trace: "retain-on-failure",
  },
  webServer: {
    command: "npm run build && npm start",
    url: "http://127.0.0.1:8000/api/health",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});

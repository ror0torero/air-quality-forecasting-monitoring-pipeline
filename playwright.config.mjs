import { defineConfig } from "@playwright/test";

const baseURL = process.env.AQ_BROWSER_URL || "http://127.0.0.1:8000";
export default defineConfig({
  testDir: "tests/browser",
  use: { baseURL, trace:"retain-on-failure", screenshot:"only-on-failure" },
  webServer: process.env.AQ_BROWSER_URL ? undefined : {
    command: "python -m aq preview",
    url: baseURL + "/ready",
    reuseExistingServer: false,
  },
});

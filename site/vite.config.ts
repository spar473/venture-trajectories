import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Tests that expect exact words and counts read a fixed copy. live.test.tsx reads today's data.
// The path is from src/data.ts, which is the only file that imports the data this way.
const reference = "../../tests/reference/site.json";

export default defineConfig({
  base: "./",
  plugins: [react()],
  build: { chunkSizeWarningLimit: 700 },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    alias: [{ find: /^\.\/generated\/site\.json$/, replacement: reference }],
  },
});

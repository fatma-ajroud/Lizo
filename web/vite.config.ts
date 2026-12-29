import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // While developing, requests for data go on to the backend, as nginx does in Docker.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: {
    // jsdom imitates a browser page, so tests run without opening one.
    environment: "jsdom",
    setupFiles: "./src/test-setup.ts",
  },
});

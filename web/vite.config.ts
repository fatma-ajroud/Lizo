import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    // jsdom imitates a browser page, so tests run without opening one.
    environment: "jsdom",
  },
});

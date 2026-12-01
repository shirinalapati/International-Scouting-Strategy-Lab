/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Served from GitHub Pages at /International-Scouting-Strategy-Lab/. Routing uses the URL hash,
// so direct links and page refreshes work on static hosting without server rewrites.
export default defineConfig({
  base: process.env.VITE_BASE ?? "/International-Scouting-Strategy-Lab/",
  plugins: [react()],
  build: { target: "es2022", sourcemap: false, chunkSizeWarningLimit: 600 },
  test: { include: ["src/**/*.test.ts"], environment: "node" },
});

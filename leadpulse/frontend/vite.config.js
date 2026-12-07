import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";

// Dev: `npm run dev` proxies /api to the Python server on :8000.
// Build: `npm run build` writes ONE self-contained dist/index.html (copied to ../api/static by build.sh).
export default defineConfig({
  plugins: [react(), viteSingleFile()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The built page is committed, so its files keep their names from build to build.
export default defineConfig({
  base: "/static/app/",
  plugins: [react()],
  build: {
    outDir: "../socio_sim/web/static/app",
    emptyOutDir: true,
    assetsInlineLimit: 0,
    modulePreload: false,
    cssCodeSplit: false,
    rolldownOptions: { output: { entryFileNames: "app.js", assetFileNames: "[name][extname]" } },
  },
  // `npm run dev` beside `python run.py --web --no-open`
  server: { proxy: { "/api": "http://127.0.0.1:8765" } },
});

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Libraries that change rarely go in one vendor file, so a release that only changes app code
// does not make returning students download them again (no CDN in front of the relay).
// Ant Design is left out on purpose: only the rollout slider uses it, so it loads with that page.
const VENDOR = /node_modules\/(react|react-dom|scheduler|react-router|react-router-dom|@remix-run|cookie|set-cookie-parser|turbo-stream|axios|i18next|react-i18next|html-parse-stringify|void-elements|lucide-react)\//;

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (VENDOR.test(id)) return "vendor";
          return undefined;
        }
      }
    }
  },
  server: {
    port: 3000,
    proxy: {
      // API_TARGET lets a local rehearsal API run beside the production container on 8211.
      "/api": process.env.API_TARGET || "http://localhost:8211"
    }
  }
});


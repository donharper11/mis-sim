import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // API_TARGET lets a local rehearsal API run beside the production container on 8211.
      "/api": process.env.API_TARGET || "http://localhost:8211"
    }
  }
});


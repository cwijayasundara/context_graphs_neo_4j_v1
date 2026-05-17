import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const proxyTarget = "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    proxy: {
      "/chat": {
        target: proxyTarget,
        changeOrigin: true,
        // SSE streams must not be buffered or timed out by the dev proxy.
        ws: false,
        configure: (proxy) => {
          proxy.on("proxyRes", (proxyRes) => {
            proxyRes.headers["cache-control"] = "no-cache, no-transform";
            proxyRes.headers["x-accel-buffering"] = "no";
            delete proxyRes.headers["content-length"];
          });
        },
        proxyTimeout: 0,
        timeout: 0,
      },
      "/graph": { target: proxyTarget, changeOrigin: true },
      "/healthz": { target: proxyTarget, changeOrigin: true },
    },
  },
});

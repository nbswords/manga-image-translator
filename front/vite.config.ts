import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";
import tsconfigPaths from "vite-tsconfig-paths";

// 127.0.0.1, not localhost: the server listens on IPv4 only, and Node may try IPv6 first.
const translationServer = process.env.MT_SERVER_URL ?? "http://127.0.0.1:5003";

export default defineConfig({
  plugins: [tailwindcss(), reactRouter(), tsconfigPaths()],
  server: {
    proxy: {
      "/api": {
        target: translationServer,
        changeOrigin: true,
        // The server gives each upload from its own page a fresh context, and recognises
        // its page by a Referer that matches the Host.
        headers: { referer: translationServer },
        rewrite: (path) => path.replace(/^\/api/, ""),
        secure: false,
        // Configure WebSocket proxy if needed
        ws: true,
      },
    },
  },
});

import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath, URL } from "node:url";
import { defineConfig, loadEnv } from "vite";
import { VitePWA } from "vite-plugin-pwa";
import solidPlugin from "vite-plugin-solid";
import devtools from "solid-devtools/vite";

export default defineConfig(({ mode }) => {
  // Serves the app and the API from one address, like a real install.
  const proxy = {
    "/api": {
      target: `http://${loadEnv(mode, ".").VITE_WEBSOCKET_BASE_URL ?? "127.0.0.1:8080"}`,
      rewrite: (path: string) => path.replace(/^\/api/, ""),
      ws: true,
    },
  };
  return {
    server: { proxy },
    // The built app, for reaching Lykke from other devices. Only this machine can connect
    // directly; a tunnel such as Tailscale Funnel brings in the rest, under its own name.
    preview: {
      host: "127.0.0.1",
      port: 8888,
      strictPort: true,
      allowedHosts: true as const,
      proxy,
    },
    plugins: [
      devtools(),
      solidPlugin(),
      VitePWA({
        registerType: "autoUpdate",
        injectRegister: null,
        strategies: "injectManifest",
        srcDir: "src",
        filename: "sw.ts",
        manifestFilename: "manifest.webmanifest",
        devOptions: {
          enabled: true,
        },
        includeAssets: ["favicon.ico", "icons/*"],
        manifest: {
          name: "Lykke.Day",
          short_name: "lykke.day",
          description: "Intentional daily living",
          start_url: "/me",
          display: "standalone",
          background_color: "#fef3c7",
          theme_color: "#fef3c7",
          icons: [
            {
              src: "/icons/icon-192x192.png",
              sizes: "192x192",
              type: "image/png",
            },
            {
              src: "/icons/icon-512x512.png",
              sizes: "512x512",
              type: "image/png",
            },
            {
              src: "/icons/maskable-icon-192x192.png",
              sizes: "192x192",
              type: "image/png",
              purpose: "maskable",
            },
            {
              src: "/icons/maskable-icon-512x512.png",
              sizes: "512x512",
              type: "image/png",
              purpose: "maskable",
            },
          ],
        },
        workbox: {
          globPatterns: ["**/*.{js,css,html,ico,png,svg,webp}"],
        },
      }),
      tailwindcss(),
    ],
    resolve: {
      alias: {
        "@": fileURLToPath(new URL("./src", import.meta.url)),
      },
    },
    build: {
      target: "esnext",
    },
  };
});

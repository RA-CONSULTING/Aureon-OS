import { defineConfig, type ProxyOptions } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  // The React app talks to the Aureon operator's REST surface over relative
  // `/api/...` paths (see src/services/apiClient.ts). In dev the operator runs
  // as a separate process, so proxy `/api` to it. Target + optional bearer are
  // env-configurable so the client code never carries a token.
  const operatorUrl = process.env.VITE_OPERATOR_URL
    || process.env.AUREON_OPERATOR_URL
    || "http://127.0.0.1:8790";
  const operatorToken =
    process.env.VITE_OPERATOR_TOKEN || process.env.AUREON_OPERATOR_API_KEY || "";
  const frontierUrl = process.env.VITE_FRONTIER_URL || "http://127.0.0.1:3000";
  const stackUrl = process.env.VITE_STACK_URL || "http://127.0.0.1:8787";
  const stackWsUrl = stackUrl.replace(/^http/, "ws");
  const mcpPublicUrl = process.env.VITE_MCP_PUBLIC_URL || "http://127.0.0.1:8077";
  const harnessUrl = process.env.VITE_HARNESS_URL || "http://127.0.0.1:8792";

  const apiProxy: ProxyOptions = {
    target: operatorUrl,
    changeOrigin: true,
    // Bearer is injected here (not in client code) so a secured operator
    // (AUREON_OPERATOR_API_KEY set) still works without leaking the token.
    configure: (proxy) => {
      if (!operatorToken) return;
      proxy.on("proxyReq", (proxyReq) => {
        proxyReq.setHeader("Authorization", `Bearer ${operatorToken}`);
      });
    },
  };

  return {
  server: {
    host: "0.0.0.0",
    // The unified UI is http://127.0.0.1:5173/. The operator gateway is 8790.
    // The error sink keeps 8088. This config does not bind 8080.
    port: 5173,
    proxy: {
      "/frontier-api": {
        target: frontierUrl,
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/frontier-api/, ""),
      },
      "/stack-api": {
        target: stackUrl,
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/stack-api/, ""),
      },
      "/bridge-ws": {
        target: stackWsUrl,
        ws: true,
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/bridge-ws/, ""),
      },
      "/mcp-public": {
        target: mcpPublicUrl,
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/mcp-public/, "/mcp"),
      },
      "/harness-api": {
        target: harnessUrl,
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/harness-api/, "/api"),
      },
      "/operator-mcp": apiProxy,
      "/api": apiProxy,
      "/healthz": apiProxy,
      "/readyz": apiProxy,
    },
  },
  plugins: [react(), mode === "development" && componentTagger()].filter(Boolean),
  // The SGP4 Web Worker (src/bridge/globe/sgp4Worker.ts) imports satellite.js v7, whose
  // package entry re-exports optional WASM builds that use top-level await. Module
  // workers (`new Worker(url, { type: "module" })`) must therefore be emitted as ES.
  worker: {
    format: "es",
  },
  resolve: {
    alias: [
      {
        // satellite.js v7 optional Emscripten WASM runtimes (top-level await + node:* imports).
        // The SGP4 worker uses only the pure-JS API, so exclude the WASM payload from the bundle.
        find: /^#wasm-(single|multi)-thread$/,
        replacement: path.resolve(__dirname, "./src/bridge/globe/satelliteWasmStub.ts"),
      },
      {
        find: /^@\/integrations\/supabase\/client$/,
        replacement: path.resolve(__dirname, "./src/integrations/supabase/client.ts"),
      },
      {
        find: "@",
        replacement: path.resolve(__dirname, "./src"),
      },
    ],
  },
  build: {
    // The big trading/console route chunks (WarRoom, LegacyConsole) and recharts
    // legitimately exceed 500 kB; raise the warning bar so real regressions stand
    // out instead of drowning in expected noise. Splitting them further is staged.
    chunkSizeWarningLimit: 800,
    // Route-level chunks come from React.lazy in src/shell/nav.ts; these split
    // the big vendor groups so no chunk carries the whole platform.
    rollupOptions: {
      output: {
        manualChunks: {
          "vendor-react": ["react", "react-dom", "react-router-dom"],
          "vendor-radix": [
            "@radix-ui/react-dialog",
            "@radix-ui/react-dropdown-menu",
            "@radix-ui/react-popover",
            "@radix-ui/react-scroll-area",
            "@radix-ui/react-select",
            "@radix-ui/react-tabs",
            "@radix-ui/react-toast",
            "@radix-ui/react-tooltip",
          ],
          "vendor-charts": ["recharts"],
          "vendor-supabase": ["@supabase/supabase-js"],
        },
      },
    },
  },
  };
});

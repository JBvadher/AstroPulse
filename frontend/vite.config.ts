import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative base works for both https://<user>.github.io/<repo>/ and a custom domain.
export default defineConfig({
  build: { chunkSizeWarningLimit: 700 },
  base: "./",
  plugins: [react()],
});

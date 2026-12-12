import { defineConfig, loadEnv, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/** Content Security Policy for the built site. GitHub Pages can't send headers, so it goes in a meta tag, and only in
 * production builds (the dev server needs inline scripts). Scripts may only come from the site itself and Razorpay
 * checkout; data may only go to the API, place search and Razorpay. */
function csp(apiOrigin: string): Plugin {
  const policy = [
    "default-src 'self'",
    "script-src 'self' https://checkout.razorpay.com https://*.razorpay.com",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://*.razorpay.com",
    "font-src 'self' data: https://fonts.gstatic.com https://*.razorpay.com",
    "img-src 'self' data: blob: https://*.razorpay.com",
    ["connect-src 'self'", apiOrigin, "https://photon.komoot.io https://*.razorpay.com"].filter(Boolean).join(" "),
    "frame-src https://*.razorpay.com",
    "worker-src 'self'",
    "manifest-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
  ].join("; ");
  return {
    name: "astropulse-csp",
    apply: "build",
    transformIndexHtml: (html) =>
      html.replace('<meta charset="UTF-8" />', `<meta charset="UTF-8" />\n    <meta http-equiv="Content-Security-Policy" content="${policy}" />`),
  };
}

function originOf(url: string): string {
  try { return url ? new URL(url).origin : ""; } catch { return ""; }
}

// Relative base works for both https://<user>.github.io/<repo>/ and a custom domain.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  return {
    build: { chunkSizeWarningLimit: 700 },
    base: "./",
    plugins: [react(), csp(originOf(process.env.VITE_API_URL || env.VITE_API_URL || ""))],
  };
});

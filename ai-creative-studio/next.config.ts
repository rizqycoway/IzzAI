import type { NextConfig } from "next";

const storage = process.env.SUPABASE_URL ? new URL(process.env.SUPABASE_URL).origin : "";
const dev = process.env.NODE_ENV !== "production";
const csp = [
  "default-src 'self'", `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`, "style-src 'self' 'unsafe-inline'", "font-src 'self'",
  `img-src 'self' data: blob: ${storage}`, `connect-src 'self' ${storage}${dev ? " ws:" : ""}`, "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'",
].join("; ");

export default {
  poweredByHeader: false,
  serverExternalPackages: ["sharp", "undici"],
  async headers() {
    return [{ source: "/(.*)", headers: [
      { key: "Content-Security-Policy", value: csp }, { key: "X-Content-Type-Options", value: "nosniff" }, { key: "Referrer-Policy", value: "same-origin" },
      { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" }, { key: "Strict-Transport-Security", value: "max-age=31536000" },
    ] }];
  },
} satisfies NextConfig;

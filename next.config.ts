import fs from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

try {
  const rootEnvPath = path.resolve(__dirname, ".env");
  if (fs.existsSync(rootEnvPath)) {
    const lines = fs.readFileSync(rootEnvPath, "utf8").split(/\r?\n/);
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const eqIdx = trimmed.indexOf("=");
      if (eqIdx === -1) continue;
      const key = trimmed.slice(0, eqIdx).trim();
      let val = trimmed.slice(eqIdx + 1).trim();
      if (!val.startsWith('"') && !val.startsWith("'")) {
        const commentIdx = val.indexOf("#");
        if (commentIdx !== -1) {
          val = val.slice(0, commentIdx).trim();
        }
      } else {
        val = val.replace(/^["']|["']$/g, "");
      }
      if (key && !process.env[key] && val) {
        process.env[key] = val;
      }
    }
  }
} catch {
  // Ignore if root .env cannot be read
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: process.env.BUILD_STANDALONE === "true" ? "standalone" : undefined,
  skipTrailingSlashRedirect: true,
  poweredByHeader: false,
  env: {
    NEXT_PUBLIC_VOICE_PROVIDER:
      process.env.VOICE_PROVIDER ?? process.env.NEXT_PUBLIC_VOICE_PROVIDER ?? "auto",
    NEXT_PUBLIC_ELEVENLABS_VOICE_ID:
      process.env.ELEVENLABS_VOICE_ID ??
      process.env.NEXT_PUBLIC_ELEVENLABS_VOICE_ID ??
      "EXAVITQu4vr4xnSDxMaL",
    NEXT_PUBLIC_ELEVENLABS_AGENT_ID:
      process.env.ELEVENLABS_AGENT_ID ?? process.env.NEXT_PUBLIC_ELEVENLABS_AGENT_ID ?? "",
    NEXT_PUBLIC_VAPI_PUBLIC_KEY:
      process.env.VAPI_PUBLIC_KEY ?? process.env.NEXT_PUBLIC_VAPI_PUBLIC_KEY ?? "",
    NEXT_PUBLIC_VAPI_ASSISTANT_ID:
      process.env.VAPI_ASSISTANT_ID ?? process.env.NEXT_PUBLIC_VAPI_ASSISTANT_ID ?? "",
  },
  async rewrites() {
    const apiOrigin = process.env.BACKEND_INTERNAL_URL ?? "http://127.0.0.1:8000";
    // Django collection roots that require a trailing slash; all other /api/v1/* endpoints omit it.
    const trailingSlashPaths = [
      "/api/v1/patients",
      "/api/v1/referrals",
      "/api/v1/documents",
      "/api/v1/consents",
      "/api/v1/notifications",
      "/api/v1/audit/events",
      "/api/v1/schema",
      "/api/v1/schema/swagger-ui",
    ];
    return [
      ...trailingSlashPaths.map((p) => ({
        source: p,
        destination: `${apiOrigin}${p}/`,
      })),
      {
        source: "/api/:path*",
        destination: `${apiOrigin}/api/:path*`,
      },
    ];
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "same-origin" },
          { key: "Permissions-Policy", value: "microphone=(self), camera=(), geolocation=()" },
          { key: "X-Frame-Options", value: "DENY" },
        ],
      },
    ];
  },
};

export default nextConfig;

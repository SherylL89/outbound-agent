import type { NextConfig } from "next";

const raw = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const apiUrl = raw.startsWith("http") ? raw : `https://${raw}`;

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${apiUrl}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;

import type { NextConfig } from "next";

// The browser talks only to the Next server; /api/* is proxied to FastAPI.
const backend = process.env.SALES_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${backend}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;

import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8001",
    NEXT_PUBLIC_ARIADNE_URL: process.env.NEXT_PUBLIC_ARIADNE_URL ?? "http://127.0.0.1:8002",
  },
};

export default nextConfig;

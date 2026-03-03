import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  outputFileTracingIncludes: {
    "/api/exercises": ["./data/**/*"],
    "/api/workout/generate": ["./data/**/*"],
  },
};

export default nextConfig;

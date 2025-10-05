import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: false, // Disable to prevent double WebSocket connections
  
  // Allow all local network devices to access the dev server
  // @ts-ignore - allowedDevOrigins is a new feature, types not yet updated
  allowedDevOrigins: [
    "192.168.29.236",  // Allow specific IP
    "192.168.*.*",     // Allow all IPs in local network
  ],
};

export default nextConfig;

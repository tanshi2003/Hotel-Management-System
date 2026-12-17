import type { NextConfig } from "next";

const onGitHubPages = process.env.GITHUB_PAGES === "true";
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  ...(onGitHubPages ? { basePath: "/Hotel-Management-System", assetPrefix: "/Hotel-Management-System/" } : {}),
  poweredByHeader: false,
};
export default nextConfig;

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    // This runs on the Next.js server. The browser always uses /api.
    // Docker uses "backend", a local node dev server uses localhost.
    const upstream = (
      process.env.API_INTERNAL_URL || "http://localhost:8000"
    ).replace(/\/$/, "");
    return [
      { source: "/api/:path*", destination: `${upstream}/api/:path*` }
    ];
  },
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "crests.football-data.org" },
      { protocol: "https", hostname: "**" }
    ]
  }
};

export default nextConfig;


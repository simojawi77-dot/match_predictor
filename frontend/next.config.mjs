/** @type {import('next').NextConfig} */
const staticExport = process.env.CLOUDFLARE_STATIC_EXPORT === "1";

const nextConfig = {
  reactStrictMode: true,
  ...(staticExport
    ? { output: "export", trailingSlash: true }
    : {
        async rewrites() {
          // Node/Docker uses its existing Next.js reverse proxy to FastAPI.
          const upstream = (
            process.env.API_INTERNAL_URL || "http://localhost:8000"
          ).replace(/\/$/, "");
          return [
            { source: "/api/:path*", destination: upstream + "/api/:path*" },
          ];
        },
        async redirects() {
          return [
            { source: "/match/:id", destination: "/match?id=:id", permanent: false },
          ];
        },
      }),
  images: {
    ...(staticExport ? { unoptimized: true } : {}),
    remotePatterns: [
      { protocol: "https", hostname: "crests.football-data.org" },
      { protocol: "https", hostname: "**" },
    ],
  },
};

export default nextConfig;

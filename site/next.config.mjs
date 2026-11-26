/** Static export: every page is pre-rendered at build time from the repository's documents and model data. */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  // The documents live one level up (../plan, ../analysis ...); allow tracing outside site/.
  outputFileTracingRoot: new URL("..", import.meta.url).pathname,
};

export default nextConfig;

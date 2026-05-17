export function resolveApiUrl(path: string, baseUrl = ""): string {
  if (!baseUrl) return path.startsWith("/") ? path : `/${path}`;

  const normalizedBase = baseUrl.replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${normalizedBase}${normalizedPath}`;
}

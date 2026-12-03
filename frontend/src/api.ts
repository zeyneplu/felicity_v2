/** Base URL of the Felicity API. Empty = same origin (Vite proxies it in dev). */
export const API_BASE: string = import.meta.env.VITE_API_URL ?? "";

export function apiUrl(path: string, base: string = API_BASE): string {
  return base.replace(/\/+$/, "") + path;
}

export interface Health {
  status: string;
  version: string;
  classifier: { name: string; reason: string };
  disclaimer: string;
}

export async function getHealth(signal?: AbortSignal): Promise<Health> {
  const res = await fetch(apiUrl("/health"), { signal });
  if (!res.ok) throw new Error(`Health check failed: HTTP ${res.status}`);
  return (await res.json()) as Health;
}

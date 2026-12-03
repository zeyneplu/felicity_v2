import type { BreathingPattern } from "./breathing";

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

export interface Support {
  emotion: string;
  affirmation: string;
  breathing: BreathingPattern;
}

export interface ClassifyResult {
  emotion: string;
  confidence: number;
  probabilities: Record<string, number>;
  model: string;
  support: Support;
  disclaimer: string;
}

/** Send one frame (a data URL) for classification. The frame is not kept. */
export async function classifyFrame(image: string, signal?: AbortSignal): Promise<ClassifyResult> {
  const res = await fetch(apiUrl("/api/classify"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ image }),
    signal,
  });
  if (!res.ok) throw new Error(`Classify failed: HTTP ${res.status}`);
  return (await res.json()) as ClassifyResult;
}

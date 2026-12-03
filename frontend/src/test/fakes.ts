import { vi } from "vitest";

/** Replace global fetch with one that answers /health with `body` (or fails). */
export function fakeHealth(body: unknown, { ok = true, reject = false } = {}) {
  const fetchMock = vi.fn(async () => {
    if (reject) throw new TypeError("Failed to fetch");
    return new Response(JSON.stringify(body), { status: ok ? 200 : 500 });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** Spy on getUserMedia so tests can prove the camera is NOT requested. */
export function spyCamera() {
  const getUserMedia = vi.fn(async () => ({}) as MediaStream);
  Object.defineProperty(navigator, "mediaDevices", {
    value: { getUserMedia },
    configurable: true,
  });
  return getUserMedia;
}

export const STUB_HEALTH = {
  status: "ok",
  version: "0.1.0",
  classifier: { name: "stub", reason: "MODEL_PATH is not set; using the stub classifier." },
  disclaimer: "Felicity is a wellness support tool, not a medical device.",
};

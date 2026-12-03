import { describe, expect, it, vi } from "vitest";

import { apiUrl } from "./api";

describe("apiUrl", () => {
  it("uses same-origin paths by default", () => {
    expect(apiUrl("/health", "")).toBe("/health");
  });

  it("prefixes a configured base URL without doubling slashes", () => {
    expect(apiUrl("/health", "http://localhost:8000/")).toBe("http://localhost:8000/health");
  });
});

describe("classifyFrame", () => {
  it("POSTs the frame as JSON to /api/classify and returns the result", async () => {
    const { classifyFrame } = await import("./api");
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ emotion: "happy" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const out = await classifyFrame("data:image/jpeg;base64,AAAA");
    expect(out.emotion).toBe("happy");
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/classify");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ image: "data:image/jpeg;base64,AAAA" });
  });

  it("rejects on an error status", async () => {
    const { classifyFrame } = await import("./api");
    vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 400 })));
    await expect(classifyFrame("x")).rejects.toThrow(/400/);
  });
});

import { describe, expect, it } from "vitest";

import { apiUrl } from "./api";

describe("apiUrl", () => {
  it("uses same-origin paths by default", () => {
    expect(apiUrl("/health", "")).toBe("/health");
  });

  it("prefixes a configured base URL without doubling slashes", () => {
    expect(apiUrl("/health", "http://localhost:8000/")).toBe("http://localhost:8000/health");
  });
});

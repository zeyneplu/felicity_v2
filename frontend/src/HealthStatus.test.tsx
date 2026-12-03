import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import HealthStatus from "./HealthStatus";
import { fakeHealth, STUB_HEALTH } from "./test/fakes";

describe("HealthStatus", () => {
  it("calls the backend health endpoint", async () => {
    const fetchMock = fakeHealth(STUB_HEALTH);
    render(<HealthStatus />);
    await screen.findByText(/connected/i);
    expect(fetchMock).toHaveBeenCalledWith("/health", expect.anything());
  });

  it("warns that the stub is demo mode, not a real model", async () => {
    fakeHealth(STUB_HEALTH);
    render(<HealthStatus />);
    expect(await screen.findByText(/demo mode/i)).toBeInTheDocument();
    expect(screen.getByText(/not a trained model/i)).toBeInTheDocument();
  });

  it("names the Keras model and shows no demo warning when one is loaded", async () => {
    fakeHealth({ ...STUB_HEALTH, classifier: { name: "keras", reason: "Loaded Keras model from emotion.keras." } });
    render(<HealthStatus />);
    expect(await screen.findByText(/keras/i)).toBeInTheDocument();
    expect(screen.queryByText(/demo mode/i)).not.toBeInTheDocument();
  });

  it("says the backend is unreachable when the request fails", async () => {
    fakeHealth(null, { reject: true });
    render(<HealthStatus />);
    expect(await screen.findByText(/can't reach the felicity server/i)).toBeInTheDocument();
  });

  it("treats an error status as unreachable", async () => {
    fakeHealth({ detail: "boom" }, { ok: false });
    render(<HealthStatus />);
    expect(await screen.findByText(/can't reach the felicity server/i)).toBeInTheDocument();
  });
});

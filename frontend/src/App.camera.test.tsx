import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import App from "./App";
import { fakeHealth, STUB_HEALTH } from "./test/fakes";

describe("App camera flow", () => {
  it("starts the camera only after consent and returns to the consent screen on stop", async () => {
    fakeHealth(STUB_HEALTH);
    const track = { stop: vi.fn() };
    const getUserMedia = vi.fn(async () => ({ getTracks: () => [track] }) as unknown as MediaStream);
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
    render(<App />);
    expect(getUserMedia).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: /allow camera/i }));
    expect(getUserMedia).toHaveBeenCalledTimes(1);
    await userEvent.click(await screen.findByRole("button", { name: /stop camera/i }));
    expect(track.stop).toHaveBeenCalled();
    expect(screen.getByRole("heading", { name: /before we use your camera/i })).toBeInTheDocument();
  });
});

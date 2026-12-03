import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import BreathingGuide from "./BreathingGuide";

const PATTERN = { name: "Long exhale", inhale: 4, hold: 0, exhale: 6, hold_after: 0, cycles: 1 };

describe("BreathingGuide", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("waits for the user to start", () => {
    render(<BreathingGuide pattern={PATTERN} />);
    expect(screen.getByRole("button", { name: /start long exhale/i })).toBeInTheDocument();
    expect(screen.queryByText(/breathe in/i)).not.toBeInTheDocument();
  });

  it("guides through the phases and finishes", async () => {
    render(<BreathingGuide pattern={PATTERN} />);
    fireEvent.click(screen.getByRole("button", { name: /start long exhale/i }));
    expect(screen.getByText(/breathe in/i)).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4500);
    });
    expect(screen.getByText(/breathe out/i)).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(6000);
    });
    expect(screen.getByText(/well done/i)).toBeInTheDocument();
  });
});

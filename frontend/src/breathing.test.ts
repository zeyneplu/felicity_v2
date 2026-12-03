import { describe, expect, it } from "vitest";

import { breathingPhase } from "./breathing";

const BOX = { name: "Box breathing", inhale: 4, hold: 4, exhale: 4, hold_after: 4, cycles: 2 };
const LONG_EXHALE = { name: "Long exhale", inhale: 4, hold: 0, exhale: 6, hold_after: 0, cycles: 1 };

describe("breathingPhase", () => {
  it.each([
    [0, "inhale", 4, 1],
    [4.5, "hold", 3.5, 1],
    [9, "exhale", 3, 1],
    [13, "rest", 3, 1],
    [16, "inhale", 4, 2],
    [31.9, "rest", 0.1, 2],
  ])("box breathing at %ss is %s with %ss left (cycle %i)", (t, phase, left, cycle) => {
    const p = breathingPhase(BOX, t);
    expect(p.done).toBe(false);
    expect(p.phase).toBe(phase);
    expect(p.secondsLeft).toBeCloseTo(left as number, 5);
    expect(p.cycle).toBe(cycle);
  });

  it("is done after the last cycle", () => {
    expect(breathingPhase(BOX, 32).done).toBe(true);
  });

  it("skips zero-length phases", () => {
    expect(breathingPhase(LONG_EXHALE, 4).phase).toBe("exhale");
    expect(breathingPhase(LONG_EXHALE, 10).done).toBe(true);
  });
});

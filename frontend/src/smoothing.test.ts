import { describe, expect, it } from "vitest";

import { createSmoother } from "./smoothing";

const P = (top: string, p = 0.7) => {
  const labels = ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"];
  const rest = (1 - p) / 6;
  return Object.fromEntries(labels.map((l) => [l, l === top ? p : rest]));
};

describe("createSmoother", () => {
  it("shows the first frame's top emotion straight away", () => {
    const s = createSmoother();
    expect(s.update(P("happy"))).toBe("happy");
  });

  it("ignores a single contradicting frame", () => {
    const s = createSmoother();
    s.update(P("happy"));
    s.update(P("happy"));
    expect(s.update(P("sad", 0.95))).toBe("happy");
  });

  it("switches once a new emotion has led the smoothed scores for 3 frames in a row", () => {
    const s = createSmoother({ alpha: 0.6, switchAfter: 3 });
    s.update(P("happy"));
    // EMA alpha .6: after the 1st sad frame sad=.44, happy=.31, so sad leads from then on.
    expect(s.update(P("sad"))).toBe("happy");
    expect(s.update(P("sad"))).toBe("happy");
    expect(s.update(P("sad"))).toBe("sad");
  });

  it("resets the switch count when the old emotion leads again", () => {
    const s = createSmoother({ alpha: 0.9, switchAfter: 3 });
    s.update(P("happy"));
    s.update(P("sad"));
    s.update(P("sad"));
    s.update(P("happy")); // breaks the run
    s.update(P("sad"));
    expect(s.update(P("sad"))).toBe("happy");
    expect(s.update(P("sad"))).toBe("sad");
  });

  it("smooths probabilities with an exponential moving average", () => {
    const s = createSmoother({ alpha: 0.5 });
    s.update({ happy: 1, sad: 0 });
    s.update({ happy: 0, sad: 1 });
    expect(s.scores()).toEqual({ happy: 0.5, sad: 0.5 });
    s.update({ happy: 0, sad: 1 });
    expect(s.scores()).toEqual({ happy: 0.25, sad: 0.75 });
  });
});

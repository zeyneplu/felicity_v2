/**
 * Steadies the live emotion guess so feedback does not flicker.
 *
 * Probabilities are smoothed with an exponential moving average, and the shown
 * emotion only changes once a different emotion has led the smoothed scores
 * for `switchAfter` consecutive frames.
 */
export type Probabilities = Record<string, number>;

export function createSmoother({ alpha = 0.4, switchAfter = 3 }: { alpha?: number; switchAfter?: number } = {}) {
  let scores: Probabilities | null = null;
  let shown: string | null = null;
  let candidate: string | null = null;
  let run = 0;

  const leader = (p: Probabilities) => Object.entries(p).reduce((a, b) => (b[1] > a[1] ? b : a))[0];

  return {
    update(probs: Probabilities): string {
      if (scores === null) {
        scores = { ...probs };
      } else {
        const prev: Probabilities = scores;
        scores = Object.fromEntries(
          Object.keys(probs).map((k) => [k, alpha * probs[k] + (1 - alpha) * (prev[k] ?? 0)]),
        );
      }
      const top = leader(scores);
      if (shown === null) {
        shown = top;
      } else if (top === shown) {
        candidate = null;
        run = 0;
      } else {
        run = top === candidate ? run + 1 : 1;
        candidate = top;
        if (run >= switchAfter) {
          shown = top;
          candidate = null;
          run = 0;
        }
      }
      return shown;
    },
    scores(): Probabilities {
      return { ...(scores ?? {}) };
    },
  };
}

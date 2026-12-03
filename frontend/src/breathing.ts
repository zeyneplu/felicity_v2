/** Breathing exercise timing (all values in seconds), as served by /api/support. */
export interface BreathingPattern {
  name: string;
  inhale: number;
  hold: number;
  exhale: number;
  hold_after: number;
  cycles: number;
}

export type Phase = "inhale" | "hold" | "exhale" | "rest";

export interface PhaseState {
  phase: Phase;
  secondsLeft: number;
  /** Length of the current phase, for animation timing. */
  duration: number;
  cycle: number;
  done: boolean;
}

export function breathingPhase(p: BreathingPattern, t: number): PhaseState {
  const phases: [Phase, number][] = (
    [
      ["inhale", p.inhale],
      ["hold", p.hold],
      ["exhale", p.exhale],
      ["rest", p.hold_after],
    ] as [Phase, number][]
  ).filter(([, d]) => d > 0);
  const cycleLength = phases.reduce((sum, [, d]) => sum + d, 0);

  if (cycleLength <= 0 || t >= p.cycles * cycleLength) {
    return { phase: "rest", secondsLeft: 0, duration: 0, cycle: p.cycles, done: true };
  }
  const cycle = Math.floor(t / cycleLength) + 1;
  let within = t - (cycle - 1) * cycleLength;
  for (const [phase, d] of phases) {
    if (within < d) return { phase, secondsLeft: d - within, duration: d, cycle, done: false };
    within -= d;
  }
  /* c8 ignore next */
  return { phase: "rest", secondsLeft: 0, duration: 0, cycle, done: true };
}

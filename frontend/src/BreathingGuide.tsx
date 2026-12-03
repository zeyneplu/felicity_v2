import { useEffect, useState } from "react";

import { breathingPhase, type BreathingPattern, type Phase } from "./breathing";

const LABEL: Record<Phase, string> = {
  inhale: "Breathe in",
  hold: "Hold",
  exhale: "Breathe out",
  rest: "Rest",
};

export default function BreathingGuide({ pattern }: { pattern: BreathingPattern }) {
  // The pattern is fixed when the exercise starts, so a change in the live
  // emotion guess never interrupts an exercise in progress.
  const [active, setActive] = useState<{ pattern: BreathingPattern; startedAt: number } | null>(null);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!active) return;
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [active]);

  if (!active) {
    return (
      <button type="button" className="secondary" onClick={() => { const t = Date.now(); setNow(t); setActive({ pattern, startedAt: t }); }}>
        Start {pattern.name.toLowerCase()} ({pattern.cycles} rounds)
      </button>
    );
  }

  const state = breathingPhase(active.pattern, (now - active.startedAt) / 1000);
  if (state.done) {
    return (
      <div className="breathing">
        <p>Well done. Notice how you feel now.</p>
        <button type="button" className="secondary" onClick={() => setActive(null)}>
          Close
        </button>
      </div>
    );
  }

  return (
    <div className="breathing" aria-live="polite">
      <div
        className={`breathing__circle breathing__circle--${state.phase}`}
        style={{ transitionDuration: `${state.duration}s` }}
        aria-hidden="true"
      />
      <p className="breathing__label">
        {LABEL[state.phase]} · {Math.ceil(state.secondsLeft)}
      </p>
      <p className="breathing__meta">
        {active.pattern.name}, round {state.cycle} of {active.pattern.cycles}
      </p>
      <button type="button" className="secondary" onClick={() => setActive(null)}>
        Stop exercise
      </button>
    </div>
  );
}

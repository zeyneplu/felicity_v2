import { useEffect, useState } from "react";

import { getHealth, type Health } from "./api";

type State = { kind: "loading" } | { kind: "ok"; health: Health } | { kind: "down" };

export default function HealthStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const ctrl = new AbortController();
    getHealth(ctrl.signal)
      .then((health) => setState({ kind: "ok", health }))
      .catch(() => {
        if (!ctrl.signal.aborted) setState({ kind: "down" });
      });
    return () => ctrl.abort();
  }, []);

  if (state.kind === "loading") return <p className="status">Checking the Felicity server…</p>;
  if (state.kind === "down")
    return (
      <p className="status status--down" role="alert">
        Can't reach the Felicity server. Is the backend running on port 8000?
      </p>
    );

  const { classifier } = state.health;
  return (
    <div className="status">
      <p>
        Connected to the Felicity server · classifier: <strong>{classifier.name}</strong>
      </p>
      {classifier.name === "stub" && (
        <p className="status--demo" role="note">
          Demo mode: the server is using a placeholder, not a trained model. Its "emotion" is not a
          reading of your face.
        </p>
      )}
    </div>
  );
}

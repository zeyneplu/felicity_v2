import { useState } from "react";

import ConsentScreen from "./ConsentScreen";
import Disclaimer from "./Disclaimer";
import HealthStatus from "./HealthStatus";

type Consent = "unasked" | "allowed" | "declined";

export default function App() {
  // Consent is deliberately not persisted: every visit asks again.
  const [consent, setConsent] = useState<Consent>("unasked");

  return (
    <div className="app">
      <header>
        <h1>Felicity</h1>
        <p className="tagline">A moment to check in with yourself.</p>
      </header>

      <HealthStatus />

      <main>
        {consent === "unasked" && (
          <ConsentScreen onAllow={() => setConsent("allowed")} onDecline={() => setConsent("declined")} />
        )}
        {consent === "allowed" && (
          <section className="card">
            <h2>Camera allowed</h2>
            <p>The live camera view is not built yet; it comes in the next step.</p>
          </section>
        )}
        {consent === "declined" && (
          <section className="card">
            <h2>That's okay</h2>
            <p>The camera stays off. Nothing has been recorded.</p>
            <button type="button" className="secondary" onClick={() => setConsent("unasked")}>
              I've changed my mind
            </button>
          </section>
        )}
      </main>

      <footer>
        <Disclaimer />
      </footer>
    </div>
  );
}

interface Props {
  onAllow: () => void;
  onDecline: () => void;
}

export default function ConsentScreen({ onAllow, onDecline }: Props) {
  return (
    <section className="card" aria-labelledby="consent-title">
      <h2 id="consent-title">Before we use your camera</h2>
      <ul>
        <li>Felicity looks at your face to guess how you might be feeling and offer a gentle response.</li>
        <li>
          Frames go only to the Felicity server you are running yourself. They are processed in
          memory, discarded straight after, and never stored or shared.
        </li>
        <li>You can turn the camera off at any time.</li>
      </ul>
      <div className="actions">
        <button type="button" onClick={onAllow}>
          Allow camera
        </button>
        <button type="button" className="secondary" onClick={onDecline}>
          Not now
        </button>
      </div>
    </section>
  );
}

import { useEffect, useRef, useState } from "react";

import { classifyFrame, type ClassifyResult, type Support } from "./api";
import BreathingGuide from "./BreathingGuide";
import { captureFrame } from "./capture";
import { createSmoother } from "./smoothing";

interface Props {
  onStop: () => void;
  capture?: (video: HTMLVideoElement | null) => string | null;
  classify?: (image: string, signal?: AbortSignal) => Promise<ClassifyResult>;
  intervalMs?: number;
}

type CameraState = "starting" | "live" | "denied";

export default function CameraView({ onStop, capture = captureFrame, classify = classifyFrame, intervalMs = 750 }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const stopRef = useRef<() => void>(() => {});
  const [camera, setCamera] = useState<CameraState>("starting");
  const [shown, setShown] = useState<{ emotion: string; support: Support } | null>(null);
  const [model, setModel] = useState<string | null>(null);
  const [frameError, setFrameError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setInterval> | undefined;
    let inFlight = false;
    const abort = new AbortController();
    const smoother = createSmoother();
    let current: string | null = null;

    const stopAll = () => {
      cancelled = true;
      if (timer) clearInterval(timer);
      abort.abort();
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    };
    stopRef.current = stopAll;

    const tick = () => {
      if (inFlight || cancelled) return;
      const frame = capture(videoRef.current);
      if (!frame) return;
      inFlight = true;
      classify(frame, abort.signal)
        .then((r) => {
          if (cancelled) return;
          const emotion = smoother.update(r.probabilities);
          if (emotion !== current) {
            current = emotion;
            // r.support matches r.emotion, which equals the smoothed emotion
            // whenever the switch rule fires on a sustained change.
            setShown({ emotion, support: r.support.emotion === emotion ? r.support : { ...r.support, emotion } });
          }
          setModel(r.model);
          setFrameError(false);
        })
        .catch(() => {
          if (!cancelled) setFrameError(true);
        })
        .finally(() => {
          inFlight = false;
        });
    };

    navigator.mediaDevices
      .getUserMedia({ video: true, audio: false })
      .then((stream) => {
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        const video = videoRef.current;
        if (video) {
          video.srcObject = stream;
          video.play()?.catch(() => {});
        }
        setCamera("live");
        timer = setInterval(tick, intervalMs);
      })
      .catch(() => {
        if (!cancelled) setCamera("denied");
      });

    return stopAll;
  }, [capture, classify, intervalMs]);

  const stop = () => {
    stopRef.current();
    onStop();
  };

  return (
    <section className="card camera" aria-label="Live check-in">
      {camera === "denied" ? (
        <p role="alert">
          Felicity couldn't open your camera. You may have said no in the browser, or another app is
          using it. That's okay — nothing was recorded.
        </p>
      ) : (
        <video ref={videoRef} className="camera__video" muted playsInline aria-label="Your camera" />
      )}

      {model === "stub" && (
        <p className="status--demo" role="note">
          Demo mode: this guess comes from a placeholder, not a trained model. It is not a reading of
          your face.
        </p>
      )}
      {frameError && <p className="status">Felicity couldn't read that frame; trying again…</p>}

      {shown && (
        <div className="feedback">
          <p className="feedback__guess">
            Felicity's guess: <strong>{shown.emotion}</strong>
          </p>
          <p className="feedback__affirmation">{shown.support.affirmation}</p>
          <BreathingGuide pattern={shown.support.breathing} />
        </div>
      )}

      <div className="actions">
        <button type="button" onClick={stop}>
          Stop camera
        </button>
      </div>
    </section>
  );
}

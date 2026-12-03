import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { ClassifyResult } from "./api";
import CameraView from "./CameraView";

const FRAME = "data:image/jpeg;base64,SECRETFRAMEBYTES";

function result(emotion: string, extra: Partial<ClassifyResult> = {}): ClassifyResult {
  const labels = ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"];
  return {
    emotion,
    confidence: 0.7,
    probabilities: Object.fromEntries(labels.map((l) => [l, l === emotion ? 0.7 : 0.05])),
    model: "keras",
    support: {
      emotion,
      affirmation: `Affirmation for ${emotion}`,
      breathing: { name: "Box breathing", inhale: 4, hold: 4, exhale: 4, hold_after: 4, cycles: 4 },
    },
    disclaimer: "not a medical device",
    ...extra,
  };
}

function fakeCamera({ deny = false } = {}) {
  const track = { stop: vi.fn() };
  const stream = { getTracks: () => [track] } as unknown as MediaStream;
  const getUserMedia = vi.fn(async () => {
    if (deny) throw new DOMException("Permission denied", "NotAllowedError");
    return stream;
  });
  Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
  return { getUserMedia, track };
}

async function tick(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

describe("CameraView", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("asks for video only, never audio", async () => {
    const { getUserMedia } = fakeCamera();
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy")} />);
    await tick(0);
    expect(getUserMedia).toHaveBeenCalledWith({ video: true, audio: false });
  });

  it("explains gently when camera permission is denied", async () => {
    fakeCamera({ deny: true });
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy")} />);
    await tick(0); // findBy* polls with timers, which are fake here
    expect(screen.getByText(/couldn't open your camera/i)).toBeInTheDocument();
  });

  it("classifies a frame on each interval and shows the guess and an affirmation", async () => {
    fakeCamera();
    const classify = vi.fn(async () => result("sad"));
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={classify} intervalMs={750} />);
    await tick(750);
    expect(classify).toHaveBeenCalledTimes(1);
    expect(classify).toHaveBeenCalledWith(FRAME, expect.anything());
    expect(screen.getByText(/felicity's guess/i)).toHaveTextContent(/sad/i);
    expect(screen.getByText("Affirmation for sad")).toBeInTheDocument();
    await tick(750);
    expect(classify).toHaveBeenCalledTimes(2);
  });

  it("skips frames while a request is still in flight", async () => {
    fakeCamera();
    let release: (r: ClassifyResult) => void = () => {};
    const classify = vi.fn(() => new Promise<ClassifyResult>((r) => (release = r)));
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={classify} intervalMs={500} />);
    await tick(2000);
    expect(classify).toHaveBeenCalledTimes(1);
    await act(async () => release(result("happy")));
    await tick(500);
    expect(classify).toHaveBeenCalledTimes(2);
  });

  it("does not send anything while the video has no frame yet", async () => {
    fakeCamera();
    const classify = vi.fn(async () => result("happy"));
    render(<CameraView onStop={() => {}} capture={() => null} classify={classify} intervalMs={500} />);
    await tick(2000);
    expect(classify).not.toHaveBeenCalled();
  });

  it("keeps the affirmation steady while the guessed emotion is unchanged", async () => {
    fakeCamera();
    let n = 0;
    const classify = vi.fn(async () => result("happy", { support: { ...result("happy").support, affirmation: `A${n++}` } }));
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={classify} intervalMs={500} />);
    await tick(500);
    expect(screen.getByText("A0")).toBeInTheDocument();
    await tick(1500);
    expect(classify.mock.calls.length).toBeGreaterThanOrEqual(3);
    expect(screen.getByText("A0")).toBeInTheDocument();
  });

  it("does not flip the guess on a single different frame", async () => {
    fakeCamera();
    const seq = ["happy", "happy", "angry", "happy"];
    let i = 0;
    const classify = vi.fn(async () => result(seq[Math.min(i++, seq.length - 1)]));
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={classify} intervalMs={500} />);
    await tick(2000);
    expect(classify).toHaveBeenCalledTimes(4);
    expect(screen.getByText(/felicity's guess/i)).toHaveTextContent(/happy/i);
  });

  it("shows the demo-mode note on every result from the stub", async () => {
    fakeCamera();
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy", { model: "stub" })} intervalMs={500} />);
    await tick(500);
    expect(screen.getByText(/demo mode/i)).toBeInTheDocument();
  });

  it("shows no demo-mode note for a real model", async () => {
    fakeCamera();
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy")} intervalMs={500} />);
    await tick(500);
    expect(screen.queryByText(/demo mode/i)).not.toBeInTheDocument();
  });

  it("keeps going after a failed request and says so gently", async () => {
    fakeCamera();
    const classify = vi.fn().mockRejectedValueOnce(new Error("HTTP 500")).mockResolvedValue(result("neutral"));
    render(<CameraView onStop={() => {}} capture={() => FRAME} classify={classify} intervalMs={500} />);
    await tick(500);
    expect(screen.getByText(/couldn't read that frame/i)).toBeInTheDocument();
    await tick(500);
    expect(screen.getByText(/felicity's guess/i)).toHaveTextContent(/neutral/i);
    expect(screen.queryByText(/couldn't read that frame/i)).not.toBeInTheDocument();
  });

  it("stops the camera and the loop when the user presses Stop", async () => {
    const { track } = fakeCamera();
    const onStop = vi.fn();
    const classify = vi.fn(async () => result("happy"));
    render(<CameraView onStop={onStop} capture={() => FRAME} classify={classify} intervalMs={500} />);
    await tick(500);
    fireEvent.click(screen.getByRole("button", { name: /stop camera/i }));
    expect(track.stop).toHaveBeenCalled();
    expect(onStop).toHaveBeenCalled();
    const calls = classify.mock.calls.length;
    await tick(2000);
    expect(classify).toHaveBeenCalledTimes(calls);
  });

  it("stops the camera when unmounted", async () => {
    const { track } = fakeCamera();
    const { unmount } = render(<CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy")} />);
    await tick(0);
    unmount();
    expect(track.stop).toHaveBeenCalled();
  });

  it("never logs, stores or renders frame data", async () => {
    fakeCamera();
    const spies = (["log", "info", "debug", "warn", "error"] as const).map((m) => vi.spyOn(console, m));
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const { container } = render(
      <CameraView onStop={() => {}} capture={() => FRAME} classify={async () => result("happy")} intervalMs={500} />,
    );
    await tick(2000);
    for (const spy of spies) {
      for (const call of spy.mock.calls) expect(JSON.stringify(call)).not.toContain("SECRETFRAMEBYTES");
    }
    expect(setItem).not.toHaveBeenCalled();
    expect(container.innerHTML).not.toContain("SECRETFRAMEBYTES");
    expect(container.querySelector("img")).toBeNull();
  });
});

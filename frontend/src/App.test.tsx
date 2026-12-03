import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import App from "./App";
import { fakeHealth, spyCamera, STUB_HEALTH } from "./test/fakes";

describe("App", () => {
  it("always shows the not-a-medical-tool disclaimer and a crisis pointer", async () => {
    fakeHealth(STUB_HEALTH);
    render(<App />);
    expect(screen.getByText(/not a medical tool/i)).toBeInTheDocument();
    expect(screen.getByText(/crisis/i)).toBeInTheDocument();
  });

  it("asks for consent first and does not touch the camera before it", async () => {
    fakeHealth(STUB_HEALTH);
    const camera = spyCamera();
    render(<App />);
    expect(screen.getByRole("heading", { name: /before we use your camera/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /allow camera/i })).toBeInTheDocument();
    expect(camera).not.toHaveBeenCalled();
  });

  it("explains that frames stay with the user's own server and are discarded", () => {
    fakeHealth(STUB_HEALTH);
    render(<App />);
    expect(screen.getByText(/never stored/i)).toBeInTheDocument();
    expect(screen.getByText(/discarded/i)).toBeInTheDocument();
  });

  it("records consent when the user allows the camera", async () => {
    fakeHealth(STUB_HEALTH);
    render(<App />);
    await userEvent.click(screen.getByRole("button", { name: /allow camera/i }));
    expect(screen.queryByRole("heading", { name: /before we use your camera/i })).not.toBeInTheDocument();
    expect(screen.getByText(/camera allowed/i)).toBeInTheDocument();
  });

  it("keeps the camera off when the user declines, and lets them change their mind", async () => {
    fakeHealth(STUB_HEALTH);
    const camera = spyCamera();
    render(<App />);
    await userEvent.click(screen.getByRole("button", { name: /not now/i }));
    expect(screen.getByText(/camera stays off/i)).toBeInTheDocument();
    expect(camera).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: /changed my mind/i }));
    expect(screen.getByRole("button", { name: /allow camera/i })).toBeInTheDocument();
  });
});

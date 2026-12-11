import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";
import { getSessionToken } from "@/lib/api";

import Screen from "./Start";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

function renderScreen() {
  render(
    <MemoryRouter>
      <Screen />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.mocked(api.GET).mockReset();
  vi.mocked(api.POST).mockReset();
  window.localStorage.clear();
});

describe("Start a Demo", () => {
  it("[AC-001] shows a confirmation of how many entries were loaded by resource type", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ jobId: "job-1", status: "queued" }));
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        byResourceType: { Patient: 1, Observation: 12 },
        skipped: [],
        recordCount: 13,
        claimCount: 0,
      }),
    );

    renderScreen();
    const user = userEvent.setup();
    await user.click(
      screen.getByRole("button", { name: /Load the Marisol Vega persona, synth-hero-01/i }),
    );

    await waitFor(() => {
      expect(screen.getByText("1 Patient loaded")).toBeInTheDocument();
      expect(screen.getByText("12 Observation loaded")).toBeInTheDocument();
    });
  });

  it("[AC-002] reports an unsupported resource type as skipped without aborting the load", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ jobId: "job-2", status: "queued" }));
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        byResourceType: { Patient: 1 },
        skipped: [{ resourceType: "ImagingStudy", count: 2 }],
        recordCount: 1,
        claimCount: 0,
      }),
    );

    renderScreen();
    const user = userEvent.setup();
    await user.click(
      screen.getByRole("button", { name: /Load the Marisol Vega persona, synth-hero-01/i }),
    );

    await waitFor(() => {
      expect(screen.getByText("1 Patient loaded")).toBeInTheDocument();
      expect(screen.getByText("2 ImagingStudy skipped, not supported")).toBeInTheDocument();
    });
  });

  it("[AC-003] marks the loaded data as synthetic with no real patient identifiers", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ jobId: "job-3", status: "queued" }));
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        byResourceType: { Patient: 1 },
        skipped: [],
        recordCount: 1,
        claimCount: 0,
      }),
    );

    renderScreen();
    const user = userEvent.setup();
    await user.click(
      screen.getByRole("button", { name: /Load the Marisol Vega persona, synth-hero-01/i }),
    );

    await waitFor(() => {
      expect(screen.getByText("synthetic data — no real patient identifiers")).toBeInTheDocument();
    });
  });

  it("[AC-001] shows a loading state while the persona is being ingested", async () => {
    let resolvePost: (value: {
      data: { jobId: string; status: string };
      response: Response;
    }) => void = () => {};
    vi.mocked(api.POST).mockReturnValue(
      new Promise((resolve) => {
        resolvePost = resolve;
      }),
    );
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ byResourceType: { Patient: 1 }, skipped: [], recordCount: 1, claimCount: 0 }),
    );

    renderScreen();
    const user = userEvent.setup();
    const button = screen.getByRole("button", {
      name: /Load the Marisol Vega persona, synth-hero-01/i,
    });
    await user.click(button);

    expect(screen.getByText("loading persona…")).toBeInTheDocument();
    resolvePost(apiOk({ jobId: "job-4", status: "queued" }));
    await waitFor(() => expect(button).not.toBeDisabled());
  });

  it("[AC-001] shows an error without losing the screen when the ingest call fails", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: [{ loc: ["path", "id"], msg: "not found", type: "value_error" }] }, 404),
    );

    renderScreen();
    const user = userEvent.setup();
    await user.click(
      screen.getByRole("button", { name: /Load the Marisol Vega persona, synth-hero-01/i }),
    );

    await waitFor(() => {
      expect(screen.getByText(/could not load Marisol Vega/i)).toBeInTheDocument();
    });
  });

  it("[AC-058] picking a persona's view redeems it and opens the corresponding view", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        token: crypto.randomUUID(),
        role: "clinician",
        personaId: "synth-hero-01",
        expiresAt: new Date().toISOString(),
      }),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.click(
      screen.getByRole("button", {
        name: "Open the clinician view for Marisol Vega, synth-hero-01",
      }),
    );

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/auth/redeem", {
        body: { personaId: "synth-hero-01", role: "clinician" },
      }),
    );
    await waitFor(() => expect(getSessionToken()).not.toBeNull());
  });

  it("[AC-058] picking a persona's patient view redeems it with the patient role", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        token: crypto.randomUUID(),
        role: "patient",
        personaId: "synth-hero-05",
        expiresAt: new Date().toISOString(),
      }),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.click(
      screen.getByRole("button", { name: "Open the patient view for Ava Delgado, synth-hero-05" }),
    );

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/auth/redeem", {
        body: { personaId: "synth-hero-05", role: "patient" },
      }),
    );
  });

  it("[AC-057] redeeming a valid invite link enters the intended view", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        token: crypto.randomUUID(),
        role: "clinician",
        personaId: "synth-hero-01",
        expiresAt: new Date().toISOString(),
      }),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.type(screen.getByLabelText("invite link token"), "a-valid-invite-token");
    await user.click(screen.getByRole("button", { name: "open invite" }));

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/auth/redeem", {
        body: { inviteToken: "a-valid-invite-token" },
      }),
    );
    await waitFor(() => expect(getSessionToken()).not.toBeNull());
  });

  it("[AC-057] shows the invite error message for an invalid or already-used invite link", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiError(
        { detail: [{ loc: ["body", "inviteToken"], msg: "Invalid invite", type: "value_error" }] },
        400,
      ),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.type(screen.getByLabelText("invite link token"), "a-stale-invite-token");
    await user.click(screen.getByRole("button", { name: "open invite" }));

    await waitFor(() =>
      expect(
        screen.getByText("This invite link is invalid, expired or has already been used."),
      ).toBeInTheDocument(),
    );
  });

  it("[AC-059] shows no payment, billing or subscription text anywhere on the screen", async () => {
    renderScreen();
    const text = document.body.textContent?.toLowerCase() ?? "";
    expect(text).not.toMatch(/payment|billing|subscription|invoice|upgrade/);
  });
});

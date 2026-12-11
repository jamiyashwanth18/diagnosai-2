import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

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
});

import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

import Screen from "./OdysseyReplay";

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
});

describe("Odyssey Replay", () => {
  it("[AC-048] shows a loading state while the replay is being fetched", () => {
    vi.mocked(api.GET).mockReturnValue(new Promise(() => {}));

    renderScreen();

    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("[AC-048] shows an error state when the replay cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not scored yet." }, 400));

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("we could not rebuild this journey")).toBeInTheDocument();
    });
  });

  it("[AC-048] shows the real journey beside the copilot journey, highlighting the facts nobody connected", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        realJourney: [
          {
            date: "2017-03-01T00:00:00Z",
            description: "urgent care for low back pain.",
            provenance: "Insurance claim",
            isGap: false,
          },
          {
            date: "2019-03-12T00:00:00Z",
            description: "HLA-B27 positive, ordered by ophthalmology.",
            provenance: "Record",
            isGap: false,
          },
        ],
        copilotJourney: [
          {
            date: "2019-03-12T00:00:00Z",
            description: "HLA-B27 joined to onset at 24 and to the uveitis episode.",
            provenance: "Record",
            isGap: false,
          },
        ],
        unconnectedFacts: [
          {
            date: "2019-03-12T00:00:00Z",
            description: "HLA-B27 positive, ordered by ophthalmology.",
            provenance: "Record",
            isGap: false,
          },
        ],
        leadTimeDays: 857,
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("urgent care for low back pain.")).toBeInTheDocument();
    });
    expect(
      screen.getByText("HLA-B27 joined to onset at 24 and to the uveitis episode."),
    ).toBeInTheDocument();

    const highlighted = screen
      .getByText("HLA-B27 positive, ordered by ophthalmology.")
      .closest("li") as HTMLElement;
    expect(highlighted.textContent).toContain("nobody connected this");

    const notHighlighted = screen
      .getByText("urgent care for low back pain.")
      .closest("li") as HTMLElement;
    expect(notHighlighted.textContent).not.toContain("nobody connected this");
  });

  it("[AC-049] shows the lead time when the persona was flagged earlier than the simulated diagnosis date", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        realJourney: [],
        copilotJourney: [],
        unconnectedFacts: [],
        leadTimeDays: 120,
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(
        screen.getByText(
          "the copilot would have flagged this patient 120 days earlier than the simulated diagnosis date.",
        ),
      ).toBeInTheDocument();
    });
    expect(
      screen.getAllByText((_, node) => node?.textContent === "120 days").length,
    ).toBeGreaterThan(0);
  });

  it("[AC-049] shows no lead time claim when the persona was not flagged earlier than the simulated diagnosis date", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        realJourney: [],
        copilotJourney: [],
        unconnectedFacts: [],
        leadTimeDays: 0,
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(
        screen.getByText("not flagged earlier than the simulated diagnosis date"),
      ).toBeInTheDocument();
    });
  });
});

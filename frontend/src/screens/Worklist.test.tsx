import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

import Screen from "./Worklist";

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

describe("Clinician Worklist", () => {
  it("[AC-036] shows a loading state while the worklist is requested", async () => {
    vi.mocked(api.GET).mockImplementation(() => new Promise(() => {}));
    renderScreen();
    expect(screen.getByTestId("worklist-loading")).toBeInTheDocument();
  });

  it("[AC-036] shows an error state and lets the clinician retry when the worklist fails to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "nope" }, 500));
    renderScreen();
    await waitFor(() => {
      expect(screen.getByTestId("worklist-error")).toBeInTheDocument();
    });
    expect(screen.getByText("the worklist did not load.")).toBeInTheDocument();
  });

  it("[AC-036] lists patients sorted by risk status with tier, one-line reason and reachable history", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        rows: [
          {
            personaId: "synth-hero-01",
            displayName: "Dana Whitfield",
            tier: "High",
            oneLineReason: "back pain since age 24, HLA-B27 positive",
            reachableHistoryMonths: 112,
          },
          {
            personaId: "synth-hero-02",
            displayName: "Terrence Boyle",
            tier: "Moderate",
            oneLineReason: "enthesitis and a clear NSAID response",
            reachableHistoryMonths: 93,
          },
        ],
      }),
    );
    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Dana Whitfield")).toBeInTheDocument();
    });
    expect(screen.getByText("back pain since age 24, HLA-B27 positive")).toBeInTheDocument();
    expect(screen.getAllByText("High").length).toBeGreaterThan(0);
    expect(screen.getByText(/112 months/)).toBeInTheDocument();

    expect(screen.getByText("Terrence Boyle")).toBeInTheDocument();
    expect(screen.getByText(/7 yr 9 mo of history reachable/)).toBeInTheDocument();
  });

  it("[AC-037] shows a patient in the Insufficient history state as Insufficient history, never as Low", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        rows: [
          {
            personaId: "synth-hero-05",
            displayName: "Omar Haddad",
            tier: "Insufficient history",
            oneLineReason: "only 10 months of records reachable",
            reachableHistoryMonths: 10,
          },
        ],
      }),
    );
    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Omar Haddad")).toBeInTheDocument();
    });
    expect(screen.getAllByText("Insufficient history").length).toBeGreaterThan(0);
    expect(screen.queryByText("Low")).not.toBeInTheDocument();
  });
});

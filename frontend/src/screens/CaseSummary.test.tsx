import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

import Screen from "./CaseSummary";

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

async function openCriteriaTab() {
  await waitFor(
    () => {
      expect(screen.getByRole("button", { name: "ASAS / SPARTAN" })).toBeInTheDocument();
    },
    { timeout: 2000 },
  );
  await userEvent.click(screen.getByRole("button", { name: "ASAS / SPARTAN" }));
}

beforeEach(() => {
  vi.mocked(api.GET).mockReset();
});

describe("Case Summary: ASAS/SPARTAN criteria", () => {
  it("[AC-016] shows a met criterion linked to the timeline entry that satisfied it", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        criteria: [
          {
            name: "HLA-B27 positive",
            status: "met",
            linkedEntries: [
              {
                date: "2023-11-02T00:00:00Z",
                description: "Lab result, HLA-B27 detected, Mercy Valley Labs.",
                provenance: "Record",
                isGap: false,
              },
            ],
          },
        ],
      }),
    );

    renderScreen();
    await openCriteriaTab();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27 positive")).toBeInTheDocument();
    });
    expect(screen.getByRole("cell", { name: "Met" })).toBeInTheDocument();
    expect(
      screen.getByText("Lab result, HLA-B27 detected, Mercy Valley Labs."),
    ).toBeInTheDocument();
  });

  it("[AC-017] lists both met and missing criteria, so none is silently omitted", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        criteria: [
          { name: "HLA-B27 positive", status: "met", linkedEntries: [] },
          { name: "Sacroiliitis on imaging", status: "missing", linkedEntries: [] },
        ],
      }),
    );

    renderScreen();
    await openCriteriaTab();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27 positive")).toBeInTheDocument();
    });
    expect(screen.getByText("Sacroiliitis on imaging")).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "Met" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "Missing" })).toBeInTheDocument();
  });

  it("[AC-017] shows an error state when the criteria cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();
    await openCriteriaTab();

    await waitFor(() => {
      expect(
        screen.getByText("We could not load the ASAS/SPARTAN criteria for this case."),
      ).toBeInTheDocument();
    });
  });

  it("[AC-017] shows an empty state when no criteria are returned", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({ criteria: [] }));

    renderScreen();
    await openCriteriaTab();

    await waitFor(() => {
      expect(
        screen.getByText("no recognised criteria were returned for this case."),
      ).toBeInTheDocument();
    });
  });
});

describe("Case Summary: combined risk tier and counter-evidence", () => {
  it("[AC-020] shows the single combined risk tier returned by the engine", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Low",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { level: 2, name: /combined risk tier/i }),
      ).toBeInTheDocument();
    });
    await waitFor(() => {
      expect(screen.getByText("now: low")).toBeInTheDocument();
    });
  });

  it("[AC-021] lists the counter-evidence for a look-alike patient and the tier is not High", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Moderate",
        evidenceFor: [],
        evidenceAgainst: [
          {
            description: "Triangular iliac-side sclerosis, no erosions, osteitis condensans ilii",
            date: "2024-11-05T00:00:00Z",
            source: "Record",
          },
          {
            description: "HLA-B27 negative",
            date: "2024-11-20T00:00:00Z",
            source: "Record",
          },
        ],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(
        screen.getByText("Triangular iliac-side sclerosis, no erosions, osteitis condensans ilii"),
      ).toBeInTheDocument();
    });
    expect(screen.getByText("HLA-B27 negative")).toBeInTheDocument();
    expect(screen.queryByText("now: high")).not.toBeInTheDocument();
  });
});

describe("Case Summary: Insufficient history state", () => {
  it("[AC-025] shows the 'what we need' list for a patient held at Insufficient history", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Insufficient history",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
        whatWeNeed: [
          "The symptom intake finished, 4 of 11 questions answered so far",
          "Records before February 2026 from Lakeshore Family Health",
        ],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("now: insufficient history")).toBeInTheDocument();
    });
    expect(screen.getByText("What we need before this case can be scored")).toBeInTheDocument();
    expect(
      screen.getByText("The symptom intake finished, 4 of 11 questions answered so far"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Records before February 2026 from Lakeshore Family Health"),
    ).toBeInTheDocument();
    expect(screen.queryByText("now: low")).not.toBeInTheDocument();
  });

  it("[AC-025] shows a fallback message when the 'what we need' list is empty", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Insufficient history",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
        whatWeNeed: [],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("now: insufficient history")).toBeInTheDocument();
    });
    expect(
      screen.getByText("no 'what we need' items were returned for this case."),
    ).toBeInTheDocument();
  });
});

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

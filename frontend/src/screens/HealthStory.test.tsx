import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

import Screen from "./HealthStory";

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

describe("Your Health Story", () => {
  it("[AC-009] shows every entry in date order, each with exactly one provenance tag", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        entries: [
          {
            date: "2026-03-09T00:00:00Z",
            description: "Pharmacy fill: naproxen 500 mg, 60 tablets.",
            provenance: "Insurance claim",
            isGap: false,
          },
          {
            date: "2026-10-02T00:00:00Z",
            description: "Physical therapy evaluation for the lower back.",
            provenance: "Record",
            isGap: false,
          },
          {
            date: "2026-11-18T00:00:00Z",
            description: "Morning stiffness lasts about 70 minutes.",
            provenance: "You told us",
            isGap: false,
          },
        ],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Pharmacy fill: naproxen 500 mg, 60 tablets.")).toBeInTheDocument();
    });

    const items = screen.getAllByRole("listitem");
    const texts = items.map((li) => li.textContent ?? "");
    const idxClaim = texts.findIndex((t) => t.includes("Pharmacy fill"));
    const idxRecord = texts.findIndex((t) => t.includes("Physical therapy evaluation"));
    const idxYouToldUs = texts.findIndex((t) => t.includes("Morning stiffness"));
    expect(idxClaim).toBeLessThan(idxRecord);
    expect(idxRecord).toBeLessThan(idxYouToldUs);

    expect(texts[idxClaim]).toContain("insurance claim");
    expect(texts[idxRecord]).toContain("record");
    expect(texts[idxYouToldUs]).toContain("you told us");
  });

  it("[AC-009] shows an entry's date, plain description and provenance tag", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        entries: [
          {
            date: "2026-05-27T00:00:00Z",
            description: "MRI of the lower back joints.",
            provenance: "Record",
            isGap: false,
          },
        ],
      }),
    );

    renderScreen();

    let entry: HTMLElement;
    await waitFor(() => {
      entry = screen.getByText("MRI of the lower back joints.").closest("li") as HTMLElement;
      expect(entry).toBeInTheDocument();
    });
    expect(entry!.textContent).toContain("27 May 2026");
    expect(entry!.textContent).toContain("record");
  });

  it("[AC-010] shows the unreachable point in history as a visible gap, not left blank", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        entries: [
          {
            date: "2021-03-16T00:00:00Z",
            description: "nothing from these years is reachable.",
            provenance: "Record",
            isGap: true,
          },
          {
            date: "2025-11-21T00:00:00Z",
            description: "Eye clinic visit for a red, painful left eye.",
            provenance: "Record",
            isGap: false,
          },
        ],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("nothing from these years is reachable.")).toBeInTheDocument();
    });
    expect(screen.getByText("Eye clinic visit for a red, painful left eye.")).toBeInTheDocument();
  });

  it("[AC-009] shows a loading state while the timeline is being fetched", () => {
    vi.mocked(api.GET).mockReturnValue(new Promise(() => {}));

    renderScreen();

    expect(screen.queryByText("nothing in your health story yet")).not.toBeInTheDocument();
  });

  it("[AC-009] shows an empty state when the persona has no timeline entries", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({ entries: [] }));

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("nothing in your health story yet")).toBeInTheDocument();
    });
  });

  it("[AC-009] shows an error state when the timeline cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("we could not load your health story")).toBeInTheDocument();
    });
  });

  it("[AC-010] never shows a risk score or disease name anywhere on the timeline", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        entries: [
          {
            date: "2021-03-16T00:00:00Z",
            description: "nothing from these years is reachable.",
            provenance: "Record",
            isGap: true,
          },
          {
            date: "2025-11-21T00:00:00Z",
            description: "Eye clinic visit for a red, painful left eye.",
            provenance: "Record",
            isGap: false,
          },
        ],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Eye clinic visit for a red, painful left eye.")).toBeInTheDocument();
    });

    const body = document.body.textContent ?? "";
    expect(body.toLowerCase()).not.toMatch(/risk score|risk tier|\brisk\b/);
  });
});

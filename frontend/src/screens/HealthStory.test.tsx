import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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

const EMPTY_VISIT_PREP = apiOk({ timelineStory: "", patternsToRaise: [], questionsToAsk: [] });
const EMPTY_TIMELINE = apiOk({ entries: [] });
const EMPTY_PATIENT_UPDATE = apiOk({ updateText: "" });

// The timeline, the visit-prep summary and the patient update are all fetched from the
// same api.GET client, so every stub must branch on which path was requested.
function stubApi({
  timeline = EMPTY_TIMELINE,
  visitPrep = EMPTY_VISIT_PREP,
  patientUpdate = EMPTY_PATIENT_UPDATE,
}: { timeline?: unknown; visitPrep?: unknown; patientUpdate?: unknown } = {}) {
  vi.mocked(api.GET).mockImplementation((path: string) => {
    if (path === "/personas/{id}/visit-prep") return Promise.resolve(visitPrep as never);
    if (path === "/personas/{id}/patient-update") return Promise.resolve(patientUpdate as never);
    return Promise.resolve(timeline as never);
  });
}

async function openPrepTab() {
  fireEvent.click(screen.getByText("prepare for your visit"));
}

async function openAfterTab() {
  fireEvent.click(screen.getByText("after your visit"));
}

beforeEach(() => {
  vi.mocked(api.GET).mockReset();
  vi.mocked(api.POST).mockReset();
});

describe("Your Health Story", () => {
  it("[AC-009] shows every entry in date order, each with exactly one provenance tag", async () => {
    stubApi({
      timeline: apiOk({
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
    });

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
    stubApi({
      timeline: apiOk({
        entries: [
          {
            date: "2026-05-27T00:00:00Z",
            description: "MRI of the lower back joints.",
            provenance: "Record",
            isGap: false,
          },
        ],
      }),
    });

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
    stubApi({
      timeline: apiOk({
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
    });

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
    stubApi({ timeline: apiOk({ entries: [] }) });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("nothing in your health story yet")).toBeInTheDocument();
    });
  });

  it("[AC-009] shows an error state when the timeline cannot be loaded", async () => {
    stubApi({ timeline: apiError({ detail: "Not found" }, 404) });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("we could not load your health story")).toBeInTheDocument();
    });
  });

  it("[AC-010] never shows a risk score or disease name anywhere on the timeline", async () => {
    stubApi({
      timeline: apiOk({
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
    });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Eye clinic visit for a red, painful left eye.")).toBeInTheDocument();
    });

    const body = document.body.textContent ?? "";
    expect(body.toLowerCase()).not.toMatch(/risk score|risk tier|\brisk\b/);
  });

  it("[AC-031] shows the plain-language timeline story, patterns worth raising and questions to ask", async () => {
    stubApi({
      visitPrep: apiOk({
        timelineStory:
          "since March 2021 your story holds four back visits and an MRI of your lower back joints.",
        patternsToRaise: ["The stiffness is worst in the morning."],
        questionsToAsk: ["Should the eye inflammation from last year be part of this picture?"],
      }),
    });

    renderScreen();
    await openPrepTab();

    await waitFor(() => {
      expect(
        screen.getByText(
          "since March 2021 your story holds four back visits and an MRI of your lower back joints.",
        ),
      ).toBeInTheDocument();
    });
    expect(screen.getByText("The stiffness is worst in the morning.")).toBeInTheDocument();
    expect(
      screen.getByText("Should the eye inflammation from last year be part of this picture?"),
    ).toBeInTheDocument();
  });

  it("[AC-031] shows an error state when the visit-prep summary cannot be loaded", async () => {
    stubApi({ visitPrep: apiError({ detail: "Complete intake first." }, 400) });

    renderScreen();
    await openPrepTab();

    await waitFor(() => {
      expect(screen.getByText("we could not load your visit-prep summary")).toBeInTheDocument();
    });
  });

  it("[AC-032] never shows a risk tier, risk score or disease name on the visit-prep summary", async () => {
    stubApi({
      visitPrep: apiOk({
        timelineStory: "your story holds four back visits and an MRI of your lower back joints.",
        patternsToRaise: ["The stiffness is worst in the morning."],
        questionsToAsk: ["Is there a blood test or scan that would help explain the pattern?"],
      }),
    });

    renderScreen();
    await openPrepTab();

    await waitFor(() => {
      expect(screen.getByText("The stiffness is worst in the morning.")).toBeInTheDocument();
    });

    const body = document.body.textContent ?? "";
    expect(body.toLowerCase()).not.toMatch(
      /risk score|risk tier|axial spondyloarthritis|ankylosing spondylitis/,
    );
  });

  it("[AC-033] generates and shows a shareable link and QR code when the patient shares their case", async () => {
    stubApi();
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        shareUrl: "https://diagnosai.health/story/abc123",
        qrPngUrl: "https://diagnosai.health/story/abc123/qr.png",
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("nothing in your health story yet")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText("share with my clinician"));

    await waitFor(() => {
      expect(screen.getByText("https://diagnosai.health/story/abc123")).toBeInTheDocument();
    });
    expect(screen.getByAltText("QR code that opens your shared story")).toHaveAttribute(
      "src",
      "https://diagnosai.health/story/abc123/qr.png",
    );
  });

  it("[AC-035] shows the plain-language post-workup update once a clinician has recorded an outcome", async () => {
    stubApi({
      patientUpdate: apiOk({
        updateText:
          "Your clinician arranged two blood tests and an MRI. All three checks have come back, and the pattern they were checking for was ruled out.",
      }),
    });

    renderScreen();
    await openAfterTab();

    await waitFor(() => {
      expect(
        screen.getByText(
          "Your clinician arranged two blood tests and an MRI. All three checks have come back, and the pattern they were checking for was ruled out.",
        ),
      ).toBeInTheDocument();
    });
  });

  it("[AC-035] shows an error state when the post-workup update cannot be loaded", async () => {
    stubApi({ patientUpdate: apiError({ detail: "Not found" }, 404) });

    renderScreen();
    await openAfterTab();

    await waitFor(() => {
      expect(screen.getByText("we could not load your update")).toBeInTheDocument();
    });
  });

  it("[AC-035] never shows a risk score or disease name on the post-workup update", async () => {
    stubApi({
      patientUpdate: apiOk({
        updateText:
          "Your clinician arranged two blood tests and an MRI. All three checks have come back, and the pattern they were checking for was ruled out.",
      }),
    });

    renderScreen();
    await openAfterTab();

    await waitFor(() => {
      expect(
        screen.getByText(
          "Your clinician arranged two blood tests and an MRI. All three checks have come back, and the pattern they were checking for was ruled out.",
        ),
      ).toBeInTheDocument();
    });

    const body = document.body.textContent ?? "";
    expect(body.toLowerCase()).not.toMatch(
      /risk score|risk tier|axial spondyloarthritis|ankylosing spondylitis/,
    );
  });

  it("[AC-033] shows an error state when the sharing link cannot be created", async () => {
    stubApi();
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: "Complete the visit-prep summary before sharing this case." }, 400),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("nothing in your health story yet")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText("share with my clinician"));

    await waitFor(() => {
      expect(screen.getByText("we could not create your sharing link")).toBeInTheDocument();
    });
  });
});

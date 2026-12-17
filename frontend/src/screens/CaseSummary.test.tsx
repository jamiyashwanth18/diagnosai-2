import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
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

function renderSharedCase(personaId: string) {
  render(
    <MemoryRouter initialEntries={["/case-summary/" + personaId]}>
      <Routes>
        <Route path="/case-summary/:personaId" element={<Screen />} />
      </Routes>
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
  vi.mocked(api.POST).mockReset();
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

describe("Case Summary: evidence for and against, each traceable to a source", () => {
  it("[AC-022] lists the top evidence for and against axSpA, each named to its source with a date", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [
          {
            id: "ev-1",
            description: "HLA-B27 positive",
            date: "2023-11-02T00:00:00Z",
            source: "Record",
          },
        ],
        evidenceAgainst: [
          {
            id: "ev-2",
            description: "No uveitis, psoriasis or IBD reported",
            date: "2026-11-28T00:00:00Z",
            source: "You told us",
          },
        ],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27 positive")).toBeInTheDocument();
    });
    expect(screen.getByText("No uveitis, psoriasis or IBD reported")).toBeInTheDocument();
    expect(screen.getAllByText("Record").length).toBeGreaterThan(0);
    expect(screen.getAllByText("You told us").length).toBeGreaterThan(0);
    expect(screen.getByText("2023-11-02T00:00:00Z")).toBeInTheDocument();
    expect(screen.getByText("2026-11-28T00:00:00Z")).toBeInTheDocument();
  });

  it("[AC-022] shows an error state when the evidence for axSpA cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();

    await waitFor(() => {
      expect(
        screen.getByText("We could not load the evidence for axSpA for this case."),
      ).toBeInTheDocument();
    });
  });

  it("[AC-023] drills an evidence item down to its source timeline entry via the drill-down endpoint", async () => {
    vi.mocked(api.GET).mockImplementation((url) => {
      if (url === "/personas/{id}/case-summary") {
        return Promise.resolve(
          apiOk({
            riskTier: "High",
            evidenceFor: [
              {
                id: "ev-1",
                description: "HLA-B27 positive",
                date: "2023-11-02T00:00:00Z",
                source: "Record",
              },
            ],
            evidenceAgainst: [],
            criteria: [],
            conflictingLabels: [],
            suggestedWorkup: [],
          }),
        );
      }
      if (url === "/personas/{id}/evidence/{evidence_id}/source") {
        return Promise.resolve(
          apiOk({
            date: "2023-11-02T00:00:00Z",
            description: "Lab result, HLA-B27 detected, Mercy Valley Labs.",
            provenance: "Record",
          }),
        );
      }
      return Promise.resolve(apiError({ detail: "unexpected" }, 404));
    });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27 positive")).toBeInTheDocument();
    });
    await userEvent.click(screen.getByText("HLA-B27 positive"));

    await waitFor(() => {
      expect(
        screen.getByText("Lab result, HLA-B27 detected, Mercy Valley Labs."),
      ).toBeInTheDocument();
    });
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("[AC-040] opens the source timeline entry for a selected evidence item, showing its date, description and provenance tag", async () => {
    vi.mocked(api.GET).mockImplementation((url) => {
      if (url === "/personas/{id}/case-summary") {
        return Promise.resolve(
          apiOk({
            riskTier: "High",
            evidenceFor: [
              {
                id: "ev-9",
                description: "Nine back-pain visits across four years",
                date: "2022-02-09T00:00:00Z",
                source: "Insurance claim",
              },
            ],
            evidenceAgainst: [],
            criteria: [],
            conflictingLabels: [],
            suggestedWorkup: [],
          }),
        );
      }
      if (url === "/personas/{id}/evidence/{evidence_id}/source") {
        return Promise.resolve(
          apiOk({
            date: "2022-02-09T00:00:00Z",
            description: "Claim M54.50 low back pain, office visit, Riverbend Family Medicine.",
            provenance: "Insurance claim",
          }),
        );
      }
      return Promise.resolve(apiError({ detail: "unexpected" }, 404));
    });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Nine back-pain visits across four years")).toBeInTheDocument();
    });
    await userEvent.click(screen.getByText("Nine back-pain visits across four years"));

    await waitFor(() => {
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
    const dialog = screen.getByRole("dialog");
    expect(
      screen.getByText("Claim M54.50 low back pain, office visit, Riverbend Family Medicine."),
    ).toBeInTheDocument();
    expect(dialog.textContent).toContain("2022-02-09T00:00:00Z");
    expect(dialog.textContent).toContain("Insurance claim");
  });

  it("[AC-023] shows an error when an evidence item's source cannot be loaded, without hiding the item", async () => {
    vi.mocked(api.GET).mockImplementation((url) => {
      if (url === "/personas/{id}/case-summary") {
        return Promise.resolve(
          apiOk({
            riskTier: "High",
            evidenceFor: [
              {
                id: "ev-1",
                description: "HLA-B27 positive",
                date: "2023-11-02T00:00:00Z",
                source: "Record",
              },
            ],
            evidenceAgainst: [],
            criteria: [],
            conflictingLabels: [],
            suggestedWorkup: [],
          }),
        );
      }
      if (url === "/personas/{id}/evidence/{evidence_id}/source") {
        return Promise.resolve(apiError({ detail: "Evidence item not found." }, 404));
      }
      return Promise.resolve(apiError({ detail: "unexpected" }, 404));
    });

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27 positive")).toBeInTheDocument();
    });
    await userEvent.click(screen.getByText("HLA-B27 positive"));

    await waitFor(() => {
      expect(
        screen.getByText("We could not load the source timeline entry for this evidence item."),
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
            id: "against-1",
            description: "Triangular iliac-side sclerosis, no erosions, osteitis condensans ilii",
            date: "2024-11-05T00:00:00Z",
            source: "Record",
          },
          {
            id: "against-2",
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

describe("Case Summary: conflicting labels", () => {
  it("[AC-041] surfaces a conflicting record label with a plain note on why it may not fully explain the findings", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Moderate",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [
          {
            label: "Fibromyalgia",
            note: "Fibromyalgia does not explain the alternating buttock pain, the night waking that settles on standing, or the full response to naproxen.",
          },
        ],
        suggestedWorkup: [],
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("Fibromyalgia")).toBeInTheDocument();
    });
    expect(
      screen.getByText(
        "Fibromyalgia does not explain the alternating buttock pain, the night waking that settles on standing, or the full response to naproxen.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-041] shows no conflicting-label section when none are returned", async () => {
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
      expect(screen.getByText("now: low")).toBeInTheDocument();
    });
    expect(
      screen.queryByText("Labels already in the record that may not fit"),
    ).not.toBeInTheDocument();
  });
});

describe("Case Summary: suggested workup with reasoning", () => {
  async function openWorkupTab() {
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Suggested workup" })).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole("button", { name: "Suggested workup" }));
  }

  it("[AC-042] shows the suggested workup with the reasoning behind each item", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [
          {
            item: "HLA-B27",
            reasoning: "Never drawn. A positive result moves this case to a firm referral.",
          },
          {
            item: "MRI sacroiliac joints with STIR",
            reasoning: "A fresh protocolled study answers the sacroiliitis question directly.",
          },
        ],
      }),
    );

    renderScreen();
    await openWorkupTab();

    await waitFor(() => {
      expect(screen.getByText("HLA-B27")).toBeInTheDocument();
    });
    expect(
      screen.getByText("Never drawn. A positive result moves this case to a firm referral."),
    ).toBeInTheDocument();
    expect(screen.getByText("MRI sacroiliac joints with STIR")).toBeInTheDocument();
    expect(
      screen.getByText("A fresh protocolled study answers the sacroiliitis question directly."),
    ).toBeInTheDocument();
  });

  it("[AC-043] shows the workup as advisory only, with no ordering, scheduling or billing action", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [
          {
            item: "CRP and ESR",
            reasoning: "A current pair separates inflammatory from central pain.",
          },
        ],
      }),
    );

    renderScreen();
    await openWorkupTab();

    await waitFor(() => {
      expect(screen.getByText("CRP and ESR")).toBeInTheDocument();
    });
    expect(
      screen.getByText("advisory only. nothing here orders, schedules or bills."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /order|schedule|bill/i })).not.toBeInTheDocument();
  });

  it("[AC-042] shows an empty state when no workup is returned", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Insufficient history",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );

    renderScreen();
    await openWorkupTab();

    await waitFor(() => {
      expect(screen.getByText("No workup is suggested yet")).toBeInTheDocument();
    });
  });

  it("[AC-042] shows an error state when the suggested workup cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();
    await openWorkupTab();

    await waitFor(() => {
      expect(
        screen.getByText("We could not load the suggested workup for this case."),
      ).toBeInTheDocument();
    });
  });
});

describe("Case Summary: clinician decision capture", () => {
  it("[AC-044] records a decision and reason, and shows them saved on the case", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        saved: true,
        decision: "disagree",
        reason: "The imaging read does not support this tier.",
        recordedAt: "2026-12-16T12:00:00Z",
      }),
    );

    renderScreen();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Decision/ })).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole("button", { name: /Decision/ }));

    await userEvent.selectOptions(screen.getByLabelText(/Your decision/), "Disagree");
    await userEvent.type(
      screen.getByLabelText(/Reason/),
      "The imaging read does not support this tier.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save decision" }));

    await waitFor(() => {
      expect(vi.mocked(api.POST)).toHaveBeenCalledWith("/personas/{id}/decision", {
        params: { path: { id: "synth-hero-02" } },
        body: { decision: "disagree", reason: "The imaging read does not support this tier." },
      });
    });

    await waitFor(() => {
      expect(
        screen.getByText("The imaging read does not support this tier.", { selector: "p" }),
      ).toBeInTheDocument();
    });
    expect(screen.getAllByText("Disagree").length).toBeGreaterThan(0);
  });

  it("[AC-044] shows a previously recorded decision loaded from the case summary", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
        decision: "agree",
        decisionReason: "Matches the evidence on file.",
      }),
    );

    renderScreen();
    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));

    await waitFor(() => {
      expect(
        screen.getByText("Matches the evidence on file.", { selector: "p" }),
      ).toBeInTheDocument();
    });
    expect(screen.getAllByText("Agree").length).toBeGreaterThan(0);
  });

  it("[AC-044] shows an error when the decision cannot be saved", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: "Only a clinician may record a decision." }, 403),
    );

    renderScreen();
    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));

    await userEvent.selectOptions(screen.getByLabelText(/Your decision/), "Agree");
    await userEvent.type(screen.getByLabelText(/Reason/), "Consistent with the ASAS criteria met.");
    await userEvent.click(screen.getByRole("button", { name: "Save decision" }));

    await waitFor(() => {
      expect(screen.getByText("We could not save your decision on this case.")).toBeInTheDocument();
    });
  });
});

describe("Case Summary: post-workup outcome", () => {
  it("[AC-046] records a negative outcome and lowers the risk tier to reflect it", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        saved: true,
        outcome: "negative",
        riskTier: "Low",
        patientUpdate:
          "Your recent tests came back reassuring, and your care team has updated your record.",
      }),
    );

    renderScreen();

    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));

    await waitFor(() => {
      expect(screen.getByText("now: high")).toBeInTheDocument();
    });

    await userEvent.selectOptions(
      screen.getByLabelText(/Workup outcome/),
      "Negative, axSpA ruled out",
    );
    await userEvent.type(
      screen.getByLabelText(/What was done/),
      "HLA-B27, CRP and MRI all negative.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save outcome" }));

    await waitFor(() => {
      expect(vi.mocked(api.POST)).toHaveBeenCalledWith("/personas/{id}/workup-outcome", {
        params: { path: { id: "synth-hero-02" } },
        body: { outcome: "negative", details: "HLA-B27, CRP and MRI all negative." },
      });
    });

    await waitFor(() => {
      expect(screen.getByText("now: low")).toBeInTheDocument();
    });
  });

  it("[AC-047] shows the plain, non-alarming patient-side update once the outcome is saved", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        saved: true,
        outcome: "negative",
        riskTier: "Low",
        patientUpdate:
          "Your recent tests came back reassuring, and your care team has updated your record.",
      }),
    );

    renderScreen();

    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));
    await userEvent.selectOptions(
      screen.getByLabelText(/Workup outcome/),
      "Negative, axSpA ruled out",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save outcome" }));

    await waitFor(() => {
      expect(screen.getByText("what the patient will read")).toBeInTheDocument();
    });
    expect(
      screen.getByText(
        "Your recent tests came back reassuring, and your care team has updated your record.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-056] shows the lowered tier together with a clear, non-alarming update once a flagged look-alike's negative workup outcome is recorded", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "Moderate",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        saved: true,
        outcome: "negative",
        riskTier: "Low",
        patientUpdate:
          "Your recent tests came back reassuring, and your care team has updated your record.",
      }),
    );

    renderScreen();

    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));

    await waitFor(() => {
      expect(screen.getByText("now: moderate")).toBeInTheDocument();
    });

    await userEvent.selectOptions(
      screen.getByLabelText(/Workup outcome/),
      "Negative, axSpA ruled out",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save outcome" }));

    await waitFor(() => {
      expect(screen.getByText("now: low")).toBeInTheDocument();
    });
    expect(
      screen.getByText(
        "Your recent tests came back reassuring, and your care team has updated your record.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("now: moderate")).not.toBeInTheDocument();
  });

  it("[AC-046] shows an error when the post-workup outcome cannot be saved", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        riskTier: "High",
        evidenceFor: [],
        evidenceAgainst: [],
        criteria: [],
        conflictingLabels: [],
        suggestedWorkup: [],
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(apiError({ detail: "Persona not found." }, 404));

    renderScreen();

    await userEvent.click(await screen.findByRole("button", { name: /Decision/ }));
    await userEvent.selectOptions(
      screen.getByLabelText(/Workup outcome/),
      "Positive, axSpA confirmed",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save outcome" }));

    await waitFor(() => {
      expect(
        screen.getByText("We could not save the post-workup outcome for this case."),
      ).toBeInTheDocument();
    });
  });
});

describe("Case Summary: shared case link routing", () => {
  it("[AC-034] opening a shared case link lands on the clinician case view for that patient", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({ criteria: [], riskTier: "Low" }));

    renderSharedCase("synth-hero-01");

    await waitFor(() => {
      expect(screen.getByText("Dana Whitfield, 34, back pain since age 24")).toBeInTheDocument();
    });
    expect(vi.mocked(api.GET)).toHaveBeenCalledWith(
      "/personas/{id}/case-summary",
      expect.objectContaining({ params: { path: { id: "synth-hero-01" } } }),
    );
  });

  it("[AC-034] no EHR inbox or referral-network integration appears on the shared case view", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({ criteria: [], riskTier: "Low" }));

    renderSharedCase("synth-hero-03");

    await waitFor(() => {
      expect(
        screen.getByText("Priya Raghunathan, 38, two pregnancies, sclerosis on pelvic imaging"),
      ).toBeInTheDocument();
    });

    const body = document.body.textContent ?? "";
    expect(body.toLowerCase()).not.toMatch(/ehr inbox|referral network/);
  });
});

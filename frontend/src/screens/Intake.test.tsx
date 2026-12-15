import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiError, apiOk } from "@/api/test-responses";

import Screen from "./Intake";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), PUT: vi.fn(), POST: vi.fn() },
}));

function renderScreen() {
  render(<Screen />);
}

const QUESTIONS = [
  {
    key: "morning_stiffness_duration",
    prompt: "How long does the stiffness last after you wake up?",
    whyWeAsk: "Stiffness lasting more than half an hour can point to inflammation.",
    options: [
      { value: "under_30", label: "Less than 30 minutes" },
      { value: "over_60", label: "More than an hour" },
    ],
  },
  {
    key: "night_pain",
    prompt: "Does back pain wake you in the second half of the night?",
    whyWeAsk: "Waking at night with pain is a pattern records rarely capture.",
    options: [
      { value: "never", label: "Never" },
      { value: "most_nights", label: "Most nights" },
    ],
  },
  {
    key: "exercise_response",
    prompt: "Does your back pain improve with exercise?",
    whyWeAsk: "Pain that eases with movement is a pattern records rarely capture.",
    options: [
      { value: "improves", label: "Improves" },
      { value: "worsens", label: "Gets worse" },
    ],
  },
  {
    key: "nsaid_response",
    prompt: "Does an anti-inflammatory (NSAID) ease your pain?",
    whyWeAsk: "How your pain responds to NSAIDs can point to its cause.",
    options: [
      { value: "yes", label: "Yes" },
      { value: "no", label: "No" },
    ],
  },
  {
    key: "alternating_buttock_pain",
    prompt: "Does your pain switch sides between your buttocks?",
    whyWeAsk: "Alternating buttock pain is a specific, easy-to-miss pattern.",
    options: [
      { value: "yes", label: "Yes" },
      { value: "no", label: "No" },
    ],
  },
  {
    key: "family_history",
    prompt: "Does anyone in your family have axSpA, uveitis, psoriasis or IBD?",
    whyWeAsk: "Family history is not always captured in your records.",
    options: [
      { value: "yes", label: "Yes" },
      { value: "no", label: "No" },
    ],
  },
  {
    key: "pain_location",
    prompt: "Where do you feel the pain? Tap the body map.",
    whyWeAsk: "Exactly where your pain is helps your care team narrow things down.",
    options: [
      { value: "neck", label: "Neck" },
      { value: "upper_back", label: "Upper back" },
      { value: "lower_back", label: "Lower back" },
      { value: "hips", label: "Hips" },
      { value: "knees", label: "Knees" },
      { value: "other", label: "Somewhere else" },
    ],
  },
];

beforeEach(() => {
  vi.mocked(api.GET).mockReset();
  vi.mocked(api.PUT).mockReset();
  vi.mocked(api.POST).mockReset();
});

describe("Symptom Intake", () => {
  it("[AC-014] includes a question for morning stiffness duration, night pain, exercise response, NSAID response, alternating buttock pain and family history", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "morning_stiffness_duration" }),
    );

    renderScreen();

    expect(
      await screen.findByText("How long does the stiffness last after you wake up?"),
    ).toBeInTheDocument();

    const keys = [
      "night_pain",
      "exercise_response",
      "nsaid_response",
      "alternating_buttock_pain",
      "family_history",
    ];
    for (const key of keys) {
      const question = QUESTIONS.find((q) => q.key === key)!;
      expect(screen.queryByText(question.prompt)).not.toBeInTheDocument();
    }
  });

  it("[AC-014] shows a body map to tap for the pain-location question", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "pain_location" }),
    );

    renderScreen();

    expect(await screen.findByTestId("body-map")).toBeInTheDocument();
    expect(screen.getByTestId("body-map-neck")).toBeInTheDocument();
    expect(screen.getByTestId("body-map-lower_back")).toBeInTheDocument();
    expect(screen.getByTestId("body-map-hips")).toBeInTheDocument();
    expect(screen.getByText("Somewhere else")).toBeInTheDocument();
  });

  it("[AC-014] saves the body map's tapped location like any other answer", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "pain_location" }),
    );
    vi.mocked(api.PUT).mockResolvedValue(apiOk({ saved: true, nextQuestionKey: null }));
    vi.mocked(api.POST).mockResolvedValue(apiOk({ completed: true, addedEntries: 7 }));

    renderScreen();
    await screen.findByTestId("body-map");

    await userEvent.click(screen.getByTestId("body-map-lower_back"));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    await waitFor(() => {
      expect(vi.mocked(api.PUT)).toHaveBeenCalledWith(
        "/personas/{id}/intake/{question_key}",
        expect.objectContaining({
          params: { path: expect.objectContaining({ question_key: "pain_location" }) },
          body: { answerValue: "lower_back" },
        }),
      );
    });
  });

  it("[AC-015] submits the intake and shows a completion confirmation once every question is answered", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "pain_location" }),
    );
    vi.mocked(api.PUT).mockResolvedValue(apiOk({ saved: true, nextQuestionKey: null }));
    vi.mocked(api.POST).mockResolvedValue(apiOk({ completed: true, addedEntries: 7 }));

    renderScreen();
    await screen.findByTestId("body-map");

    await userEvent.click(screen.getByTestId("body-map-lower_back"));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    expect(await screen.findByText("Your symptom check-in is complete")).toBeInTheDocument();
    expect(screen.getByText("Thank you for answering every question.")).toBeInTheDocument();
    expect(
      screen.getByText(
        (_, node) =>
          node?.textContent === "We added 7 answers to your timeline, each tagged “You told us”.",
      ),
    ).toBeInTheDocument();
    expect(vi.mocked(api.POST)).toHaveBeenCalledWith(
      "/personas/{id}/intake/submit",
      expect.objectContaining({
        params: { path: expect.objectContaining({ id: "synth-hero-04" }) },
      }),
    );
  });

  it("[AC-015] submits straight away and shows the completion confirmation when every question is already answered on load", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        questions: QUESTIONS,
        answers: Object.fromEntries(QUESTIONS.map((q) => [q.key, q.options[0].value])),
        resumeKey: null,
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(apiOk({ completed: true, addedEntries: 7 }));

    renderScreen();

    expect(await screen.findByText("Your symptom check-in is complete")).toBeInTheDocument();
    expect(vi.mocked(api.POST)).toHaveBeenCalledTimes(1);
  });

  it("[AC-015] shows an error and a retry when submitting the completed intake fails", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        questions: QUESTIONS,
        answers: Object.fromEntries(QUESTIONS.map((q) => [q.key, q.options[0].value])),
        resumeKey: null,
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: "Answer every intake question before submitting." }, 400),
    );

    renderScreen();

    expect(
      await screen.findByText("We could not submit your symptom check-in. Try again."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("[AC-012] shows a validation message when the patient moves forward without choosing an answer", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "morning_stiffness_duration" }),
    );

    renderScreen();
    await screen.findByText("How long does the stiffness last after you wake up?");

    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    expect(await screen.findByText("Choose one answer to carry on.")).toBeInTheDocument();
    expect(vi.mocked(api.PUT)).not.toHaveBeenCalled();
  });

  it("[AC-013] resumes at the first unanswered question using the patient's saved answers", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        questions: QUESTIONS,
        answers: { morning_stiffness_duration: "under_30" },
        resumeKey: "night_pain",
      }),
    );

    renderScreen();

    expect(
      await screen.findByText("Does back pain wake you in the second half of the night?"),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("How long does the stiffness last after you wake up?"),
    ).not.toBeInTheDocument();
  });

  it("shows an error state when the intake cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("We could not load your symptom check-in.")).toBeInTheDocument();
    });
  });
});

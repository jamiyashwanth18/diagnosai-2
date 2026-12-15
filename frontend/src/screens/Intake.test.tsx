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
];

beforeEach(() => {
  vi.mocked(api.GET).mockReset();
  vi.mocked(api.PUT).mockReset();
});

describe("Symptom Intake", () => {
  it("[AC-011] shows one question at a time with its options, why-we-ask text and next/previous controls", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "morning_stiffness_duration" }),
    );

    renderScreen();

    expect(
      await screen.findByText("How long does the stiffness last after you wake up?"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Stiffness lasting more than half an hour can point to inflammation."),
    ).toBeInTheDocument();
    expect(screen.getByText("Less than 30 minutes")).toBeInTheDocument();
    expect(screen.getByText("More than an hour")).toBeInTheDocument();
    expect(
      screen.queryByText("Does back pain wake you in the second half of the night?"),
    ).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Previous" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeInTheDocument();
  });

  it("[AC-012] saves the answer and shows the next unanswered question when the patient moves forward", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ questions: QUESTIONS, answers: {}, resumeKey: "morning_stiffness_duration" }),
    );
    vi.mocked(api.PUT).mockResolvedValue(apiOk({ saved: true, nextQuestionKey: "night_pain" }));

    renderScreen();
    await screen.findByText("How long does the stiffness last after you wake up?");

    await userEvent.click(screen.getByText("Less than 30 minutes"));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    expect(
      await screen.findByText("Does back pain wake you in the second half of the night?"),
    ).toBeInTheDocument();
    expect(vi.mocked(api.PUT)).toHaveBeenCalledWith(
      "/personas/{id}/intake/{question_key}",
      expect.objectContaining({
        params: { path: expect.objectContaining({ question_key: "morning_stiffness_duration" }) },
        body: { answerValue: "under_30" },
      }),
    );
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

  it("[AC-013] shows a previously saved answer as selected when the patient steps back to it", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        questions: QUESTIONS,
        answers: { morning_stiffness_duration: "under_30" },
        resumeKey: "night_pain",
      }),
    );

    renderScreen();
    await screen.findByText("Does back pain wake you in the second half of the night?");

    await userEvent.click(screen.getByRole("button", { name: "Previous" }));

    await waitFor(() => {
      expect(screen.getByLabelText("Less than 30 minutes")).toBeChecked();
    });
  });

  it("shows an error state when the intake cannot be loaded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));

    renderScreen();

    await waitFor(() => {
      expect(screen.getByText("We could not load your symptom check-in.")).toBeInTheDocument();
    });
  });
});

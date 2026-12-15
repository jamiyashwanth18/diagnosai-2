import * as React from "react";

import { Button } from "@/lib/ui";
import { api } from "@/api/client";
import type { components } from "@/api/schema";

// The demo persona this screen runs the symptom intake for; the app has no per-user
// routing yet, so every visit to Symptom Intake is this synthetic patient's intake.
const INTAKE_PERSONA_ID = "synth-hero-04";

type IntakeQuestion = components["schemas"]["IntakeQuestion"];

type Status = "loading" | "error" | "ready" | "submitting" | "submit-error" | "done";

// The question whose answer is a pain location: shown as a body map (AC-014) rather
// than a plain options list. Known option values are placed on the diagram; any other
// option the backend adds still shows as a plain choice beneath it.
const BODY_MAP_QUESTION_KEY = "pain_location";

const BODY_MAP_POSITIONS: Record<string, { top: string; left: string }> = {
  neck: { top: "8%", left: "50%" },
  upper_back: { top: "28%", left: "50%" },
  lower_back: { top: "50%", left: "50%" },
  hips: { top: "64%", left: "50%" },
  knees: { top: "86%", left: "50%" },
};

function findResumeIndex(
  questions: IntakeQuestion[],
  answers: Record<string, string>,
  resumeKey: string | null,
): number {
  if (resumeKey) {
    const i = questions.findIndex((q) => q.key === resumeKey);
    if (i !== -1) return i;
  }
  const firstUnanswered = questions.findIndex((q) => !answers[q.key]);
  return firstUnanswered === -1 ? 0 : firstUnanswered;
}

export default function Screen() {
  const [status, setStatus] = React.useState<Status>("loading");
  const [questions, setQuestions] = React.useState<IntakeQuestion[]>([]);
  const [answers, setAnswers] = React.useState<Record<string, string>>({});
  const [index, setIndex] = React.useState(0);
  const [selected, setSelected] = React.useState("");
  const [fieldError, setFieldError] = React.useState("");
  const [saving, setSaving] = React.useState(false);
  const [addedEntries, setAddedEntries] = React.useState(0);

  const submitIntake = React.useCallback(async () => {
    setStatus("submitting");
    const { data, error } = await api.POST("/personas/{id}/intake/submit", {
      params: { path: { id: INTAKE_PERSONA_ID } },
    });
    if (error || !data) {
      setStatus("submit-error");
      return;
    }
    setAddedEntries(data.addedEntries);
    setStatus("done");
  }, []);

  React.useEffect(() => {
    let cancelled = false;
    setStatus("loading");
    (async () => {
      const { data, error } = await api.GET("/personas/{id}/intake", {
        params: { path: { id: INTAKE_PERSONA_ID } },
      });
      if (cancelled) return;
      if (error || !data) {
        setStatus("error");
        return;
      }
      const resumeIndex = findResumeIndex(data.questions, data.answers, data.resumeKey);
      setQuestions(data.questions);
      setAnswers(data.answers);
      setIndex(resumeIndex);
      setSelected(data.answers[data.questions[resumeIndex]?.key ?? ""] ?? "");
      if (data.resumeKey === null && data.questions.length > 0) {
        await submitIntake();
        return;
      }
      setStatus("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [submitIntake]);

  const question = questions[index];

  const goTo = (i: number) => {
    const q = questions[i];
    setIndex(i);
    setSelected(q ? (answers[q.key] ?? "") : "");
    setFieldError("");
  };

  const goBack = () => {
    if (index === 0) return;
    goTo(index - 1);
  };

  const goNext = async () => {
    if (!question) return;
    if (!selected) {
      setFieldError("Choose one answer to carry on.");
      return;
    }
    setFieldError("");
    setSaving(true);
    const { data, error } = await api.PUT("/personas/{id}/intake/{question_key}", {
      params: { path: { id: INTAKE_PERSONA_ID, question_key: question.key } },
      body: { answerValue: selected },
    });
    setSaving(false);
    if (error || !data) {
      setFieldError("We could not save that answer. Try again.");
      return;
    }
    const updatedAnswers = { ...answers, [question.key]: selected };
    setAnswers(updatedAnswers);
    if (data.nextQuestionKey) {
      const nextIndex = questions.findIndex((q) => q.key === data.nextQuestionKey);
      if (nextIndex !== -1) {
        goTo(nextIndex);
        return;
      }
    }
    await submitIntake();
  };

  if (status === "loading" || status === "submitting") {
    return (
      <div className="mx-auto w-full max-w-md px-5 py-10">
        <p>Loading your symptom check-in...</p>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="mx-auto w-full max-w-md px-5 py-10">
        <p>We could not load your symptom check-in.</p>
      </div>
    );
  }

  if (status === "submit-error") {
    return (
      <div className="mx-auto w-full max-w-md px-5 py-10">
        <p>We could not submit your symptom check-in. Try again.</p>
        <Button type="button" className="mt-4" onClick={submitIntake}>
          Try again
        </Button>
      </div>
    );
  }

  if (status === "done") {
    return (
      <div className="mx-auto w-full max-w-md px-5 py-10">
        <h1 className="text-2xl font-semibold">Your symptom check-in is complete</h1>
        <p className="mt-4">Thank you for answering every question.</p>
        <p className="mt-2 text-sm text-slate-600">
          We added {addedEntries} {addedEntries === 1 ? "answer" : "answers"} to your timeline, each
          tagged &ldquo;You told us&rdquo;.
        </p>
      </div>
    );
  }

  if (!question) {
    return null;
  }

  const isBodyMap = question.key === BODY_MAP_QUESTION_KEY;
  const mappedOptions = isBodyMap
    ? question.options.filter((opt) => BODY_MAP_POSITIONS[opt.value])
    : [];
  const unmappedOptions = isBodyMap
    ? question.options.filter((opt) => !BODY_MAP_POSITIONS[opt.value])
    : question.options;

  return (
    <div className="mx-auto w-full max-w-md px-5 py-10">
      <h1 className="text-2xl font-semibold">Your symptom check-in</h1>
      <p className="mt-2 text-sm text-slate-500">
        Question {index + 1} of {questions.length}
      </p>

      <section className="mt-6">
        <h2 className="text-lg font-semibold">{question.prompt}</h2>
        <p className="mt-2 text-sm text-slate-600">
          <span className="font-semibold">Why we ask: </span>
          {question.whyWeAsk}
        </p>

        {isBodyMap ? (
          <div
            data-testid="body-map"
            className="relative mx-auto mt-6 h-80 w-48 rounded-[40%] border-2 border-slate-300 bg-slate-50"
          >
            {mappedOptions.map((opt) => {
              const pos = BODY_MAP_POSITIONS[opt.value];
              const isSelected = selected === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  data-testid={`body-map-${opt.value}`}
                  aria-label={opt.label}
                  aria-pressed={isSelected}
                  style={{ top: pos.top, left: pos.left }}
                  className={
                    "absolute -translate-x-1/2 -translate-y-1/2 rounded-full border px-2 py-1 text-xs whitespace-nowrap " +
                    (isSelected ? "border-slate-900 bg-slate-900 text-white" : "bg-white")
                  }
                  onClick={() => {
                    setSelected(opt.value);
                    setFieldError("");
                  }}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
        ) : null}

        <fieldset className="mt-6 space-y-2">
          {unmappedOptions.map((opt) => (
            <label key={opt.value} className="flex items-center gap-3 rounded-md border p-3">
              <input
                type="radio"
                name={question.key}
                value={opt.value}
                checked={selected === opt.value}
                onChange={() => {
                  setSelected(opt.value);
                  setFieldError("");
                }}
              />
              {opt.label}
            </label>
          ))}
        </fieldset>

        {fieldError ? (
          <p role="alert" className="mt-3 text-sm text-red-600">
            {fieldError}
          </p>
        ) : null}
      </section>

      <div className="mt-8 flex items-center justify-between gap-3">
        <Button type="button" variant="secondary" onClick={goBack} disabled={index === 0}>
          Previous
        </Button>
        <Button type="button" onClick={goNext} disabled={saving}>
          {saving ? "Saving..." : "Next"}
        </Button>
      </div>
    </div>
  );
}

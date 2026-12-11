// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Button, Badge } = UI;

const { Check, ChevronRight, Clock, Edit, ArrowLeft, ArrowRight, AlertCircle, CheckCircle } = Icons;

// Symptom Intake (route: intake) - DiagnosAI 2, Atrium direction.
// One question per screen, "why we ask", resume, submit to timeline.

const TODAY = "11 Dec 2026";

const rgba = (hex, a) => {
  const n = parseInt(String(hex).slice(1), 16);
  return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")";
};

const QUESTIONS = [
  {
    key: "morning_stiffness_duration",
    short: "morning stiffness",
    type: "single",
    title: "How long does the stiffness last after you wake up?",
    why: "stiffness that hangs around for more than half an hour points to inflammation. ordinary mechanical back pain usually loosens up faster than that.",
    options: [
      { value: "none", label: "No stiffness at all" },
      { value: "under_30", label: "Less than 30 minutes" },
      { value: "30_60", label: "Between 30 and 60 minutes" },
      { value: "over_60", label: "More than an hour" },
    ],
  },
  {
    key: "night_pain",
    short: "night pain",
    type: "single",
    title: "Does back pain wake you in the second half of the night?",
    why: "waking at 3 or 4am, then needing to move about before you can settle, is a pattern your records almost never capture.",
    options: [
      { value: "never", label: "Never" },
      { value: "few_nights", label: "A few nights a month" },
      { value: "most_nights", label: "Most nights, and I get up to ease it" },
      { value: "every_night", label: "Every night" },
    ],
  },
  {
    key: "exercise_response",
    short: "response to exercise",
    type: "single",
    title: "What happens to the pain when you move around or exercise?",
    why: "inflammatory back pain tends to ease with movement and worsen with rest. the other kind usually does the opposite.",
    options: [
      { value: "better", label: "It gets better" },
      { value: "same", label: "No real change" },
      { value: "worse", label: "It gets worse" },
      { value: "unsure", label: "I am not sure yet" },
    ],
  },
  {
    key: "nsaid_response",
    short: "response to anti-inflammatories",
    type: "single",
    title: "If you take ibuprofen or naproxen, what happens to the pain?",
    why: "a clear response inside a day or two is one of the asas referral signals. say what you actually notice, even if you only took one dose.",
    options: [
      { value: "clear", label: "Clearly better within 24 to 48 hours" },
      { value: "slight", label: "A little better" },
      { value: "none", label: "No difference" },
      { value: "not_tried", label: "I have not taken one" },
    ],
  },
  {
    key: "alternating_buttock_pain",
    short: "alternating buttock pain",
    type: "single",
    title: "Do you get buttock pain that swaps from one side to the other?",
    why: "pain that alternates sides points at the sacroiliac joints rather than one strained muscle on one side.",
    options: [
      { value: "alternating", label: "Yes, it swaps sides" },
      { value: "same_side", label: "Yes, but always the same side" },
      { value: "no_pain", label: "No buttock pain" },
      { value: "unsure", label: "Not sure" },
    ],
  },
  {
    key: "family_history",
    short: "family history",
    type: "multi",
    title: "Has anyone in your family been told they have any of these?",
    why: "these run in families alongside axial spondyloarthritis. a parent, brother, sister or child counts.",
    noneValue: "none",
    options: [
      { value: "axspa", label: "Ankylosing spondylitis or axial spondyloarthritis" },
      { value: "uveitis", label: "Uveitis or iritis (inflamed eye)" },
      { value: "psoriasis", label: "Psoriasis" },
      { value: "ibd", label: "Crohn disease or ulcerative colitis" },
      { value: "none", label: "None of these" },
      { value: "unknown", label: "I do not know" },
    ],
  },
  {
    key: "pain_map",
    short: "pain map",
    type: "multi",
    title: "Where has it hurt in the last three months?",
    why: "choose every area. pain that reaches your heels or chest wall tells your clinician something different from lower back pain alone.",
    options: [
      { value: "neck", label: "Neck" },
      { value: "upper_back", label: "Upper back" },
      { value: "lower_back", label: "Lower back" },
      { value: "left_buttock", label: "Left buttock" },
      { value: "right_buttock", label: "Right buttock" },
      { value: "hips", label: "Hips" },
      { value: "chest_wall", label: "Chest wall or ribs" },
      { value: "heels", label: "Heels or achilles" },
    ],
  },
];

const SAVED_ANSWERS = {
  morning_stiffness_duration: "30_60",
  night_pain: "most_nights",
  exercise_response: "better",
};

export default function Screen() {
  const navigate = useNavigate();
  const ink = brand.primaryColor;
  const accent = brand.accentColor;
  const hairline = rgba(ink, 0.12);

  const [answers, setAnswers] = React.useState(SAVED_ANSWERS);
  const [index, setIndex] = React.useState(() => {
    const i = QUESTIONS.findIndex((q) => !SAVED_ANSWERS[q.key]);
    return i === -1 ? 0 : i;
  });
  const [fieldError, setFieldError] = React.useState("");
  const [phase, setPhase] = React.useState("answering"); // answering | saving | done
  const [recovery, setRecovery] = React.useState("pending"); // pending | retrying | resolved
  const timer = React.useRef(null);

  React.useEffect(() => () => clearTimeout(timer.current), []);

  const q = QUESTIONS[index];
  const answered = QUESTIONS.filter((item) => {
    const v = answers[item.key];
    return Array.isArray(v) ? v.length > 0 : Boolean(v);
  }).length;

  const valueOf = (item) => answers[item.key] || (item.type === "multi" ? [] : "");
  const hasAnswer = (item) => {
    const v = valueOf(item);
    return Array.isArray(v) ? v.length > 0 : Boolean(v);
  };

  const pickSingle = (value) => {
    setAnswers((a) => Object.assign({}, a, { [q.key]: value }));
    setFieldError("");
  };

  const toggleMulti = (value) => {
    setAnswers((a) => {
      const current = a[q.key] || [];
      let next;
      if (current.indexOf(value) > -1) next = current.filter((v) => v !== value);
      else if (value === q.noneValue) next = [value];
      else next = current.filter((v) => v !== q.noneValue).concat(value);
      return Object.assign({}, a, { [q.key]: next });
    });
    setFieldError("");
  };

  const goNext = () => {
    if (!hasAnswer(q)) {
      setFieldError(
        q.type === "multi"
          ? "pick at least one before carrying on. there is no wrong answer here."
          : "choose one answer to carry on, or step back to change an earlier one.",
      );
      return;
    }
    setFieldError("");
    if (index < QUESTIONS.length - 1) {
      setIndex(index + 1);
      return;
    }
    setPhase("saving");
    timer.current = setTimeout(() => setPhase("done"), 700);
  };

  const retrySave = () => {
    setRecovery("retrying");
    timer.current = setTimeout(() => setRecovery("resolved"), 600);
  };

  const answerText = (item) => {
    const v = valueOf(item);
    const list = Array.isArray(v) ? v : [v];
    return item.options
      .filter((o) => list.indexOf(o.value) > -1)
      .map((o) => o.label)
      .join(", ");
  };

  const panelStyle = {
    backgroundColor: rgba(ink, 0.05),
    borderRadius: "200px 200px " + brand.radius + " " + brand.radius,
    boxShadow: "0 1px 0 " + hairline + " inset",
  };

  return (
    <div
      className="min-h-full w-full"
      style={{ backgroundColor: brand.backgroundColor, color: ink, fontFamily: brand.fontBody }}
    >
      <style>{`
        @keyframes atriumRise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
        .atrium-rise { animation: atriumRise 260ms ease-out both; }
        @media (prefers-reduced-motion: reduce) { .atrium-rise { animation: none; } }
      `}</style>

      <div className="mx-auto w-full max-w-2xl px-5 py-10 sm:px-8 sm:py-12">
        <header className="mb-8">
          <h1
            className="text-3xl leading-tight sm:text-4xl"
            style={{ fontFamily: brand.fontHeading, fontStyle: "italic" }}
          >
            Your symptom check-in
          </h1>
          <p className="mt-3 max-w-xl text-base leading-relaxed" style={{ color: rgba(ink, 0.78) }}>
            Seven questions, one at a time. About ten minutes. Your answers join your timeline
            tagged <span className="whitespace-nowrap">You told us</span>, so nothing you say gets
            lost.
          </p>
          <p
            className="mt-3 flex items-center gap-2 text-sm lowercase"
            style={{ color: rgba(ink, 0.62) }}
          >
            <Clock className="h-4 w-4" aria-hidden="true" />
            picking up where you left off. three answers were saved on 8 dec.
          </p>
        </header>

        {recovery !== "resolved" ? (
          <div
            className="mb-8 p-5 sm:p-6"
            style={{ backgroundColor: rgba(accent, 0.16), borderRadius: brand.radius }}
            role="status"
          >
            <div className="flex items-start gap-3">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <div className="flex-1">
                <h2 className="text-base font-semibold">One answer has not reached us yet</h2>
                <p
                  className="mt-1 text-sm leading-relaxed lowercase"
                  style={{ color: rgba(ink, 0.78) }}
                >
                  your night pain answer from 8 dec is still held on this device. the connection
                  dropped while it was saving. nothing was lost, and it only needs sending again.
                </p>
                <Button
                  type="button"
                  onClick={retrySave}
                  disabled={recovery === "retrying"}
                  className="mt-4 min-h-11 rounded-full px-5 text-sm font-semibold disabled:opacity-70"
                  style={{ backgroundColor: ink, color: brand.backgroundColor }}
                >
                  {recovery === "retrying" ? "sending that answer..." : "Send that answer again"}
                </Button>
              </div>
            </div>
          </div>
        ) : null}

        {phase !== "done" ? (
          <>
            <nav aria-label="Your seven questions" className="mb-6">
              <div className="mb-3 flex items-baseline justify-between">
                <p className="text-sm font-semibold" style={{ fontVariantNumeric: "tabular-nums" }}>
                  Question {index + 1} of {QUESTIONS.length}
                </p>
                <p
                  className="text-sm lowercase"
                  style={{ color: rgba(ink, 0.62), fontVariantNumeric: "tabular-nums" }}
                >
                  {answered} of {QUESTIONS.length} answered
                </p>
              </div>
              <ol className="relative flex items-center justify-between">
                <span
                  aria-hidden="true"
                  className="absolute left-5 right-5 top-1/2 h-px -translate-y-1/2"
                  style={{ backgroundColor: hairline }}
                />
                {QUESTIONS.map((item, i) => {
                  const done = hasAnswer(item);
                  const current = i === index;
                  return (
                    <li key={item.key} className="relative">
                      <button
                        type="button"
                        onClick={() => {
                          setIndex(i);
                          setFieldError("");
                        }}
                        aria-current={current ? "step" : undefined}
                        aria-label={
                          "Question " +
                          (i + 1) +
                          ", " +
                          item.short +
                          ", " +
                          (done ? "answered" : "not answered yet")
                        }
                        className="flex h-11 w-11 items-center justify-center rounded-full text-sm font-semibold transition-transform duration-150 hover:scale-105 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                        style={{
                          backgroundColor: done ? accent : current ? ink : rgba(ink, 0.07),
                          color: current ? brand.backgroundColor : ink,
                          boxShadow: current ? "0 0 0 3px " + rgba(accent, 0.45) : "none",
                          fontVariantNumeric: "tabular-nums",
                        }}
                      >
                        {done ? <Check className="h-4 w-4" aria-hidden="true" /> : i + 1}
                      </button>
                    </li>
                  );
                })}
              </ol>
            </nav>

            <section
              key={q.key}
              className="atrium-rise px-6 pb-8 pt-14 sm:px-10 sm:pt-16"
              style={panelStyle}
            >
              <fieldset className="w-full">
                <legend className="mx-auto block max-w-md text-center">
                  <h2
                    className="text-2xl leading-snug sm:text-[28px]"
                    style={{ fontFamily: brand.fontHeading, fontStyle: "italic" }}
                  >
                    {q.title}
                  </h2>
                </legend>
                <p
                  className="mx-auto mt-4 max-w-md text-center text-sm leading-relaxed lowercase"
                  style={{ color: rgba(ink, 0.7) }}
                >
                  <span className="font-semibold">why we ask: </span>
                  {q.why}
                </p>

                <div className="mt-8 space-y-3">
                  {q.options.map((opt) => {
                    const v = valueOf(q);
                    const selected = Array.isArray(v) ? v.indexOf(opt.value) > -1 : v === opt.value;
                    return (
                      <label key={opt.value} className="relative block cursor-pointer">
                        <input
                          type={q.type === "multi" ? "checkbox" : "radio"}
                          name={q.key}
                          value={opt.value}
                          checked={selected}
                          onChange={() =>
                            q.type === "multi" ? toggleMulti(opt.value) : pickSingle(opt.value)
                          }
                          className="peer sr-only"
                        />
                        <span
                          className="flex min-h-[56px] items-center gap-4 rounded-full px-5 py-3 text-base transition-colors duration-150 peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2"
                          style={{
                            backgroundColor: selected ? rgba(accent, 0.22) : brand.backgroundColor,
                            boxShadow: selected
                              ? "inset 0 0 0 2px " + accent
                              : "inset 0 0 0 1px " + hairline,
                            fontWeight: selected ? 600 : 400,
                          }}
                        >
                          <span
                            className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full"
                            style={{
                              backgroundColor: selected ? accent : "transparent",
                              boxShadow: selected ? "none" : "inset 0 0 0 1px " + rgba(ink, 0.3),
                            }}
                          >
                            {selected ? <Check className="h-4 w-4" aria-hidden="true" /> : null}
                          </span>
                          {opt.label}
                        </span>
                      </label>
                    );
                  })}
                </div>

                {fieldError ? (
                  <p
                    role="alert"
                    className="mt-4 flex items-start gap-2 text-sm lowercase"
                    style={{ color: ink }}
                  >
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                    {fieldError}
                  </p>
                ) : null}
              </fieldset>
            </section>

            <div className="mt-8 flex flex-col-reverse items-stretch gap-3 sm:flex-row sm:items-center sm:justify-between">
              <Button
                type="button"
                onClick={() => {
                  setFieldError("");
                  setIndex(Math.max(0, index - 1));
                }}
                disabled={index === 0}
                className="min-h-12 rounded-full px-6 text-sm font-semibold disabled:opacity-40"
                style={{
                  backgroundColor: "transparent",
                  color: ink,
                  boxShadow: "inset 0 0 0 1px " + hairline,
                }}
              >
                <ArrowLeft className="mr-2 inline h-4 w-4" aria-hidden="true" />
                Back
              </Button>

              <Button
                type="button"
                onClick={goNext}
                disabled={phase === "saving"}
                className="min-h-14 rounded-full px-8 text-base font-semibold transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-75"
                style={{ backgroundColor: ink, color: brand.backgroundColor }}
              >
                {phase === "saving"
                  ? "adding to your timeline..."
                  : index === QUESTIONS.length - 1
                    ? "Add my answers to my timeline"
                    : "Save and continue"}
                {phase === "saving" ? null : (
                  <ArrowRight className="ml-2 inline h-4 w-4" aria-hidden="true" />
                )}
              </Button>
            </div>

            <p className="mt-6 text-sm lowercase" style={{ color: rgba(ink, 0.62) }}>
              you can stop at any point. every answer is saved as you go, and you will come back to
              the first question you have not answered.
            </p>
          </>
        ) : (
          <section className="atrium-rise px-6 pb-8 pt-14 sm:px-10 sm:pt-16" style={panelStyle}>
            <div className="text-center">
              <CheckCircle
                className="mx-auto h-8 w-8"
                style={{ color: accent }}
                aria-hidden="true"
              />
              <h2
                className="mt-4 text-2xl leading-snug sm:text-[28px]"
                style={{ fontFamily: brand.fontHeading, fontStyle: "italic" }}
              >
                All seven answers are on your timeline
              </h2>
              <p
                className="mx-auto mt-3 max-w-md text-sm leading-relaxed lowercase"
                style={{ color: rgba(ink, 0.7) }}
              >
                added {TODAY.toLowerCase()} and tagged you told us, so your clinician can see what
                you told us next to what the records say.
              </p>
            </div>

            <ul className="mt-8 space-y-0">
              {QUESTIONS.map((item, i) => (
                <li
                  key={item.key}
                  className="flex flex-col gap-2 py-4 sm:flex-row sm:items-start sm:justify-between sm:gap-6"
                  style={{ borderTop: i === 0 ? "none" : "1px solid " + hairline }}
                >
                  <div className="min-w-0">
                    <p className="text-base font-semibold capitalize">{item.short}</p>
                    <p className="mt-1 text-sm leading-relaxed" style={{ color: rgba(ink, 0.78) }}>
                      {answerText(item)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    <span
                      className="text-sm"
                      style={{ color: rgba(ink, 0.6), fontVariantNumeric: "tabular-nums" }}
                    >
                      {TODAY}
                    </span>
                    <Badge
                      className="rounded-full px-3 py-1 text-xs font-semibold"
                      style={{ backgroundColor: rgba(accent, 0.22), color: ink }}
                    >
                      You told us
                    </Badge>
                  </div>
                </li>
              ))}
            </ul>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <Button
                type="button"
                onClick={() => navigate("health-story")}
                className="min-h-14 rounded-full px-8 text-base font-semibold transition-transform duration-150 hover:-translate-y-0.5"
                style={{ backgroundColor: ink, color: brand.backgroundColor }}
              >
                See your health story
                <ChevronRight className="ml-2 inline h-4 w-4" aria-hidden="true" />
              </Button>
              <Button
                type="button"
                onClick={() => {
                  setPhase("answering");
                  setIndex(0);
                }}
                className="min-h-12 rounded-full px-6 text-sm font-semibold"
                style={{
                  backgroundColor: "transparent",
                  color: ink,
                  boxShadow: "inset 0 0 0 1px " + hairline,
                }}
              >
                <Edit className="mr-2 inline h-4 w-4" aria-hidden="true" />
                Change an answer
              </Button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

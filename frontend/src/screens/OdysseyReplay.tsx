// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Button, Label, Switch, Badge, Stat, Empty } = UI;

const { Check, ChevronRight, ArrowLeft, AlertCircle } = Icons;

const rgba = (hex, a) => {
  const h = hex.replace("#", "");
  const f =
    h.length === 3
      ? h
          .split("")
          .map((c) => c + c)
          .join("")
      : h;
  const n = parseInt(f, 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};

const SCORED_AT =
  "scored Dec 9, 2026 with model v0.1.3. the replay reads the stored scores, it does not re-run them.";

const JOURNEYS = [
  {
    key: "synth-hero-01",
    cohort: "synth-hero-01",
    name: "Rosa Delgado, 31",
    chip: "strong signal",
    tier: "High",
    reason: "back pain from age 24 with HLA-B27 and a full NSAID response.",
    flagged: "Mar 12, 2019",
    diagnosed: "Jul 9, 2021",
    lead: "2 years, 4 months",
    reach: "9 years, 2 months",
    real: [
      {
        d: "Mar 2017",
        t: "urgent care for low back pain. naproxen, no imaging, no follow-up booked.",
        p: "Insurance claim",
      },
      {
        d: "Nov 2017",
        t: "six physical therapy visits billed. the pattern of repeat back care was never counted.",
        p: "Insurance claim",
        missed: true,
      },
      {
        d: "Mar 2019",
        t: "HLA-B27 positive, ordered by ophthalmology after acute uveitis. nobody read it next to the back pain.",
        p: "Record",
        missed: true,
      },
      {
        d: "Jul 2021",
        t: "rheumatology confirms axSpA, four years after the first back pain claim.",
        p: "Record",
      },
    ],
    copilot: [
      {
        d: "Nov 2017",
        t: "three back pain claims in eight months joined into one care-seeking pattern.",
        join: true,
      },
      {
        d: "Mar 2019",
        t: "HLA-B27 joined to onset at 24 and to the uveitis episode. tier: High.",
        join: true,
      },
      {
        d: "Mar 2019",
        t: "suggested workup: CRP, ESR, SI-joint MRI, rheumatology referral. advisory only, nothing ordered.",
      },
    ],
  },
  {
    key: "synth-hero-02",
    cohort: "synth-hero-02",
    name: "Darnell Boyce, 38",
    chip: "conflicting labels",
    tier: "High",
    reason: "enthesitis and NSAID response sitting under a fibromyalgia label.",
    flagged: "Jun 4, 2020",
    diagnosed: "Feb 17, 2023",
    lead: "2 years, 8 months",
    reach: "7 years, 5 months",
    notice:
      "the Jan 2019 radiology report was not interpreted: no language model key is configured. the replay is built from the remaining signals and says so rather than scoring the report as negative.",
    real: [
      {
        d: "Aug 2018",
        t: "fibromyalgia label added after a 15-minute visit. anxiety added three months later.",
        p: "Record",
        missed: true,
      },
      {
        d: "Jan 2019",
        t: "SI-joint x-ray reported as no acute finding. the report text was never re-read.",
        p: "Record",
      },
      {
        d: "Jun 2020",
        t: "heel enthesitis treated by podiatry, coded M77.3. it stayed a foot problem.",
        p: "Insurance claim",
        missed: true,
      },
      {
        d: "Feb 2023",
        t: "rheumatology confirms axSpA. the fibromyalgia label stays in the chart.",
        p: "Record",
      },
    ],
    copilot: [
      {
        d: "Aug 2018",
        t: "fibromyalgia kept on the record but surfaced as a label that does not explain night pain.",
        join: true,
      },
      {
        d: "Jun 2020",
        t: "enthesitis joined to 70 minutes of morning stiffness and a full NSAID response. tier: High.",
        join: true,
      },
      {
        d: "Jun 2020",
        t: "conflicting labels named on the case summary: fibromyalgia, generalized anxiety.",
      },
    ],
  },
  {
    key: "synth-hero-03",
    cohort: "synth-hero-03",
    name: "Priya Raghunathan, 34",
    chip: "look-alike",
    tier: "Moderate",
    reason:
      "iliac-side-only sclerosis with no erosions. the alternative is named, so the tier is not High.",
    flagged: "Oct 22, 2021",
    diagnosed: "Mar 3, 2022",
    lead: "4 months",
    leadNote: "earlier than the simulated diagnosis date, and with no rheumatology referral spent.",
    reach: "6 years, 1 month",
    real: [
      {
        d: "Feb 2021",
        t: "bilateral buttock pain after a second pregnancy. three primary care visits.",
        p: "Insurance claim",
      },
      {
        d: "Sep 2021",
        t: "pelvic x-ray: triangular sclerosis, iliac side only, no erosion. filed and forgotten.",
        p: "Record",
        missed: true,
      },
      {
        d: "Mar 2022",
        t: "orthopedics names osteitis condensans ilii after an MRI and a seven-month wait.",
        p: "Record",
      },
    ],
    copilot: [
      {
        d: "Oct 2021",
        t: "report text read: iliac-side-only sclerosis, no erosions, no bone marrow edema. filed as evidence against axSpA.",
        join: true,
      },
      {
        d: "Oct 2021",
        t: "rules fired on back pain before 45, model score 0.41. tier held at Moderate, never High.",
        join: true,
      },
      { d: "Oct 2021", t: "alternative named on the summary: osteitis condensans ilii." },
    ],
  },
  {
    key: "synth-hero-04",
    cohort: "synth-hero-04",
    name: "Owen Castellanos, 29",
    chip: "side door",
    tier: "High",
    reason: "uveitis cited as top evidence, joined to intake answers his claims never held.",
    flagged: "Jan 14, 2021",
    diagnosed: "Sep 6, 2022",
    lead: "1 year, 8 months",
    reach: "5 years, 8 months",
    real: [
      {
        d: "2019 to 2021",
        t: "two years of back pain managed with cash-pay chiropractic. no claim, no record.",
        p: "gap",
      },
      {
        d: "Jan 2021",
        t: "second acute anterior uveitis episode, seen by ophthalmology only.",
        p: "Record",
        missed: true,
      },
      {
        d: "Sep 2022",
        t: "axSpA diagnosed after a third uveitis episode sends him to rheumatology.",
        p: "Record",
      },
    ],
    copilot: [
      {
        d: "Jan 2021",
        t: "intake answers: alternating buttock pain, 90 minutes of morning stiffness, father with psoriasis.",
        join: true,
      },
      {
        d: "Jan 2021",
        t: "uveitis joined to those answers as top evidence. tier: High, on two eye visits and an intake.",
        join: true,
      },
      { d: "Jan 2021", t: "suggested workup: HLA-B27, CRP, SI-joint MRI." },
    ],
  },
  {
    key: "synth-hero-05",
    cohort: "synth-hero-05",
    name: "Marcus Vreeland, 41",
    chip: "insufficient history",
    tier: "Insufficient history",
    reason:
      "ten months of reachable records. the gap is the finding, and it is never shown as Low.",
    flagged: null,
    diagnosed: "not simulated for this persona",
    lead: null,
    reach: "10 months",
    needs: [
      "the symptom intake, which has 2 of 11 answers",
      "records before Feb 2026, held by his previous plan",
      "any imaging of the SI joints",
    ],
    real: [
      { d: "Feb 2026", t: "plan change. nothing before this date is reachable.", p: "gap" },
      { d: "Jun 2026", t: "back pain visit, ibuprofen advised, no imaging.", p: "Insurance claim" },
      { d: "Oct 2026", t: "same complaint four months later, coded M54.50.", p: "Insurance claim" },
    ],
    copilot: [
      {
        d: "Oct 2026",
        t: "tier: Insufficient history. no Low tier is offered, so no false reassurance is given.",
        join: true,
      },
      { d: "Oct 2026", t: "what we need is listed on the case instead of a score." },
    ],
  },
  {
    key: "synth-hero-06",
    cohort: "synth-hero-06",
    name: "Carol Jesperson, 47",
    chip: "look-alike",
    tier: "Moderate",
    reason: "normal inflammatory markers and no NSAID response weigh against axSpA.",
    flagged: "Apr 9, 2024",
    diagnosed: "Aug 21, 2024",
    lead: "4 months",
    leadNote:
      "earlier than the simulated diagnosis date, with the counter-evidence already written down.",
    reach: "8 years, 3 months",
    real: [
      {
        d: "Nov 2023",
        t: "widespread pain, fourteen visits in a year across four clinicians.",
        p: "Insurance claim",
      },
      {
        d: "Feb 2024",
        t: "CRP 2.1 mg/L and ESR 9 mm/h, both normal. never weighed against the back pain.",
        p: "Record",
        missed: true,
      },
      { d: "Aug 2024", t: "fibromyalgia diagnosed at a rheumatology visit.", p: "Record" },
    ],
    copilot: [
      {
        d: "Apr 2024",
        t: "normal CRP and ESR filed as evidence against axSpA, each linked to its lab entry.",
        join: true,
      },
      {
        d: "Apr 2024",
        t: "intake: no change after two weeks of naproxen at full dose. second item against.",
        join: true,
      },
      { d: "Apr 2024", t: "tier held at Moderate. HLA-B27 suggested before any MRI." },
    ],
  },
  {
    key: "synth-hero-03-outcome",
    cohort: "synth-hero-03",
    name: "Priya Raghunathan, after workup",
    chip: "workup returned negative",
    tier: "Low",
    reason:
      "HLA-B27 negative and no bone marrow edema. the clinician recorded it and the tier came down.",
    flagged: "Oct 22, 2021",
    diagnosed: "Mar 3, 2022",
    lead: "4 months",
    leadNote:
      "earlier than the simulated diagnosis date, and the flag was corrected rather than left standing.",
    reach: "6 years, 1 month",
    real: [
      {
        d: "Oct 2021",
        t: "an axSpA working label sat in the chart for six months before anyone dropped it.",
        p: "Record",
        missed: true,
      },
      {
        d: "Mar 2022",
        t: "osteitis condensans ilii confirmed. the old label is still searchable.",
        p: "Record",
      },
    ],
    copilot: [
      {
        d: "Nov 2021",
        t: "clinician records the outcome: HLA-B27 negative, MRI shows no bone marrow edema.",
        join: true,
      },
      {
        d: "Nov 2021",
        t: "tier lowered from Moderate to Low, with the outcome kept on the case.",
        join: true,
      },
      {
        d: "Nov 2021",
        t: "patient sees a plain update: what was checked, what was ruled out, no score.",
      },
    ],
  },
];

export default function Screen() {
  const navigate = useNavigate();
  const ink = brand.primaryColor;
  const accent = brand.accentColor;
  const [key, setKey] = React.useState(JOURNEYS[0].key);
  const [attempt, setAttempt] = React.useState(0);
  const [phase, setPhase] = React.useState("ready");
  const [retried, setRetried] = React.useState(false);
  const [onlyMissed, setOnlyMissed] = React.useState(false);

  const j = JOURNEYS.find((x) => x.key === key) || JOURNEYS[0];

  React.useEffect(() => {
    if (attempt === 0) return undefined;
    setPhase("loading");
    const t = setTimeout(() => {
      setPhase(key === "synth-hero-06" && !retried ? "error" : "ready");
    }, 620);
    return () => clearTimeout(t);
  }, [attempt]);

  const pick = (k) => {
    setKey(k);
    setOnlyMissed(false);
    setAttempt((a) => a + 1);
  };

  const css = `
@keyframes atriumRise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes atriumPulse { 0%, 100% { opacity: .45; } 50% { opacity: .8; } }
.atrium-item { animation: atriumRise .3s ease-out both; }
.atrium-skel { animation: atriumPulse 1.2s ease-in-out infinite; }
.atrium-focus:focus-visible { outline: 2px solid ${ink}; outline-offset: 3px; }
@media (prefers-reduced-motion: reduce) { .atrium-item, .atrium-skel { animation: none; } }
`;

  const tierStyle = (tier) =>
    tier === "High"
      ? { backgroundColor: ink, color: brand.backgroundColor }
      : { backgroundColor: rgba(ink, 0.1), color: ink };

  const missedCount = j.real.filter((e) => e.missed).length;

  const rail = (items, side) => {
    const shown = onlyMissed ? items.filter((e) => (side === "real" ? e.missed : e.join)) : items;
    if (shown.length === 0) {
      return (
        <Empty
          title="nothing highlighted here"
          description={
            side === "real"
              ? "no fact in this journey was left unconnected. there was too little reachable history to connect."
              : "the copilot made no joining step in this journey. it listed what it still needs instead."
          }
        />
      );
    }
    return (
      <ol className="space-y-5">
        {shown.map((e, i) => (
          <li
            key={side + i}
            className="atrium-item relative pl-6"
            style={{ animationDelay: `${i * 55}ms` }}
          >
            <span
              aria-hidden="true"
              className="absolute left-0 top-2 block h-2.5 w-2.5 rounded-full"
              style={{
                backgroundColor: side === "copilot" ? accent : rgba(ink, 0.25),
                boxShadow: e.missed ? `0 0 0 4px ${rgba(ink, 0.12)}` : "none",
              }}
            />
            {i < shown.length - 1 ? (
              <span
                aria-hidden="true"
                className="absolute left-[4px] top-6 bottom-[-20px] w-px"
                style={{
                  backgroundColor: side === "copilot" ? rgba(accent, 0.55) : rgba(ink, 0.18),
                }}
              />
            ) : null}
            <p
              className="text-[13px] tracking-wide"
              style={{ color: rgba(ink, 0.65), fontVariantNumeric: "tabular-nums" }}
            >
              {e.d}
            </p>
            <p className="mt-1 text-[15px] leading-relaxed">{e.t}</p>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {side === "real" && e.p !== "gap" ? (
                <Badge
                  className="rounded-full px-3 py-1 text-[12px] font-medium"
                  style={{ backgroundColor: rgba(ink, 0.08), color: ink }}
                >
                  {e.p}
                </Badge>
              ) : null}
              {side === "real" && e.p === "gap" ? (
                <span className="text-[12px] italic" style={{ color: rgba(ink, 0.7) }}>
                  gap: no record or claim is reachable for this period
                </span>
              ) : null}
              {e.missed ? (
                <span
                  className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] font-semibold"
                  style={{ backgroundColor: rgba(accent, 0.22), color: ink }}
                >
                  <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  nobody connected this
                </span>
              ) : null}
              {e.join ? (
                <span
                  className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] font-semibold"
                  style={{ backgroundColor: rgba(accent, 0.22), color: ink }}
                >
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  joined by the copilot
                </span>
              ) : null}
            </div>
          </li>
        ))}
      </ol>
    );
  };

  const skeletonRows = (n) =>
    Array.from({ length: n }).map((_, i) => (
      <div
        key={i}
        className="atrium-skel space-y-2 pl-6"
        style={{ animationDelay: `${i * 120}ms` }}
      >
        <div className="h-3 w-20 rounded-full" style={{ backgroundColor: rgba(ink, 0.14) }} />
        <div className="h-4 w-full rounded-full" style={{ backgroundColor: rgba(ink, 0.1) }} />
        <div className="h-4 w-3/5 rounded-full" style={{ backgroundColor: rgba(ink, 0.1) }} />
      </div>
    ));

  return (
    <div
      className="mx-auto max-w-5xl px-5 py-8 sm:px-8 sm:py-12"
      style={{ fontFamily: brand.fontBody, color: ink }}
    >
      <style>{css}</style>

      <header className="mb-8">
        <p className="text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
          demo replay, synthetic cohort dataset v0.1
        </p>
        <h1 className="mt-2 text-4xl italic sm:text-5xl" style={{ fontFamily: brand.fontHeading }}>
          Odyssey replay
        </h1>
        <p
          className="mt-3 max-w-2xl text-[16px] leading-relaxed"
          style={{ color: rgba(ink, 0.85) }}
        >
          the journey as it happened, beside the journey with the copilot. seven scripted journeys,
          all synthetic, including the two that are meant to stay quiet.
        </p>
      </header>

      <section aria-labelledby="pick-heading" className="mb-10">
        <h2 id="pick-heading" className="text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
          pick a journey
        </h2>
        <div role="group" aria-label="scripted journeys" className="mt-3 flex flex-wrap gap-2.5">
          {JOURNEYS.map((p) => {
            const on = p.key === key;
            return (
              <button
                key={p.key}
                type="button"
                aria-pressed={on}
                onClick={() => pick(p.key)}
                className="atrium-focus min-h-[44px] rounded-full px-5 text-left text-[14px] transition-colors duration-150"
                style={{
                  backgroundColor: on ? ink : rgba(ink, 0.07),
                  color: on ? brand.backgroundColor : ink,
                }}
              >
                <span className="font-semibold" style={{ fontVariantNumeric: "tabular-nums" }}>
                  {p.cohort}
                </span>
                <span className="opacity-80">
                  {"  "}
                  {p.chip}
                </span>
              </button>
            );
          })}
        </div>
        <p className="mt-3 text-[13px]" style={{ color: rgba(ink, 0.65) }}>
          {SCORED_AT}
        </p>
      </section>

      <section aria-labelledby="replay-heading" aria-busy={phase === "loading"}>
        <h2 id="replay-heading" className="sr-only">
          replay for {j.cohort}
        </h2>

        {phase === "error" ? (
          <div
            className="px-6 py-10 text-center sm:px-12"
            style={{ backgroundColor: rgba(ink, 0.07), borderRadius: "24px" }}
          >
            <AlertCircle className="mx-auto h-7 w-7" aria-hidden="true" style={{ color: ink }} />
            <h3 className="mt-4 text-2xl italic" style={{ fontFamily: brand.fontHeading }}>
              we could not rebuild this journey
            </h3>
            <p
              className="mx-auto mt-3 max-w-md text-[15px] leading-relaxed"
              style={{ color: rgba(ink, 0.85) }}
            >
              the claims file for synth-hero-06 is still ingesting, so the copilot side would be
              missing the two lab entries it weighs against axSpA. your pick is kept. try again in a
              moment.
            </p>
            <Button
              className="atrium-focus mt-6 min-h-[44px] rounded-full px-7"
              style={{ backgroundColor: ink, color: brand.backgroundColor }}
              onClick={() => {
                setRetried(true);
                setAttempt((a) => a + 1);
              }}
            >
              Try again
            </Button>
          </div>
        ) : phase === "loading" ? (
          <div>
            <div
              className="atrium-skel px-6 py-12"
              style={{ backgroundColor: rgba(ink, 0.07), borderRadius: "320px 320px 24px 24px" }}
            >
              <div
                className="mx-auto h-4 w-28 rounded-full"
                style={{ backgroundColor: rgba(ink, 0.14) }}
              />
              <div
                className="mx-auto mt-5 h-12 w-64 rounded-full"
                style={{ backgroundColor: rgba(ink, 0.12) }}
              />
            </div>
            <p className="mt-5 text-center text-[14px]" style={{ color: rgba(ink, 0.75) }}>
              rebuilding {j.cohort} from records, claims and intake answers.
            </p>
            <div className="mt-8 grid gap-10 md:grid-cols-2">
              <div className="space-y-6">{skeletonRows(3)}</div>
              <div className="space-y-6">{skeletonRows(3)}</div>
            </div>
          </div>
        ) : (
          <div>
            <div
              className="atrium-item px-6 py-10 text-center sm:px-12 sm:py-12"
              style={{ backgroundColor: rgba(ink, 0.07), borderRadius: "320px 320px 24px 24px" }}
            >
              <p className="text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
                {j.cohort}, {j.name}
              </p>
              <Badge
                className="mt-3 inline-block rounded-full px-4 py-1.5 text-[13px] font-semibold"
                style={tierStyle(j.tier)}
              >
                tier: {j.tier}
              </Badge>

              {j.lead ? (
                <React.Fragment>
                  <p className="mt-7 text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
                    lead time
                  </p>
                  <p
                    className="mt-1 text-5xl italic sm:text-6xl"
                    style={{ fontFamily: brand.fontHeading, fontVariantNumeric: "tabular-nums" }}
                  >
                    {j.lead}
                  </p>
                  <p
                    className="mx-auto mt-3 max-w-md text-[15px] leading-relaxed"
                    style={{ color: rgba(ink, 0.85) }}
                  >
                    {j.leadNote || "earlier than the simulated diagnosis date."}
                  </p>
                  <div className="mx-auto mt-7 flex max-w-lg items-center gap-4">
                    <span
                      className="text-[13px] font-semibold"
                      style={{ fontVariantNumeric: "tabular-nums" }}
                    >
                      flagged {j.flagged}
                    </span>
                    <span
                      aria-hidden="true"
                      className="h-px flex-1"
                      style={{ backgroundColor: rgba(accent, 0.7) }}
                    />
                    <span
                      className="text-[13px]"
                      style={{ color: rgba(ink, 0.75), fontVariantNumeric: "tabular-nums" }}
                    >
                      diagnosed {j.diagnosed}
                    </span>
                  </div>
                </React.Fragment>
              ) : (
                <React.Fragment>
                  <p className="mt-7 text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
                    lead time
                  </p>
                  <p
                    className="mt-1 text-3xl italic sm:text-4xl"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    not calculated yet
                  </p>
                  <p
                    className="mx-auto mt-3 max-w-md text-[15px] leading-relaxed"
                    style={{ color: rgba(ink, 0.85) }}
                  >
                    this persona has no simulated diagnosis date and too little reachable history to
                    flag. what we need:
                  </p>
                  <ul className="mx-auto mt-4 max-w-md space-y-2 text-left">
                    {j.needs.map((n) => (
                      <li key={n} className="flex items-start gap-2.5 text-[15px]">
                        <ChevronRight
                          className="mt-1 h-4 w-4 shrink-0"
                          aria-hidden="true"
                          style={{ color: accent }}
                        />
                        <span>{n}</span>
                      </li>
                    ))}
                  </ul>
                </React.Fragment>
              )}
            </div>

            <div className="mt-8 grid gap-6 sm:grid-cols-3">
              <Stat
                label="facts nobody connected"
                value={String(missedCount)}
                hint="marked in the left column"
                className="rounded-[24px]"
              />
              <Stat
                label="reachable history"
                value={j.reach}
                hint="records, claims and intake on the timeline"
                className="rounded-[24px]"
              />
              <Stat
                label="why it was flagged"
                value={j.tier}
                hint={j.reason}
                className="rounded-[24px]"
              />
            </div>

            {j.notice ? (
              <p
                className="mt-6 flex items-start gap-3 rounded-[24px] px-5 py-4 text-[14px] leading-relaxed"
                style={{ backgroundColor: rgba(accent, 0.18) }}
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{j.notice}</span>
              </p>
            ) : null}

            <div className="mt-10 flex flex-wrap items-center justify-between gap-4">
              <Label
                className="atrium-focus flex min-h-[44px] cursor-pointer items-center gap-3 rounded-full px-4 text-[14px]"
                style={{ backgroundColor: rgba(ink, 0.07) }}
              >
                <span>show only the facts nobody connected</span>
                <Switch checked={onlyMissed} onChange={setOnlyMissed} />
              </Label>
              <Button
                className="atrium-focus min-h-[44px] rounded-full px-5"
                style={{
                  backgroundColor: "transparent",
                  color: ink,
                  boxShadow: `inset 0 0 0 1px ${rgba(ink, 0.25)}`,
                }}
                onClick={() => setAttempt((a) => a + 1)}
              >
                Play the replay again
              </Button>
            </div>

            <div className="mt-8 grid gap-10 md:grid-cols-2">
              <section aria-labelledby="real-heading">
                <h3
                  id="real-heading"
                  className="text-2xl italic"
                  style={{ fontFamily: brand.fontHeading }}
                >
                  What happened
                </h3>
                <p className="mt-1 mb-6 text-[14px]" style={{ color: rgba(ink, 0.7) }}>
                  records and claims in the order they arrived.
                </p>
                {rail(j.real, "real")}
              </section>

              <section
                aria-labelledby="copilot-heading"
                className="rounded-[24px] px-5 py-6 sm:px-6"
                style={{ backgroundColor: rgba(ink, 0.06) }}
              >
                <h3
                  id="copilot-heading"
                  className="text-2xl italic"
                  style={{ fontFamily: brand.fontHeading }}
                >
                  With the copilot
                </h3>
                <p className="mt-1 mb-6 text-[14px]" style={{ color: rgba(ink, 0.7) }}>
                  the same facts, joined as they arrived.
                </p>
                {rail(j.copilot, "copilot")}
              </section>
            </div>
          </div>
        )}
      </section>

      <div className="mt-12" style={{ borderTop: `1px solid ${rgba(ink, 0.12)}` }} />

      <footer className="mt-6 flex flex-wrap items-center gap-3">
        <Button
          className="atrium-focus min-h-[44px] rounded-full px-7 text-[15px] font-semibold"
          style={{ backgroundColor: ink, color: brand.backgroundColor }}
          onClick={() => navigate("case-summary")}
        >
          Open the case summary for {j.cohort}
        </Button>
        <Button
          className="atrium-focus min-h-[44px] rounded-full px-5"
          style={{
            backgroundColor: "transparent",
            color: ink,
            boxShadow: `inset 0 0 0 1px ${rgba(ink, 0.25)}`,
          }}
          onClick={() => navigate("worklist")}
        >
          Clinician worklist
        </Button>
        <Button
          className="atrium-focus min-h-[44px] rounded-full px-5"
          style={{ backgroundColor: "transparent", color: ink }}
          onClick={() => navigate("start")}
        >
          <ArrowLeft className="mr-2 h-4 w-4" aria-hidden="true" />
          Back to the persona picker
        </Button>
      </footer>
    </div>
  );
}

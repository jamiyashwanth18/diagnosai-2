// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";
import { useParams } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataTable, DataForm, DataList } from "@/blocks";
import { api } from "@/api/client";

const { Button, Label, Select, Badge, Separator, Tabs, Stat, Empty } = UI;

const { Check, ChevronRight, Clock, AlertCircle, CheckCircle } = Icons;

const TIERS = ["Insufficient history", "Low", "Moderate", "High"];

const PERSONAS = [
  {
    id: "synth-hero-01",
    name: "Dana Whitfield",
    who: "34, back pain since age 24",
    dx: "2021-06-18",
    tier: "High",
    reason: "Inflammatory back pain from age 24, HLA-B27 positive, bilateral sacroiliitis on MRI.",
    score: "0.86",
    months: 104,
    scored: "scored today at 07:42",
    imaging: { ok: true },
    conflicts: [],
    for: [
      {
        id: "e1",
        label: "HLA-B27 positive",
        date: "2023-11-02",
        prov: "Record",
        desc: "Lab result, HLA-B27 detected, Mercy Valley Labs.",
      },
      {
        id: "e2",
        label: "Bilateral bone marrow edema at the sacroiliac joints",
        date: "2024-03-12",
        prov: "Record",
        desc: "MRI pelvis without contrast. Imaging model read: subchondral bone marrow edema both sides, erosions on the iliac and sacral sides.",
      },
      {
        id: "e3",
        label: "Morning stiffness of about 90 minutes that eases with movement",
        date: "2026-11-28",
        prov: "You told us",
        desc: "Intake answer: stiffness lasts around an hour and a half and loosens once I start moving.",
      },
      {
        id: "e4",
        label: "Nine back-pain visits across four years",
        date: "2022-02-09",
        prov: "Insurance claim",
        desc: "Claim M54.50 low back pain, office visit, Riverbend Family Medicine.",
      },
    ],
    against: [
      {
        id: "a1",
        label: "No uveitis, psoriasis or IBD reported",
        date: "2026-11-28",
        prov: "You told us",
        desc: "Intake answer: none of these have been diagnosed in me or my family.",
      },
    ],
    criteria: [
      [1, "Chart note, 2019-04-03, pain since age 24"],
      [1, "Intake: night pain, morning stiffness, eases with exercise"],
      [1, "Lab, 2023-11-02"],
      [1, "MRI pelvis, 2024-03-12"],
      [1, "Intake: naproxen clears the pain within two days"],
      [0, "No family history in the records or the intake"],
      [1, "CRP 14 mg/L, 2024-02-20"],
      [0, "Nothing peripheral or extra-articular found"],
    ],
    workup: [
      {
        id: "w1",
        name: "Rheumatology referral",
        why: "Three ASAS criteria met with imaging already positive. A rheumatologist confirms and starts treatment.",
      },
      {
        id: "w2",
        name: "CRP and ESR",
        why: "Last CRP was 14 mg/L in Feb 2024. A current value helps the rheumatologist judge activity.",
      },
      {
        id: "w3",
        name: "Lateral lumbar spine radiograph",
        why: "Baseline for structural change before any biologic decision.",
      },
    ],
    need: [],
  },
  {
    id: "synth-hero-02",
    name: "Marisol Okafor",
    who: "41, carries fibromyalgia and anxiety labels",
    dx: "2024-09-04",
    tier: "Moderate",
    reason:
      "Alternating buttock pain and a clean NSAID response sit under a fibromyalgia label that was never re-examined.",
    score: "0.62",
    months: 136,
    scored: "scored yesterday at 18:05",
    imaging: {
      ok: false,
      note: "No language-model key is configured, so the MRI pelvis report of 2025-07-19 was not read. Scoring finished on the remaining signals. The missing imaging detail is reported here, not counted as a negative.",
    },
    conflicts: [
      {
        label: "Fibromyalgia",
        when: "recorded 2019-03-14, primary care",
        note: "Fibromyalgia does not explain the alternating buttock pain, the night waking that settles on standing, or the full response to naproxen.",
      },
      {
        label: "Generalised anxiety",
        when: "recorded 2020-08-22, behavioural health",
        note: "Recorded during a flare. It does not account for the raised CRP in the same month.",
      },
    ],
    for: [
      {
        id: "e1",
        label: "Alternating buttock pain",
        date: "2026-12-02",
        prov: "You told us",
        desc: "Intake answer: the deep ache swaps from one side to the other, sometimes within the same week.",
      },
      {
        id: "e2",
        label: "Pain wakes her in the second half of the night",
        date: "2026-12-02",
        prov: "You told us",
        desc: "Intake answer: I wake around 4am and have to stand up for it to settle.",
      },
      {
        id: "e3",
        label: "Twelve NSAID fills in three years",
        date: "2024-05-11",
        prov: "Insurance claim",
        desc: "Claim, naproxen 500mg, 60 tablets, fourth fill of the year.",
      },
      {
        id: "e4",
        label: "CRP 11 mg/L with no infection recorded",
        date: "2020-08-30",
        prov: "Record",
        desc: "Lab panel ordered at an urgent care visit for back pain.",
      },
    ],
    against: [
      {
        id: "a1",
        label: "Widespread tender points documented at two visits",
        date: "2019-03-14",
        prov: "Record",
        desc: "Primary care note: 14 of 18 tender points, fibromyalgia label applied.",
      },
      {
        id: "a2",
        label: "HLA-B27 has never been drawn",
        date: "2026-12-05",
        prov: "Record",
        desc: "No HLA-B27 result in the reachable record set from 2015 onward.",
      },
    ],
    criteria: [
      [1, "Pain from age 29, claim M54.50, 2015-02-18"],
      [1, "Intake: night pain, alternating buttock pain, eases with exercise"],
      [0, "Never drawn"],
      [0, "MRI report present but not interpreted"],
      [1, "Intake: naproxen takes it away within a day"],
      [1, "Intake: brother with psoriasis and back pain"],
      [1, "CRP 11 mg/L, 2020-08-30"],
      [0, "No enthesitis or uveitis in the reachable records"],
    ],
    workup: [
      {
        id: "w1",
        name: "HLA-B27",
        why: "Never drawn. With four ASAS features present, a positive result moves this case to a firm referral.",
      },
      {
        id: "w2",
        name: "MRI sacroiliac joints with STIR",
        why: "The 2025 report exists but was not read here. A fresh protocolled study answers the sacroiliitis question directly.",
      },
      {
        id: "w3",
        name: "CRP and ESR",
        why: "The only raised CRP is six years old. A current pair separates inflammatory from central pain.",
      },
      {
        id: "w4",
        name: "Rheumatology referral",
        why: "Send with the fibromyalgia label flagged so it is re-examined rather than inherited.",
      },
    ],
    need: [],
  },
  {
    id: "synth-hero-03",
    name: "Priya Raghunathan",
    who: "38, two pregnancies, sclerosis on pelvic imaging",
    dx: "2025-01-30",
    tier: "Low",
    reason:
      "Iliac-side-only sclerosis with no erosions fits osteitis condensans ilii better than axial spondyloarthritis.",
    score: "0.24",
    months: 88,
    scored: "scored today at 06:15",
    imaging: { ok: true },
    conflicts: [],
    for: [
      {
        id: "e1",
        label: "Back pain starting at age 31",
        date: "2019-10-07",
        prov: "Record",
        desc: "Primary care note, persistent low back pain after second pregnancy.",
      },
      {
        id: "e2",
        label: "Six back-pain claims in two years",
        date: "2023-06-21",
        prov: "Insurance claim",
        desc: "Claim M54.50 low back pain, physical therapy evaluation.",
      },
    ],
    against: [
      {
        id: "a1",
        label: "Triangular iliac-side sclerosis, no erosions",
        date: "2024-11-05",
        prov: "Record",
        desc: "MRI pelvis. Imaging model read: triangular sclerosis confined to the iliac side, joint space preserved, no erosions, no bone marrow edema. Pattern named as osteitis condensans ilii.",
      },
      {
        id: "a2",
        label: "HLA-B27 negative",
        date: "2024-11-20",
        prov: "Record",
        desc: "Lab result, HLA-B27 not detected.",
      },
      {
        id: "a3",
        label: "Pain worse with activity, better with rest",
        date: "2026-11-30",
        prov: "You told us",
        desc: "Intake answer: walking makes it worse, lying down helps. That is the reverse of the inflammatory pattern.",
      },
    ],
    criteria: [
      [1, "Note, 2019-10-07, onset at age 31"],
      [0, "Intake answers describe a mechanical pattern"],
      [0, "Negative, 2024-11-20"],
      [0, "Sclerosis only, no erosions or edema"],
      [0, "Intake: naproxen helps a little, not fully"],
      [0, "None reported"],
      [0, "CRP 3 mg/L, 2024-11-20"],
      [0, "None reported"],
    ],
    workup: [
      {
        id: "w1",
        name: "No rheumatology referral at this time",
        why: "One ASAS criterion met, imaging and HLA-B27 both point away. Referral would not change management.",
      },
      {
        id: "w2",
        name: "Pelvic-girdle physiotherapy",
        why: "Osteitis condensans ilii responds to load management. This addresses the pattern the evidence supports.",
      },
    ],
    need: [],
  },
  {
    id: "synth-hero-05",
    name: "Terrance Boyd",
    who: "29, new to the practice, records start Feb 2026",
    dx: "not yet simulated",
    tier: "Insufficient history",
    reason: "Only ten months of records are reachable and the symptom intake is unfinished.",
    score: "not scored",
    months: 10,
    scored: "scored today at 08:30",
    imaging: { ok: true },
    conflicts: [],
    for: [
      {
        id: "e1",
        label: "Two back-pain visits since February",
        date: "2026-04-16",
        prov: "Insurance claim",
        desc: "Claim M54.50 low back pain, office visit, Northgate Walk-in.",
      },
    ],
    against: [],
    criteria: [
      [0, "Onset age unknown, records start Feb 2026"],
      [0, "Intake stopped at question 4 of 11"],
      [0, "Not drawn"],
      [0, "No pelvic imaging in the reachable records"],
      [0, "No NSAID response recorded"],
      [0, "Family history question unanswered"],
      [0, "No inflammatory markers drawn"],
      [0, "Not assessed"],
    ],
    workup: [],
    need: [
      "The symptom intake finished, 4 of 11 questions answered so far",
      "Records before February 2026 from Lakeshore Family Health",
      "Any prior lumbar or pelvic imaging report, however old",
    ],
  },
];

const DECISION_FIELDS = [
  {
    key: "decision",
    label: "Your decision",
    type: "select",
    required: true,
    options: ["Agree", "Disagree", "Need more info"],
  },
  {
    key: "reason",
    label: "Reason",
    type: "textarea",
    required: true,
    placeholder: "what tipped it for you?",
  },
];

const DECISION_VALUE_BY_LABEL = {
  Agree: "agree",
  Disagree: "disagree",
  "Need more info": "need_more_info",
};

const DECISION_LABEL_BY_VALUE = {
  agree: "Agree",
  disagree: "Disagree",
  need_more_info: "Need more info",
};

const OUTCOME_FIELDS = [
  {
    key: "outcome",
    label: "Workup outcome",
    type: "select",
    required: true,
    options: ["Negative, axSpA ruled out", "Positive, axSpA confirmed"],
  },
  {
    key: "details",
    label: "What was done",
    type: "textarea",
    required: false,
    placeholder: "hla-b27, crp, mri sacroiliac joints",
  },
];

const OUTCOME_VALUE_BY_LABEL = {
  "Negative, axSpA ruled out": "negative",
  "Positive, axSpA confirmed": "positive",
};

const OUTCOME_LABEL_BY_VALUE = {
  negative: "Negative, axSpA ruled out",
  positive: "Positive, axSpA confirmed",
};

const rgba = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")";
};

export default function Screen() {
  const navigate = useNavigate();
  // A clinician who opens a shared case link or scans its QR code arrives here with the
  // shared persona's id in the route (AC-034); that id drives which case opens, instead
  // of the demo-case picker below.
  const { personaId: sharedPersonaId } = useParams();
  const [personaId, setPersonaId] = React.useState(
    () =>
      (sharedPersonaId && PERSONAS.some((x) => x.id === sharedPersonaId)
        ? sharedPersonaId
        : null) || "synth-hero-02",
  );
  const [tab, setTab] = React.useState("evidence");
  const [loading, setLoading] = React.useState(true);
  const [source, setSource] = React.useState(null);
  const [outcomes, setOutcomes] = React.useState({});
  const [tierShift, setTierShift] = React.useState({});
  const [criteria, setCriteria] = React.useState([]);
  const [criteriaState, setCriteriaState] = React.useState("loading");
  const [riskTier, setRiskTier] = React.useState(null);
  const [evidenceFor, setEvidenceFor] = React.useState([]);
  const [evidenceAgainst, setEvidenceAgainst] = React.useState([]);
  const [whatWeNeed, setWhatWeNeed] = React.useState([]);
  const [conflictingLabels, setConflictingLabels] = React.useState([]);
  const [suggestedWorkup, setSuggestedWorkup] = React.useState([]);
  const [savedDecision, setSavedDecision] = React.useState(null);
  const [decisionError, setDecisionError] = React.useState(false);
  const [outcomeError, setOutcomeError] = React.useState(false);
  const closeRef = React.useRef(null);

  const p = PERSONAS.find((x) => x.id === personaId);
  const tier = tierShift[personaId] || riskTier || p.tier;
  const insufficient = tier === "Insufficient history";
  const ink = brand.primaryColor;
  const cream = brand.backgroundColor;

  React.useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => setLoading(false), 420);
    return () => clearTimeout(t);
  }, [personaId]);

  React.useEffect(() => {
    let cancelled = false;
    setCriteriaState("loading");
    (async () => {
      const { data, error } = await api.GET("/personas/{id}/case-summary", {
        params: { path: { id: personaId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setCriteriaState("error");
        setRiskTier(null);
        setEvidenceFor([]);
        setEvidenceAgainst([]);
        setWhatWeNeed([]);
        setConflictingLabels([]);
        setSuggestedWorkup([]);
        return;
      }
      setCriteria(data.criteria);
      setRiskTier(data.riskTier);
      setEvidenceFor(data.evidenceFor || []);
      setEvidenceAgainst(data.evidenceAgainst || []);
      setWhatWeNeed(data.whatWeNeed || []);
      setConflictingLabels(data.conflictingLabels || []);
      setSuggestedWorkup(data.suggestedWorkup || []);
      setSavedDecision(
        data.decision
          ? {
              decision: DECISION_LABEL_BY_VALUE[data.decision] || data.decision,
              reason: data.decisionReason,
            }
          : null,
      );
      setCriteriaState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [personaId]);

  React.useEffect(() => {
    if (!source) return;
    const onKey = (e) => {
      if (e.key === "Escape") setSource(null);
    };
    window.addEventListener("keydown", onKey);
    if (closeRef.current) closeRef.current.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [source]);

  const now = () => {
    const d = new Date();
    return (
      "today at " +
      String(d.getHours()).padStart(2, "0") +
      ":" +
      String(d.getMinutes()).padStart(2, "0")
    );
  };

  const saveDecision = async (v) => {
    setDecisionError(false);
    const decisionValue = DECISION_VALUE_BY_LABEL[v.decision] || v.decision;
    const { data, error } = await api.POST("/personas/{id}/decision", {
      params: { path: { id: personaId } },
      body: { decision: decisionValue, reason: v.reason },
    });
    if (error || !data) {
      setDecisionError(true);
      return;
    }
    setSavedDecision({
      decision: DECISION_LABEL_BY_VALUE[data.decision] || data.decision,
      reason: data.reason,
    });
  };

  const saveOutcome = async (v) => {
    setOutcomeError(false);
    const outcomeValue = OUTCOME_VALUE_BY_LABEL[v.outcome] || v.outcome;
    const { data, error } = await api.POST("/personas/{id}/workup-outcome", {
      params: { path: { id: personaId } },
      body: { outcome: outcomeValue, details: v.details || null },
    });
    if (error || !data) {
      setOutcomeError(true);
      return;
    }
    setOutcomes((s) => ({
      ...s,
      [personaId]: {
        outcome: OUTCOME_LABEL_BY_VALUE[data.outcome] || data.outcome,
        details: v.details,
        patientUpdate: data.patientUpdate,
        when: now(),
      },
    }));
    setTierShift((s) => ({ ...s, [personaId]: data.riskTier }));
  };

  const panel = { backgroundColor: rgba(ink, 0.06), borderRadius: brand.radius };

  const openEvidenceSource = async (item) => {
    setSource({
      label: item.description,
      date: item.date,
      prov: item.source,
      desc: "Loading the source timeline entry...",
      loading: true,
      error: false,
    });
    const { data, error } = await api.GET("/personas/{id}/evidence/{evidence_id}/source", {
      params: { path: { id: personaId, evidence_id: item.id } },
    });
    setSource((current) => {
      if (!current) return current;
      if (error || !data) {
        return {
          ...current,
          loading: false,
          error: true,
          desc: "We could not load the source timeline entry for this evidence item.",
        };
      }
      return {
        label: item.description,
        date: data.date,
        prov: data.provenance,
        desc: data.description,
        loading: false,
        error: false,
      };
    });
  };

  const evidenceListItems = (list) =>
    list.map((e) => ({
      id: e.id,
      title: e.description,
      subtitle: e.source,
      meta: e.date,
      badge: e.source,
      _raw: e,
    }));

  const criteriaRows = criteria.map((c, i) => ({
    id: String(i),
    criterion: c.name,
    status: c.status === "met" ? "Met" : "Missing",
    support: c.linkedEntries.length
      ? c.linkedEntries.map((e) => e.description).join("; ")
      : "No linked timeline entries",
    linkedEntries: c.linkedEntries,
  }));
  const criteriaMetCount = criteriaRows.filter((r) => r.status === "Met").length;

  const evidenceForItems = evidenceListItems(evidenceFor);
  const counterEvidenceItems = evidenceListItems(evidenceAgainst);

  const outcome = outcomes[personaId];

  const styleTag = `
    .atr-focus:focus-visible{outline:2px solid ${ink};outline-offset:3px}
    @keyframes atrRise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
    .atr-rise{animation:atrRise .28s ease-out both}
    @media (prefers-reduced-motion: reduce){.atr-rise{animation:none}}
  `;

  return (
    <div
      className="px-5 py-8 sm:px-8 lg:px-12"
      style={{ fontFamily: brand.fontBody, color: ink, backgroundColor: cream }}
    >
      <style>{styleTag}</style>

      <nav
        aria-label="Breadcrumb"
        className="mb-6 flex items-center gap-2 text-sm"
        style={{ color: brand.neutralColor }}
      >
        <button
          type="button"
          onClick={() => navigate("worklist")}
          className="atr-focus rounded-full px-1 underline underline-offset-4"
        >
          clinician worklist
        </button>
        <ChevronRight size={13} aria-hidden="true" />
        <span style={{ color: ink }}>{p.name}</span>
      </nav>

      <header className="mb-8 flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-xl">
          <h1
            className="text-[34px] leading-tight italic"
            style={{ fontFamily: brand.fontHeading }}
          >
            Case summary
          </h1>
          <p className="mt-2 text-base">
            {p.name}, {p.who}
          </p>
          <p className="mt-1 text-sm" style={{ color: brand.neutralColor }}>
            {p.id}, synthetic demo data, {p.scored}
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px]">
            <Label
              htmlFor="persona"
              className="mb-1 block text-sm"
              style={{ color: brand.neutralColor }}
            >
              demo case
            </Label>
            <Select
              id="persona"
              value={personaId}
              onChange={(e) => setPersonaId(e.target.value)}
              className="atr-focus rounded-full"
            >
              {PERSONAS.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.name}, {x.id}
                </option>
              ))}
            </Select>
          </div>
          <Button
            variant="secondary"
            className="atr-focus h-11 rounded-full"
            onClick={() => navigate("odyssey-replay")}
          >
            <Clock size={15} aria-hidden="true" /> odyssey replay
          </Button>
          <Button
            className="atr-focus h-11 rounded-full px-6"
            style={{ backgroundColor: ink, color: cream }}
            onClick={() => setTab("decision")}
          >
            Record a decision
          </Button>
        </div>
      </header>

      {loading ? (
        <div aria-live="polite" className="space-y-6">
          <p className="sr-only">loading the case summary</p>
          <div
            className="h-64 w-full animate-pulse"
            style={{
              backgroundColor: rgba(ink, 0.07),
              borderTopLeftRadius: "50% 110px",
              borderTopRightRadius: "50% 110px",
              borderBottomLeftRadius: brand.radius,
              borderBottomRightRadius: brand.radius,
            }}
          />
          <div className="grid gap-4 sm:grid-cols-3">
            {[0, 1, 2].map((i) => (
              <div
                key={i}
                className="h-24 animate-pulse"
                style={{ backgroundColor: rgba(ink, 0.05), borderRadius: brand.radius }}
              />
            ))}
          </div>
          <div
            className="h-44 animate-pulse"
            style={{ backgroundColor: rgba(ink, 0.05), borderRadius: brand.radius }}
          />
        </div>
      ) : (
        <div className="space-y-10">
          <section
            aria-labelledby="tier-h"
            className="atr-rise px-6 pb-8 pt-14 text-center"
            style={{
              backgroundColor: rgba(ink, 0.08),
              borderTopLeftRadius: "50% 110px",
              borderTopRightRadius: "50% 110px",
              borderBottomLeftRadius: brand.radius,
              borderBottomRightRadius: brand.radius,
            }}
          >
            <h2 id="tier-h" className="text-sm" style={{ color: brand.neutralColor }}>
              combined risk tier, rules and model together
            </h2>
            <p
              className="mt-3 flex items-center justify-center gap-3 text-[40px] italic leading-none"
              style={{ fontFamily: brand.fontHeading }}
            >
              {insufficient ? (
                <AlertCircle size={26} aria-hidden="true" />
              ) : (
                <CheckCircle size={26} aria-hidden="true" />
              )}
              {tier}
            </p>
            <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed">{p.reason}</p>
            <ol
              className="mx-auto mt-6 flex max-w-lg flex-wrap items-center justify-center gap-2"
              aria-label="tier scale"
            >
              {TIERS.map((t) => {
                const on = t === tier;
                return (
                  <li
                    key={t}
                    className="px-3 py-1.5 text-sm"
                    aria-current={on ? "true" : undefined}
                    style={
                      on
                        ? { backgroundColor: ink, color: cream, borderRadius: "999px" }
                        : {
                            backgroundColor: rgba(ink, 0.07),
                            color: brand.neutralColor,
                            borderRadius: "999px",
                          }
                    }
                  >
                    {on ? "now: " : ""}
                    {t.toLowerCase()}
                  </li>
                );
              })}
            </ol>
            {insufficient ? (
              <p className="mx-auto mt-5 max-w-xl text-sm" style={{ color: brand.neutralColor }}>
                this case is held at insufficient history. it is never shown as low, so no one reads
                it as reassurance.
              </p>
            ) : null}
          </section>

          <section
            aria-label="case figures"
            className="grid gap-4 sm:grid-cols-3"
            style={{ fontVariantNumeric: "tabular-nums" }}
          >
            <Stat
              label="Model score"
              value={p.score}
              hint={
                insufficient
                  ? "held back until history is sufficient"
                  : "boosted tree, synthetic cohort v0.1"
              }
            />
            <Stat
              label="Reachable history"
              value={p.months + " months"}
              hint={"simulated diagnosis date " + p.dx}
            />
            <Stat
              label="ASAS / SPARTAN criteria"
              value={
                criteriaState === "error"
                  ? "could not load"
                  : criteriaState === "loading"
                    ? "loading..."
                    : criteriaMetCount + " of " + criteriaRows.length + " met"
              }
              hint="full met and missing list in the criteria tab"
            />
          </section>

          {insufficient ? (
            <section aria-labelledby="need-h" className="p-6" style={panel}>
              <h2 id="need-h" className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                What we need before this case can be scored
              </h2>
              {whatWeNeed.length ? (
                <ul className="mt-4 space-y-3">
                  {whatWeNeed.map((n) => (
                    <li key={n} className="flex gap-3 text-base leading-relaxed">
                      <span
                        className="mt-1.5 h-2 w-2 shrink-0 rounded-full"
                        style={{ backgroundColor: brand.accentColor }}
                        aria-hidden="true"
                      />
                      {n}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-4 text-sm" style={{ color: brand.neutralColor }}>
                  no 'what we need' items were returned for this case.
                </p>
              )}
              <Button
                variant="secondary"
                className="atr-focus mt-5 h-11 rounded-full"
                onClick={() => navigate("intake")}
              >
                open the symptom intake
              </Button>
            </section>
          ) : null}

          {criteriaState === "ready" && conflictingLabels.length ? (
            <section
              aria-labelledby="conf-h"
              className="p-6"
              style={{ backgroundColor: rgba(brand.accentColor, 0.16), borderRadius: brand.radius }}
            >
              <h2
                id="conf-h"
                className="flex items-center gap-2 text-xl italic"
                style={{ fontFamily: brand.fontHeading }}
              >
                <AlertCircle size={18} aria-hidden="true" /> Labels already in the record that may
                not fit
              </h2>
              <ul className="mt-4 space-y-4">
                {conflictingLabels.map((c) => (
                  <li key={c.label}>
                    <p className="text-base font-semibold">{c.label}</p>
                    <p className="mt-1 max-w-2xl text-base leading-relaxed">{c.note}</p>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <div>
            <Tabs
              tabs={[
                { key: "evidence", label: "Evidence" },
                { key: "criteria", label: "ASAS / SPARTAN" },
                { key: "workup", label: "Suggested workup" },
                {
                  key: "decision",
                  label: "Decision" + (savedDecision ? " (1)" : ""),
                },
              ]}
              active={tab}
              onChange={setTab}
            />

            <div className="mt-8">
              {tab === "evidence" ? (
                <section aria-label="evidence" className="space-y-8">
                  {p.imaging.ok ? null : (
                    <p
                      className="p-5 text-base leading-relaxed"
                      style={{ backgroundColor: rgba(ink, 0.06), borderRadius: brand.radius }}
                    >
                      <span className="font-semibold">imaging reading unavailable. </span>
                      {p.imaging.note}
                    </p>
                  )}
                  <div>
                    <h2 className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                      Evidence for axSpA
                    </h2>
                    <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                      select an item to open the source timeline entry behind it.
                    </p>
                    {criteriaState === "error" ? (
                      <p role="alert" className="text-sm">
                        We could not load the evidence for axSpA for this case.
                      </p>
                    ) : (
                      <DataList
                        items={evidenceForItems}
                        onItemClick={(i) => openEvidenceSource(i._raw)}
                        state={
                          criteriaState === "loading"
                            ? "loading"
                            : evidenceForItems.length
                              ? "ready"
                              : "empty"
                        }
                        emptyText="nothing in the reachable records supports axspa yet."
                      />
                    )}
                  </div>
                  <div>
                    <h2 className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                      Evidence against axSpA
                    </h2>
                    <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                      counter-evidence is kept on the page, not filtered out.
                    </p>
                    {criteriaState === "error" ? (
                      <p role="alert" className="text-sm">
                        We could not load the evidence against axSpA for this case.
                      </p>
                    ) : (
                      <DataList
                        items={counterEvidenceItems}
                        onItemClick={(i) => openEvidenceSource(i._raw)}
                        state={
                          criteriaState === "loading"
                            ? "loading"
                            : counterEvidenceItems.length
                              ? "ready"
                              : "empty"
                        }
                        emptyText="no counter-evidence found in the reachable records."
                      />
                    )}
                  </div>
                </section>
              ) : null}

              {tab === "criteria" ? (
                <section aria-labelledby="crit-h">
                  <h2
                    id="crit-h"
                    className="text-xl italic"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    Criteria met and missing
                  </h2>
                  <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                    every recognised criterion is listed, met or missing, so none is silently
                    omitted. each met criterion links to the timeline entries that satisfied it.
                    filter to compare, select a row to open a linked entry.
                  </p>
                  {criteriaState === "error" ? (
                    <p role="alert" className="text-sm">
                      We could not load the ASAS/SPARTAN criteria for this case.
                    </p>
                  ) : (
                    <DataTable
                      columns={[
                        { key: "criterion", label: "Criterion" },
                        { key: "status", label: "Status" },
                        { key: "support", label: "Linked timeline entries" },
                      ]}
                      rows={criteriaRows}
                      state={criteriaState}
                      emptyText="no recognised criteria were returned for this case."
                      searchKeys={["criterion", "support"]}
                      filterKey="status"
                      pageSize={criteriaRows.length || 8}
                      onRowClick={(r) => {
                        const linked = r.linkedEntries || [];
                        setSource(
                          linked[0]
                            ? {
                                label: r.criterion,
                                date: linked[0].date,
                                prov: linked[0].provenance,
                                desc: linked[0].description,
                              }
                            : {
                                label: r.criterion,
                                date: p.scored.replace("scored ", ""),
                                prov: "Record",
                                desc: "No timeline entries are linked, because this criterion is missing.",
                              },
                        );
                      }}
                    />
                  )}
                </section>
              ) : null}

              {tab === "workup" ? (
                <section aria-labelledby="work-h">
                  <h2
                    id="work-h"
                    className="text-xl italic"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    Suggested workup
                  </h2>
                  <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                    advisory only. nothing here orders, schedules or bills.
                  </p>
                  {criteriaState === "error" ? (
                    <p role="alert" className="text-sm">
                      We could not load the suggested workup for this case.
                    </p>
                  ) : criteriaState === "loading" ? (
                    <DataList items={[]} state="loading" />
                  ) : suggestedWorkup.length ? (
                    <DataList
                      items={suggestedWorkup.map((w, i) => ({
                        id: String(i),
                        title: w.item,
                        subtitle: w.reasoning,
                        badge: "advisory",
                      }))}
                      state="ready"
                    />
                  ) : (
                    <Empty
                      title="No workup is suggested yet"
                      description="this case sits at insufficient history. finish the intake and add the older records, then the engine can suggest what would confirm or rule out axSpA."
                      action={
                        <Button
                          variant="secondary"
                          className="atr-focus rounded-full"
                          onClick={() => navigate("health-story")}
                        >
                          see what records are reachable
                        </Button>
                      }
                    />
                  )}
                </section>
              ) : null}

              {tab === "decision" ? (
                <section aria-label="decision and outcome" className="grid gap-10 lg:grid-cols-2">
                  <div>
                    <h2 className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                      Record your decision
                    </h2>
                    <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                      kept with the case and used later to tune the engine. nothing retrains on its
                      own.
                    </p>
                    <DataForm
                      fields={DECISION_FIELDS}
                      submitLabel="Save decision"
                      successMessage="decision saved to this case."
                      onSubmit={saveDecision}
                    />
                    {decisionError ? (
                      <p role="alert" className="mt-4 text-sm">
                        We could not save your decision on this case.
                      </p>
                    ) : null}
                    {savedDecision ? (
                      <div className="atr-rise mt-6 p-5" style={panel}>
                        <p className="flex items-center gap-2 text-base font-semibold">
                          <Check size={16} aria-hidden="true" /> {savedDecision.decision}
                        </p>
                        <p className="mt-2 text-base leading-relaxed">{savedDecision.reason}</p>
                      </div>
                    ) : (
                      <p className="mt-6 text-sm" style={{ color: brand.neutralColor }}>
                        no decision recorded on this case yet.
                      </p>
                    )}
                  </div>

                  <div>
                    <h2 className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                      Record the post-workup outcome
                    </h2>
                    <p className="mb-4 mt-1 text-sm" style={{ color: brand.neutralColor }}>
                      a negative workup lowers the tier here, and the patient sees your plain update
                      instead of a score.
                    </p>
                    <DataForm
                      fields={OUTCOME_FIELDS}
                      submitLabel="Save outcome"
                      successMessage="outcome saved. the tier above reflects it."
                      onSubmit={saveOutcome}
                    />
                    {outcomeError ? (
                      <p role="alert" className="mt-4 text-sm">
                        We could not save the post-workup outcome for this case.
                      </p>
                    ) : null}
                    {outcome ? (
                      <div className="atr-rise mt-6 p-5" style={panel}>
                        <p className="text-base font-semibold">{outcome.outcome}</p>
                        {outcome.details ? (
                          <p className="mt-2 text-base leading-relaxed">{outcome.details}</p>
                        ) : null}
                        <Separator className="my-4" />
                        <p className="text-sm" style={{ color: brand.neutralColor }}>
                          what the patient will read
                        </p>
                        <p className="mt-1 text-base leading-relaxed">{outcome.patientUpdate}</p>
                        <p className="mt-3 text-sm" style={{ color: brand.neutralColor }}>
                          recorded {outcome.when}, tier now {tier.toLowerCase()}
                        </p>
                      </div>
                    ) : null}
                  </div>
                </section>
              ) : null}
            </div>
          </div>
        </div>
      )}

      {source ? (
        <div
          className="fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center"
          style={{ backgroundColor: rgba(ink, 0.45) }}
          onClick={() => setSource(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="src-h"
            className="atr-rise w-full max-w-lg p-7"
            style={{
              backgroundColor: cream,
              borderRadius: brand.radius,
              boxShadow: "0 24px 60px " + rgba(ink, 0.32),
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <h2 id="src-h" className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                Source timeline entry
              </h2>
              {source.loading ? null : <Badge>{source.prov}</Badge>}
            </div>
            <p
              className="mt-4 text-sm"
              style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
            >
              {source.date}
            </p>
            <p className="mt-1 text-base font-semibold">{source.label}</p>
            <p role={source.error ? "alert" : undefined} className="mt-3 text-base leading-relaxed">
              {source.desc}
            </p>
            <div className="mt-7 flex flex-wrap justify-end gap-3">
              <Button
                ref={closeRef}
                variant="secondary"
                className="atr-focus h-11 rounded-full"
                onClick={() => setSource(null)}
              >
                Close
              </Button>
              <Button
                className="atr-focus h-11 rounded-full px-5"
                style={{ backgroundColor: ink, color: cream }}
                onClick={() => navigate("health-story")}
              >
                Open the full timeline
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

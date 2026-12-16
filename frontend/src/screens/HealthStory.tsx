// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import { DataForm } from "@/blocks";

// The demo persona this screen tells the story of; the app has no per-user routing yet,
// so every visit to Your Health Story is this synthetic patient's timeline.
const TIMELINE_PERSONA_ID = "synth-hero-04";

const { Button, Input, Label, Checkbox, Badge, Avatar, Separator, Tabs, Empty } = UI;

const { Search, Check, X, CheckCircle } = Icons;

// Your Health Story - patient view: merged provenance-tagged timeline, visit prep, post-visit update, sharing.
const INK = "#46412f";
const CREAM = "#faf7ec";
const tint = (a) => `rgba(70, 65, 47, ${a})`;
const gold = (a) => `rgba(181, 150, 74, ${a})`;

const PERSONA = {
  name: "Maya Ellison",
  note: "synthetic demo record · synth-hero-04",
  synced: "9 Dec 2026, 7:12am",
};

const PROV = {
  Record: { label: "record", bg: tint(0.11) },
  "Insurance claim": { label: "insurance claim", bg: tint(0.05) },
  "You told us": { label: "you told us", bg: gold(0.3) },
};

const fmt = (iso) => {
  const m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const d = new Date(iso);
  return d.getUTCDate() + " " + m[d.getUTCMonth()] + " " + d.getUTCFullYear();
};

export default function Screen() {
  const navigate = useNavigate();
  const [tab, setTab] = React.useState("story");
  const [query, setQuery] = React.useState("");
  const [filter, setFilter] = React.useState("all");
  const [recs, setRecs] = React.useState("partial");
  const [shareOpen, setShareOpen] = React.useState(false);
  const [share, setShare] = React.useState("idle");
  const [shareData, setShareData] = React.useState(null);
  const [copied, setCopied] = React.useState(false);
  const [questions, setQuestions] = React.useState([]);
  const [timeline, setTimeline] = React.useState(null);
  const [timelineError, setTimelineError] = React.useState(false);
  const [visitPrep, setVisitPrep] = React.useState(null);
  const [visitPrepError, setVisitPrepError] = React.useState(false);
  const timers = React.useRef([]);
  const panelRef = React.useRef(null);

  const loadTimeline = React.useCallback(() => {
    let cancelled = false;
    setTimelineError(false);
    setTimeline(null);
    (async () => {
      const { data, error } = await api.GET("/personas/{id}/timeline", {
        params: { path: { id: TIMELINE_PERSONA_ID } },
      });
      if (cancelled) return;
      if (error || !data) {
        setTimelineError(true);
        return;
      }
      setTimeline(data.entries);
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  React.useEffect(() => {
    const cancel = loadTimeline();
    return () => {
      cancel();
      timers.current.forEach(clearTimeout);
    };
  }, [loadTimeline]);

  const loadVisitPrep = React.useCallback(() => {
    let cancelled = false;
    setVisitPrepError(false);
    setVisitPrep(null);
    (async () => {
      const { data, error } = await api.GET("/personas/{id}/visit-prep", {
        params: { path: { id: TIMELINE_PERSONA_ID } },
      });
      if (cancelled) return;
      if (error || !data) {
        setVisitPrepError(true);
        return;
      }
      setVisitPrep(data);
      setQuestions(data.questionsToAsk.map((text, i) => ({ id: "q" + i, text, checked: true })));
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  React.useEffect(() => {
    const cancel = loadVisitPrep();
    return cancel;
  }, [loadVisitPrep]);

  React.useEffect(() => {
    if (!shareOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") setShareOpen(false);
    };
    window.addEventListener("keydown", onKey);
    if (panelRef.current) panelRef.current.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [shareOpen]);

  const push = (fn, ms) => {
    const t = setTimeout(fn, ms);
    timers.current.push(t);
  };

  const loadShare = React.useCallback(() => {
    let cancelled = false;
    setShare("creating");
    (async () => {
      const { data, error } = await api.POST("/personas/{id}/share", {
        params: { path: { id: TIMELINE_PERSONA_ID } },
      });
      if (cancelled) return;
      if (error || !data) {
        setShare("error");
        return;
      }
      setShareData(data);
      setShare("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const openShare = () => {
    setShareOpen(true);
    if (share === "idle" || share === "error") {
      loadShare();
    }
  };

  const recheck = () => {
    setRecs("checking");
    push(() => setRecs("unreachable"), 900);
  };

  const q = query.trim().toLowerCase();
  const entries = timeline ?? [];
  const ready = timeline !== null || timelineError;
  const shown = entries.filter(
    (e) =>
      e.isGap ||
      ((filter === "all" || e.provenance === filter) &&
        (q === "" || e.description.toLowerCase().includes(q))),
  );
  const picked = questions.filter((x) => x.checked).length;

  const focusable =
    "focus:outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";
  const pill = (on) => ({
    backgroundColor: on ? INK : tint(0.07),
    color: on ? CREAM : INK,
    outlineColor: INK,
  });

  const TABS = [
    { key: "story", label: "your timeline" },
    { key: "prep", label: "prepare for your visit" },
    { key: "after", label: "after your visit" },
  ];

  return (
    <div
      className="min-h-full px-5 pb-20 pt-8 sm:px-8"
      style={{ backgroundColor: CREAM, color: INK, fontFamily: brand.fontBody }}
    >
      <style>{`
        @keyframes ds-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
        .ds-rise { animation: ds-rise .28s ease-out both; }
        .ds-soft { transition: background-color .15s ease, transform .15s ease, opacity .15s ease; }
        @media (prefers-reduced-motion: reduce) { .ds-rise, .ds-soft { animation: none !important; transition: none !important; } }
      `}</style>

      <div className="mx-auto w-full max-w-3xl">
        <header className="mb-8">
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <Avatar name={PERSONA.name} />
            <div className="leading-tight">
              <p className="text-base font-semibold">{PERSONA.name}</p>
              <p className="text-xs" style={{ color: tint(0.72) }}>
                {PERSONA.note}
              </p>
            </div>
          </div>
          <h1
            className="text-[34px] italic leading-tight sm:text-[40px]"
            style={{ fontFamily: brand.fontHeading }}
          >
            your health story
          </h1>
          <p className="mt-3 max-w-[62ch] text-base leading-relaxed" style={{ color: tint(0.86) }}>
            everything we could reach from your records, your insurance claims and what you told us,
            gathered in one place and kept in date order. no scores and no labels here, just what
            happened and when.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Button
              onClick={openShare}
              aria-expanded={shareOpen}
              aria-controls="share-panel"
              className={"rounded-full px-7 py-3 text-base font-semibold ds-soft " + focusable}
              style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
            >
              share with my clinician
            </Button>
            <Button
              onClick={() => navigate("intake")}
              className={"rounded-full px-6 py-3 text-base ds-soft " + focusable}
              style={{
                backgroundColor: "transparent",
                color: INK,
                boxShadow: "inset 0 0 0 1px " + tint(0.25),
                outlineColor: INK,
              }}
            >
              answer more symptom questions
            </Button>
          </div>
        </header>

        {shareOpen && (
          <section
            id="share-panel"
            ref={panelRef}
            tabIndex={-1}
            aria-labelledby="share-head"
            className="ds-rise mb-10 rounded-t-[140px] rounded-b-[24px] px-6 pb-8 pt-12 sm:px-12"
            style={{ backgroundColor: gold(0.16), outlineColor: INK }}
          >
            <div className="flex items-start justify-between gap-4">
              <h2
                id="share-head"
                className="text-2xl italic"
                style={{ fontFamily: brand.fontHeading }}
              >
                send your story ahead
              </h2>
              <Button
                aria-label="close the sharing panel"
                onClick={() => setShareOpen(false)}
                className={"rounded-full p-2 ds-soft " + focusable}
                style={{ backgroundColor: tint(0.08), color: INK, outlineColor: INK }}
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </Button>
            </div>

            {share === "creating" && (
              <div className="mt-6 space-y-3" role="status">
                <p className="text-sm" style={{ color: tint(0.8) }}>
                  making a link only your clinician can open...
                </p>
                <div
                  className="h-11 w-full max-w-md animate-pulse rounded-full"
                  style={{ backgroundColor: tint(0.1) }}
                />
                <div
                  className="h-28 w-28 animate-pulse rounded-[24px]"
                  style={{ backgroundColor: tint(0.1) }}
                />
              </div>
            )}

            {share === "error" && (
              <div className="ds-rise mt-5">
                <Empty
                  title="we could not create your sharing link"
                  description="something went wrong generating your shareable link and QR code. try again in a moment."
                  action={
                    <Button
                      onClick={loadShare}
                      className={"rounded-full px-6 py-3 text-base font-semibold " + focusable}
                      style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                    >
                      try again
                    </Button>
                  }
                />
              </div>
            )}

            {share === "ready" && shareData && (
              <div className="ds-rise mt-5 flex flex-col gap-6 sm:flex-row sm:items-start">
                <div className="flex-1">
                  <p
                    className="max-w-[48ch] text-base leading-relaxed"
                    style={{ color: tint(0.88) }}
                  >
                    your clinician opens this and lands on your timeline and the notes you prepared.
                  </p>
                  <p className="mt-4 text-sm font-semibold">link for your clinician</p>
                  <p
                    className="mt-2 break-all rounded-[20px] px-4 py-3 text-sm"
                    style={{ backgroundColor: CREAM, fontVariantNumeric: "tabular-nums" }}
                  >
                    {shareData.shareUrl}
                  </p>
                  <Button
                    onClick={() => setCopied(true)}
                    className={
                      "mt-3 rounded-full px-6 py-3 text-base font-semibold ds-soft " + focusable
                    }
                    style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                  >
                    {copied ? "link copied" : "copy link"}
                  </Button>
                  {copied && (
                    <p className="ds-rise mt-2 flex items-center gap-2 text-sm">
                      <Check className="h-4 w-4" aria-hidden="true" />
                      copied. paste it into an email or a message.
                    </p>
                  )}
                </div>
                <figure className="shrink-0">
                  <img
                    src={shareData.qrPngUrl}
                    alt="QR code that opens your shared story"
                    className="h-32 w-32 rounded-[18px] p-2"
                    style={{ backgroundColor: CREAM }}
                  />
                  <figcaption className="mt-2 text-center text-xs" style={{ color: tint(0.75) }}>
                    scan at the desk
                  </figcaption>
                </figure>
              </div>
            )}
          </section>
        )}

        <Tabs tabs={TABS} active={tab} onChange={setTab} className="mb-8" />

        {tab === "story" && (
          <section aria-labelledby="story-head">
            <h2 id="story-head" className="sr-only">
              your timeline
            </h2>

            <div className="mb-6 rounded-[24px] px-5 py-4" style={{ backgroundColor: tint(0.06) }}>
              {recs === "partial" && (
                <p className="text-sm leading-relaxed">
                  two visits from Cardinal Family Medicine have not come through yet. everything
                  else is current as of{" "}
                  <span style={{ fontVariantNumeric: "tabular-nums" }}>{PERSONA.synced}</span>.
                </p>
              )}
              {recs === "checking" && (
                <p className="text-sm" role="status">
                  checking Cardinal Family Medicine again...
                </p>
              )}
              {recs === "unreachable" && (
                <p className="ds-rise text-sm leading-relaxed">
                  still no answer from Cardinal Family Medicine. their records system is offline
                  this morning, so those two visits are missing from the list below. we will add
                  them the moment they arrive.
                </p>
              )}
              {recs !== "checking" && (
                <Button
                  onClick={recheck}
                  className={
                    "mt-3 rounded-full px-5 py-2 text-sm font-semibold ds-soft " + focusable
                  }
                  style={{
                    backgroundColor: "transparent",
                    color: INK,
                    boxShadow: "inset 0 0 0 1px " + tint(0.28),
                    outlineColor: INK,
                  }}
                >
                  check again
                </Button>
              )}
            </div>

            <div className="mb-6">
              <Label htmlFor="story-search" className="mb-2 block text-sm font-semibold">
                find something in your story
              </Label>
              <div className="relative">
                <Search
                  className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2"
                  aria-hidden="true"
                  style={{ color: tint(0.6) }}
                />
                <Input
                  id="story-search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="naproxen, eye, physical therapy"
                  className={"w-full rounded-full border-0 py-3 pl-11 pr-4 text-base " + focusable}
                  style={{ backgroundColor: tint(0.07), color: INK, outlineColor: INK }}
                />
              </div>
              <div
                className="mt-4 flex flex-wrap gap-2"
                role="group"
                aria-label="filter by where an entry came from"
              >
                {["all", "Record", "Insurance claim", "You told us"].map((f) => (
                  <button
                    key={f}
                    type="button"
                    aria-pressed={filter === f}
                    onClick={() => setFilter(f)}
                    className={"rounded-full px-5 py-2 text-sm ds-soft " + focusable}
                    style={pill(filter === f)}
                  >
                    {f === "all" ? "everything" : PROV[f].label}
                  </button>
                ))}
              </div>
            </div>

            {!ready && (
              <ul className="space-y-6" aria-hidden="true">
                {[0, 1, 2, 3].map((i) => (
                  <li key={i} className="flex gap-5">
                    <div
                      className="h-3 w-3 animate-pulse rounded-full"
                      style={{ backgroundColor: tint(0.18) }}
                    />
                    <div className="flex-1 space-y-2">
                      <div
                        className="h-3 w-24 animate-pulse rounded-full"
                        style={{ backgroundColor: tint(0.12) }}
                      />
                      <div
                        className="h-4 w-full animate-pulse rounded-full"
                        style={{ backgroundColor: tint(0.09) }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            )}

            {ready && timelineError && (
              <Empty
                title="we could not load your health story"
                description="something went wrong reaching your timeline. try again in a moment."
                action={
                  <Button
                    onClick={loadTimeline}
                    className={"rounded-full px-6 py-3 text-base font-semibold " + focusable}
                    style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                  >
                    try again
                  </Button>
                }
              />
            )}

            {ready && !timelineError && entries.length === 0 && (
              <Empty
                title="nothing in your health story yet"
                description="once there are records, claims or answers for you, they will appear here in date order."
              />
            )}

            {ready && !timelineError && entries.length > 0 && shown.length === 0 && (
              <Empty
                title="nothing in your story matches that"
                description={
                  'no record, claim or answer mentions "' +
                  query.trim() +
                  '". try a simpler word, or show everything again.'
                }
                action={
                  <Button
                    onClick={() => {
                      setQuery("");
                      setFilter("all");
                    }}
                    className={"rounded-full px-6 py-3 text-base font-semibold " + focusable}
                    style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                  >
                    show my whole story
                  </Button>
                }
              />
            )}

            {ready && !timelineError && shown.length > 0 && (
              <ol
                className="relative ml-1 space-y-7 pl-7"
                style={{ borderLeft: "2px solid " + gold(0.45) }}
              >
                {shown.map((e, i) =>
                  e.isGap ? (
                    <li key={"gap-" + i} className="relative">
                      <span
                        className="absolute -left-[37px] top-3 h-4 w-4 rounded-full"
                        style={{
                          backgroundColor: CREAM,
                          boxShadow: "inset 0 0 0 2px " + tint(0.35),
                        }}
                        aria-hidden="true"
                      />
                      <div
                        className="rounded-[22px] px-5 py-4"
                        style={{
                          backgroundColor: tint(0.05),
                          border: "1px dashed " + tint(0.3),
                        }}
                      >
                        <p
                          className="text-sm font-semibold"
                          style={{ fontVariantNumeric: "tabular-nums" }}
                        >
                          {fmt(e.date)}
                        </p>
                        <p className="mt-1 max-w-[56ch] text-base leading-relaxed">
                          {e.description}
                        </p>
                      </div>
                    </li>
                  ) : (
                    <li key={e.date + "-" + i} className="relative">
                      <span
                        className="absolute -left-[35px] top-2 h-3 w-3 rounded-full"
                        style={{ backgroundColor: gold(1) }}
                        aria-hidden="true"
                      />
                      <div className="rounded-[22px] px-4 py-3" style={{ outlineColor: INK }}>
                        <span className="flex flex-wrap items-center gap-3">
                          <span
                            className="text-sm font-semibold"
                            style={{ fontVariantNumeric: "tabular-nums" }}
                          >
                            {fmt(e.date)}
                          </span>
                          <Badge
                            className="rounded-full px-3 py-1 text-xs"
                            style={{ backgroundColor: PROV[e.provenance].bg, color: INK }}
                          >
                            {PROV[e.provenance].label}
                          </Badge>
                        </span>
                        <span className="mt-1 block max-w-[58ch] text-base leading-relaxed">
                          {e.description}
                        </span>
                      </div>
                    </li>
                  ),
                )}
              </ol>
            )}
          </section>
        )}

        {tab === "prep" && (
          <section aria-labelledby="prep-head" className="ds-rise">
            {!visitPrep && !visitPrepError && (
              <ul className="space-y-4" aria-hidden="true">
                {[0, 1, 2].map((i) => (
                  <li
                    key={i}
                    className="h-4 w-full animate-pulse rounded-full"
                    style={{ backgroundColor: tint(0.09) }}
                  />
                ))}
              </ul>
            )}

            {visitPrepError && (
              <Empty
                title="we could not load your visit-prep summary"
                description="something went wrong reaching your visit-prep summary. try again in a moment."
                action={
                  <Button
                    onClick={loadVisitPrep}
                    className={"rounded-full px-6 py-3 text-base font-semibold " + focusable}
                    style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                  >
                    try again
                  </Button>
                }
              />
            )}

            {visitPrep && (
              <>
                <div
                  className="rounded-t-[150px] rounded-b-[24px] px-6 pb-8 pt-14 sm:px-12"
                  style={{ backgroundColor: tint(0.07) }}
                >
                  <h2
                    id="prep-head"
                    className="text-2xl italic sm:text-3xl"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    what to bring to the visit
                  </h2>
                  <p className="mt-4 max-w-[60ch] text-base leading-relaxed">
                    {visitPrep.timelineStory}
                  </p>
                </div>

                {visitPrep.patternsToRaise.length > 0 && (
                  <>
                    <h3
                      className="mb-4 mt-10 text-xl italic"
                      style={{ fontFamily: brand.fontHeading }}
                    >
                      patterns worth raising
                    </h3>
                    <ul className="space-y-5">
                      {visitPrep.patternsToRaise.map((pattern, i) => (
                        <li key={"pattern-" + i} className="flex gap-4">
                          <span
                            className="mt-2 h-2.5 w-2.5 shrink-0 rounded-full"
                            style={{ backgroundColor: gold(1) }}
                            aria-hidden="true"
                          />
                          <p
                            className="max-w-[58ch] text-base leading-relaxed"
                            style={{ color: tint(0.86) }}
                          >
                            {pattern}
                          </p>
                        </li>
                      ))}
                    </ul>
                  </>
                )}

                <div
                  className="mt-10 rounded-[24px] px-6 py-7"
                  style={{ backgroundColor: tint(0.06) }}
                >
                  <h3 className="text-xl italic" style={{ fontFamily: brand.fontHeading }}>
                    questions to ask
                  </h3>
                  <p
                    className="mt-1 text-sm"
                    style={{ color: tint(0.75), fontVariantNumeric: "tabular-nums" }}
                  >
                    {picked} of {questions.length} picked to bring with you
                  </p>
                  <ul className="mt-5 space-y-4">
                    {questions.map((qn) => (
                      <li key={qn.id} className="flex items-start gap-3">
                        <Checkbox
                          id={qn.id}
                          checked={qn.checked}
                          onChange={() =>
                            setQuestions((prev) =>
                              prev.map((x) => (x.id === qn.id ? { ...x, checked: !x.checked } : x)),
                            )
                          }
                          className={"mt-1 h-5 w-5 shrink-0 " + focusable}
                          style={{ accentColor: INK, outlineColor: INK }}
                        />
                        <Label htmlFor={qn.id} className="max-w-[56ch] text-base leading-relaxed">
                          {qn.text}
                        </Label>
                      </li>
                    ))}
                  </ul>

                  <Separator className="my-7" />

                  <h4 className="mb-3 text-base font-semibold">add a question of your own</h4>
                  <DataForm
                    fields={[
                      {
                        key: "question",
                        label: "your question",
                        type: "textarea",
                        required: true,
                        placeholder: "something you want to make sure you ask",
                      },
                    ]}
                    submitLabel="add to my list"
                    successMessage="added. it is at the top of your list."
                    onSubmit={(values) =>
                      setQuestions((prev) => [
                        {
                          id: "q" + (prev.length + 1) + "-own",
                          text: values.question,
                          checked: true,
                        },
                        ...prev,
                      ])
                    }
                  />
                </div>
              </>
            )}
          </section>
        )}

        {tab === "after" && (
          <section aria-labelledby="after-head" className="ds-rise">
            <div
              className="rounded-t-[150px] rounded-b-[24px] px-6 pb-8 pt-14 sm:px-12"
              style={{ backgroundColor: gold(0.16) }}
            >
              <p
                className="text-sm"
                style={{ color: tint(0.8), fontVariantNumeric: "tabular-nums" }}
              >
                recorded 4 Dec 2026
              </p>
              <h2
                id="after-head"
                className="mt-2 text-2xl italic sm:text-3xl"
                style={{ fontFamily: brand.fontHeading }}
              >
                what your clinician looked at
              </h2>
              <p className="mt-4 max-w-[60ch] text-base leading-relaxed">
                Dr. Priya Raman went through your timeline with you on 2 December and arranged three
                checks. all three are back now, and she has written down what they showed.
              </p>
            </div>

            <ul className="mt-8 space-y-5">
              {[
                {
                  k: "a1",
                  h: "two blood tests",
                  b: "one measures inflammation in the body, the other looks for a marker that runs in some families. neither came back raised.",
                },
                {
                  k: "a2",
                  h: "the MRI of your lower back joints",
                  b: "a specialist read it again with your whole story in front of them. the swelling it showed is not the pattern they were checking for.",
                },
                {
                  k: "a3",
                  h: "the eye visit from last year",
                  b: "the eye clinic notes were requested and added to your story, so they stay with the rest of it.",
                },
              ].map((x) => (
                <li key={x.k} className="flex gap-4">
                  <CheckCircle
                    className="mt-1 h-5 w-5 shrink-0"
                    aria-hidden="true"
                    style={{ color: INK }}
                  />
                  <div>
                    <p className="text-base font-semibold">{x.h}</p>
                    <p
                      className="mt-1 max-w-[58ch] text-base leading-relaxed"
                      style={{ color: tint(0.86) }}
                    >
                      {x.b}
                    </p>
                  </div>
                </li>
              ))}
            </ul>

            <div className="mt-8 rounded-[24px] px-6 py-6" style={{ backgroundColor: tint(0.06) }}>
              <h3 className="text-base font-semibold">what happens next</h3>
              <p className="mt-2 max-w-[58ch] text-base leading-relaxed">
                one explanation has been set aside, which is useful to know. your back pain is still
                real and still being worked on: the physical therapy plan continues, and Dr. Raman
                will see you again in March. keep adding to your symptom answers whenever something
                changes, it all stays in this story.
              </p>
              <Button
                onClick={() => setTab("story")}
                className={
                  "mt-4 rounded-full px-6 py-3 text-base font-semibold ds-soft " + focusable
                }
                style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
              >
                back to my timeline
              </Button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataList } from "@/blocks";

const { Button, Input, Label, Select, Separator } = UI;

const { Search, ChevronRight, FileText, Clock, AlertCircle, CheckCircle } = Icons;

// Clinician Worklist - DiagnosAI 2 (Atrium direction). US-017 only.

const INK = brand.primaryColor;
const ACCENT = brand.accentColor;
const CREAM = brand.backgroundColor;

const rgba = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};
const MUTED = rgba(INK, 0.74);

const TIERS = ["High", "Moderate", "Insufficient history", "Low"];
const TIER_RANK = { High: 0, Moderate: 1, "Insufficient history": 2, Low: 3 };
const TIER_STYLE = {
  High: { bg: INK, fg: CREAM, pips: 3 },
  Moderate: { bg: rgba(ACCENT, 0.34), fg: INK, pips: 2 },
  "Insufficient history": { bg: rgba(INK, 0.1), fg: INK, pips: 0 },
  Low: { bg: rgba(INK, 0.06), fg: INK, pips: 1 },
};

const PERSONAS = [
  {
    id: "synth-hero-01",
    name: "Dana Whitfield",
    tier: "High",
    reason: "back pain since age 24, HLA-B27 positive, six NSAID fills since 2023",
    months: 112,
    reachNote: "records reach back to feb 2017. intake finished 7 dec.",
    scored: "today 08:50",
    rank: 1,
    flag: "flagged 2 yr 4 mo before the simulated diagnosis date",
  },
  {
    id: "synth-hero-04",
    name: "Nadia Castellanos",
    tier: "High",
    reason: "two uveitis episodes joined to her intake answers, no back care coded in claims",
    months: 74,
    reachNote: "claims reach back to oct 2020, none of them code back pain.",
    scored: "today 08:50",
    rank: 2,
    flag: "intake completed 9 dec",
  },
  {
    id: "synth-hero-02",
    name: "Terrence Boyle",
    tier: "Moderate",
    reason: "enthesitis and a clear NSAID response sitting under a fibromyalgia label",
    months: 93,
    reachNote: "records from mar 2019, carries a fibromyalgia label added in 2021.",
    scored: "today 08:50",
    rank: 3,
    flag: "conflicting label on record",
  },
  {
    id: "synth-hero-05",
    name: "Omar Haddad",
    tier: "Insufficient history",
    reason: "only 10 months of records reachable and the symptom intake has not been started",
    months: 10,
    reachNote: "records start feb 2026. nothing before the plan switch is reachable.",
    scored: "today 08:50",
    rank: 4,
    flag: "what we need list is ready",
  },
  {
    id: "synth-hero-06",
    name: "Grace Lindqvist",
    tier: "Moderate",
    reason:
      "night pain reported, but normal CRP on three draws and widespread tender points weigh against",
    months: 68,
    reachNote: "records from apr 2021, CRP normal on every draw.",
    scored: "yesterday 17:20",
    rank: 5,
    flag: null,
  },
  {
    id: "synth-hero-03",
    name: "Beverly Nakashima",
    tier: "Low",
    reason:
      "iliac-side-only sclerosis with no erosions, osteitis condensans ilii fits the imaging better",
    months: 121,
    reachNote: "records from nov 2016, SI-joint MRI read on 2 dec.",
    scored: "8 dec, 14:05",
    rank: 6,
    flag: "workup negative, tier lowered",
  },
];

const SORTS = [
  { key: "tier", label: "risk tier" },
  { key: "history", label: "least history reachable" },
  { key: "scored", label: "most recently scored" },
];

const KEYFRAMES = `
@keyframes atriumRise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
.atrium-rise { animation: atriumRise 320ms ease-out both; }
@media (prefers-reduced-motion: reduce) { .atrium-rise { animation: none; } .atrium-bar { transition: none !important; } }
`;

function monthsLabel(m) {
  const y = Math.floor(m / 12);
  const r = m % 12;
  if (y === 0) return r + " mo";
  return r ? y + " yr " + r + " mo" : y + " yr";
}

function TierPill({ tier, large }) {
  const s = TIER_STYLE[tier];
  return (
    <span
      className={
        "inline-flex items-center gap-2 rounded-full font-medium " +
        (large ? "px-4 py-1.5 text-sm" : "px-3 py-1 text-xs")
      }
      style={{ backgroundColor: s.bg, color: s.fg }}
    >
      <span aria-hidden="true" className="flex items-center gap-1">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="block h-1.5 w-1.5 rounded-full"
            style={{
              backgroundColor: i < s.pips ? s.fg : "transparent",
              border: i < s.pips ? "none" : "1px dashed " + rgba(INK, 0.45),
            }}
          />
        ))}
      </span>
      {tier}
    </span>
  );
}

export default function Screen() {
  const navigate = useNavigate();
  const [query, setQuery] = React.useState("");
  const [tierFilter, setTierFilter] = React.useState("all");
  const [sort, setSort] = React.useState("tier");
  const [sync, setSync] = React.useState("stale");
  const [syncedAt, setSyncedAt] = React.useState("08:50");

  React.useEffect(() => {
    if (sync !== "loading") return undefined;
    const t = setTimeout(() => {
      setSync("ready");
      setSyncedAt("11:42");
    }, 900);
    return () => clearTimeout(t);
  }, [sync]);

  const loading = sync === "loading";

  const counts = React.useMemo(() => {
    const c = { all: PERSONAS.length };
    TIERS.forEach((t) => {
      c[t] = PERSONAS.filter((p) => p.tier === t).length;
    });
    return c;
  }, []);

  const matches = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = PERSONAS.filter((p) => {
      const hitTier = tierFilter === "all" || p.tier === tierFilter;
      const hitQuery =
        !q ||
        p.name.toLowerCase().includes(q) ||
        p.id.includes(q) ||
        p.reason.toLowerCase().includes(q);
      return hitTier && hitQuery;
    });
    return list.sort((a, b) => {
      if (sort === "history") return a.months - b.months;
      if (sort === "scored") return a.rank - b.rank;
      return TIER_RANK[a.tier] - TIER_RANK[b.tier] || a.months - b.months;
    });
  }, [query, tierFilter, sort]);

  const focal = matches[0];
  const rest = matches.slice(1);
  const secondary =
    focal && focal.tier === "Insufficient history"
      ? { label: "Open symptom intake", route: "intake" }
      : { label: "View health story", route: "health-story" };

  const items = rest.map((p) => ({
    id: p.id,
    title: p.name,
    subtitle: p.reason,
    meta:
      monthsLabel(p.months) +
      " of history reachable, scored " +
      p.scored +
      (p.flag ? ", " + p.flag : ""),
    badge: p.tier,
  }));

  const emptyText =
    matches.length === 1
      ? focal.name + " is the only match, and they are in the card above."
      : 'no patient matches "' +
        query.trim() +
        (tierFilter === "all" ? "" : '" in the ' + tierFilter.toLowerCase() + " tier") +
        '". try a persona code such as synth-hero-03, or clear the tier filter.';

  const focusRing = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

  return (
    <div
      className="mx-auto w-full max-w-5xl px-5 py-10 sm:px-8"
      style={{ fontFamily: brand.fontBody, color: INK }}
    >
      <style>{KEYFRAMES}</style>

      <header className="flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-xl space-y-3">
          <h1
            className="text-[34px] italic leading-tight"
            style={{ fontFamily: brand.fontHeading }}
          >
            Patients to review
          </h1>
          <p className="text-base leading-relaxed" style={{ color: MUTED }}>
            six synthetic personas, scored on the records and claims we can reach. highest risk
            status first.
          </p>
        </div>
        <Button
          variant="ghost"
          className={"min-h-[44px] rounded-full px-5 " + focusRing}
          style={{ color: INK, outlineColor: INK }}
          onClick={() => navigate("odyssey-replay")}
        >
          <FileText size={16} aria-hidden="true" />
          Odyssey replay
        </Button>
      </header>

      <div
        className="mt-8 flex flex-wrap items-center gap-x-4 gap-y-3 rounded-full px-5 py-3"
        style={{ backgroundColor: rgba(ACCENT, sync === "ready" ? 0.14 : 0.2) }}
      >
        {sync === "ready" ? (
          <CheckCircle size={18} aria-hidden="true" style={{ color: INK }} />
        ) : (
          <Clock size={18} aria-hidden="true" style={{ color: INK }} />
        )}
        <p className="flex-1 text-sm leading-relaxed" style={{ color: INK }}>
          {sync === "ready" ? (
            <>
              scores are current as of{" "}
              <span style={{ fontVariantNumeric: "tabular-nums" }}>{syncedAt}</span> today.
            </>
          ) : sync === "loading" ? (
            "asking the scoring service for fresh tiers, your filters are kept."
          ) : (
            <>
              the scoring service did not answer at{" "}
              <span style={{ fontVariantNumeric: "tabular-nums" }}>09:14</span>. these tiers are
              from the <span style={{ fontVariantNumeric: "tabular-nums" }}>08:50</span> run today.
            </>
          )}
        </p>
        {sync !== "ready" ? (
          <Button
            size="sm"
            disabled={loading}
            className={"min-h-[44px] rounded-full px-5 " + focusRing}
            style={{
              backgroundColor: INK,
              color: CREAM,
              opacity: loading ? 0.6 : 1,
              outlineColor: INK,
            }}
            onClick={() => setSync("loading")}
          >
            {loading ? "Retrying" : "Retry sync"}
          </Button>
        ) : null}
      </div>

      <section className="mt-10" aria-labelledby="focal-heading">
        <h2
          id="focal-heading"
          className="text-[22px] italic"
          style={{ fontFamily: brand.fontHeading }}
        >
          Needs you first
        </h2>

        {loading ? (
          <div
            className="mt-4 animate-pulse p-8 pt-12"
            style={{
              backgroundColor: rgba(INK, 0.06),
              borderTopLeftRadius: "120px",
              borderTopRightRadius: "120px",
              borderBottomLeftRadius: brand.radius,
              borderBottomRightRadius: brand.radius,
            }}
          >
            <div
              className="mx-auto h-5 w-32 rounded-full"
              style={{ backgroundColor: rgba(INK, 0.14) }}
            />
            <div
              className="mx-auto mt-4 h-8 w-56 rounded-full"
              style={{ backgroundColor: rgba(INK, 0.14) }}
            />
            <div
              className="mt-6 h-4 w-full rounded-full"
              style={{ backgroundColor: rgba(INK, 0.1) }}
            />
            <div
              className="mt-3 h-4 w-3/4 rounded-full"
              style={{ backgroundColor: rgba(INK, 0.1) }}
            />
            <div
              className="mt-8 h-11 w-48 rounded-full"
              style={{ backgroundColor: rgba(INK, 0.14) }}
            />
          </div>
        ) : focal ? (
          <article
            key={focal.id}
            className="atrium-rise mt-4 px-6 pb-8 pt-10 sm:px-10"
            style={{
              backgroundColor: rgba(INK, 0.07),
              borderTopLeftRadius: "120px",
              borderTopRightRadius: "120px",
              borderBottomLeftRadius: brand.radius,
              borderBottomRightRadius: brand.radius,
            }}
          >
            <div className="flex flex-wrap items-center justify-center gap-3 text-center">
              <TierPill tier={focal.tier} large />
              <span
                className="text-sm"
                style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}
              >
                scored {focal.scored}
              </span>
            </div>

            <h3
              className="mt-5 text-center text-[30px] italic leading-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              {focal.name}
            </h3>
            <p className="mt-1 text-center text-sm" style={{ color: MUTED }}>
              {focal.id}, synthetic record
            </p>

            <p className="mx-auto mt-6 max-w-2xl text-center text-[17px] leading-relaxed">
              {focal.reason}
            </p>

            {focal.flag ? (
              <p className="mt-4 text-center">
                <span
                  className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-sm"
                  style={{ backgroundColor: rgba(ACCENT, 0.24), color: INK }}
                >
                  <AlertCircle size={14} aria-hidden="true" />
                  {focal.flag}
                </span>
              </p>
            ) : null}

            <div className="mx-auto mt-8 max-w-xl">
              <div className="flex items-baseline justify-between text-sm">
                <span style={{ color: MUTED }}>history reachable</span>
                <span style={{ fontVariantNumeric: "tabular-nums" }}>
                  {monthsLabel(focal.months)} ({focal.months} months)
                </span>
              </div>
              <div
                aria-hidden="true"
                className="mt-2 h-2 w-full rounded-full"
                style={{ backgroundColor: rgba(INK, 0.12) }}
              >
                <div
                  className="atrium-bar h-2 rounded-full transition-all duration-500"
                  style={{
                    width: Math.min(100, Math.round((focal.months / 132) * 100)) + "%",
                    backgroundColor: ACCENT,
                  }}
                />
              </div>
              <p className="mt-2 text-sm leading-relaxed" style={{ color: MUTED }}>
                {focal.reachNote}
              </p>
            </div>

            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Button
                className={"min-h-[48px] rounded-full px-7 text-base " + focusRing}
                style={{ backgroundColor: INK, color: CREAM, outlineColor: INK }}
                onClick={() => navigate("case-summary")}
              >
                Open case
                <ChevronRight size={16} aria-hidden="true" />
              </Button>
              <Button
                variant="ghost"
                className={"min-h-[48px] rounded-full px-6 " + focusRing}
                style={{ color: INK, outlineColor: INK }}
                onClick={() => navigate(secondary.route)}
              >
                {secondary.label}
              </Button>
            </div>
          </article>
        ) : (
          <div
            className="mt-4 px-6 py-10 text-center"
            style={{ backgroundColor: rgba(INK, 0.05), borderRadius: brand.radius }}
          >
            <p className="text-[17px]">nobody matches these filters right now.</p>
            <p className="mt-2 text-sm" style={{ color: MUTED }}>
              widen the tier filter or clear the search to see all six personas.
            </p>
          </div>
        )}
      </section>

      <section className="mt-12" aria-labelledby="list-heading">
        <h2
          id="list-heading"
          className="text-[22px] italic"
          style={{ fontFamily: brand.fontHeading }}
        >
          The rest of the list
        </h2>

        <div className="mt-5 flex flex-wrap items-end gap-5">
          <div className="min-w-[220px] flex-1">
            <Label htmlFor="worklist-search" className="text-sm">
              find a patient
            </Label>
            <div className="relative mt-2">
              <Search
                size={16}
                aria-hidden="true"
                className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2"
                style={{ color: MUTED }}
              />
              <Input
                id="worklist-search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="name, persona code or a word from the reason"
                className={"min-h-[44px] w-full rounded-full pl-10 " + focusRing}
                style={{
                  backgroundColor: rgba(ACCENT, 0.1),
                  borderColor: "transparent",
                  color: INK,
                  outlineColor: INK,
                }}
              />
            </div>
          </div>
          <div className="min-w-[200px]">
            <Label htmlFor="worklist-sort" className="text-sm">
              sort by
            </Label>
            <Select
              id="worklist-sort"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className={"mt-2 min-h-[44px] w-full rounded-full " + focusRing}
              style={{
                backgroundColor: rgba(ACCENT, 0.1),
                borderColor: "transparent",
                color: INK,
                outlineColor: INK,
              }}
            >
              {SORTS.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.label}
                </option>
              ))}
            </Select>
          </div>
        </div>

        <div role="group" aria-label="filter by risk status" className="mt-5 flex flex-wrap gap-2">
          {["all"].concat(TIERS).map((t) => {
            const on = tierFilter === t;
            return (
              <button
                key={t}
                type="button"
                aria-pressed={on}
                onClick={() => setTierFilter(t)}
                className={
                  "min-h-[44px] rounded-full px-5 text-sm transition-colors duration-150 " +
                  focusRing
                }
                style={{
                  backgroundColor: on ? INK : rgba(INK, 0.07),
                  color: on ? CREAM : INK,
                  outlineColor: INK,
                }}
              >
                {t === "all" ? "everyone" : t.toLowerCase()}{" "}
                <span style={{ fontVariantNumeric: "tabular-nums", opacity: 0.8 }}>
                  {counts[t]}
                </span>
              </button>
            );
          })}
        </div>

        <p className="mt-4 text-sm" style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}>
          {matches.length} of {PERSONAS.length} patients match, scored against synthetic data only.
        </p>

        <div className="mt-4">
          <DataList
            items={items}
            layout="rows"
            state={loading ? "loading" : items.length ? "ready" : "empty"}
            emptyText={emptyText}
            actions={[{ key: "open", label: "Open case" }]}
            onAction={() => navigate("case-summary")}
            onItemClick={() => navigate("case-summary")}
          />
        </div>

        <div className="mt-8" style={{ color: rgba(INK, 0.18) }}>
          <Separator />
        </div>
        <p className="mt-6 max-w-2xl text-sm leading-relaxed" style={{ color: MUTED }}>
          insufficient history is its own status. a patient we cannot score confidently is never
          shown as low, so nobody here is quietly reassured by a thin record.
        </p>
      </section>
    </div>
  );
}

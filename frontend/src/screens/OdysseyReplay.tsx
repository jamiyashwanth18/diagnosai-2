// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";

const { Button, Badge, Stat, Empty } = UI;

const { Check, ArrowLeft, AlertCircle } = Icons;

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

// The six synthetic demo personas the replay can be run for; no persona-pick routing
// exists yet, so the replay offers its own picker here.
const PERSONAS = [
  { id: "synth-hero-01", cohort: "synth-hero-01" },
  { id: "synth-hero-02", cohort: "synth-hero-02" },
  { id: "synth-hero-03", cohort: "synth-hero-03" },
  { id: "synth-hero-04", cohort: "synth-hero-04" },
  { id: "synth-hero-05", cohort: "synth-hero-05" },
  { id: "synth-hero-06", cohort: "synth-hero-06" },
];

const fmt = (iso) => {
  const m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const d = new Date(iso);
  return d.getUTCDate() + " " + m[d.getUTCMonth()] + " " + d.getUTCFullYear();
};

const sameEntry = (a, b) => a.date === b.date && a.description === b.description;

export default function Screen() {
  const navigate = useNavigate();
  const ink = brand.primaryColor;
  const accent = brand.accentColor;

  const [personaId, setPersonaId] = React.useState(PERSONAS[0].id);
  const [state, setState] = React.useState("loading");
  const [replay, setReplay] = React.useState(null);

  const load = React.useCallback(() => {
    let cancelled = false;
    setState("loading");
    setReplay(null);
    (async () => {
      const { data, error } = await api.GET("/personas/{id}/odyssey-replay", {
        params: { path: { id: personaId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setState("error");
        return;
      }
      setReplay(data);
      setState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [personaId]);

  React.useEffect(() => load(), [load]);

  const pick = (id) => setPersonaId(id);

  const unconnected = replay?.unconnectedFacts ?? [];
  const isUnconnected = (entry) => unconnected.some((f) => sameEntry(f, entry));

  const leadTimeDays = replay?.leadTimeDays ?? 0;
  const flaggedEarlier = leadTimeDays > 0;

  const rail = (entries, side) => {
    if (!entries || entries.length === 0) {
      return (
        <Empty
          title="nothing on this side of the replay"
          description={
            side === "real"
              ? "no real-journey entry was reachable for this persona."
              : "the copilot made no entry for this persona."
          }
        />
      );
    }
    return (
      <ol className="space-y-5">
        {entries.map((e, i) => {
          const flagged = side === "real" && isUnconnected(e);
          return (
            <li key={side + i} className="relative pl-6">
              <span
                aria-hidden="true"
                className="absolute left-0 top-2 block h-2.5 w-2.5 rounded-full"
                style={{
                  backgroundColor: side === "copilot" ? accent : rgba(ink, 0.25),
                  boxShadow: flagged ? `0 0 0 4px ${rgba(ink, 0.12)}` : "none",
                }}
              />
              <p
                className="text-[13px] tracking-wide"
                style={{ color: rgba(ink, 0.65), fontVariantNumeric: "tabular-nums" }}
              >
                {fmt(e.date)}
              </p>
              <p className="mt-1 text-[15px] leading-relaxed">{e.description}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                {!e.isGap ? (
                  <Badge
                    className="rounded-full px-3 py-1 text-[12px] font-medium"
                    style={{ backgroundColor: rgba(ink, 0.08), color: ink }}
                  >
                    {e.provenance}
                  </Badge>
                ) : (
                  <span className="text-[12px] italic" style={{ color: rgba(ink, 0.7) }}>
                    gap: no record or claim is reachable for this period
                  </span>
                )}
                {flagged ? (
                  <span
                    className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] font-semibold"
                    style={{ backgroundColor: rgba(accent, 0.22), color: ink }}
                  >
                    <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    nobody connected this
                  </span>
                ) : null}
                {side === "copilot" ? (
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
          );
        })}
      </ol>
    );
  };

  const skeletonRows = (n) =>
    Array.from({ length: n }).map((_, i) => (
      <div key={i} className="animate-pulse space-y-2 pl-6">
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
          the journey as it happened, beside the journey with the copilot, and the facts that were
          never connected.
        </p>
      </header>

      <section aria-labelledby="pick-heading" className="mb-10">
        <h2 id="pick-heading" className="text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
          pick a persona
        </h2>
        <div role="group" aria-label="personas" className="mt-3 flex flex-wrap gap-2.5">
          {PERSONAS.map((p) => {
            const on = p.id === personaId;
            return (
              <button
                key={p.id}
                type="button"
                aria-pressed={on}
                onClick={() => pick(p.id)}
                className="min-h-[44px] rounded-full px-5 text-left text-[14px] transition-colors duration-150"
                style={{
                  backgroundColor: on ? ink : rgba(ink, 0.07),
                  color: on ? brand.backgroundColor : ink,
                }}
              >
                <span className="font-semibold" style={{ fontVariantNumeric: "tabular-nums" }}>
                  {p.cohort}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      <section aria-labelledby="replay-heading" aria-busy={state === "loading"}>
        <h2 id="replay-heading" className="sr-only">
          replay for {personaId}
        </h2>

        {state === "error" ? (
          <Empty
            title="we could not rebuild this journey"
            description="something went wrong reaching the odyssey replay for this persona. try again in a moment."
            action={
              <Button
                className="min-h-[44px] rounded-full px-7"
                style={{ backgroundColor: ink, color: brand.backgroundColor }}
                onClick={load}
              >
                Try again
              </Button>
            }
          />
        ) : state === "loading" ? (
          <div>
            <p className="text-center text-[14px]" style={{ color: rgba(ink, 0.75) }} role="status">
              rebuilding {personaId} from records, claims and intake answers.
            </p>
            <div className="mt-8 grid gap-10 md:grid-cols-2">
              <div className="space-y-6">{skeletonRows(3)}</div>
              <div className="space-y-6">{skeletonRows(3)}</div>
            </div>
          </div>
        ) : (
          <div>
            <div
              className="px-6 py-10 text-center sm:px-12"
              style={{ backgroundColor: rgba(ink, 0.07), borderRadius: "320px 320px 24px 24px" }}
            >
              <p className="text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
                {personaId}
              </p>
              <p className="mt-7 text-[13px] lowercase" style={{ color: rgba(ink, 0.7) }}>
                lead time
              </p>
              {flaggedEarlier ? (
                <React.Fragment>
                  <p
                    className="mt-1 text-5xl italic sm:text-6xl"
                    style={{ fontFamily: brand.fontHeading, fontVariantNumeric: "tabular-nums" }}
                  >
                    {leadTimeDays} days
                  </p>
                  <p
                    className="mx-auto mt-3 max-w-md text-[15px] leading-relaxed"
                    style={{ color: rgba(ink, 0.85) }}
                  >
                    the copilot would have flagged this patient {leadTimeDays} days earlier than the
                    simulated diagnosis date.
                  </p>
                </React.Fragment>
              ) : (
                <p
                  className="mx-auto mt-1 max-w-md text-3xl italic sm:text-4xl"
                  style={{ fontFamily: brand.fontHeading }}
                >
                  not flagged earlier than the simulated diagnosis date
                </p>
              )}
            </div>

            <div className="mt-8 grid gap-6 sm:grid-cols-2">
              <Stat
                label="facts nobody connected"
                value={String(unconnected.length)}
                hint="highlighted in the real journey, left"
                className="rounded-[24px]"
              />
              <Stat
                label="lead time"
                value={flaggedEarlier ? `${leadTimeDays} days` : "none"}
                hint="how much earlier the copilot would have flagged the patient"
                className="rounded-[24px]"
              />
            </div>

            <div className="mt-10 grid gap-10 md:grid-cols-2">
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
                {rail(replay.realJourney, "real")}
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
                {rail(replay.copilotJourney, "copilot")}
              </section>
            </div>
          </div>
        )}
      </section>

      <div className="mt-12" style={{ borderTop: `1px solid ${rgba(ink, 0.12)}` }} />

      <footer className="mt-6 flex flex-wrap items-center gap-3">
        <Button
          className="min-h-[44px] rounded-full px-7 text-[15px] font-semibold"
          style={{ backgroundColor: ink, color: brand.backgroundColor }}
          onClick={() => navigate("case-summary")}
        >
          Open the case summary for {personaId}
        </Button>
        <Button
          className="min-h-[44px] rounded-full px-5"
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
          className="min-h-[44px] rounded-full px-5"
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

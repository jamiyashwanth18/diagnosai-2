// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import { setSessionToken } from "@/lib/api";

const { Search } = Icons;

const PRODUCT = "DiagnosAI 2";
const SCREEN = "Start a Demo";
const tint = (pct) => `color-mix(in srgb, ${brand.primaryColor} ${pct}%, ${brand.backgroundColor})`;

const FILTERS = ["all", "ingested", "records only", "not loaded"];

const PERSONAS = [
  {
    id: "synth-hero-01",
    name: "Marisol Vega",
    note: "synth-hero-01, opens the clinician view",
    status: "ingested",
    route: "case-summary",
    view: "clinician",
  },
  {
    id: "synth-hero-02",
    name: "Dale Whitcomb",
    note: "synth-hero-02, opens the clinician view",
    status: "ingested",
    route: "case-summary",
    view: "clinician",
  },
  {
    id: "synth-hero-03",
    name: "Priya Raman",
    note: "synth-hero-03, opens the clinician view",
    status: "ingested",
    route: "worklist",
    view: "clinician",
  },
  {
    id: "synth-hero-04",
    name: "Tobias Lindqvist",
    note: "synth-hero-04, opens the symptom intake",
    status: "records only",
    route: "intake",
    view: "patient",
  },
  {
    id: "synth-hero-05",
    name: "Ava Delgado",
    note: "synth-hero-05, opens the patient view",
    status: "ingested",
    route: "health-story",
    view: "patient",
  },
  {
    id: "synth-hero-06",
    name: "Grant Mueller",
    note: "synth-hero-06, opens the odyssey replay",
    status: "not loaded",
    route: "odyssey-replay",
    view: "demo viewer",
  },
];

// The only error /auth/redeem documents (app/errors.py INVITE_INVALID): shown for a bad
// invite token or a persona pick the server refuses, since the 400 response carries no
// typed body to read a message from.
const REDEEM_ERROR_MESSAGE = "This invite link is invalid, expired or has already been used.";

// A persona card's view is one of "clinician", "patient" or "demo viewer" (synth-hero-06);
// /auth/redeem only knows the two roles, and the odyssey replay is a clinician-side view.
function roleForPersona(p) {
  return p.view === "patient" ? "patient" : "clinician";
}

// An invite link names a role, not a specific persona card, so it lands on that role's
// default view rather than one of the cards' own routes.
function routeForRole(role) {
  return role === "clinician" ? "worklist" : "health-story";
}

export default function Screen() {
  const navigate = useNavigate();
  const [query, setQuery] = React.useState("");
  const [filter, setFilter] = React.useState("all");
  const [ingestingId, setIngestingId] = React.useState(null);
  const [summaries, setSummaries] = React.useState({});
  const [inviteToken, setInviteToken] = React.useState("");
  const [redeeming, setRedeeming] = React.useState(false);
  const [redeemError, setRedeemError] = React.useState(null);

  async function loadPersona(p) {
    setIngestingId(p.id);
    setSummaries((s) => ({ ...s, [p.id]: null }));
    const { error: ingestError } = await api.POST("/personas/{id}/ingest", {
      params: { path: { id: p.id } },
    });
    if (ingestError) {
      setIngestingId(null);
      setSummaries((s) => ({ ...s, [p.id]: { error: true } }));
      return;
    }
    const { data, error: summaryError } = await api.GET("/personas/{id}/ingest-summary", {
      params: { path: { id: p.id } },
    });
    setIngestingId(null);
    if (summaryError || !data) {
      setSummaries((s) => ({ ...s, [p.id]: { error: true } }));
      return;
    }
    setSummaries((s) => ({ ...s, [p.id]: { data } }));
  }

  async function redeem(body, fallbackRoute) {
    setRedeeming(true);
    setRedeemError(null);
    const { data, error } = await api.POST("/auth/redeem", { body });
    setRedeeming(false);
    if (error || !data) {
      setRedeemError(REDEEM_ERROR_MESSAGE);
      return;
    }
    setSessionToken(data.token);
    navigate(fallbackRoute ?? routeForRole(data.role));
  }

  function handleInviteSubmit(event) {
    event.preventDefault();
    const trimmed = inviteToken.trim();
    if (!trimmed || redeeming) return;
    void redeem({ inviteToken: trimmed });
  }

  function openPersonaView(p) {
    void redeem({ personaId: p.id, role: roleForPersona(p) }, p.route);
  }

  const cards = PERSONAS.filter(
    (p) =>
      (filter === "all" || p.status === filter) &&
      (p.name.toLowerCase().includes(query.toLowerCase()) ||
        p.id.toLowerCase().includes(query.toLowerCase())),
  );

  return (
    <div className="space-y-7" style={{ color: brand.primaryColor, fontFamily: brand.fontBody }}>
      <header className="flex items-end justify-between">
        <div>
          <h1 className="text-4xl italic" style={{ fontFamily: brand.fontHeading }}>
            {SCREEN}
          </h1>
          <p
            className="mt-2 text-sm lowercase"
            style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
          >
            {cards.length} of 6 synthetic personas in {PRODUCT}, no real patient data
          </p>
        </div>
        <input
          aria-label="Search personas by name or cohort code"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="search personas…"
          className="h-11 w-64 px-5 text-sm lowercase outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
          style={{
            borderRadius: 999,
            border: 0,
            backgroundColor: tint(8),
            color: brand.primaryColor,
            outlineColor: brand.accentColor,
          }}
        />
      </header>

      <form
        onSubmit={handleInviteSubmit}
        aria-label="Redeem an invite link"
        className="flex items-end gap-3"
      >
        <div className="flex flex-col gap-1">
          <label
            htmlFor="invite-token"
            className="text-xs lowercase"
            style={{ color: brand.neutralColor }}
          >
            invite link token
          </label>
          <input
            id="invite-token"
            value={inviteToken}
            onChange={(e) => setInviteToken(e.target.value)}
            placeholder="paste the invite token…"
            className="h-11 w-80 px-4 text-sm outline-none"
            style={{ borderRadius: 999, border: `1px solid ${brand.neutralColor}` }}
          />
        </div>
        <button
          type="submit"
          disabled={redeeming || !inviteToken.trim()}
          className="h-11 rounded-full px-5 text-sm"
          style={{ backgroundColor: brand.accentColor, color: brand.backgroundColor }}
        >
          open invite
        </button>
      </form>

      {redeemError && (
        <p role="alert" className="text-sm">
          {redeemError}
        </p>
      )}

      <div className="flex gap-3">
        {FILTERS.map((f) => (
          <button
            key={f}
            type="button"
            aria-pressed={filter === f}
            onClick={() => setFilter(f)}
            className="rounded-full px-4 py-1.5 text-xs lowercase focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
            style={
              filter === f
                ? {
                    backgroundColor: brand.accentColor,
                    color: brand.backgroundColor,
                    outlineColor: brand.primaryColor,
                  }
                : { backgroundColor: tint(8), outlineColor: brand.accentColor }
            }
          >
            {f}
          </button>
        ))}
      </div>

      {cards.length === 0 ? (
        <div
          className="px-8 py-10 text-center"
          style={{ backgroundColor: tint(5), borderRadius: 24 }}
        >
          <h2 className="text-lg italic" style={{ fontFamily: brand.fontHeading }}>
            no persona matches that
          </h2>
          <p className="mt-2 text-sm lowercase" style={{ color: brand.neutralColor }}>
            the cohort holds synth-hero-01 through synth-hero-06. clear the search or choose “all”.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-5">
          {cards.map((p) => (
            <div
              key={p.id}
              className="w-full overflow-hidden transition-transform duration-150 hover:-translate-y-0.5 motion-reduce:transform-none motion-reduce:transition-none"
              style={{ backgroundColor: tint(5), borderRadius: "130px 130px 24px 24px" }}
            >
              <button
                type="button"
                aria-label={`Open the ${p.view} view for ${p.name}, ${p.id}`}
                onClick={() => openPersonaView(p)}
                disabled={redeeming}
                className="w-full focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50"
                style={{ outlineColor: brand.accentColor }}
              >
                <div className="h-20" style={{ backgroundColor: tint(12) }} aria-hidden="true" />
                <div className="px-6 pt-4 text-center">
                  <h2 className="text-lg italic" style={{ fontFamily: brand.fontHeading }}>
                    {p.name}
                  </h2>
                  <p
                    className="mt-1 text-xs lowercase"
                    style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
                  >
                    {p.note}
                  </p>
                  <span
                    className="mt-3 inline-block rounded-full px-3 py-1 text-xs lowercase"
                    style={{ backgroundColor: tint(10), color: brand.primaryColor }}
                  >
                    {p.status}
                  </span>
                </div>
              </button>
              <div className="px-6 pb-6 pt-3 text-center">
                <button
                  type="button"
                  aria-label={`Load the ${p.name} persona, ${p.id}`}
                  onClick={() => loadPersona(p)}
                  disabled={ingestingId === p.id}
                  className="rounded-full px-4 py-1.5 text-xs lowercase focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50"
                  style={{
                    backgroundColor: brand.accentColor,
                    color: brand.backgroundColor,
                    outlineColor: brand.primaryColor,
                  }}
                >
                  {ingestingId === p.id ? "loading persona…" : "load persona"}
                </button>
                {summaries[p.id] && (
                  <div
                    role="status"
                    className="mt-3 rounded-2xl px-4 py-3 text-left text-xs lowercase"
                    style={{ backgroundColor: tint(10), color: brand.primaryColor }}
                  >
                    {summaries[p.id].error ? (
                      <p>
                        could not load {p.name}. the supported resources may still be ingested; try
                        again.
                      </p>
                    ) : (
                      <>
                        <p className="font-semibold">
                          synthetic data — no real patient identifiers
                        </p>
                        <ul
                          className="mt-2 space-y-1"
                          style={{ fontVariantNumeric: "tabular-nums" }}
                        >
                          {Object.entries(summaries[p.id].data.byResourceType).map(
                            ([type, count]) => (
                              <li key={type}>
                                {count} {type} loaded
                              </li>
                            ),
                          )}
                        </ul>
                        {summaries[p.id].data.skipped.length > 0 && (
                          <ul
                            className="mt-2 space-y-1"
                            style={{
                              color: brand.neutralColor,
                              fontVariantNumeric: "tabular-nums",
                            }}
                          >
                            {summaries[p.id].data.skipped.map((s) => (
                              <li key={s.resourceType}>
                                {s.count} {s.resourceType} skipped, not supported
                              </li>
                            ))}
                          </ul>
                        )}
                      </>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

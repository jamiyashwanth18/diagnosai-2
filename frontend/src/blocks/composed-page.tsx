/**
 * Block: a composed page. A page header and a stack of snippets (see `snippets.tsx`). It is the
 * way to build a screen that has no full page block but is made of the common sections. Data
 * comes through props; the brand CSS variables give the look.
 */
import * as React from "react";

import { Button } from "@/lib/ui";
import { CardGrid, Callout, DataTable, DetailList, FeedList, FormCard, StatRow } from "./snippets";
import type { Section } from "./snippets";
import { BlockFrame } from "./skin";
import type { Skin } from "./skin";
import type { Navigate } from "./types";

export interface ComposedPageProps {
  title: string;
  subtitle?: string;
  actionLabel?: string;
  actionRoute?: string;
  sections: Section[];
  skin?: Skin;
  navigate?: Navigate;
}

function SectionView({ section, navigate }: { section: Section; navigate?: Navigate }) {
  const { snippet, ...rest } = section;
  switch (snippet) {
    case "statRow":
      return <StatRow {...(rest as Omit<Extract<Section, { snippet: "statRow" }>, "snippet">)} />;
    case "dataTable":
      return (
        <DataTable
          {...(rest as Omit<Extract<Section, { snippet: "dataTable" }>, "snippet">)}
          navigate={navigate}
        />
      );
    case "formCard":
      return <FormCard {...(rest as Omit<Extract<Section, { snippet: "formCard" }>, "snippet">)} />;
    case "callout":
      return (
        <Callout
          {...(rest as Omit<Extract<Section, { snippet: "callout" }>, "snippet">)}
          navigate={navigate}
        />
      );
    case "feedList":
      return <FeedList {...(rest as Omit<Extract<Section, { snippet: "feedList" }>, "snippet">)} />;
    case "detailList":
      return (
        <DetailList {...(rest as Omit<Extract<Section, { snippet: "detailList" }>, "snippet">)} />
      );
    case "cardGrid":
      return (
        <CardGrid
          {...(rest as Omit<Extract<Section, { snippet: "cardGrid" }>, "snippet">)}
          navigate={navigate}
        />
      );
    default:
      return null;
  }
}

export function ComposedPage({
  title,
  subtitle,
  actionLabel,
  actionRoute,
  sections,
  skin,
  navigate,
}: ComposedPageProps) {
  return (
    <BlockFrame skin={skin} className="space-y-6 p-6">
      <header data-slot="page-header" className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1
            className="text-2xl font-semibold"
            style={{ fontFamily: "var(--brand-font-heading)" }}
          >
            {title}
          </h1>
          {subtitle ? <p className="text-sm text-slate-500">{subtitle}</p> : null}
        </div>
        {actionLabel ? (
          <Button onClick={actionRoute && navigate ? () => navigate(actionRoute) : undefined}>
            {actionLabel}
          </Button>
        ) : null}
      </header>
      {sections.map((s, n) => (
        <SectionView key={n} section={s} navigate={navigate} />
      ))}
    </BlockFrame>
  );
}

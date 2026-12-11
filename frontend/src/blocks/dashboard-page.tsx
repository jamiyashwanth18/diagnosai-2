/**
 * Block T2: a dashboard. KPI tiles, a trend chart with a range picker, an activity feed and
 * a short table. It has no colour or font of its own: it reads the brand CSS variables, so
 * a template's theme restyles it. Data comes in through props; it never fetches.
 */
import * as React from "react";

import { Icons } from "@/lib/icons";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Empty,
  Select,
  Stat,
  Table,
  TBody,
  TD,
  TH,
  THead,
  TR,
} from "@/lib/ui";
import { BlockFrame } from "./skin";
import type { Skin } from "./skin";
import type { BlockState, Column, Navigate, Row } from "./types";

export interface DashboardPageProps {
  title: string;
  subtitle?: string;
  ranges: { key: string; label: string }[];
  kpis: { label: string; value: string; hint?: string }[];
  series: Record<string, number[]>;
  chartTitle: string;
  chartCaption?: string;
  feedTitle?: string;
  feed?: string[];
  tableTitle: string;
  columns: Column[];
  rows: Row[];
  statusKey?: string;
  dangerValues?: string[];
  state?: BlockState;
  skin?: Skin;
  navigate?: Navigate;
}

function TrendChart({ points }: { points: number[] }) {
  const max = Math.max(...points, 1);
  const step = 100 / (points.length - 1);
  const path = points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"}${(i * step).toFixed(1)} ${(40 - (p / max) * 36).toFixed(1)}`,
    )
    .join(" ");
  return (
    <svg
      data-slot="trend-chart"
      role="img"
      aria-label="Trend over the selected range"
      viewBox="0 0 100 40"
      preserveAspectRatio="none"
      className="h-40 w-full"
    >
      <path
        d={path}
        fill="none"
        stroke="var(--brand-primary)"
        strokeWidth="1.5"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}

export function DashboardPage(props: DashboardPageProps) {
  const {
    title,
    subtitle,
    ranges,
    kpis,
    series,
    chartTitle,
    chartCaption,
    feedTitle = "Activity",
    feed = [],
    tableTitle,
    columns,
    rows,
    statusKey,
    dangerValues = [],
  } = props;
  const [range, setRange] = React.useState(ranges[0]?.key ?? "");
  const [state, setState] = React.useState<BlockState>(props.state ?? "ready");
  const label = ranges.find((r) => r.key === range)?.label ?? "";

  return (
    <BlockFrame skin={props.skin} className="space-y-6 p-6">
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
        <div className="flex items-center gap-2">
          <Select
            aria-label="Date range"
            value={range}
            onChange={(e) => setRange(e.target.value)}
            options={ranges.map((r) => ({ value: r.key, label: r.label }))}
            className="w-36"
          />
          <Button variant="secondary" size="md">
            <Icons.Download size={14} /> Export
          </Button>
        </div>
      </header>

      {state === "loading" ? (
        <div
          data-slot="skeleton"
          aria-busy="true"
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          {[0, 1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-24 animate-pulse rounded-[var(--brand-radius)] bg-slate-200"
            />
          ))}
        </div>
      ) : state === "error" ? (
        <Card>
          <CardContent className="flex items-center gap-2 pt-5 text-sm">
            <Icons.AlertCircle size={16} /> The numbers did not load.{" "}
            <Button size="sm" variant="secondary" onClick={() => setState("ready")}>
              Try again
            </Button>
          </CardContent>
        </Card>
      ) : state === "empty" ? (
        <Empty title="No data yet" description="Numbers appear after the first item is created." />
      ) : (
        <>
          <section data-slot="kpi-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {kpis.map((k) => (
              <Stat key={k.label} label={k.label} value={k.value} hint={k.hint} />
            ))}
          </section>
          <div className="grid gap-4 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>{chartTitle}</CardTitle>
                <CardDescription>
                  {chartCaption ? `${chartCaption}, last ${label}` : `Last ${label}`}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <TrendChart points={series[range] ?? [0, 0]} />
              </CardContent>
            </Card>
            <Card data-slot="activity-feed">
              <CardHeader>
                <CardTitle>{feedTitle}</CardTitle>
              </CardHeader>
              <CardContent>
                {feed.length === 0 ? (
                  <p className="text-sm text-slate-500">Nothing yet.</p>
                ) : (
                  <ul className="space-y-3 text-sm">
                    {feed.map((f) => (
                      <li key={f} className="flex gap-2">
                        <Icons.Clock size={14} className="mt-0.5 shrink-0" />
                        {f}
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
          <Card data-slot="top-rows">
            <CardHeader>
              <CardTitle>{tableTitle}</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <THead>
                  <TR>
                    {columns.map((c) => (
                      <TH key={c.key}>{c.label}</TH>
                    ))}
                  </TR>
                </THead>
                <TBody>
                  {rows.map((r, i) => (
                    <TR key={i}>
                      {columns.map((c) => (
                        <TD key={c.key}>
                          {c.key === statusKey ? (
                            <Badge
                              variant={
                                dangerValues.includes(String(r[c.key])) ? "danger" : "default"
                              }
                            >
                              {String(r[c.key])}
                            </Badge>
                          ) : (
                            String(r[c.key] ?? "")
                          )}
                        </TD>
                      ))}
                    </TR>
                  ))}
                </TBody>
              </Table>
            </CardContent>
          </Card>
        </>
      )}
    </BlockFrame>
  );
}

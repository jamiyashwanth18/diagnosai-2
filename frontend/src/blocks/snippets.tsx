/**
 * Snippets: small, finished page sections (a stat row, a table, a form, a callout, a feed, a
 * detail list, a card grid). `ComposedPage` stacks them under a page header. Like the full
 * page blocks they read the brand CSS variables and take data through props. The `snippet`
 * key names the section kind and is the discriminator of the backend `Section` model.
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
  Checkbox,
  Empty,
  Input,
  Label,
  Select,
  Stat,
  Switch,
  Table,
  TBody,
  TD,
  TH,
  THead,
  Textarea,
  TR,
} from "@/lib/ui";
import type { Cell, Column, Navigate, Row } from "./types";

const text = (value: unknown) => String(value ?? "");

export interface StatRowSection {
  snippet: "statRow";
  items: { label: string; value: string; hint?: string }[];
}
export function StatRow({ items }: Omit<StatRowSection, "snippet">) {
  return (
    <section data-slot="kpi-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((i) => (
        <Stat key={i.label} label={i.label} value={i.value} hint={i.hint} />
      ))}
    </section>
  );
}

export interface DataTableSection {
  snippet: "dataTable";
  title?: string;
  columns: Column[];
  rows: Row[];
  statusKey?: string;
  dangerValues?: string[];
  rowRoute?: string;
  emptyText?: string;
}
export function DataTable({
  title,
  columns,
  rows,
  statusKey,
  dangerValues = [],
  rowRoute,
  emptyText = "Nothing here yet.",
  navigate,
}: Omit<DataTableSection, "snippet"> & { navigate?: Navigate }) {
  return (
    <Card data-slot="data-table">
      {title ? (
        <CardHeader>
          <CardTitle>{title}</CardTitle>
        </CardHeader>
      ) : null}
      {rows.length === 0 ? (
        <CardContent>
          <Empty title={emptyText} description="" />
        </CardContent>
      ) : (
        <Table>
          <THead>
            <TR>
              {columns.map((c) => (
                <TH key={c.key}>{c.label}</TH>
              ))}
            </TR>
          </THead>
          <TBody>
            {rows.map((r, n) => (
              <TR
                key={n}
                className={rowRoute ? "cursor-pointer" : undefined}
                onClick={
                  rowRoute && navigate ? () => navigate(rowRoute + text(r.id ?? n)) : undefined
                }
              >
                {columns.map((c) => (
                  <TD key={c.key}>
                    {c.key === statusKey ? (
                      <Badge variant={dangerValues.includes(text(r[c.key])) ? "danger" : "default"}>
                        {text(r[c.key])}
                      </Badge>
                    ) : (
                      text(r[c.key])
                    )}
                  </TD>
                ))}
              </TR>
            ))}
          </TBody>
        </Table>
      )}
    </Card>
  );
}

export interface FormField {
  key: string;
  label: string;
  type?: "text" | "email" | "password" | "number" | "textarea" | "select" | "switch" | "checkbox";
  required?: boolean;
  placeholder?: string;
  options?: string[];
}
export interface FormCardSection {
  snippet: "formCard";
  title: string;
  description?: string;
  fields: FormField[];
  submitLabel?: string;
  successMessage?: string;
}
export function FormCard({
  title,
  description,
  fields,
  submitLabel = "Save",
  successMessage = "Saved.",
}: Omit<FormCardSection, "snippet">) {
  const [values, setValues] = React.useState<Record<string, string | boolean>>(() =>
    Object.fromEntries(
      fields.map((f) => [
        f.key,
        f.type === "switch" || f.type === "checkbox"
          ? false
          : f.type === "select"
            ? (f.options?.[0] ?? "")
            : "",
      ]),
    ),
  );
  const [errors, setErrors] = React.useState<Record<string, string>>({});
  const [done, setDone] = React.useState(false);
  const set = (key: string, value: string | boolean) => {
    setValues({ ...values, [key]: value });
    setDone(false);
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const next: Record<string, string> = {};
    for (const f of fields) {
      const v = values[f.key];
      if (f.required && (v === "" || v === false)) next[f.key] = `Enter ${f.label.toLowerCase()}.`;
      else if (f.type === "email" && v && !/^\S+@\S+\.\S+$/.test(String(v)))
        next[f.key] = "Enter a valid email address.";
    }
    setErrors(next);
    setDone(Object.keys(next).length === 0);
  };

  return (
    <Card data-slot="form-card" className="max-w-2xl">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description ? <CardDescription>{description}</CardDescription> : null}
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={submit} noValidate>
          {fields.map((f) => {
            const id = `f-${f.key}`;
            const error = errors[f.key];
            const common = {
              id,
              "aria-invalid": Boolean(error),
              "aria-describedby": error ? `${id}-error` : undefined,
            };
            return (
              <div key={f.key} className="space-y-1">
                {f.type === "switch" || f.type === "checkbox" ? (
                  <label className="flex items-center justify-between gap-2 text-sm">
                    {f.label}
                    {f.type === "switch" ? (
                      <Switch
                        {...common}
                        checked={Boolean(values[f.key])}
                        onChange={(e) => set(f.key, e.target.checked)}
                      />
                    ) : (
                      <Checkbox
                        {...common}
                        checked={Boolean(values[f.key])}
                        onChange={(e) => set(f.key, e.target.checked)}
                      />
                    )}
                  </label>
                ) : (
                  <>
                    <Label htmlFor={id}>{f.label}</Label>
                    {f.type === "textarea" ? (
                      <Textarea
                        {...common}
                        placeholder={f.placeholder}
                        value={String(values[f.key])}
                        onChange={(e) => set(f.key, e.target.value)}
                      />
                    ) : f.type === "select" ? (
                      <Select
                        {...common}
                        value={String(values[f.key])}
                        onChange={(e) => set(f.key, e.target.value)}
                        options={(f.options ?? []).map((o) => ({ value: o, label: o }))}
                      />
                    ) : (
                      <Input
                        {...common}
                        type={f.type ?? "text"}
                        placeholder={f.placeholder}
                        value={String(values[f.key])}
                        onChange={(e) => set(f.key, e.target.value)}
                      />
                    )}
                  </>
                )}
                {error ? (
                  <p id={`${id}-error`} role="alert" className="text-xs text-red-600">
                    {error}
                  </p>
                ) : null}
              </div>
            );
          })}
          <div className="flex items-center gap-3">
            <Button type="submit">{submitLabel}</Button>
            {done ? (
              <span role="status" className="flex items-center gap-1 text-sm">
                <Icons.CheckCircle size={16} /> {successMessage}
              </span>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

export interface CalloutSection {
  snippet: "callout";
  tone?: "info" | "success" | "warning" | "danger";
  title: string;
  text?: string;
  actionLabel?: string;
  actionRoute?: string;
}
export function Callout({
  tone = "info",
  title,
  text: body,
  actionLabel,
  actionRoute,
  navigate,
}: Omit<CalloutSection, "snippet"> & { navigate?: Navigate }) {
  const Icon = tone === "success" ? Icons.CheckCircle : Icons.AlertCircle;
  return (
    <Card
      role={tone === "danger" || tone === "warning" ? "alert" : "status"}
      data-slot="callout"
      data-tone={tone}
    >
      <CardContent className="flex flex-wrap items-center justify-between gap-3 pt-5 text-sm">
        <span className="flex items-start gap-2">
          <Icon size={16} />
          <span>
            <strong>{title}</strong>
            {body ? <> {body}</> : null}
          </span>
        </span>
        {actionLabel ? (
          <Button
            size="sm"
            variant="secondary"
            onClick={actionRoute && navigate ? () => navigate(actionRoute) : undefined}
          >
            {actionLabel}
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}

export interface FeedListSection {
  snippet: "feedList";
  title: string;
  items: { text: string; meta?: string }[];
}
export function FeedList({ title, items }: Omit<FeedListSection, "snippet">) {
  return (
    <Card data-slot="feed">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {items.length === 0 ? (
          <Empty title="No activity yet" description="" />
        ) : (
          <ul className="space-y-2 text-sm">
            {items.map((i, n) => (
              <li key={n} className="flex justify-between gap-3">
                <span>{i.text}</span>
                {i.meta ? <span className="text-slate-500">{i.meta}</span> : null}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

export interface DetailListSection {
  snippet: "detailList";
  title: string;
  items: { label: string; value: string }[];
}
export function DetailList({ title, items }: Omit<DetailListSection, "snippet">) {
  return (
    <Card data-slot="detail-list">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          {items.map((i) => (
            <div key={i.label}>
              <dt className="text-slate-500">{i.label}</dt>
              <dd className="font-medium">{i.value}</dd>
            </div>
          ))}
        </dl>
      </CardContent>
    </Card>
  );
}

export interface CardGridSection {
  snippet: "cardGrid";
  title?: string;
  cards: { title: string; text?: string; meta?: string; badge?: string; route?: string }[];
}
export function CardGrid({
  title,
  cards,
  navigate,
}: Omit<CardGridSection, "snippet"> & { navigate?: Navigate }) {
  return (
    <section data-slot="card-grid" className="space-y-3">
      {title ? (
        <h2 className="text-lg font-semibold" style={{ fontFamily: "var(--brand-font-heading)" }}>
          {title}
        </h2>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map((c) => (
          <Card
            key={c.title}
            className={c.route ? "cursor-pointer" : undefined}
            onClick={c.route && navigate ? () => navigate(c.route as string) : undefined}
          >
            <CardContent className="space-y-2 pt-5">
              <div className="flex items-center justify-between gap-2">
                <p className="font-medium">{c.title}</p>
                {c.badge ? <Badge variant="default">{c.badge}</Badge> : null}
              </div>
              {c.text ? <p className="text-sm text-slate-600">{c.text}</p> : null}
              {c.meta ? <p className="text-xs text-slate-500">{c.meta}</p> : null}
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}

export type Section =
  | StatRowSection
  | DataTableSection
  | FormCardSection
  | CalloutSection
  | FeedListSection
  | DetailListSection
  | CardGridSection;
export type { Cell };

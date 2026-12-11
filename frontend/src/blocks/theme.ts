import { slotTheme } from "./theme-values";
import type { SlotTheme } from "./types";

// Neutral classes, used for a slot that the theme does not style.
const DEFAULTS: SlotTheme = {
  DataTable: {
    root: "w-full space-y-3",
    toolbar: "flex flex-wrap items-center gap-2",
    search:
      "w-64 rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-1.5 text-sm",
    filter:
      "w-40 rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-1.5 text-sm",
    table: "w-full text-left text-sm",
    head: "border-b border-[var(--brand-border)]",
    headCell: "px-3 py-2 font-medium",
    row: "border-b border-[var(--brand-border)] hover:bg-[var(--brand-surface)]",
    cell: "px-3 py-2",
    empty: "p-6 text-center text-sm",
    skeleton: "h-10 animate-pulse rounded-[var(--brand-radius)] bg-[var(--brand-border)]",
    error: "flex items-center gap-2 p-5 text-sm",
    pagination: "flex items-center justify-between text-sm",
    pageButton:
      "rounded-[var(--brand-radius)] border border-[var(--brand-border)] px-3 py-1 text-sm disabled:opacity-50",
  },
  AuthForm: {
    root: "mx-auto w-full max-w-md space-y-4",
    title: "text-xl font-semibold",
    form: "space-y-4",
    field: "space-y-1",
    label: "block text-sm font-medium",
    input:
      "w-full rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-2 text-sm",
    error: "text-xs text-red-600",
    submit:
      "w-full rounded-[var(--brand-radius)] bg-[var(--brand-primary)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50",
    sso: "grid grid-cols-2 gap-2",
    ssoButton:
      "rounded-[var(--brand-radius)] border border-[var(--brand-border)] px-3 py-2 text-sm",
    link: "mr-4 text-sm underline",
    notice: "text-sm",
  },
  DataForm: {
    root: "w-full max-w-2xl space-y-4",
    field: "space-y-1",
    label: "text-sm font-medium",
    input:
      "block w-full rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-2 text-sm",
    select:
      "block w-full rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-2 text-sm",
    textarea:
      "block min-h-24 w-full rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-2 text-sm",
    checkbox: "mr-2 h-4 w-4 align-middle accent-[var(--brand-primary)]",
    error: "text-xs text-red-600",
    actions: "flex items-center gap-3",
    submit:
      "rounded-[var(--brand-radius)] bg-[var(--brand-primary)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50",
    notice: "text-sm",
  },
  DataList: {
    root: "w-full space-y-3",
    search:
      "w-64 rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] px-3 py-1.5 text-sm",
    list: "grid gap-2 data-[layout=cards]:sm:grid-cols-2 data-[layout=cards]:lg:grid-cols-3",
    item: "flex items-start gap-3 rounded-[var(--brand-radius)] border border-[var(--brand-border)] bg-[var(--brand-surface)] p-3 hover:bg-[var(--brand-hover)]",
    image: "h-12 w-12 shrink-0 rounded-[var(--brand-radius)] object-cover",
    itemTitle: "truncate text-sm font-medium",
    itemSubtitle: "truncate text-sm opacity-80",
    itemMeta: "text-xs opacity-60",
    badge: "rounded-full border border-[var(--brand-border)] px-2 py-0.5 text-xs",
    action: "rounded-[var(--brand-radius)] border border-[var(--brand-border)] px-3 py-1 text-sm",
    empty: "p-6 text-center text-sm",
    skeleton: "h-14 animate-pulse rounded-[var(--brand-radius)] bg-[var(--brand-border)]",
    error: "flex items-center gap-2 p-5 text-sm",
  },
};

let current: SlotTheme = slotTheme;

/** The preview calls this with the theme from the design payload. */
export function setSlotTheme(next: SlotTheme | undefined) {
  current = next ?? slotTheme;
}

/** Screen override first, then the design theme, then the default. An override replaces, it does not merge. */
export function slotClass(prefab: string, slot: string, overrides?: Record<string, string>) {
  return overrides?.[slot] ?? current[prefab]?.[slot] ?? DEFAULTS[prefab]?.[slot] ?? "";
}

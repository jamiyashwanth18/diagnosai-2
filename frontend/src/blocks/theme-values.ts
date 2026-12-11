import type { SlotTheme } from "./types";

export const slotTheme: SlotTheme = {
  AuthForm: {
    error: "text-sm text-red-600",
    field: "flex flex-col gap-2",
    form: "mt-10 flex flex-col gap-6",
    input:
      "w-full rounded-full bg-[var(--brand-bg)] px-6 py-3.5 text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    label: "text-sm lowercase text-[var(--brand-fg-muted)]",
    link: "rounded-full text-sm lowercase text-[var(--brand-fg-muted)] underline underline-offset-4 transition hover:text-[var(--brand-accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    notice: "mt-6 text-center text-xs lowercase text-[var(--brand-fg-muted)]",
    root: "mx-auto w-full max-w-md rounded-t-[50%] rounded-b-[var(--brand-radius)] bg-[var(--brand-surface)] px-10 pb-12 pt-20 shadow-sm font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    sso: "mt-8 flex flex-col gap-3",
    ssoButton:
      "w-full rounded-full bg-[var(--brand-primary)]/5 px-6 py-3.5 text-sm lowercase text-[var(--brand-fg)] shadow-sm transition hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    submit:
      "w-full rounded-full bg-[var(--brand-accent)] px-6 py-3.5 text-sm lowercase text-[var(--brand-surface)] shadow-sm transition hover:bg-[var(--brand-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2",
    title:
      "text-center text-3xl italic lowercase text-[var(--brand-fg)] font-[family-name:var(--brand-font-heading)]",
  },
  DataForm: {
    actions: "flex items-center justify-end gap-4 pt-4",
    checkbox:
      "h-5 w-5 rounded-full bg-[var(--brand-bg)] text-[var(--brand-accent)] shadow-sm transition hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    error: "text-sm text-red-600",
    field: "flex flex-col gap-2",
    input:
      "w-full rounded-full bg-[var(--brand-bg)] px-6 py-3.5 text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    label: "text-sm lowercase text-[var(--brand-fg-muted)]",
    notice:
      "rounded-[var(--brand-radius)] bg-[var(--brand-primary)]/5 px-6 py-4 text-xs lowercase text-[var(--brand-fg-muted)]",
    root: "flex w-full flex-col gap-7 rounded-[var(--brand-radius)] bg-[var(--brand-surface)] p-10 shadow-sm font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    select:
      "w-full rounded-full bg-[var(--brand-bg)] px-6 py-3.5 text-sm text-[var(--brand-fg)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    submit:
      "rounded-full bg-[var(--brand-accent)] px-8 py-3.5 text-sm lowercase text-[var(--brand-surface)] shadow-sm transition hover:bg-[var(--brand-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2",
    textarea:
      "min-h-32 w-full rounded-[var(--brand-radius)] bg-[var(--brand-bg)] px-6 py-4 text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
  },
  DataList: {
    action:
      "rounded-full bg-[var(--brand-accent)] px-5 py-2.5 text-xs lowercase text-[var(--brand-surface)] shadow-sm transition hover:bg-[var(--brand-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2",
    badge:
      "rounded-full bg-[var(--brand-primary)]/10 px-4 py-1.5 text-xs lowercase text-[var(--brand-fg)]",
    empty:
      "py-16 text-center italic lowercase text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    error:
      "rounded-[var(--brand-radius)] bg-[var(--brand-primary)]/5 px-6 py-5 text-sm text-red-600",
    image: "h-16 w-16 shrink-0 rounded-full bg-[var(--brand-primary)]/10 object-cover",
    item: "flex cursor-pointer items-center gap-5 rounded-[var(--brand-radius)] bg-[var(--brand-bg)] p-5 shadow-sm transition hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    itemMeta: "ml-auto text-xs lowercase text-[var(--brand-fg-muted)]",
    itemSubtitle: "text-sm lowercase text-[var(--brand-fg-muted)]",
    itemTitle:
      "text-base italic text-[var(--brand-fg)] font-[family-name:var(--brand-font-heading)]",
    list: "mt-6 flex flex-col gap-4",
    root: "w-full rounded-[var(--brand-radius)] bg-[var(--brand-surface)] p-8 shadow-sm font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    search:
      "w-full rounded-full bg-[var(--brand-bg)] px-6 py-3.5 text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    skeleton:
      "h-20 w-full animate-pulse rounded-[var(--brand-radius)] bg-[var(--brand-primary)]/10",
  },
  DataTable: {
    cell: "px-6 py-5 text-[var(--brand-fg)] first:rounded-l-[var(--brand-radius)] last:rounded-r-[var(--brand-radius)]",
    empty:
      "px-6 py-16 text-center italic lowercase text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    error:
      "rounded-[var(--brand-radius)] bg-[var(--brand-primary)]/5 px-6 py-5 text-sm text-red-600",
    filter:
      "rounded-full bg-[var(--brand-bg)] px-5 py-3 text-sm text-[var(--brand-fg)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    head: "bg-[var(--brand-primary)]/5",
    headCell:
      "px-6 py-4 text-xs uppercase tracking-wide text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)] first:rounded-l-full last:rounded-r-full",
    pageButton:
      "rounded-full bg-[var(--brand-bg)] px-5 py-2.5 text-sm text-[var(--brand-fg)] shadow-sm transition hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)] disabled:opacity-40",
    pagination: "flex items-center justify-end gap-3 pt-6",
    root: "w-full rounded-[var(--brand-radius)] bg-[var(--brand-surface)] p-8 shadow-sm font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    row: "bg-[var(--brand-bg)] shadow-sm transition cursor-pointer hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    search:
      "flex-1 min-w-56 rounded-full bg-[var(--brand-bg)] px-6 py-3 text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] shadow-sm outline-none transition hover:bg-[var(--brand-hover)] focus-visible:ring-2 focus-visible:ring-[var(--brand-accent)]",
    skeleton: "h-5 w-full animate-pulse rounded-full bg-[var(--brand-primary)]/10",
    table: "w-full border-separate border-spacing-y-2 text-left text-sm",
    toolbar: "flex flex-wrap items-center gap-4 pb-6",
  },
};

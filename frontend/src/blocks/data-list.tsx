/**
 * Prefab DataList: a list of items as rows or cards, with search, item actions and the
 * loading, empty and error states. It has no look of its own: each part carries a `data-slot`
 * and takes its classes from the slot theme (`./theme`). The list carries `data-layout`, so a
 * theme can style rows and cards apart.
 */
import * as React from "react";

import { slotClass } from "./theme";
import type { BlockState } from "./types";

export type DataListSlot =
  | "root"
  | "search"
  | "list"
  | "item"
  | "image"
  | "itemTitle"
  | "itemSubtitle"
  | "itemMeta"
  | "badge"
  | "action"
  | "empty"
  | "skeleton"
  | "error";

export interface ListItem {
  id: string | number;
  title: string;
  subtitle?: string;
  meta?: string;
  badge?: string;
  /** Image URL, for a product or a person. Shown first in the item. */
  image?: string;
}

export interface ListAction {
  key: string;
  label: string;
}

export interface DataListProps {
  items: ListItem[];
  layout?: "rows" | "cards";
  searchable?: boolean;
  state?: BlockState;
  emptyText?: string;
  onItemClick?: (item: ListItem) => void;
  actions?: ListAction[];
  onAction?: (key: string, item: ListItem) => void;
  classNames?: Partial<Record<DataListSlot, string>>;
}

export function DataList(props: DataListProps) {
  const {
    items,
    layout = "rows",
    searchable = false,
    emptyText = "Nothing here yet",
    onItemClick,
    actions = [],
    onAction,
    classNames,
  } = props;
  const cls = (slot: DataListSlot) => slotClass("DataList", slot, classNames);
  const [retried, setRetried] = React.useState(false);
  const state = props.state === "error" && retried ? "ready" : (props.state ?? "ready");
  const [query, setQuery] = React.useState("");

  const needle = query.trim().toLowerCase();
  const shown = needle
    ? items.filter((i) =>
        [i.title, i.subtitle, i.meta].some((t) => (t ?? "").toLowerCase().includes(needle)),
      )
    : items;

  let body: React.ReactNode;
  if (state === "loading") {
    body = (
      <div aria-busy="true" className="space-y-2">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} data-slot="skeleton" className={cls("skeleton")} />
        ))}
      </div>
    );
  } else if (state === "error") {
    body = (
      <div data-slot="error" role="alert" className={cls("error")}>
        The list did not load.
        <button
          type="button"
          data-slot="action"
          className={cls("action")}
          onClick={() => setRetried(true)}
        >
          Try again
        </button>
      </div>
    );
  } else if (state === "empty" || items.length === 0) {
    body = (
      <div data-slot="empty" className={cls("empty")}>
        {emptyText}
      </div>
    );
  } else if (shown.length === 0) {
    body = (
      <div data-slot="empty" className={cls("empty")}>
        Nothing matches
        <button
          type="button"
          data-slot="action"
          className={cls("action")}
          onClick={() => setQuery("")}
        >
          Clear search
        </button>
      </div>
    );
  } else {
    body = (
      <ul data-slot="list" data-layout={layout} className={cls("list")}>
        {shown.map((item) => (
          <li
            key={item.id}
            data-slot="item"
            className={cls("item")}
            tabIndex={onItemClick ? 0 : undefined}
            onClick={onItemClick ? () => onItemClick(item) : undefined}
            onKeyDown={
              onItemClick
                ? (e) => {
                    if (e.key === "Enter" && e.target === e.currentTarget) onItemClick(item);
                  }
                : undefined
            }
          >
            {/* A plain <img>: this block also runs in the preview and the Vite app, which have no next/image. No eslint-disable here: the Vite app has no Next.js lint rules, and naming one is a lint error there. */}
            {item.image ? (
              <img
                data-slot="image"
                className={cls("image")}
                src={item.image}
                alt=""
                loading="lazy"
              />
            ) : null}
            <div className="min-w-0 flex-1">
              <p data-slot="itemTitle" className={cls("itemTitle")}>
                {item.title}
              </p>
              {item.subtitle ? (
                <p data-slot="itemSubtitle" className={cls("itemSubtitle")}>
                  {item.subtitle}
                </p>
              ) : null}
              {item.meta ? (
                <p data-slot="itemMeta" className={cls("itemMeta")}>
                  {item.meta}
                </p>
              ) : null}
            </div>
            {item.badge ? (
              <span data-slot="badge" className={cls("badge")}>
                {item.badge}
              </span>
            ) : null}
            {actions.map((a) => (
              <button
                key={a.key}
                type="button"
                data-slot="action"
                className={cls("action")}
                aria-label={a.label + " " + item.title}
                onClick={(e) => {
                  e.stopPropagation();
                  onAction?.(a.key, item);
                }}
              >
                {a.label}
              </button>
            ))}
          </li>
        ))}
      </ul>
    );
  }

  return (
    <div data-slot="root" className={cls("root")}>
      {searchable ? (
        <input
          type="search"
          aria-label="Search"
          placeholder="Search"
          data-slot="search"
          className={cls("search")}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      ) : null}
      {body}
    </div>
  );
}

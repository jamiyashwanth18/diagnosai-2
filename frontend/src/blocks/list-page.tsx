/**
 * Block T3: a list. The table is the `DataTable` prefab (search, status filter, sort, row
 * selection, paging, states), so it takes its classes from the design's slot theme like every
 * other screen. This block adds the page header around it. A click on a row opens its detail
 * screen. `navigate` comes from the host: the preview frame passes its own, a generated app
 * passes its router.
 */
import * as React from "react";

import { Icons } from "@/lib/icons";
import { Button } from "@/lib/ui";
import { DataTable } from "./data-table";
import { BlockFrame } from "./skin";
import type { Skin } from "./skin";
import type { BlockState, Column, Navigate, Row } from "./types";

export interface ListPageProps {
  title: string;
  recordNoun?: string;
  newLabel?: string;
  columns: Column[];
  rows: Row[];
  statusKey?: string;
  searchKeys?: string[];
  pageSize?: number;
  detailRoute?: string;
  state?: BlockState;
  skin?: Skin;
  navigate?: Navigate;
}

export function ListPage(props: ListPageProps) {
  const {
    title,
    recordNoun = "records",
    newLabel = "New record",
    columns,
    rows,
    statusKey,
    searchKeys = [],
    pageSize = 5,
    detailRoute,
    state,
    navigate,
  } = props;

  return (
    <BlockFrame skin={props.skin} className="space-y-4 p-6">
      <header data-slot="page-header" className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1
            className="text-2xl font-semibold"
            style={{ fontFamily: "var(--brand-font-heading)" }}
          >
            {title}
          </h1>
          <p className="text-sm text-slate-500">
            {rows.length} {recordNoun}
          </p>
        </div>
        <Button>
          <Icons.Plus size={14} /> {newLabel}
        </Button>
      </header>
      <DataTable
        columns={columns}
        rows={rows}
        searchKeys={searchKeys}
        filterKey={statusKey}
        pageSize={pageSize}
        selectable
        state={state}
        emptyText={`No ${recordNoun} yet`}
        onRowClick={
          detailRoute && navigate ? (r) => navigate(detailRoute + String(r.id ?? "")) : undefined
        }
      />
    </BlockFrame>
  );
}

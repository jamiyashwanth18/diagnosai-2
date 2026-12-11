/**
 * Prefab DataTable: a table of records with search, one filter, column sort, paging and row
 * selection. It handles the loading, empty and error states. It has no look of its own: each
 * part carries a `data-slot` and takes its classes from the slot theme (`./theme`).
 */
import * as React from "react";
import {
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
} from "@tanstack/react-table";
import type { ColumnDef, FilterFn, RowSelectionState, SortingState } from "@tanstack/react-table";

import { slotClass } from "./theme";
import type { BlockState, Column, Row } from "./types";

export type DataTableSlot =
  | "root"
  | "toolbar"
  | "search"
  | "filter"
  | "table"
  | "head"
  | "headCell"
  | "row"
  | "cell"
  | "empty"
  | "skeleton"
  | "error"
  | "pagination"
  | "pageButton";

export interface DataTableProps {
  columns: Column[];
  rows: Row[];
  searchKeys?: string[];
  filterKey?: string;
  pageSize?: number;
  selectable?: boolean;
  state?: BlockState;
  emptyText?: string;
  onRowClick?: (row: Row) => void;
  classNames?: Partial<Record<DataTableSlot, string>>;
}

interface Query {
  text: string;
  value: string;
}

const text = (value: unknown) => String(value ?? "");

export function DataTable(props: DataTableProps) {
  const {
    columns,
    rows,
    searchKeys = [],
    filterKey,
    pageSize = 10,
    selectable = false,
    emptyText = "No records yet",
    onRowClick,
    classNames,
  } = props;
  const cls = (slot: DataTableSlot) => slotClass("DataTable", slot, classNames);
  const [retried, setRetried] = React.useState(false);
  const state = props.state === "error" && retried ? "ready" : (props.state ?? "ready");
  const [query, setQuery] = React.useState<Query>({ text: "", value: "all" });
  const [sorting, setSorting] = React.useState<SortingState>([]);
  const [rowSelection, setRowSelection] = React.useState<RowSelectionState>({});

  const defs = React.useMemo<ColumnDef<Row>[]>(
    () => columns.map((c) => ({ id: c.key, header: c.label, accessorFn: (r: Row) => r[c.key] })),
    [columns],
  );
  const values = React.useMemo(
    () => (filterKey ? [...new Set(rows.map((r) => text(r[filterKey])))] : []),
    [rows, filterKey],
  );
  // One filter function for both the search and the filter; it reads the whole row.
  const matches = React.useCallback<FilterFn<Row>>(
    (row, _id, q: Query) => {
      const needle = q.text.trim().toLowerCase();
      return (
        (q.value === "all" || !filterKey || text(row.original[filterKey]) === q.value) &&
        (!needle || searchKeys.some((k) => text(row.original[k]).toLowerCase().includes(needle)))
      );
    },
    [filterKey, searchKeys],
  );

  const table = useReactTable<Row>({
    data: rows,
    columns: defs,
    state: { sorting, globalFilter: query, rowSelection },
    initialState: { pagination: { pageIndex: 0, pageSize } },
    onSortingChange: setSorting,
    onGlobalFilterChange: setQuery,
    onRowSelectionChange: setRowSelection,
    globalFilterFn: matches,
    getColumnCanGlobalFilter: () => true,
    enableRowSelection: selectable,
    sortDescFirst: false,
    getRowId: (r, i) => (r.id == null ? String(i) : text(r.id)),
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  });

  const filterLabel = columns.find((c) => c.key === filterKey)?.label ?? filterKey;
  const visible = table.getRowModel().rows;
  const pages = Math.max(1, table.getPageCount());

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
          data-slot="pageButton"
          className={cls("pageButton")}
          onClick={() => setRetried(true)}
        >
          Try again
        </button>
      </div>
    );
  } else if (state === "empty" || rows.length === 0) {
    body = (
      <div data-slot="empty" className={cls("empty")}>
        {emptyText}
      </div>
    );
  } else if (table.getFilteredRowModel().rows.length === 0) {
    body = (
      <div data-slot="empty" className={cls("empty")}>
        Nothing matches
        <button
          type="button"
          data-slot="pageButton"
          className={cls("pageButton")}
          onClick={() => setQuery({ text: "", value: "all" })}
        >
          Clear filters
        </button>
      </div>
    );
  } else {
    body = (
      <>
        <table data-slot="table" className={cls("table")}>
          <thead data-slot="head" className={cls("head")}>
            <tr>
              {selectable ? (
                <th data-slot="headCell" className={cls("headCell")}>
                  <span className="sr-only">Select</span>
                </th>
              ) : null}
              {table.getHeaderGroups()[0].headers.map((h) => {
                const dir = h.column.getIsSorted();
                const label = text(h.column.columnDef.header);
                return (
                  <th
                    key={h.id}
                    data-slot="headCell"
                    className={cls("headCell")}
                    aria-sort={dir === "asc" ? "ascending" : dir === "desc" ? "descending" : "none"}
                  >
                    <button
                      type="button"
                      aria-label={"Sort by " + label}
                      onClick={h.column.getToggleSortingHandler()}
                    >
                      {label}
                      {dir === "asc" ? " ▲" : dir === "desc" ? " ▼" : ""}
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {visible.map((r) => (
              <tr
                key={r.id}
                data-slot="row"
                className={cls("row")}
                tabIndex={onRowClick ? 0 : undefined}
                onClick={onRowClick ? () => onRowClick(r.original) : undefined}
                onKeyDown={
                  onRowClick
                    ? (e) => {
                        if (e.key === "Enter") onRowClick(r.original);
                      }
                    : undefined
                }
              >
                {selectable ? (
                  <td data-slot="cell" className={cls("cell")} onClick={(e) => e.stopPropagation()}>
                    <input
                      type="checkbox"
                      aria-label={"Select " + r.id}
                      checked={r.getIsSelected()}
                      onChange={r.getToggleSelectedHandler()}
                    />
                  </td>
                ) : null}
                {r.getVisibleCells().map((c) => (
                  <td key={c.id} data-slot="cell" className={cls("cell")}>
                    {text(c.getValue())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <nav data-slot="pagination" aria-label="Pages" className={cls("pagination")}>
          <span>
            Page {table.getState().pagination.pageIndex + 1} of {pages}
          </span>
          <span>
            <button
              type="button"
              data-slot="pageButton"
              className={cls("pageButton")}
              disabled={!table.getCanPreviousPage()}
              onClick={() => table.previousPage()}
            >
              Previous
            </button>
            <button
              type="button"
              data-slot="pageButton"
              className={cls("pageButton")}
              disabled={!table.getCanNextPage()}
              onClick={() => table.nextPage()}
            >
              Next
            </button>
          </span>
        </nav>
      </>
    );
  }

  return (
    <div data-slot="root" className={cls("root")}>
      {searchKeys.length > 0 || filterKey ? (
        <div data-slot="toolbar" className={cls("toolbar")}>
          {searchKeys.length > 0 ? (
            <input
              type="search"
              aria-label="Search"
              placeholder="Search"
              data-slot="search"
              className={cls("search")}
              value={query.text}
              onChange={(e) => setQuery({ ...query, text: e.target.value })}
            />
          ) : null}
          {filterKey ? (
            <select
              aria-label={"Filter by " + filterLabel}
              data-slot="filter"
              className={cls("filter")}
              value={query.value}
              onChange={(e) => setQuery({ ...query, value: e.target.value })}
            >
              <option value="all">All</option>
              {values.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          ) : null}
        </div>
      ) : null}
      {body}
    </div>
  );
}

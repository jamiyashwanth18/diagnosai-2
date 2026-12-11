/** Shared prop types of the page blocks. The backend models in
 * `backend/app/modules/app_design/application/page_blocks/models.py` are the contract. */
export type Cell = string | number | boolean | null;
export type Row = Record<string, Cell>;
export interface Column {
  key: string;
  label: string;
}
export type BlockState = "ready" | "loading" | "empty" | "error";
export type Navigate = (route: string) => void;
/** Tailwind classes for each named part (slot) of each prefab: `{ DataTable: { row: "..." } }`. */
export type SlotTheme = Record<string, Record<string, string>>;

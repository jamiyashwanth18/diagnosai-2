/**
 * The skin of a block: a few bounded tokens that carry the app's look (its canvas, surfaces,
 * ink, border weight, corners, shadow and density) into a block. The design agent picks them
 * from the look's rules, so a block follows the same look as a screen written as code. A token
 * that is missing falls back to the brand variables the host sets, then to a light default.
 * `BlockFrame` is the root of every block: it turns the tokens into CSS variables and restyles
 * the kit parts inside it, so the blocks and the kit need no colour of their own.
 */
import * as React from "react";

export interface Skin {
  canvas?: string;
  surface?: string;
  text?: string;
  muted?: string;
  border?: string;
  radius?: "none" | "sm" | "md" | "lg" | "xl";
  borderWidth?: "none" | "thin" | "bold";
  shadow?: "none" | "soft" | "lifted";
  density?: "compact" | "comfortable" | "spacious";
}

const RADIUS = { none: "0px", sm: "4px", md: "8px", lg: "14px", xl: "22px" };
const BORDER = { none: "0px", thin: "1px", bold: "2px" };
const SHADOW = {
  none: "none",
  soft: "0 1px 2px rgb(0 0 0 / 0.06)",
  lifted: "0 10px 30px rgb(0 0 0 / 0.14)",
};
const CELL = { compact: "0.25rem", comfortable: "0.625rem", spacious: "1rem" };

// Scoped to the block root. Each rule remaps a kit class to a skin variable.
const SURFACE = "var(--sk-surface, var(--brand-surface, #fff))";
const INK = "var(--sk-text, var(--brand-fg, #0f172a))";
const MUTED = "var(--sk-muted, var(--brand-fg-muted, #64748b))";
const LINE = "var(--sk-border, var(--brand-border, #e2e8f0))";
const WASH = `color-mix(in srgb, ${INK} 7%, ${SURFACE})`;
const CSS = `
[data-skin]{color:${INK}}
[data-skin] .bg-white{background-color:${SURFACE}}
[data-skin] .bg-slate-50,[data-skin] .bg-slate-100,[data-skin] .hover\\:bg-slate-50:hover{background-color:${WASH}}
[data-skin] .bg-slate-200{background-color:color-mix(in srgb, ${INK} 14%, ${SURFACE})}
[data-skin] .border-slate-100,[data-skin] .border-slate-200,[data-skin] .border-slate-300,[data-skin] .divide-slate-100>*+*{border-color:${LINE}}
[data-skin] .text-slate-400,[data-skin] .text-slate-500,[data-skin] .text-slate-600{color:${MUTED}}
[data-skin] .text-slate-700,[data-skin] .text-slate-800,[data-skin] .text-slate-900{color:${INK}}
[data-skin] .border{border-width:var(--sk-bw, 1px)}
[data-skin] .shadow-sm{box-shadow:var(--sk-shadow, 0 1px 2px rgb(0 0 0 / 0.06))}
[data-skin] td,[data-skin] th{padding-top:var(--sk-cell, 0.625rem);padding-bottom:var(--sk-cell, 0.625rem)}
`;

export function BlockFrame({
  skin,
  className,
  children,
}: {
  skin?: Skin;
  className?: string;
  children: React.ReactNode;
}) {
  const s = skin ?? {};
  const vars: Record<string, string> = {};
  if (s.canvas) vars["--sk-canvas"] = s.canvas;
  if (s.surface) vars["--sk-surface"] = s.surface;
  if (s.text) vars["--sk-text"] = s.text;
  if (s.muted) vars["--sk-muted"] = s.muted;
  if (s.border) vars["--sk-border"] = s.border;
  if (s.radius) vars["--brand-radius"] = RADIUS[s.radius];
  if (s.borderWidth) vars["--sk-bw"] = BORDER[s.borderWidth];
  if (s.shadow) vars["--sk-shadow"] = SHADOW[s.shadow];
  if (s.density) vars["--sk-cell"] = CELL[s.density];
  return (
    <div
      data-skin=""
      className={className}
      style={{
        fontFamily: "var(--brand-font-body)",
        ...(s.canvas ? { backgroundColor: s.canvas } : {}),
        ...vars,
      }}
    >
      <style>{CSS}</style>
      {children}
    </div>
  );
}

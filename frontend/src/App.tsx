import { NavLink, Navigate, Route, Routes } from "react-router-dom";

import Start from "@/screens/Start";
import HealthStory from "@/screens/HealthStory";
import Intake from "@/screens/Intake";
import Worklist from "@/screens/Worklist";
import CaseSummary from "@/screens/CaseSummary";
import OdysseyReplay from "@/screens/OdysseyReplay";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "block rounded-[var(--brand-radius)] px-3 py-2 text-sm font-medium transition-colors",
    isActive ? "bg-[var(--brand-hover)] text-[var(--brand-fg)]" : "text-[var(--brand-fg-muted)]",
  ].join(" ");

export default function App() {
  return (
    <div className="flex min-h-screen">
      <aside
        className="w-56 shrink-0 border-r p-4"
        style={{
          backgroundColor: "var(--brand-surface)",
          borderColor: "var(--brand-border)",
        }}
      >
        <p
          className="mb-4 px-3 text-sm font-semibold"
          style={{ fontFamily: "var(--brand-font-heading)" }}
        >
          {"DiagnosAI 2"}
        </p>
        <nav className="flex flex-col gap-1">
          <NavLink to="/start" className={navLinkClass}>
            {"Start a Demo"}
          </NavLink>
          <NavLink to="/health-story" className={navLinkClass}>
            {"Your Health Story"}
          </NavLink>
          <NavLink to="/intake" className={navLinkClass}>
            {"Symptom Intake"}
          </NavLink>
          <NavLink to="/worklist" className={navLinkClass}>
            {"Clinician Worklist"}
          </NavLink>
          <NavLink to="/case-summary" className={navLinkClass}>
            {"Case Summary"}
          </NavLink>
          <NavLink to="/odyssey-replay" className={navLinkClass}>
            {"Odyssey Replay"}
          </NavLink>
        </nav>
      </aside>
      <main className="flex-1 overflow-auto">
        <Routes>
          <Route path="/start" element={<Start />} />
          <Route path="/health-story" element={<HealthStory />} />
          <Route path="/intake" element={<Intake />} />
          <Route path="/worklist" element={<Worklist />} />
          <Route path="/case-summary" element={<CaseSummary />} />
          <Route path="/case-summary/:personaId" element={<CaseSummary />} />
          <Route path="/odyssey-replay" element={<OdysseyReplay />} />
          <Route path="*" element={<Navigate to="/start" replace />} />
        </Routes>
      </main>
    </div>
  );
}

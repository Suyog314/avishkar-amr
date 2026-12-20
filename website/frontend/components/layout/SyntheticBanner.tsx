import React from "react";
import { FlaskConical } from "lucide-react";

/** Shown on every page (Proposal Section 7.1): the model is built from made-up data. */
export function SyntheticBanner() {
  return (
    <div role="note" className="border-b-2 border-amber-400 bg-amber-100">
      <div className="mx-auto flex max-w-7xl items-start gap-3 px-4 py-2.5 text-amber-950 sm:px-6 lg:px-8">
        <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
        <p className="text-xs sm:text-sm">
          <strong className="uppercase tracking-wide">Practice model:</strong> built from made-up
          (synthetic) data. Its estimates have no clinical meaning and must not guide antibiotic
          choice. Final MDR status needs antimicrobial susceptibility testing (AST).
        </p>
      </div>
    </div>
  );
}

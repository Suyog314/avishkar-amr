import React from "react";
import { ShieldAlert } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2.5 text-xs text-slate-600 max-w-3xl">
            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
            <p>
              <strong className="text-slate-800">Research &amp; Demonstration Disclaimer:</strong>{" "}
              This prototype uses machine-learning models trained on synthetic demonstration data
              aligned with CLSI M100 breakpoints. Estimated MDR probabilities and antibiotic
              resistance predictions are not a confirmed diagnosis and must not guide clinical
              treatment until validated on IEC-approved hospital microbiology records.
            </p>
          </div>
          <p className="text-xs text-slate-500 shrink-0">
            AVISHKAR 2026 &middot; Microbiology &amp; Clinical AI
          </p>
        </div>
      </div>
    </footer>
  );
}

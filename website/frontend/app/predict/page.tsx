import React from "react";
import { PredictionForm } from "@/components/prediction-form/PredictionForm";

export default function PredictPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="space-y-1.5">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">
          AVISHKAR 2026 &middot; Clinical Isolate Assessment
        </p>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
          Antimicrobial Resistance Prediction Form
        </h1>
        <p className="text-sm text-slate-600">
          Complete patient, clinical, and bacterial species details to generate live ML-based MDR
          and antibiotic class-wise resistance predictions.
        </p>
      </div>

      <PredictionForm />
    </div>
  );
}

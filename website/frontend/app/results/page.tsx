"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, FlaskConical, LayoutGrid, Printer, Layers } from "lucide-react";
import { Button, Card, cn } from "@/components/ui/primitives";
import { OverallSummaryCard } from "@/components/result-cards/OverallSummaryCard";
import { SpeciesResultCard } from "@/components/result-cards/SpeciesResultCard";
import { RESULTS_STORAGE_KEY } from "@/lib/constants";
import type { PredictionResponse } from "@/types/prediction";

export default function ResultsPage() {
  const [data, setData] = useState<PredictionResponse | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [activeTab, setActiveTab] = useState<number>(0);
  const [viewMode, setViewMode] = useState<"tabs" | "all">("tabs");

  useEffect(() => {
    try {
      const raw = sessionStorage.getItem(RESULTS_STORAGE_KEY);
      if (raw) {
        setData(JSON.parse(raw) as PredictionResponse);
      }
    } catch {
      setData(null);
    } finally {
      setLoaded(true);
    }
  }, []);

  if (!loaded) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-16 text-center text-sm text-slate-500">
        Loading prediction results...
      </div>
    );
  }

  if (!data || !data.predictions_by_species?.length) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <Card className="p-8 text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-navy-50 text-navy-800">
            <FlaskConical className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-bold text-navy-900">
            No Active Prediction Results
          </h1>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            Submit a patient and bacterial isolate assessment through the prediction form to view
            live ML-generated MDR probabilities and antibiotic resistance profiles.
          </p>
          <div className="pt-2">
            <Link
              href="/predict"
              className="inline-flex items-center gap-2 rounded-lg bg-navy-800 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-700"
            >
              Go to Prediction Form
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  const preds = data.predictions_by_species;
  const multipleSpecies = preds.length > 1;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">
            Live ML Inference Dashboard
          </p>
          <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
            Prediction Results
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {multipleSpecies && (
            <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
              <button
                type="button"
                onClick={() => setViewMode("tabs")}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium",
                  viewMode === "tabs"
                    ? "bg-navy-800 text-white"
                    : "text-slate-600 hover:bg-slate-100"
                )}
              >
                <Layers className="h-3.5 w-3.5" />
                By Tab
              </button>
              <button
                type="button"
                onClick={() => setViewMode("all")}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium",
                  viewMode === "all"
                    ? "bg-navy-800 text-white"
                    : "text-slate-600 hover:bg-slate-100"
                )}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
                Show All ({preds.length})
              </button>
            </div>
          )}

          <Button
            type="button"
            variant="outline"
            onClick={() => window.print()}
            className="text-xs py-2 px-3"
          >
            <Printer className="h-3.5 w-3.5" />
            Print Report
          </Button>

          <Link
            href="/predict"
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            New Prediction
          </Link>
        </div>
      </div>

      {/* Patient & Overall Summary */}
      <OverallSummaryCard data={data} />

      {/* Multi-Species Tabs or Stacked Cards */}
      {multipleSpecies && viewMode === "tabs" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {preds.map((sp, idx) => {
              const isMdr = sp.mdr_prediction.predicted_mdr_status === "Yes";
              return (
                <button
                  key={`${sp.bacterial_species}-${idx}`}
                  type="button"
                  onClick={() => setActiveTab(idx)}
                  className={cn(
                    "inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-semibold transition-colors",
                    activeTab === idx
                      ? "border-navy-800 bg-navy-800 text-white shadow-sm"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  )}
                >
                  <span>{sp.display_species_name}</span>
                  <span
                    className={cn(
                      "rounded-full px-2 py-0.5 text-[10px] font-bold",
                      isMdr
                        ? activeTab === idx
                          ? "bg-rose-500 text-white"
                          : "bg-rose-100 text-rose-800"
                        : activeTab === idx
                        ? "bg-teal-500 text-white"
                        : "bg-teal-100 text-teal-800"
                    )}
                  >
                    {sp.mdr_prediction.mdr_percentage.toFixed(1)}%
                  </span>
                </button>
              );
            })}
          </div>

          <SpeciesResultCard result={preds[activeTab] ?? preds[0]} />
        </div>
      )}

      {(!multipleSpecies || viewMode === "all") && (
        <div className="space-y-6">
          {preds.map((sp, idx) => (
            <SpeciesResultCard key={`${sp.bacterial_species}-${idx}`} result={sp} />
          ))}
        </div>
      )}
    </div>
  );
}

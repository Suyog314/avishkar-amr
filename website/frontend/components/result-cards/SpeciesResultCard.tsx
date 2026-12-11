"use client";

import React from "react";
import { AlertTriangle, Info, ShieldCheck, ShieldAlert } from "lucide-react";
import { Badge, Card } from "@/components/ui/primitives";
import { MdrGauge } from "@/components/charts/MdrGauge";
import { ClassResistanceBarChart } from "@/components/charts/ClassResistanceBarChart";
import { AntibioticTables } from "@/components/result-cards/AntibioticTables";
import type { SpeciesPredictionResult } from "@/types/prediction";

interface SpeciesResultCardProps {
  result: SpeciesPredictionResult;
}

export function SpeciesResultCard({ result }: SpeciesResultCardProps) {
  const { mdr_prediction: mdr, organism_metadata: org } = result;
  const isMdr = mdr.predicted_mdr_status === "Yes";

  return (
    <Card className="overflow-hidden">
      {/* Header */}
      <div className="border-b border-slate-200 bg-gradient-to-r from-navy-900 to-navy-800 px-6 py-4 text-white">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-300">
              {org.broad_group} &middot; {org.mdr_tier}
            </p>
            <h3 className="mt-0.5 text-lg font-bold tracking-tight">
              {result.display_species_name}
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
                isMdr
                  ? "bg-rose-500/20 text-rose-100 border border-rose-400/50"
                  : "bg-teal-500/20 text-teal-100 border border-teal-400/50"
              }`}
            >
              {isMdr ? (
                <ShieldAlert className="h-3.5 w-3.5" />
              ) : (
                <ShieldCheck className="h-3.5 w-3.5" />
              )}
              Predicted MDR Status: {mdr.predicted_mdr_status}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-6">
        {org.limited_data && (
          <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
            <div>
              <strong>Limited Data Fallback (Proposal Section 6.5):</strong>{" "}
              <span className="font-medium">{result.bacterial_species}</span> had fewer than 30
              training isolates and is modeled at the{" "}
              <span className="font-semibold">{org.modeled_as}</span> level (n=
              {org.training_isolate_count} isolates).
            </div>
          </div>
        )}

        {result.clsi_panel_note && (
          <div className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-700">
            <Info className="h-4 w-4 shrink-0 text-navy-600 mt-0.5" />
            <p>{result.clsi_panel_note}</p>
          </div>
        )}

        {/* Row 1: MDR Gauge + Class Resistance Bar Chart */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="lg:col-span-4 rounded-xl border border-slate-200 bg-slate-50/60 p-5 flex flex-col justify-between">
            <div>
              <h4 className="text-sm font-semibold text-navy-900">
                A. MDR Risk Estimation
              </h4>
              <p className="text-xs text-slate-500 mt-0.5">
                Probability calibrated from pre-AST predictors
              </p>
            </div>

            <MdrGauge
              percentage={mdr.mdr_percentage}
              status={mdr.predicted_mdr_status}
              riskBand={mdr.exploratory_risk_band}
            />

            <div className="mt-4 grid grid-cols-2 gap-2 border-t border-slate-200 pt-3 text-xs">
              <div>
                <span className="text-slate-500 block">Modeled Level</span>
                <span className="font-semibold text-navy-900">{org.modeled_as}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Training Isolates</span>
                <span className="font-semibold text-navy-900">
                  {org.training_isolate_count}
                </span>
              </div>
            </div>
          </div>

          <div className="lg:col-span-8 rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <h4 className="text-sm font-semibold text-navy-900">
                  C. Antibiotic Class-wise Resistance Percentage
                </h4>
                <p className="text-xs text-slate-500">
                  Mean ML-predicted resistance (%) across CLSI-applicable agents per class
                </p>
              </div>
              <div className="flex items-center gap-2 text-[11px]">
                <Badge variant="danger">&ge;60% High</Badge>
                <Badge variant="warning">45–59% Moderate</Badge>
                <Badge variant="teal">&lt;45% Lower</Badge>
              </div>
            </div>

            <ClassResistanceBarChart data={result.class_wise_resistance_percentage} />
          </div>
        </div>

        {/* Row 2: Detailed Antibiotic Resistance Tables */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-4">
            <h4 className="text-sm font-semibold text-navy-900">
              B. Antibiotic Resistance &amp; Utility Breakdown
            </h4>
            <p className="text-xs text-slate-500">
              Generic antibiotic names grouped by antimicrobial class, integrating ML predictions
              with CLSI M100 intrinsic resistance and specimen-site rules
            </p>
          </div>
          <AntibioticTables prediction={result} />
        </div>
      </div>
    </Card>
  );
}

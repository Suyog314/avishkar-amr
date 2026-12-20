import React from "react";
import { Activity, Building2, Calendar, MapPin, User } from "lucide-react";
import { Badge, Card } from "@/components/ui/primitives";
import type { PredictionResponse } from "@/types/prediction";

export function OverallSummaryCard({ data }: { data: PredictionResponse }) {
  const { patient_inputs: p, predictions_by_species: preds, model_info: m } = data;
  const mdrPositiveCount = preds.filter(
    (s) => s.mdr_prediction.predicted_mdr_status === "Yes"
  ).length;
  const highestRisk = [...preds].sort(
    (a, b) => b.mdr_prediction.mdr_percentage - a.mdr_prediction.mdr_percentage
  )[0];

  return (
    <Card className="p-6 border-navy-200 bg-white">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <Badge variant="navy">{m.model_name}</Badge>
            <Badge variant="teal">v{m.model_version}</Badge>
            <span className="text-xs text-slate-500">{m.clsi_edition}</span>
          </div>
          <h2 className="mt-2 text-lg font-bold text-navy-900">
            Patient &amp; Multi-Isolate Summary
          </h2>
        </div>

        <div className="flex flex-wrap gap-3">
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2 text-center">
            <span className="block text-[11px] text-slate-500">Species Analyzed</span>
            <span className="text-lg font-bold text-navy-900">{preds.length}</span>
          </div>
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-center">
            <span className="block text-[11px] text-rose-700">Predicted MDR+</span>
            <span className="text-lg font-bold text-rose-800">{mdrPositiveCount}</span>
          </div>
          {highestRisk && (
            <div className="rounded-lg border border-teal-200 bg-teal-50 px-3.5 py-2 text-center">
              <span className="block text-[11px] text-teal-800">Peak MDR Risk</span>
              <span className="text-lg font-bold text-teal-900">
                {highestRisk.mdr_prediction.mdr_percentage.toFixed(1)}%
              </span>
            </div>
          )}
        </div>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-3 text-xs text-slate-700 sm:grid-cols-2 lg:grid-cols-5">
        <div className="flex items-center gap-2">
          <User className="h-4 w-4 text-teal-600 shrink-0" />
          <span>
            <strong>Age / Sex:</strong> {p.age_decimal_years.toFixed(1)} yrs &middot; {p.sex}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-teal-600 shrink-0" />
          <span>
            <strong>Dept:</strong> {p.clinical_department}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-teal-600 shrink-0" />
          <span>
            <strong>Setting / Specimen:</strong> {p.patient_setting} &middot; {p.specimen_type}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Calendar className="h-4 w-4 text-teal-600 shrink-0" />
          <span>
            <strong>Admitted:</strong> {p.date_of_admission || "N/A"}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-teal-600 shrink-0" />
          <span className="truncate">
            <strong>Locality:</strong> {p.address_locality_district || "N/A"}
          </span>
        </div>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-slate-100 pt-4 text-xs text-slate-700">
        <span>
          <strong>Model version:</strong> v{m.model_version}
        </span>
        <span>
          <strong>Data period:</strong> {m.data_period}
        </span>
        <span>
          <strong>Isolates behind this estimate:</strong>{" "}
          {m.total_training_isolates.toLocaleString()}
        </span>
        <span className="w-full text-[11px] text-slate-500">
          This is a model estimate, not a confirmed diagnosis. Final MDR status must be established by
          antimicrobial susceptibility testing.
        </span>
      </div>
    </Card>
  );
}

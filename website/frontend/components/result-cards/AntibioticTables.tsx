"use client";

import React, { useState } from "react";
import { Badge, cn } from "@/components/ui/primitives";
import type { SpeciesPredictionResult } from "@/types/prediction";

interface AntibioticTablesProps {
  prediction: SpeciesPredictionResult;
}

type TableTab = "resistant" | "not_useful" | "by_class" | "susceptible";

export function AntibioticTables({ prediction }: AntibioticTablesProps) {
  const [tab, setTab] = useState<TableTab>("resistant");
  const abx = prediction.antibiotic_resistance_prediction;

  const tabs: Array<{ id: TableTab; label: string; count: number }> = [
    {
      id: "resistant",
      label: "Predicted Resistant",
      count: abx.antibiotics_predicted_resistant.length,
    },
    {
      id: "not_useful",
      label: "Predicted Not Useful",
      count: abx.antibiotics_predicted_not_useful.length,
    },
    {
      id: "by_class",
      label: "Grouped by Class",
      count: abx.antibiotics_grouped_by_class.length,
    },
    {
      id: "susceptible",
      label: "Potentially Susceptible",
      count: abx.antibiotics_predicted_susceptible.length,
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors",
              tab === t.id
                ? "bg-navy-800 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            )}
          >
            <span>{t.label}</span>
            <span
              className={cn(
                "rounded-full px-1.5 py-0.5 text-[10px]",
                tab === t.id ? "bg-white/20 text-white" : "bg-white text-slate-700"
              )}
            >
              {t.count}
            </span>
          </button>
        ))}
      </div>

      {tab === "resistant" && (
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          {abx.antibiotics_predicted_resistant.length === 0 ? (
            <p className="p-6 text-center text-xs text-slate-500">
              No CLSI-applicable antibiotics crossed the &ge;50% predicted resistance threshold.
            </p>
          ) : (
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Generic Antibiotic Name</th>
                  <th className="px-4 py-2.5 font-semibold">CLSI Disc Label</th>
                  <th className="px-4 py-2.5 font-semibold">Antibiotic Class</th>
                  <th className="px-4 py-2.5 font-semibold text-right">Predicted Resistance</th>
                  <th className="px-4 py-2.5 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {abx.antibiotics_predicted_resistant.map((item) => (
                  <tr key={item.antibiotic} className="hover:bg-rose-50/30">
                    <td className="px-4 py-2.5 font-medium text-navy-900">
                      {item.generic_name}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">{item.antibiotic}</td>
                    <td className="px-4 py-2.5 text-slate-700">{item.antibiotic_class}</td>
                    <td className="px-4 py-2.5 text-right font-semibold text-rose-700">
                      {item.resistance_percentage.toFixed(1)}%
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge variant="danger">Resistant</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "not_useful" && (
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          {abx.antibiotics_predicted_not_useful.length === 0 ? (
            <p className="p-6 text-center text-xs text-slate-500">
              No antibiotics flagged as not useful for this organism/specimen combination.
            </p>
          ) : (
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Generic Antibiotic Name</th>
                  <th className="px-4 py-2.5 font-semibold">Antibiotic Class</th>
                  <th className="px-4 py-2.5 font-semibold">Reason Flagged Not Useful</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {abx.antibiotics_predicted_not_useful.map((item, idx) => (
                  <tr key={`${item.antibiotic}-${idx}`} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium text-navy-900">
                      {item.generic_name}
                      {item.antibiotic !== item.generic_name && (
                        <span className="ml-1 text-slate-400">({item.antibiotic})</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-slate-700">{item.antibiotic_class}</td>
                    <td className="px-4 py-2.5">
                      <Badge
                        variant={
                          item.reason.startsWith("Predicted resistant")
                            ? "danger"
                            : item.reason.includes("Intrinsic")
                            ? "warning"
                            : "neutral"
                        }
                      >
                        {item.reason}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "by_class" && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {abx.antibiotics_grouped_by_class.length === 0 ? (
            <p className="col-span-full p-6 text-center text-xs text-slate-500 border rounded-lg border-slate-200">
              No CLSI class groups available for this selection.
            </p>
          ) : (
            abx.antibiotics_grouped_by_class.map((grp) => (
              <div
                key={grp.antibiotic_class}
                className="rounded-lg border border-slate-200 bg-slate-50/50 p-3.5"
              >
                <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-2 mb-2.5">
                  <h4 className="text-xs font-bold text-navy-900">
                    {grp.antibiotic_class}
                  </h4>
                  <Badge
                    variant={
                      grp.mean_resistance_percentage >= 50 ? "danger" : "teal"
                    }
                  >
                    {grp.mean_resistance_percentage.toFixed(1)}% mean
                  </Badge>
                </div>
                <ul className="space-y-1.5">
                  {grp.antibiotics.map((a) => (
                    <li
                      key={a.antibiotic}
                      className="flex items-center justify-between text-xs"
                    >
                      <span className="text-slate-800">{a.generic_name}</span>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[11px] text-slate-600">
                          {a.resistance_percentage.toFixed(1)}%
                        </span>
                        <Badge
                          variant={
                            a.predicted_status === "Resistant" ? "danger" : "success"
                          }
                        >
                          {a.predicted_status}
                        </Badge>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "susceptible" && (
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          {abx.antibiotics_predicted_susceptible.length === 0 ? (
            <p className="p-6 text-center text-xs text-slate-500">
              No CLSI-applicable antibiotics were predicted below the resistance threshold.
            </p>
          ) : (
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Generic Antibiotic Name</th>
                  <th className="px-4 py-2.5 font-semibold">Antibiotic Class</th>
                  <th className="px-4 py-2.5 font-semibold text-right">Predicted Resistance</th>
                  <th className="px-4 py-2.5 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {abx.antibiotics_predicted_susceptible.map((item) => (
                  <tr key={item.antibiotic} className="hover:bg-emerald-50/30">
                    <td className="px-4 py-2.5 font-medium text-navy-900">
                      {item.generic_name}
                    </td>
                    <td className="px-4 py-2.5 text-slate-700">{item.antibiotic_class}</td>
                    <td className="px-4 py-2.5 text-right font-semibold text-emerald-700">
                      {item.resistance_percentage.toFixed(1)}%
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge variant="success">Potentially Susceptible</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

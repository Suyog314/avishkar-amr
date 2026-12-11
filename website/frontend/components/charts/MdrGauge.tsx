"use client";

import React from "react";
import {
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
} from "recharts";

interface MdrGaugeProps {
  percentage: number;
  status: "Yes" | "No";
  riskBand: string;
}

export function MdrGauge({ percentage, status, riskBand }: MdrGaugeProps) {
  const clamped = Math.max(0, Math.min(100, percentage));
  const fillColor =
    status === "Yes" || clamped >= 60.5
      ? "#e11d48"
      : clamped >= 15
      ? "#d97706"
      : "#0d9488";

  const data = [{ name: "MDR", value: clamped, fill: fillColor }];

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative h-44 w-56">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            cx="50%"
            cy="78%"
            innerRadius="72%"
            outerRadius="100%"
            barSize={18}
            data={data}
            startAngle={180}
            endAngle={0}
          >
            <PolarAngleAxis
              type="number"
              domain={[0, 100]}
              angleAxisId={0}
              tick={false}
            />
            <RadialBar
              background={{ fill: "#e2e8f0" }}
              dataKey="value"
              cornerRadius={10}
            />
          </RadialBarChart>
        </ResponsiveContainer>

        <div className="pointer-events-none absolute inset-x-0 bottom-4 flex flex-col items-center">
          <span className="text-3xl font-bold tracking-tight text-navy-900">
            {clamped.toFixed(1)}%
          </span>
          <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            MDR Probability
          </span>
        </div>
      </div>

      <div className="mt-1 flex items-center gap-2 text-xs text-slate-600">
        <span>Exploratory Risk Band:</span>
        <span className="font-semibold text-navy-900">{riskBand}</span>
      </div>
    </div>
  );
}

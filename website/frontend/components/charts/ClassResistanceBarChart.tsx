"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ClassResistanceSummary } from "@/types/prediction";

interface ClassResistanceBarChartProps {
  data: ClassResistanceSummary[];
}

export function ClassResistanceBarChart({ data }: ClassResistanceBarChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50 px-4 text-center text-xs text-slate-500">
        No CLSI class-wise resistance breakdown is available for this organism selection.
      </div>
    );
  }

  const chartHeight = Math.max(240, data.length * 36 + 40);

  return (
    <div style={{ width: "100%", height: chartHeight }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 8, right: 24, left: 16, bottom: 8 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
            tick={{ fontSize: 11, fill: "#475569" }}
          />
          <YAxis
            type="category"
            dataKey="antibiotic_class"
            width={185}
            tick={{ fontSize: 11, fill: "#1e293b" }}
          />
          <Tooltip
            formatter={(value: number, _name, props) => {
              const row = props.payload as ClassResistanceSummary;
              return [
                `${value.toFixed(1)}% (${row.predicted_resistant_count}/${row.applicable_antibiotics_count} resistant)`,
                "Mean Class Resistance",
              ];
            }}
            contentStyle={{
              borderRadius: "8px",
              border: "1px solid #cbd5e1",
              fontSize: "12px",
            }}
          />
          <Bar dataKey="resistance_percentage" radius={[0, 6, 6, 0]} barSize={20}>
            {data.map((entry) => {
              const color =
                entry.resistance_percentage >= 60
                  ? "#e11d48"
                  : entry.resistance_percentage >= 45
                  ? "#d97706"
                  : "#0d9488";
              return <Cell key={entry.antibiotic_class} fill={color} />;
            })}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

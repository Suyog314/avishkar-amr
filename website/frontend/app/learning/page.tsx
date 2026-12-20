"use client";

import React, { useEffect, useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui/primitives";
import { fetchBackendMetadata } from "@/lib/api";
import {
  loadRecords,
  recordsToCsv,
  saveRecords,
  summarizeRecords,
  type LocalRecord,
} from "@/lib/records";
import type { BackendMetadata } from "@/types/prediction";

export default function LearningPage() {
  const [meta, setMeta] = useState<BackendMetadata | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [records, setRecords] = useState<LocalRecord[]>([]);

  useEffect(() => {
    setRecords(loadRecords());
    fetchBackendMetadata()
      .then(setMeta)
      .catch((err: Error) => setMetaError(err.message));
  }, []);

  const stats = summarizeRecords(records);
  const tm = meta?.test_metrics;

  const downloadCsv = () => {
    const blob = new Blob([recordsToCsv(records)], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "local_records.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAll = () => {
    if (!window.confirm("Delete all records saved on this device?")) return;
    saveRecords([]);
    setRecords([]);
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="space-y-1.5">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">
          AVISHKAR 2026 &middot; Section 7.4
        </p>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">Learning</h1>
        <p className="text-sm text-slate-600">
          Records used, model version and validation results. Models are refitted in batches, not after
          every record.
        </p>
      </div>

      {metaError && (
        <Card className="p-4 text-xs text-rose-800 border-rose-200 bg-rose-50">
          Could not load model details: {metaError}
        </Card>
      )}

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <Card className="p-6 space-y-4">
          <h2 className="text-base font-semibold text-navy-900">Model</h2>
          <div className="flex flex-wrap gap-2">
            <Badge variant="navy">{meta?.model_name ?? "Loading..."}</Badge>
            {meta && <Badge variant="teal">v{meta.model_version}</Badge>}
            <Badge variant="warning">Practice model</Badge>
          </div>
          <dl className="grid grid-cols-2 gap-y-3 text-xs">
            <dt className="text-slate-500">Data period</dt>
            <dd className="font-semibold text-navy-900">{meta?.data_period ?? "N/A"}</dd>
            <dt className="text-slate-500">Isolates used for training</dt>
            <dd className="font-semibold text-navy-900">
              {meta?.total_clean_isolates?.toLocaleString() ?? "N/A"}
            </dd>
            <dt className="text-slate-500">Records added on this device</dt>
            <dd className="font-semibold text-navy-900">{stats.total}</dd>
          </dl>
        </Card>

        <Card className="p-6 space-y-4">
          <h2 className="text-base font-semibold text-navy-900">Validation (held-out test set)</h2>
          <dl className="grid grid-cols-2 gap-y-3 text-xs">
            <dt className="text-slate-500">AUROC</dt>
            <dd className="font-semibold text-teal-700">{tm ? tm.roc_auc.toFixed(4) : "N/A"}</dd>
            <dt className="text-slate-500">PR-AUC</dt>
            <dd className="font-semibold text-navy-900">{tm ? tm.pr_auc.toFixed(4) : "N/A"}</dd>
            <dt className="text-slate-500">Brier score</dt>
            <dd className="font-semibold text-navy-900">{tm ? tm.brier_score.toFixed(4) : "N/A"}</dd>
            <dt className="text-slate-500">Calibration slope</dt>
            <dd className="font-semibold text-navy-900">{tm ? tm.calibration_slope.toFixed(3) : "N/A"}</dd>
            <dt className="text-slate-500">Test isolates</dt>
            <dd className="font-semibold text-navy-900">{tm ? tm.n_samples.toLocaleString() : "N/A"}</dd>
          </dl>
        </Card>

        <Card className="p-6 space-y-4">
          <h2 className="text-base font-semibold text-navy-900">Records on this device</h2>
          <dl className="grid grid-cols-2 gap-y-3 text-xs">
            <dt className="text-slate-500">Total</dt>
            <dd className="font-semibold text-navy-900">{stats.total}</dd>
            <dt className="text-slate-500">Real records</dt>
            <dd className="font-semibold text-navy-900">{stats.real}</dd>
            <dt className="text-slate-500">Made-up practice records</dt>
            <dd className="font-semibold text-navy-900">{stats.practice}</dd>
            <dt className="text-slate-500">MDR confirmed by AST</dt>
            <dd className="font-semibold text-navy-900">{stats.mdrPct}%</dd>
          </dl>
          <div className="flex flex-wrap gap-2 pt-2">
            <Button type="button" variant="outline" onClick={downloadCsv} disabled={!records.length}>
              <Download className="h-4 w-4" /> Save as CSV
            </Button>
            <Button type="button" variant="outline" onClick={deleteAll} disabled={!records.length}>
              <Trash2 className="h-4 w-4" /> Delete all records
            </Button>
          </div>
        </Card>

        <Card className="p-6 space-y-3">
          <h2 className="text-base font-semibold text-navy-900">Update policy</h2>
          <ul className="list-disc pl-4 text-xs text-slate-600 space-y-1.5">
            <li>Only verified records are added (Section 10).</li>
            <li>The model is refitted and re-validated in batches, not after every record.</li>
            <li>Each version carries a number and date.</li>
            <li>A new version replaces the old only if it passes predefined discrimination and calibration checks.</li>
          </ul>
          <p className="text-[11px] text-amber-800">
            Batch refitting is not yet connected in this prototype. Records shown here are stored on this
            device only and do not change the model.
          </p>
        </Card>
      </div>
    </div>
  );
}

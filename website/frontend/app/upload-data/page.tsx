"use client";

import React, { useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Upload } from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";
import {
  csvToRecords,
  loadRecords,
  saveRecords,
  validateRecord,
  type LocalRecord,
  type RawRecord,
} from "@/lib/records";

export default function UploadDataPage() {
  const [rows, setRows] = useState<RawRecord[]>([]);
  const [missing, setMissing] = useState<string[]>([]);
  const [fileName, setFileName] = useState<string>("");
  const [consent, setConsent] = useState(false);
  const [allPractice, setAllPractice] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  // Rows without a practice_record value take the page-level tick-box setting.
  const checked = useMemo(() => {
    const valid: LocalRecord[] = [];
    const rejected: { row: number; errors: string[] }[] = [];
    rows.forEach((raw, i) => {
      const withDefault: RawRecord = {
        ...raw,
        practice_record: raw.practice_record?.trim() ? raw.practice_record : allPractice ? "Yes" : "No",
      };
      const { record, errors } = validateRecord(withDefault);
      if (record) valid.push(record);
      else rejected.push({ row: i + 2, errors }); // +2: header line and 1-based numbering
    });
    return { valid, rejected };
  }, [rows, allPractice]);

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    setMessage(null);
    if (!file) return;
    const text = await file.text();
    const parsed = csvToRecords(text);
    setFileName(file.name);
    setRows(parsed.rows);
    setMissing(parsed.missingColumns);
  };

  const handleSave = () => {
    if (!consent) {
      setMessage("Tick the permission box first.");
      return;
    }
    if (checked.valid.length === 0) {
      setMessage("No valid rows to save.");
      return;
    }
    const existing = loadRecords();
    saveRecords([...existing, ...checked.valid]);
    setMessage(
      `Saved ${checked.valid.length} records on this device. Total records: ${existing.length + checked.valid.length}.`
    );
    setRows([]);
    setFileName("");
    setMissing([]);
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="space-y-1.5">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">
          AVISHKAR 2026 &middot; Section 7.3
        </p>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">Upload Data</h1>
        <p className="text-sm text-slate-600">
          Upload CSV records in the same format as the Add Result form. Records stay on this device.
        </p>
      </div>

      <Card className="p-6 space-y-5">
        <label className="flex items-start gap-2.5 text-xs text-slate-700">
          <input type="checkbox" className="mt-0.5" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          <span>
            I have permission (ethics committee or institution) to use these records, and they contain
            no names or ID numbers.
          </span>
        </label>

        <label className="flex items-start gap-2.5 text-xs text-slate-700">
          <input type="checkbox" className="mt-0.5" checked={allPractice} onChange={(e) => setAllPractice(e.target.checked)} />
          <span>
            Mark rows without a <code>practice_record</code> value as made-up practice records.
          </span>
        </label>

        <div>
          <input
            type="file"
            accept=".csv,text/csv"
            onChange={handleFile}
            className="block w-full text-xs text-slate-700 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-2 file:text-xs file:font-medium hover:file:bg-slate-50"
          />
          <p className="mt-2 text-[11px] text-slate-500">
            Required columns: patient_code, admission_code, sample_date, age_years, sex,
            clinical_department, patient_setting, specimen_type, bacterial_species,
            mdr_confirmed_by_ast. Optional: study_id, practice_record (Yes/No).
          </p>
        </div>
      </Card>

      {missing.length > 0 && (
        <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <p className="text-xs">Missing required columns in {fileName}: {missing.join(", ")}</p>
        </div>
      )}

      {rows.length > 0 && missing.length === 0 && (
        <Card className="p-6 space-y-4">
          <div className="flex flex-wrap gap-3 text-xs">
            <span className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              File: <strong>{fileName}</strong>
            </span>
            <span className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-teal-900">
              Valid rows: <strong>{checked.valid.length}</strong>
            </span>
            <span className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-rose-800">
              Rejected rows: <strong>{checked.rejected.length}</strong>
            </span>
          </div>

          {checked.rejected.length > 0 && (
            <div className="max-h-48 overflow-y-auto rounded-lg border border-slate-200 p-3 text-xs text-slate-700">
              {checked.rejected.slice(0, 100).map((r) => (
                <p key={r.row}>
                  Line {r.row}: {r.errors.join("; ")}
                </p>
              ))}
            </div>
          )}

          <Button type="button" variant="primary" onClick={handleSave} disabled={!consent || checked.valid.length === 0}>
            Save {checked.valid.length} valid records
          </Button>
        </Card>
      )}

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {!rows.length && (
        <p className="flex items-center gap-2 text-xs text-slate-500">
          <Upload className="h-3.5 w-3.5" /> Choose a CSV file to check its rows before saving.
        </p>
      )}
    </div>
  );
}

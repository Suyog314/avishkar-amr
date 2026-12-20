"use client";

import React, { useState } from "react";
import { AlertCircle, CheckCircle2, Save } from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";
import { Field, inputClass, SpeciesOptions } from "@/components/ui/form";
import {
  DEPARTMENT_OPTIONS,
  PATIENT_SETTING_OPTIONS,
  SEX_OPTIONS,
  SPECIMEN_OPTIONS,
} from "@/lib/constants";
import { loadRecords, saveRecords, validateRecord, type RawRecord } from "@/lib/records";

const blankForm = (sampleDate = new Date().toISOString().slice(0, 10)): RawRecord => ({
  study_id: "",
  patient_code: "",
  admission_code: "",
  sample_date: sampleDate,
  age_years: "",
  sex: "",
  clinical_department: "",
  patient_setting: "",
  specimen_type: "",
  bacterial_species: "",
  mdr_confirmed_by_ast: "",
  practice_record: "No",
});

export default function AddResultPage() {
  const [form, setForm] = useState<RawRecord>(blankForm);
  const [errors, setErrors] = useState<string[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const setField =
    (key: keyof RawRecord) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }));

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const { record, errors: errs } = validateRecord(form);
    if (!record) {
      setErrors(errs);
      setMessage(null);
      return;
    }
    const existing = loadRecords();
    saveRecords([...existing, record]);
    setErrors([]);
    setMessage(`Record saved on this device. Total records: ${existing.length + 1}.`);
    setForm(blankForm(form.sample_date));
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="space-y-1.5">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">
          AVISHKAR 2026 &middot; Section 7.3
        </p>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
          Add Confirmed Result
        </h1>
        <p className="text-sm text-slate-600">
          Add an isolate after AST has confirmed MDR status. Enter codes only, never names or
          hospital numbers.
        </p>
      </div>

      {errors.length > 0 && (
        <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <ul className="list-disc pl-4 text-xs space-y-0.5">
            {errors.map((err) => (
              <li key={err}>{err}</li>
            ))}
          </ul>
        </div>
      )}

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      <form onSubmit={handleSave} noValidate className="space-y-6">
        <Card className="p-6 space-y-5">
          <h2 className="text-base font-semibold text-navy-900">Identifiers (codes only)</h2>
          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            <Field label="Study ID (optional)">
              <input className={inputClass} value={form.study_id} onChange={setField("study_id")} />
            </Field>
            <Field label="Patient code *">
              <input className={inputClass} value={form.patient_code} onChange={setField("patient_code")} />
            </Field>
            <Field label="Admission or visit code *">
              <input className={inputClass} value={form.admission_code} onChange={setField("admission_code")} />
            </Field>
            <Field label="Sample date *" className="md:col-span-3">
              <input type="date" className={inputClass} value={form.sample_date} onChange={setField("sample_date")} />
            </Field>
          </div>
        </Card>

        <Card className="p-6 space-y-5">
          <h2 className="text-base font-semibold text-navy-900">Six predictors</h2>
          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            <Field label="Age (years) *">
              <input type="number" min={0} max={120} className={inputClass} value={form.age_years} onChange={setField("age_years")} />
            </Field>
            <Field label="Sex *">
              <select className={inputClass} value={form.sex} onChange={setField("sex")}>
                <option value="">Select...</option>
                {SEX_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Clinical department *">
              <select className={inputClass} value={form.clinical_department} onChange={setField("clinical_department")}>
                <option value="">Select...</option>
                {DEPARTMENT_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Inpatient or outpatient *">
              <select className={inputClass} value={form.patient_setting} onChange={setField("patient_setting")}>
                <option value="">Select...</option>
                {PATIENT_SETTING_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Specimen type *">
              <select className={inputClass} value={form.specimen_type} onChange={setField("specimen_type")}>
                <option value="">Select...</option>
                {SPECIMEN_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Bacterial species *">
              <select className={inputClass} value={form.bacterial_species} onChange={setField("bacterial_species")}>
                <SpeciesOptions />
              </select>
            </Field>
          </div>
        </Card>

        <Card className="p-6 space-y-5">
          <h2 className="text-base font-semibold text-navy-900">AST outcome</h2>
          <Field
            label="MDR confirmed by AST *"
            hint="Enter the status from the AST report (Section 5.11 definition)."
          >
            <select className={inputClass} value={form.mdr_confirmed_by_ast} onChange={setField("mdr_confirmed_by_ast")}>
              <option value="">Select...</option>
              <option value="Yes">Yes (MDR)</option>
              <option value="No">No</option>
            </select>
          </Field>
          <label className="flex items-start gap-2.5 text-xs text-slate-700">
            <input
              type="checkbox"
              className="mt-0.5"
              checked={form.practice_record === "Yes"}
              onChange={(e) => setForm((f) => ({ ...f, practice_record: e.target.checked ? "Yes" : "No" }))}
            />
            <span>This is a made-up practice record (excluded from any real analysis).</span>
          </label>
        </Card>

        <div className="flex justify-end">
          <Button type="submit" variant="primary">
            <Save className="h-4 w-4" />
            Save record
          </Button>
        </div>
      </form>
    </div>
  );
}

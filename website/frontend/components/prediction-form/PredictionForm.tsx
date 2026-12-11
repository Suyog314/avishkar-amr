"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  Loader2,
  Microscope,
  Send,
  Stethoscope,
  UserRound,
} from "lucide-react";
import { Button, Card, cn } from "@/components/ui/primitives";
import { SpeciesMultiSelect } from "@/components/prediction-form/SpeciesMultiSelect";
import { fetchBackendMetadata, submitPrediction } from "@/lib/api";
import {
  DEPARTMENT_OPTIONS,
  PATIENT_SETTING_OPTIONS,
  RESULTS_STORAGE_KEY,
  SEX_OPTIONS,
  SPECIES_GROUPS,
  SPECIMEN_OPTIONS,
} from "@/lib/constants";
import type { BackendMetadata } from "@/types/prediction";

interface FormErrors {
  age?: string;
  sex?: string;
  date_of_admission?: string;
  address_locality_district?: string;
  clinical_department?: string;
  patient_setting?: string;
  specimen_type?: string;
  bacterial_species?: string;
  other_species_name?: string;
}

export function PredictionForm() {
  const router = useRouter();
  const [metadata, setMetadata] = useState<BackendMetadata | null>(null);

  const [ageYears, setAgeYears] = useState<string>("45");
  const [ageMonths, setAgeMonths] = useState<string>("0");
  const [ageDays, setAgeDays] = useState<string>("0");
  const [sex, setSex] = useState<string>("");
  const [dateOfAdmission, setDateOfAdmission] = useState<string>(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [addressLocality, setAddressLocality] = useState<string>("");
  const [clinicalDepartment, setClinicalDepartment] = useState<string>("");
  const [patientSetting, setPatientSetting] = useState<string>("");
  const [specimenType, setSpecimenType] = useState<string>("");
  const [selectedSpecies, setSelectedSpecies] = useState<string[]>([]);
  const [otherSpeciesName, setOtherSpeciesName] = useState<string>("");

  const [errors, setErrors] = useState<FormErrors>({});
  const [apiError, setApiError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchBackendMetadata()
      .then((meta) => setMetadata(meta))
      .catch(() => {
        // Fallback static proposal options remain available if metadata endpoint is warming up
      });
  }, []);

  const sexOptions = metadata?.form_options?.sex ?? SEX_OPTIONS;
  const deptOptions = metadata?.form_options?.clinical_department ?? DEPARTMENT_OPTIONS;
  const settingOptions = metadata?.form_options?.patient_setting ?? PATIENT_SETTING_OPTIONS;
  const specimenOptions = metadata?.form_options?.specimen_type ?? SPECIMEN_OPTIONS;
  const groupedSpecies = metadata?.species_grouped ?? SPECIES_GROUPS;

  const validate = (): boolean => {
    const next: FormErrors = {};

    const yr = Number(ageYears);
    const mo = Number(ageMonths || "0");
    const dy = Number(ageDays || "0");
    if (
      ageYears.trim() === "" ||
      Number.isNaN(yr) ||
      !Number.isInteger(yr) ||
      yr < 0 ||
      yr > 120 ||
      Number.isNaN(mo) ||
      !Number.isInteger(mo) ||
      mo < 0 ||
      mo > 11 ||
      Number.isNaN(dy) ||
      !Number.isInteger(dy) ||
      dy < 0 ||
      dy > 30
    ) {
      next.age =
        "Enter valid whole numbers: Years (0–120), Months (0–11), and Days (0–30).";
    }

    if (!sex) next.sex = "Please select patient sex.";

    if (!dateOfAdmission) {
      next.date_of_admission = "Date of admission is required.";
    } else {
      const parsed = new Date(dateOfAdmission);
      const maxDate = new Date();
      maxDate.setDate(maxDate.getDate() + 1);
      if (Number.isNaN(parsed.getTime()) || parsed < new Date("1950-01-01") || parsed > maxDate) {
        next.date_of_admission = "Enter a valid admission date (not in the future).";
      }
    }

    if (addressLocality.trim().length < 2) {
      next.address_locality_district = "Please enter address, locality, or district.";
    }
    if (!clinicalDepartment) {
      next.clinical_department = "Please select a clinical department / ward.";
    }
    if (!patientSetting) {
      next.patient_setting = "Please select IPD or OPD setting.";
    }
    if (!specimenType) {
      next.specimen_type = "Please select a specimen type.";
    }
    if (selectedSpecies.length === 0) {
      next.bacterial_species = "Select at least one bacterial species.";
    }
    if (selectedSpecies.includes("Other") && !otherSpeciesName.trim()) {
      next.other_species_name =
        "Please specify the bacterial species name when 'Other' is selected.";
    }

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleLoadExample = () => {
    setAgeYears("64");
    setAgeMonths("0");
    setAgeDays("0");
    setSex("Male");
    setDateOfAdmission("2025-09-14");
    setAddressLocality("Kumbhari, Solapur, Maharashtra");
    setClinicalDepartment("Intensive Care Unit (ICU)");
    setPatientSetting("Inpatient (IPD)");
    setSpecimenType("Sputum / Respiratory");
    setSelectedSpecies([
      "Acinetobacter baumannii complex",
      "Klebsiella pneumoniae",
    ]);
    setOtherSpeciesName("");
    setErrors({});
    setApiError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;
    setApiError(null);

    if (!validate()) return;

    setIsSubmitting(true);
    try {
      const result = await submitPrediction({
        bacterial_species: selectedSpecies,
        other_species_name: selectedSpecies.includes("Other")
          ? otherSpeciesName.trim()
          : null,
        age_years: Number(ageYears),
        age_months: Number(ageMonths || "0"),
        age_days: Number(ageDays || "0"),
        sex,
        date_of_admission: dateOfAdmission,
        address_locality_district: addressLocality.trim(),
        clinical_department: clinicalDepartment,
        specimen_type: specimenType,
        patient_setting: patientSetting,
      });

      sessionStorage.setItem(RESULTS_STORAGE_KEY, JSON.stringify(result));
      router.push("/results");
    } catch (err) {
      setApiError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the ML prediction API."
      );
      setIsSubmitting(false);
    }
  };

  const inputClass = (hasError?: string) =>
    cn(
      "mt-1.5 w-full rounded-lg border bg-white px-3.5 py-2.5 text-sm text-slate-900 transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500/30",
      hasError
        ? "border-rose-400 focus:border-rose-500"
        : "border-slate-300 hover:border-slate-400 focus:border-teal-600"
    );

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200 bg-teal-50/70 px-4 py-3">
        <p className="text-xs text-teal-900">
          Enter routinely available demographic, clinical, and preliminary bacterial identification
          details before final AST results.
        </p>
        <Button type="button" variant="outline" onClick={handleLoadExample} className="text-xs py-1.5 px-3">
          Load Sample ICU Case
        </Button>
      </div>

      {apiError && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
        >
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <div>
            <p className="font-semibold">Prediction Request Error</p>
            <p className="mt-0.5 text-xs">{apiError}</p>
          </div>
        </div>
      )}

      {/* Section 1: Patient Information */}
      <Card className="p-6">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-4 mb-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-50 text-navy-800">
            <UserRound className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-navy-900">
              1. Patient Information
            </h2>
            <p className="text-xs text-slate-500">
              Age (years, months, days for neonatal sensitivity), sex, admission date, and locality
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Age (Years / Months / Days) <span className="text-rose-600">*</span>
            </label>
            <div className="mt-1.5 grid grid-cols-3 gap-2.5">
              <div>
                <input
                  type="number"
                  min={0}
                  max={120}
                  value={ageYears}
                  onChange={(e) => setAgeYears(e.target.value)}
                  placeholder="Years"
                  aria-label="Age in years"
                  className={cn(
                    "w-full rounded-lg border bg-white px-3 py-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500/30",
                    errors.age ? "border-rose-400" : "border-slate-300 focus:border-teal-600"
                  )}
                />
                <span className="mt-1 block text-[11px] text-slate-500">Years (0–120)</span>
              </div>
              <div>
                <input
                  type="number"
                  min={0}
                  max={11}
                  value={ageMonths}
                  onChange={(e) => setAgeMonths(e.target.value)}
                  placeholder="Months"
                  aria-label="Age in months"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
                />
                <span className="mt-1 block text-[11px] text-slate-500">Months (0–11)</span>
              </div>
              <div>
                <input
                  type="number"
                  min={0}
                  max={30}
                  value={ageDays}
                  onChange={(e) => setAgeDays(e.target.value)}
                  placeholder="Days"
                  aria-label="Age in days"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
                />
                <span className="mt-1 block text-[11px] text-slate-500">Days (0–30)</span>
              </div>
            </div>
            {errors.age && <p className="mt-1 text-xs font-medium text-rose-600">{errors.age}</p>}
          </div>

          <div>
            <label htmlFor="sex" className="block text-xs font-semibold text-slate-700">
              Sex <span className="text-rose-600">*</span>
            </label>
            <select
              id="sex"
              value={sex}
              onChange={(e) => setSex(e.target.value)}
              className={inputClass(errors.sex)}
            >
              <option value="">Select sex...</option>
              {sexOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
            {errors.sex && <p className="mt-1 text-xs font-medium text-rose-600">{errors.sex}</p>}
          </div>

          <div>
            <label htmlFor="date_of_admission" className="block text-xs font-semibold text-slate-700">
              Date of Admission <span className="text-rose-600">*</span>
            </label>
            <input
              id="date_of_admission"
              type="date"
              value={dateOfAdmission}
              onChange={(e) => setDateOfAdmission(e.target.value)}
              className={inputClass(errors.date_of_admission)}
            />
            {errors.date_of_admission && (
              <p className="mt-1 text-xs font-medium text-rose-600">{errors.date_of_admission}</p>
            )}
          </div>

          <div>
            <label htmlFor="address_locality" className="block text-xs font-semibold text-slate-700">
              Address / Locality / District <span className="text-rose-600">*</span>
            </label>
            <input
              id="address_locality"
              type="text"
              value={addressLocality}
              onChange={(e) => setAddressLocality(e.target.value)}
              placeholder="e.g., Kumbhari, Solapur, Maharashtra"
              className={inputClass(errors.address_locality_district)}
            />
            {errors.address_locality_district && (
              <p className="mt-1 text-xs font-medium text-rose-600">
                {errors.address_locality_district}
              </p>
            )}
          </div>
        </div>
      </Card>

      {/* Section 2: Clinical Information */}
      <Card className="p-6">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-4 mb-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
            <Stethoscope className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-navy-900">
              2. Clinical Information
            </h2>
            <p className="text-xs text-slate-500">
              Hospital department/ward, inpatient vs outpatient setting, and specimen source
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
          <div>
            <label htmlFor="clinical_department" className="block text-xs font-semibold text-slate-700">
              Clinical Department / Ward <span className="text-rose-600">*</span>
            </label>
            <select
              id="clinical_department"
              value={clinicalDepartment}
              onChange={(e) => setClinicalDepartment(e.target.value)}
              className={inputClass(errors.clinical_department)}
            >
              <option value="">Select department...</option>
              {deptOptions.map((dept) => (
                <option key={dept} value={dept}>
                  {dept}
                </option>
              ))}
            </select>
            {errors.clinical_department && (
              <p className="mt-1 text-xs font-medium text-rose-600">
                {errors.clinical_department}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="patient_setting" className="block text-xs font-semibold text-slate-700">
              Patient Setting (IPD / OPD) <span className="text-rose-600">*</span>
            </label>
            <select
              id="patient_setting"
              value={patientSetting}
              onChange={(e) => setPatientSetting(e.target.value)}
              className={inputClass(errors.patient_setting)}
            >
              <option value="">Select setting...</option>
              {settingOptions.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {errors.patient_setting && (
              <p className="mt-1 text-xs font-medium text-rose-600">{errors.patient_setting}</p>
            )}
          </div>

          <div>
            <label htmlFor="specimen_type" className="block text-xs font-semibold text-slate-700">
              Specimen Type <span className="text-rose-600">*</span>
            </label>
            <select
              id="specimen_type"
              value={specimenType}
              onChange={(e) => setSpecimenType(e.target.value)}
              className={inputClass(errors.specimen_type)}
            >
              <option value="">Select specimen...</option>
              {specimenOptions.map((sp) => (
                <option key={sp} value={sp}>
                  {sp}
                </option>
              ))}
            </select>
            {errors.specimen_type && (
              <p className="mt-1 text-xs font-medium text-rose-600">{errors.specimen_type}</p>
            )}
          </div>
        </div>
      </Card>

      {/* Section 3: Microbiological Information */}
      <Card className="p-6">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-4 mb-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-50 text-navy-800">
            <Microscope className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-navy-900">
              3. Microbiological Information
            </h2>
            <p className="text-xs text-slate-500">
              Select one or more isolated bacterial species (Proposal Section 5.5). Separate
              predictions will be generated for each organism.
            </p>
          </div>
        </div>

        <SpeciesMultiSelect
          groupedSpecies={groupedSpecies}
          selected={selectedSpecies}
          onChange={setSelectedSpecies}
          otherSpeciesName={otherSpeciesName}
          onOtherSpeciesNameChange={setOtherSpeciesName}
          error={errors.bacterial_species}
          otherError={errors.other_species_name}
        />
      </Card>

      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
        <p className="text-xs text-slate-500">
          Predictions are computed live by the serialized AVISHKAR 2026 ML inference pipeline.
        </p>
        <Button
          type="submit"
          variant="primary"
          disabled={isSubmitting}
          className="w-full sm:w-auto px-7 py-3 text-sm font-semibold shadow-sm"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Running ML Prediction...
            </>
          ) : (
            <>
              <Send className="h-4 w-4" />
              Generate AMR Prediction
            </>
          )}
        </Button>
      </div>
    </form>
  );
}

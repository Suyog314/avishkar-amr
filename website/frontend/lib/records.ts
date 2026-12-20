import {
  DEPARTMENT_OPTIONS,
  PATIENT_SETTING_OPTIONS,
  SEX_OPTIONS,
  SPECIES_GROUPS,
  SPECIMEN_OPTIONS,
} from "@/lib/constants";

// Records stay in this browser (Proposal Section 7.3). Nothing is sent to the server.
export const RECORDS_STORAGE_KEY = "avishkar_2026_local_records";

export const RECORD_COLUMNS = [
  "study_id",
  "patient_code",
  "admission_code",
  "sample_date",
  "age_years",
  "sex",
  "clinical_department",
  "patient_setting",
  "specimen_type",
  "bacterial_species",
  "mdr_confirmed_by_ast",
  "practice_record",
] as const;

export type RecordColumn = (typeof RECORD_COLUMNS)[number];
export type RawRecord = Partial<Record<RecordColumn, string>>;

export interface LocalRecord {
  study_id: string;
  patient_code: string;
  admission_code: string;
  sample_date: string;
  age_years: number;
  sex: string;
  clinical_department: string;
  patient_setting: string;
  specimen_type: string;
  bacterial_species: string;
  mdr_confirmed_by_ast: "Yes" | "No";
  practice_record: "Yes" | "No";
  saved_at: string;
}

const REQUIRED_UPLOAD_COLUMNS: RecordColumn[] = RECORD_COLUMNS.filter(
  (c) => c !== "study_id" && c !== "practice_record"
);
const ALL_SPECIES = Object.values(SPECIES_GROUPS).flat();
const CODE_PATTERN = /^[A-Za-z0-9_-]{2,40}$/;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

function toYesNo(value: string): "Yes" | "No" | null {
  const v = value.trim().toLowerCase();
  if (["yes", "y", "1", "true"].includes(v)) return "Yes";
  if (["no", "n", "0", "false"].includes(v)) return "No";
  return null;
}

/** Validates one record. Codes only: anything that is not a code pattern is rejected. */
export function validateRecord(raw: RawRecord): { record: LocalRecord | null; errors: string[] } {
  const errors: string[] = [];
  const get = (k: RecordColumn) => (raw[k] ?? "").trim();
  const checkOption = (label: string, value: string, options: string[]) => {
    if (!options.includes(value)) errors.push(`${label}: choose a valid option`);
  };

  const studyId = get("study_id");
  if (studyId && !CODE_PATTERN.test(studyId)) errors.push("Study ID must be a code (letters, digits, - or _)");
  const patient = get("patient_code");
  if (!CODE_PATTERN.test(patient)) errors.push("Patient code is required (code only, no names)");
  const admission = get("admission_code");
  if (!CODE_PATTERN.test(admission)) errors.push("Admission or visit code is required (code only)");

  const date = get("sample_date");
  const today = new Date().toISOString().slice(0, 10);
  if (!DATE_PATTERN.test(date) || Number.isNaN(Date.parse(date)) || date > today) {
    errors.push("Sample date must be a valid date that is not in the future");
  }

  const ageText = get("age_years");
  const age = Number(ageText);
  if (ageText === "" || !Number.isInteger(age) || age < 0 || age > 120) {
    errors.push("Age (years) must be a whole number from 0 to 120");
  }

  checkOption("Sex", get("sex"), SEX_OPTIONS);
  checkOption("Clinical department", get("clinical_department"), DEPARTMENT_OPTIONS);
  checkOption("Inpatient or outpatient", get("patient_setting"), PATIENT_SETTING_OPTIONS);
  checkOption("Specimen type", get("specimen_type"), SPECIMEN_OPTIONS);
  checkOption("Bacterial species", get("bacterial_species"), ALL_SPECIES);

  const mdr = toYesNo(get("mdr_confirmed_by_ast"));
  if (!mdr) errors.push("MDR confirmed by AST must be Yes or No");

  const practiceRaw = get("practice_record");
  const practice = practiceRaw === "" ? "No" : toYesNo(practiceRaw);
  if (!practice) errors.push("Practice record must be Yes or No");

  if (errors.length || !mdr || !practice) return { record: null, errors };

  return {
    record: {
      study_id: studyId,
      patient_code: patient,
      admission_code: admission,
      sample_date: date,
      age_years: age,
      sex: get("sex"),
      clinical_department: get("clinical_department"),
      patient_setting: get("patient_setting"),
      specimen_type: get("specimen_type"),
      bacterial_species: get("bacterial_species"),
      mdr_confirmed_by_ast: mdr,
      practice_record: practice,
      saved_at: new Date().toISOString(),
    },
    errors: [],
  };
}

/** Minimal CSV parser with quoted-field support. */
export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (inQuotes) {
      if (c === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        field += c;
      }
    } else if (c === '"') {
      inQuotes = true;
    } else if (c === ",") {
      row.push(field);
      field = "";
    } else if (c === "\n" || c === "\r") {
      if (c === "\r" && text[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += c;
    }
  }
  if (field !== "" || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((r) => r.some((v) => v.trim() !== ""));
}

/** Reads a CSV in the data-sheet format. Returns the rows and any missing required columns. */
export function csvToRecords(text: string): { rows: RawRecord[]; missingColumns: string[] } {
  const [header, ...body] = parseCsv(text.replace(/^﻿/, ""));
  if (!header) return { rows: [], missingColumns: REQUIRED_UPLOAD_COLUMNS.map(String) };
  const names = header.map((h) => h.trim().toLowerCase());
  const missingColumns = REQUIRED_UPLOAD_COLUMNS.filter((c) => !names.includes(c));
  const rows = body.map((cells) => {
    const r: RawRecord = {};
    names.forEach((name, i) => {
      if ((RECORD_COLUMNS as readonly string[]).includes(name)) {
        r[name as RecordColumn] = cells[i] ?? "";
      }
    });
    return r;
  });
  return { rows, missingColumns };
}

export function loadRecords(): LocalRecord[] {
  try {
    const raw = localStorage.getItem(RECORDS_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as LocalRecord[]) : [];
  } catch {
    return [];
  }
}

export function saveRecords(records: LocalRecord[]): void {
  localStorage.setItem(RECORDS_STORAGE_KEY, JSON.stringify(records));
}

export function summarizeRecords(records: LocalRecord[]) {
  const total = records.length;
  const practice = records.filter((r) => r.practice_record === "Yes").length;
  const mdr = records.filter((r) => r.mdr_confirmed_by_ast === "Yes").length;
  return {
    total,
    practice,
    real: total - practice,
    mdrPct: total ? Math.round((mdr / total) * 1000) / 10 : 0,
  };
}

function csvCell(value: string | number): string {
  const s = String(value);
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

export function recordsToCsv(records: LocalRecord[]): string {
  const lines = [RECORD_COLUMNS.join(",")];
  for (const r of records) {
    lines.push(RECORD_COLUMNS.map((c) => csvCell(r[c] ?? "")).join(","));
  }
  return lines.join("\n") + "\n";
}

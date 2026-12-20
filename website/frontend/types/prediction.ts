export interface PredictionRequestPayload {
  bacterial_species: string[];
  other_species_name?: string | null;
  age_years: number;
  age_months: number;
  age_days: number;
  sex: string;
  date_of_admission: string;
  address_locality_district: string;
  clinical_department: string;
  specimen_type: string;
  patient_setting: string;
}

export interface OrganismMetadata {
  selected_species: string;
  modeled_as: string;
  limited_data: boolean;
  training_isolate_count: number;
  mdr_tier: string;
  broad_group: string;
}

export interface MdrPrediction {
  mdr_probability: number;
  mdr_percentage: number;
  predicted_mdr_status: "Yes" | "No";
  exploratory_risk_band: "Lower estimated risk" | "Intermediate" | "Higher estimated risk";
}

export interface AntibioticItem {
  antibiotic: string;
  generic_name: string;
  antibiotic_class: string;
  resistance_probability: number;
  resistance_percentage: number;
  predicted_status: "Resistant" | "Susceptible";
}

export interface NotUsefulAntibiotic {
  antibiotic: string;
  generic_name: string;
  antibiotic_class: string;
  reason: string;
}

export interface AntibioticClassGroup {
  antibiotic_class: string;
  mean_resistance_percentage: number;
  max_resistance_percentage: number;
  predicted_resistant_count: number;
  applicable_antibiotics_count: number;
  antibiotics: AntibioticItem[];
}

export interface ClassResistanceSummary {
  antibiotic_class: string;
  resistance_percentage: number;
  predicted_resistant_count: number;
  applicable_antibiotics_count: number;
}

export interface SpeciesPredictionResult {
  bacterial_species: string;
  display_species_name: string;
  custom_other_species_name?: string | null;
  clsi_panel_note?: string | null;
  organism_metadata: OrganismMetadata;
  mdr_prediction: MdrPrediction;
  antibiotic_resistance_prediction: {
    antibiotics_predicted_resistant: AntibioticItem[];
    antibiotics_predicted_susceptible: AntibioticItem[];
    antibiotics_predicted_not_useful: NotUsefulAntibiotic[];
    antibiotics_grouped_by_class: AntibioticClassGroup[];
  };
  class_wise_resistance_percentage: ClassResistanceSummary[];
  context: {
    address_locality_district?: string | null;
    date_of_admission?: string | null;
  };
}

export interface PredictionResponse {
  model_info: {
    model_name: string;
    model_version: string;
    data_period: string;
    clsi_edition: string;
    total_training_isolates: number;
    disclaimer: string;
  };
  patient_inputs: {
    selected_bacterial_species: string[];
    other_species_name?: string | null;
    age_decimal_years: number;
    sex: string;
    date_of_admission?: string | null;
    address_locality_district?: string | null;
    clinical_department: string;
    specimen_type: string;
    patient_setting: string;
  };
  predictions_by_species: SpeciesPredictionResult[];
}

export interface BackendMetadata {
  model_name: string;
  model_version: string;
  data_period: string;
  clsi_edition: string;
  total_clean_isolates: number;
  disclaimer: string;
  test_metrics?: {
    roc_auc: number;
    pr_auc: number;
    brier_score: number;
    calibration_slope: number;
    n_samples: number;
  } | null;
  species_grouped: Record<string, string[]>;
  species_options: string[];
  form_options: {
    sex: string[];
    clinical_department: string[];
    specimen_type: string[];
    patient_setting: string[];
  };
}

// Exact Section 5.5 bacterial species list grouped per AVISHKAR 2026 proposal
export const SPECIES_GROUPS: Record<string, string[]> = {
  Enterobacterales: [
    "Escherichia coli",
    "Klebsiella pneumoniae",
    "Klebsiella oxytoca",
    "Enterobacter cloacae complex",
    "Citrobacter species",
    "Serratia marcescens",
    "Proteus mirabilis",
    "Proteus vulgaris",
    "Morganella morganii",
    "Providencia species",
    "Salmonella Typhi",
    "Salmonella Paratyphi A",
    "Salmonella (non-typhoidal)",
    "Shigella species",
    "Other Enterobacterales",
  ],
  "Non-fermenting Gram-negative bacilli": [
    "Pseudomonas aeruginosa",
    "Acinetobacter baumannii complex",
    "Acinetobacter (other species)",
    "Stenotrophomonas maltophilia",
    "Burkholderia cepacia complex",
    "Other non-fermenting Gram-negative bacilli",
  ],
  "Other Gram-negative bacteria": [
    "Haemophilus influenzae",
    "Neisseria gonorrhoeae",
    "Neisseria meningitidis",
    "Vibrio cholerae",
    "Campylobacter species",
    "Aeromonas species",
    "Other Gram-negative bacteria",
  ],
  "Gram-positive bacteria": [
    "Staphylococcus aureus",
    "Coagulase-negative staphylococci",
    "Enterococcus faecalis",
    "Enterococcus faecium",
    "Enterococcus (other species)",
    "Streptococcus pneumoniae",
    "Beta-haemolytic streptococci (Group A, B, C, G)",
    "Viridans group streptococci",
    "Corynebacterium species",
    "Other Gram-positive bacteria",
  ],
};

export const SEX_OPTIONS = ["Female", "Male", "Other"];

export const PATIENT_SETTING_OPTIONS = ["Inpatient (IPD)", "Outpatient (OPD)"];

export const DEPARTMENT_OPTIONS = [
  "Medicine",
  "Surgery",
  "Intensive Care Unit (ICU)",
  "Paediatrics",
  "Obstetrics and Gynaecology (OBGY)",
  "Emergency / Casualty",
  "Orthopaedics",
  "Cardiovascular and Thoracic Surgery (CVTS)",
  "Otorhinolaryngology (ENT)",
  "Dermatology",
  "Dental",
  "Psychiatry",
  "Ophthalmology",
];

export const SPECIMEN_OPTIONS = [
  "Urine",
  "Pus",
  "Sputum / Respiratory",
  "Blood",
  "Wound",
  "Other sterile fluids",
  "Skin",
  "Stool",
  "Vaginal swab",
  "CSF",
  "Urethral swab",
  "Other",
];

export const RESULTS_STORAGE_KEY = "avishkar_2026_latest_prediction";

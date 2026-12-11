"""CLSI reference taxonomy, antibiotic classes, generic names, and intrinsic/site rules.

Strictly aligned with Proposal Section 5.5, Section 5.11, clsi_zone_breakpoints.csv,
and clsi_interpret.py. No extra bacterial species or antibiotics outside the proposal
and CLSI reference table are introduced.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

# Exact 38 species from Proposal Section 5.5 (+ 'Other' dropdown option)
SPECIES_CATALOG: List[Dict[str, str]] = [
    # Enterobacterales (15) - Tier 1 except Salmonella & Shigella
    {"species": "Escherichia coli", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Klebsiella pneumoniae", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Klebsiella oxytoca", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Enterobacter cloacae complex", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Citrobacter species", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Serratia marcescens", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Proteus mirabilis", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Proteus vulgaris", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Morganella morganii", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Providencia species", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Salmonella Typhi", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 2 (Typhoidal Salmonella)"},
    {"species": "Salmonella Paratyphi A", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 2 (Typhoidal Salmonella)"},
    {"species": "Salmonella (non-typhoidal)", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Shigella species", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Other Enterobacterales", "broad_group": "Enterobacterales", "fallback_group": "Other Enterobacterales", "mdr_tier": "Tier 1 (Magiorakos)"},
    # Non-fermenting Gram-negative bacilli (6)
    {"species": "Pseudomonas aeruginosa", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Other non-fermenting Gram-negative bacilli", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Acinetobacter baumannii complex", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Acinetobacter (other species)", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Acinetobacter (other species)", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Other non-fermenting Gram-negative bacilli", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Stenotrophomonas maltophilia", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Other non-fermenting Gram-negative bacilli", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Burkholderia cepacia complex", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Other non-fermenting Gram-negative bacilli", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Other non-fermenting Gram-negative bacilli", "broad_group": "Non-fermenting Gram-negative bacilli", "fallback_group": "Other non-fermenting Gram-negative bacilli", "mdr_tier": "Tier 3 (Operational MDR)"},
    # Other Gram-negative bacteria (7)
    {"species": "Haemophilus influenzae", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Neisseria gonorrhoeae", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Neisseria meningitidis", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Vibrio cholerae", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Campylobacter species", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Aeromonas species", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Other Gram-negative bacteria", "broad_group": "Other Gram-negative bacteria", "fallback_group": "Other Gram-negative bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    # Gram-positive bacteria (10)
    {"species": "Staphylococcus aureus", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Coagulase-negative staphylococci", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Enterococcus faecalis", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Enterococcus faecium", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Enterococcus (other species)", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 1 (Magiorakos)"},
    {"species": "Streptococcus pneumoniae", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Beta-haemolytic streptococci (Group A, B, C, G)", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Viridans group streptococci", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Corynebacterium species", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
    {"species": "Other Gram-positive bacteria", "broad_group": "Gram-positive bacteria", "fallback_group": "Other Gram-positive bacteria", "mdr_tier": "Tier 3 (Operational MDR)"},
]

SPECIES_OPTIONS_WITH_OTHER: List[str] = [r["species"] for r in SPECIES_CATALOG] + ["Other"]

_SPECIES_MAP: Dict[str, Dict[str, str]] = {r["species"]: r for r in SPECIES_CATALOG}

# CLSI organism_group mapping matching clsi_interpret.py + fallback for Tier 3 unmapped groups
SPECIES_TO_CLSI_GROUPS: Dict[str, List[str]] = {
    "Escherichia coli": ["Enterobacterales"],
    "Klebsiella pneumoniae": ["Enterobacterales"],
    "Klebsiella oxytoca": ["Enterobacterales"],
    "Enterobacter cloacae complex": ["Enterobacterales"],
    "Citrobacter species": ["Enterobacterales"],
    "Serratia marcescens": ["Enterobacterales"],
    "Proteus mirabilis": ["Enterobacterales"],
    "Proteus vulgaris": ["Enterobacterales"],
    "Morganella morganii": ["Enterobacterales"],
    "Providencia species": ["Enterobacterales"],
    "Salmonella (non-typhoidal)": ["Enterobacterales"],
    "Other Enterobacterales": ["Enterobacterales"],
    "Shigella species": ["Shigella spp.", "Enterobacterales"],
    "Salmonella Typhi": ["Salmonella Typhi", "Salmonella Typhi/extraintestinal", "Enterobacterales"],
    "Salmonella Paratyphi A": ["Salmonella Typhi/extraintestinal", "Enterobacterales"],
    "Pseudomonas aeruginosa": ["P. aeruginosa"],
    "Acinetobacter baumannii complex": ["Acinetobacter spp."],
    "Acinetobacter (other species)": ["Acinetobacter spp."],
    "Stenotrophomonas maltophilia": ["S. maltophilia"],
    "Burkholderia cepacia complex": ["B. cepacia complex"],
    "Staphylococcus aureus": ["S. aureus", "Staphylococcus spp."],
    "Coagulase-negative staphylococci": ["Coagulase-negative staphylococci", "Staphylococcus spp."],
    "Enterococcus faecalis": ["Enterococcus spp."],
    "Enterococcus faecium": ["Enterococcus spp."],
    "Enterococcus (other species)": ["Enterococcus spp."],
    "Streptococcus pneumoniae": ["S. pneumoniae"],
    "Viridans group streptococci": ["Viridans streptococci"],
    "Beta-haemolytic streptococci (Group A, B, C, G)": ["Beta-haemolytic streptococci"],
    # Groups without dedicated rows in clsi_zone_breakpoints.csv fall back gracefully at inference
    "Other non-fermenting Gram-negative bacilli": ["P. aeruginosa", "Acinetobacter spp."],
    "Haemophilus influenzae": ["Enterobacterales"],
    "Neisseria gonorrhoeae": ["Enterobacterales"],
    "Neisseria meningitidis": ["Enterobacterales"],
    "Vibrio cholerae": ["Enterobacterales"],
    "Campylobacter species": ["Enterobacterales"],
    "Aeromonas species": ["Enterobacterales"],
    "Other Gram-negative bacteria": ["Enterobacterales"],
    "Corynebacterium species": ["Staphylococcus spp."],
    "Other Gram-positive bacteria": ["Staphylococcus spp."],
    "Other": [],
}

# Exact 38 antibiotics from clsi_zone_breakpoints.csv mapped to generic names, WHO/CLSI classes, and site notes
ANTIBIOTIC_CATALOG: List[Dict[str, str]] = [
    {"antibiotic": "Amikacin", "generic_name": "Amikacin", "antibiotic_class": "Aminoglycosides", "site_scope": "all", "baseline_resistance": "low"},
    {"antibiotic": "Gentamicin", "generic_name": "Gentamicin", "antibiotic_class": "Aminoglycosides", "site_scope": "all", "baseline_resistance": "moderate"},
    {"antibiotic": "Tobramycin", "generic_name": "Tobramycin", "antibiotic_class": "Aminoglycosides", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Ampicillin", "generic_name": "Ampicillin", "antibiotic_class": "Penicillins", "site_scope": "all", "baseline_resistance": "very_high"},
    {"antibiotic": "Penicillin G", "generic_name": "Benzylpenicillin (Penicillin G)", "antibiotic_class": "Penicillins", "site_scope": "all", "baseline_resistance": "very_high"},

    {"antibiotic": "Amoxicillin-clavulanate", "generic_name": "Amoxicillin + Clavulanic acid", "antibiotic_class": "Beta-lactam / Beta-lactamase Inhibitors", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Ampicillin-sulbactam", "generic_name": "Ampicillin + Sulbactam", "antibiotic_class": "Beta-lactam / Beta-lactamase Inhibitors", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Piperacillin-tazobactam", "generic_name": "Piperacillin + Tazobactam", "antibiotic_class": "Beta-lactam / Beta-lactamase Inhibitors", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Cefazolin", "generic_name": "Cefazolin", "antibiotic_class": "1st-Gen Cephalosporins", "site_scope": "systemic", "baseline_resistance": "high"},
    {"antibiotic": "Cefazolin (uncomplicated UTI)", "generic_name": "Cefazolin", "antibiotic_class": "1st-Gen Cephalosporins", "site_scope": "urinary_only", "baseline_resistance": "moderate"},

    {"antibiotic": "Cefuroxime (parenteral)", "generic_name": "Cefuroxime (Parenteral)", "antibiotic_class": "2nd-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Cefuroxime (oral)", "generic_name": "Cefuroxime (Oral)", "antibiotic_class": "2nd-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Cefoxitin", "generic_name": "Cefoxitin", "antibiotic_class": "Cephamycins (2nd-Gen)", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Cefotaxime", "generic_name": "Cefotaxime", "antibiotic_class": "3rd-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Ceftazidime", "generic_name": "Ceftazidime", "antibiotic_class": "3rd-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Ceftriaxone", "generic_name": "Ceftriaxone", "antibiotic_class": "3rd-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "high"},

    {"antibiotic": "Cefepime", "generic_name": "Cefepime", "antibiotic_class": "4th-Gen Cephalosporins", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Aztreonam", "generic_name": "Aztreonam", "antibiotic_class": "Monobactams", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Ertapenem", "generic_name": "Ertapenem", "antibiotic_class": "Carbapenems", "site_scope": "all", "baseline_resistance": "low"},
    {"antibiotic": "Imipenem", "generic_name": "Imipenem", "antibiotic_class": "Carbapenems", "site_scope": "all", "baseline_resistance": "low"},
    {"antibiotic": "Meropenem", "generic_name": "Meropenem", "antibiotic_class": "Carbapenems", "site_scope": "all", "baseline_resistance": "low"},

    {"antibiotic": "Ciprofloxacin", "generic_name": "Ciprofloxacin", "antibiotic_class": "Fluoroquinolones", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Levofloxacin", "generic_name": "Levofloxacin", "antibiotic_class": "Fluoroquinolones", "site_scope": "all", "baseline_resistance": "high"},
    {"antibiotic": "Norfloxacin", "generic_name": "Norfloxacin", "antibiotic_class": "Fluoroquinolones", "site_scope": "urinary_only", "baseline_resistance": "high"},

    {"antibiotic": "Co-trimoxazole", "generic_name": "Trimethoprim + Sulfamethoxazole", "antibiotic_class": "Folate Pathway Inhibitors", "site_scope": "all", "baseline_resistance": "high"},

    {"antibiotic": "Doxycycline", "generic_name": "Doxycycline", "antibiotic_class": "Tetracyclines", "site_scope": "all", "baseline_resistance": "moderate"},
    {"antibiotic": "Minocycline", "generic_name": "Minocycline", "antibiotic_class": "Tetracyclines", "site_scope": "all", "baseline_resistance": "low"},
    {"antibiotic": "Tetracycline", "generic_name": "Tetracycline", "antibiotic_class": "Tetracyclines", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Azithromycin", "generic_name": "Azithromycin", "antibiotic_class": "Macrolides", "site_scope": "all", "baseline_resistance": "moderate"},
    {"antibiotic": "Erythromycin", "generic_name": "Erythromycin", "antibiotic_class": "Macrolides", "site_scope": "all", "baseline_resistance": "high"},

    {"antibiotic": "Clindamycin", "generic_name": "Clindamycin", "antibiotic_class": "Lincosamides", "site_scope": "all", "baseline_resistance": "moderate"},
    {"antibiotic": "Chloramphenicol", "generic_name": "Chloramphenicol", "antibiotic_class": "Phenicols", "site_scope": "all", "baseline_resistance": "moderate"},

    {"antibiotic": "Vancomycin", "generic_name": "Vancomycin", "antibiotic_class": "Glycopeptides", "site_scope": "all", "baseline_resistance": "very_low"},
    {"antibiotic": "Teicoplanin", "generic_name": "Teicoplanin", "antibiotic_class": "Glycopeptides", "site_scope": "all", "baseline_resistance": "very_low"},
    {"antibiotic": "Linezolid", "generic_name": "Linezolid", "antibiotic_class": "Oxazolidinones", "site_scope": "all", "baseline_resistance": "very_low"},
    {"antibiotic": "Rifampicin", "generic_name": "Rifampicin", "antibiotic_class": "Ansamycins", "site_scope": "all", "baseline_resistance": "low"},

    {"antibiotic": "Nitrofurantoin", "generic_name": "Nitrofurantoin", "antibiotic_class": "Nitrofurans", "site_scope": "urinary_only", "baseline_resistance": "low"},
    {"antibiotic": "Fosfomycin", "generic_name": "Fosfomycin", "antibiotic_class": "Phosphonic Acids", "site_scope": "urinary_only", "baseline_resistance": "very_low"},
]

_ANTIBIOTIC_MAP: Dict[str, Dict[str, str]] = {r["antibiotic"]: r for r in ANTIBIOTIC_CATALOG}

# CLSI M100 intrinsic resistance / non-utility rules (organism -> set of intrinsically resistant/not useful agents)
INTRINSIC_NOT_USEFUL: Dict[str, set] = {
    "Klebsiella pneumoniae": {"Ampicillin"},
    "Klebsiella oxytoca": {"Ampicillin"},
    "Enterobacter cloacae complex": {"Ampicillin", "Amoxicillin-clavulanate", "Ampicillin-sulbactam", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefoxitin", "Cefuroxime (parenteral)", "Cefuroxime (oral)"},
    "Citrobacter species": {"Ampicillin", "Amoxicillin-clavulanate", "Ampicillin-sulbactam", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefoxitin"},
    "Serratia marcescens": {"Ampicillin", "Amoxicillin-clavulanate", "Ampicillin-sulbactam", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Nitrofurantoin"},
    "Proteus mirabilis": {"Nitrofurantoin", "Tetracycline", "Doxycycline", "Minocycline"},
    "Proteus vulgaris": {"Ampicillin", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Nitrofurantoin", "Tetracycline"},
    "Morganella morganii": {"Ampicillin", "Amoxicillin-clavulanate", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Nitrofurantoin", "Tetracycline"},
    "Providencia species": {"Ampicillin", "Amoxicillin-clavulanate", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Nitrofurantoin", "Tetracycline"},
    "Pseudomonas aeruginosa": {"Ampicillin", "Amoxicillin-clavulanate", "Ampicillin-sulbactam", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Cefotaxime", "Ceftriaxone", "Ertapenem", "Chloramphenicol", "Co-trimoxazole", "Tetracycline", "Doxycycline", "Minocycline", "Nitrofurantoin"},
    "Acinetobacter baumannii complex": {"Ampicillin", "Amoxicillin-clavulanate", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Aztreonam", "Ertapenem", "Chloramphenicol", "Fosfomycin", "Nitrofurantoin"},
    "Acinetobacter (other species)": {"Ampicillin", "Amoxicillin-clavulanate", "Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Aztreonam", "Ertapenem", "Chloramphenicol", "Fosfomycin", "Nitrofurantoin"},
    "Stenotrophomonas maltophilia": {"Ampicillin", "Amoxicillin-clavulanate", "Piperacillin-tazobactam", "Cefazolin", "Cefepime", "Cefotaxime", "Ceftriaxone", "Aztreonam", "Imipenem", "Meropenem", "Ertapenem", "Amikacin", "Gentamicin", "Tobramycin"},
    "Burkholderia cepacia complex": {"Ampicillin", "Amoxicillin-clavulanate", "Cefazolin", "Ertapenem", "Amikacin", "Gentamicin", "Tobramycin", "Nitrofurantoin", "Fosfomycin"},
    "Enterococcus faecalis": {"Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Cefoxitin", "Cefotaxime", "Ceftazidime", "Ceftriaxone", "Cefepime", "Clindamycin", "Co-trimoxazole", "Aztreonam"},
    "Enterococcus faecium": {"Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Cefoxitin", "Cefotaxime", "Ceftazidime", "Ceftriaxone", "Cefepime", "Clindamycin", "Co-trimoxazole", "Aztreonam"},
    "Enterococcus (other species)": {"Cefazolin", "Cefazolin (uncomplicated UTI)", "Cefuroxime (parenteral)", "Cefuroxime (oral)", "Cefoxitin", "Cefotaxime", "Ceftazidime", "Ceftriaxone", "Cefepime", "Clindamycin", "Co-trimoxazole", "Aztreonam"},
    "Staphylococcus aureus": {"Ceftazidime", "Aztreonam"},
    "Coagulase-negative staphylococci": {"Ceftazidime", "Aztreonam"},
}


def get_species_taxonomy_group(species: str) -> str:
    """Return Proposal Section 5.5 broad organism group for a species."""
    if species in _SPECIES_MAP:
        return _SPECIES_MAP[species]["broad_group"]
    return "Other"


def get_species_fallback_group(species: str) -> str:
    """Return Proposal Section 6.5 fallback group when species count < 30."""
    if species in _SPECIES_MAP:
        return _SPECIES_MAP[species]["fallback_group"]
    return "Other"


def get_species_mdr_tier(species: str) -> str:
    """Return Proposal Section 5.11 MDR Tier for a species."""
    if species in _SPECIES_MAP:
        return _SPECIES_MAP[species]["mdr_tier"]
    return "Tier 3 (Operational MDR)"


def get_antibiotic_info(antibiotic: str) -> Dict[str, str]:
    """Return generic name, class, and site scope for an antibiotic."""
    return _ANTIBIOTIC_MAP.get(
        antibiotic,
        {
            "antibiotic": antibiotic,
            "generic_name": antibiotic,
            "antibiotic_class": "Other",
            "site_scope": "all",
            "baseline_resistance": "moderate",
        },
    )


def get_clsi_applicable_and_not_useful(
    species: str,
    specimen_type: str,
    clsi_df: pd.DataFrame,
) -> Tuple[List[str], List[Dict[str, str]]]:
    """Determine which CLSI antibiotics are applicable vs intrinsically/site not useful.

    Returns:
        applicable_antibiotics: List of antibiotic names valid for CLSI testing for this species + specimen.
        rule_based_not_useful: List of dicts {antibiotic, generic_name, antibiotic_class, reason}.
    """
    clsi_groups = SPECIES_TO_CLSI_GROUPS.get(species, [])
    has_breakpoint_set = set(
        clsi_df[clsi_df["organism_group"].isin(clsi_groups)]["antibiotic"].unique()
    )
    intrinsic_set = INTRINSIC_NOT_USEFUL.get(species, set())
    is_urine = str(specimen_type).strip().lower() == "urine"

    applicable: List[str] = []
    not_useful: List[Dict[str, str]] = []

    for row in ANTIBIOTIC_CATALOG:
        abx = row["antibiotic"]
        scope = row["site_scope"]
        reason: Optional[str] = None

        if abx in intrinsic_set:
            reason = "Intrinsic resistance per CLSI M100"
        elif abx not in has_breakpoint_set:
            reason = "No CLSI breakpoint / out of organism spectrum"
        elif scope == "urinary_only" and not is_urine:
            reason = "CLSI urinary-only agent (not useful for non-urine specimen)"
        elif abx == "Cefazolin" and is_urine and "Cefazolin (uncomplicated UTI)" in has_breakpoint_set:
            # Prefer urinary Cefazolin breakpoint for uncomplicated UTI, keep systemic note
            pass

        if reason is not None:
            not_useful.append(
                {
                    "antibiotic": abx,
                    "generic_name": row["generic_name"],
                    "antibiotic_class": row["antibiotic_class"],
                    "reason": reason,
                }
            )
        else:
            applicable.append(abx)

    return applicable, not_useful


def export_reference_tables(cfg: Dict[str, Any]) -> None:
    """Export species taxonomy and antibiotic class reference tables to data/reference/."""
    species_path = Path(cfg["paths"]["species_taxonomy"])
    abx_path = Path(cfg["paths"]["antibiotic_classes"])
    species_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(SPECIES_CATALOG).to_csv(species_path, index=False)
    pd.DataFrame(ANTIBIOTIC_CATALOG).to_csv(abx_path, index=False)

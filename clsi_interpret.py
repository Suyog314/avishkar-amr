"""Re-derive S / I / R from a Kirby-Bauer zone diameter using clsi_zone_breakpoints.csv.

    from clsi_interpret import interpret
    interpret('Escherichia coli', 'Ceftriaxone', 21)   # -> 'I'

Returns 'S', 'I', 'R', 'NS' (not susceptible, where the table has only an S breakpoint),
or None when the table has no row for that species group and antibiotic (do not guess).
Use the disc content in the table (column disc_content) and CLSI media and incubation.
"""
import csv, os
_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clsi_zone_breakpoints.csv')

def _load():
    rows = {}
    with open(_PATH, newline='') as f:
        for r in csv.DictReader(f):
            g = lambda k: int(r[k]) if r[k] != '' else None
            rows.setdefault((r['antibiotic'], r['organism_group']), []).append(
                (g('S_zone_mm_or_more'), g('I_zone_low_mm'), g('I_zone_high_mm'), g('R_zone_mm_or_less'), r['middle_category']))
    return rows
_ROWS = _load()

ENT = ['Escherichia coli', 'Klebsiella pneumoniae', 'Klebsiella oxytoca', 'Enterobacter cloacae complex', 'Citrobacter species',
       'Serratia marcescens', 'Proteus mirabilis', 'Proteus vulgaris', 'Morganella morganii', 'Providencia species',
       'Salmonella (non-typhoidal)', 'Shigella species', 'Other Enterobacterales']
GROUPS = {s: ['Enterobacterales'] for s in ENT}
GROUPS['Shigella species'] = ['Shigella spp.', 'Enterobacterales']
GROUPS['Salmonella Typhi'] = ['Salmonella Typhi', 'Salmonella Typhi/extraintestinal', 'Enterobacterales']
GROUPS['Salmonella Paratyphi A'] = ['Salmonella Typhi/extraintestinal', 'Enterobacterales']
GROUPS['Salmonella (non-typhoidal)'] = ['Salmonella Typhi/extraintestinal', 'Enterobacterales']
# M100 Table 2A-2: only these drugs are interpreted for Salmonella and Shigella (aminoglycosides and 1st/2nd-generation cephalosporins are not reported)
SS_ALLOWED = {'Ampicillin', 'Cefotaxime', 'Ceftriaxone', 'Ertapenem', 'Imipenem', 'Meropenem', 'Azithromycin', 'Tetracycline', 'Doxycycline',
              'Minocycline', 'Ciprofloxacin', 'Levofloxacin', 'Co-trimoxazole', 'Chloramphenicol'}
SS_SPECIES = {'Salmonella Typhi', 'Salmonella Paratyphi A', 'Salmonella (non-typhoidal)', 'Shigella species'}
GROUPS.update({
    'Pseudomonas aeruginosa': ['P. aeruginosa'],
    'Acinetobacter baumannii complex': ['Acinetobacter spp.'], 'Acinetobacter (other species)': ['Acinetobacter spp.'],
    'Stenotrophomonas maltophilia': ['S. maltophilia'], 'Burkholderia cepacia complex': ['B. cepacia complex'],
    'Staphylococcus aureus': ['S. aureus', 'Staphylococcus spp.'],
    'Coagulase-negative staphylococci': ['Coagulase-negative staphylococci', 'Staphylococcus spp.'],
    'Enterococcus faecalis': ['Enterococcus spp.'], 'Enterococcus faecium': ['Enterococcus spp.'], 'Enterococcus (other species)': ['Enterococcus spp.'],
    'Streptococcus pneumoniae': ['S. pneumoniae'], 'Viridans group streptococci': ['Viridans streptococci'],
    'Beta-haemolytic streptococci (Group A, B, C, G)': ['Beta-haemolytic streptococci']})

def interpret(species, antibiotic, zone_mm):
    """'SDD' (susceptible-dose-dependent) is returned for cefepime and piperacillin-tazobactam in Enterobacterales.
    Decide before analysis how SDD counts toward MDR and keep the rule for the whole study."""
    if species in SS_SPECIES and antibiotic not in SS_ALLOWED: return None
    for grp in GROUPS.get(species, []):
        for s, il, ih, r, mid in _ROWS.get((antibiotic, grp), []):
            if s is not None and zone_mm >= s: return 'S'
            if r is not None and zone_mm <= r: return 'R'
            if il is not None and ih is not None and il <= zone_mm <= ih: return mid
            if r is None and il is None: return 'NS'
    return None

if __name__ == '__main__':
    tests = [('Escherichia coli', 'Ceftriaxone', 25, 'S'), ('Escherichia coli', 'Ceftriaxone', 21, 'I'), ('Escherichia coli', 'Ceftriaxone', 18, 'R'),
             ('Staphylococcus aureus', 'Cefoxitin', 22, 'S'), ('Staphylococcus aureus', 'Cefoxitin', 21, 'R'),
             ('Coagulase-negative staphylococci', 'Cefoxitin', 24, 'R'), ('Pseudomonas aeruginosa', 'Meropenem', 17, 'I'),
             ('Acinetobacter baumannii complex', 'Imipenem', 15, 'R'), ('Salmonella Typhi', 'Ciprofloxacin', 25, 'I'),
             ('Enterococcus faecalis', 'Vancomycin', 18, 'S'), ('Streptococcus pneumoniae', 'Linezolid', 20, 'NS'),
             ('Klebsiella pneumoniae', 'Colistin', 12, None), ('Enterobacter cloacae complex', 'Cefepime', 20, 'SDD'),
             ('Acinetobacter baumannii complex', 'Gentamicin', 14, 'I'), ('Acinetobacter baumannii complex', 'Gentamicin', 13, 'R'), ('Staphylococcus aureus', 'Norfloxacin', 15, 'I'), ('Pseudomonas aeruginosa', 'Gentamicin', 20, None),
             ('Shigella species', 'Gentamicin', 20, None), ('Salmonella Typhi', 'Azithromycin', 12, 'R'), ('Staphylococcus aureus', 'Ceftriaxone', 25, None)]
    bad = [t for t in tests if interpret(*t[:3]) != t[3]]
    print('self-test:', 'all', len(tests), 'passed' if not bad else f'FAILED {bad}')

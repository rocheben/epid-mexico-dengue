#!/usr/bin/env python3
"""
epid_scoring.py (v2) -- single source of truth for the Mexico dengue worked example,
Guerrero, Yucatan and Mexico City, 2022-2025 (12 state-years).

Revision relative to v1 (first submission package):
  * Cases: year-close (CIERRE) laboratory-confirmed counts from the DGE Panorama
    Epidemiologico de Dengue, assigned to the state of probable infection
    (SINAVE field ENTIDAD_ASIG). v1 used mid-season or unsourced values.
  * Denominators: official CONAPO 2020-2070 mid-year projections (SSA-DGIS
    redistribution); INEGI 2020 and Panorama-implied (CONAPO 2010-2030) as sensitivities.
  * Mortality: scored from published year-close deaths as the case fatality ratio
    among confirmed cases (the scheme's own definition), cut-points fixed in
    advance (low < 0.1% <= moderate < 1.0% <= high). v1 used a constant cluster
    level attributed to Baak-Baak et al. 2022, which that paper does not support.
  * Perception: national KAP anchor (intermediate). The two Mexico City downward
    indicators are retained; 'no local outbreak signal' now applies to every year
    without a confirmed autochthonous case (all four years), not 2022 only.
  * Social severity: the compounding-disruption indicator is restricted to a
    documented external shock with a federal disaster declaration during the
    transmission season (Hurricane Otis, Guerrero, 26 Oct-9 Nov 2023). The v1
    Guerrero 2024 indicator ('sustained expanded transmission') double-counted
    incidence and is removed.
  * Direct cost: the unreachable weak-insurance branch is removed. Direct cost
    remains an incidence bracket -- the main limitation of the example (an
    individual-level parameter scored on population incidence).
  * Response deployed: coded with the I1-I6 indicator protocol (S3 Text) from
    dated sources; the literal protocol reading is primary.
All parameters are scored 1/2/3; two parameters combine into a 1-5 dimension score.
"""
import math

STATES = ["Guerrero", "Yucatan", "Mexico City"]
YEARS = [2022, 2023, 2024, 2025]
STATE_YEARS = [(s, y) for s in STATES for y in YEARS]

# ---------------------------------------------------------------------------
# 1. EMPIRICAL INPUTS
# ---------------------------------------------------------------------------
# Year-close (CIERRE) confirmed cases and deaths. Panorama Epidemiologico de Dengue,
# DGE/SINAVE, state pages (Guerrero p.21, Yucatan p.39) of the following year's
# editions: 2022 -> 2023 wk52 (extract 2 Jan 2024); 2023 -> 2024 wk52 (30 Dec 2024);
# 2024 -> 2025 wk53 (5 Jan 2026); 2025 -> 2026 wk38 (28 Sep 2026).
# Mexico City has no state page: 0 confirmed cases assigned in every year (the 30
# state closure values sum exactly to the national total).
CASES = {
    ("Guerrero", 2022): 914,   ("Guerrero", 2023): 5252,  ("Guerrero", 2024): 7029,  ("Guerrero", 2025): 512,
    ("Yucatan", 2022): 518,    ("Yucatan", 2023): 10493,  ("Yucatan", 2024): 378,    ("Yucatan", 2025): 201,
    ("Mexico City", 2022): 0,  ("Mexico City", 2023): 0,  ("Mexico City", 2024): 0,  ("Mexico City", 2025): 0,
}
DEATHS = {
    ("Guerrero", 2022): 4,     ("Guerrero", 2023): 53,    ("Guerrero", 2024): 92,    ("Guerrero", 2025): 7,
    ("Yucatan", 2022): 1,      ("Yucatan", 2023): 71,     ("Yucatan", 2024): 0,      ("Yucatan", 2025): 2,
    ("Mexico City", 2022): 0,  ("Mexico City", 2023): 0,  ("Mexico City", 2024): 0,  ("Mexico City", 2025): 0,
}
# Week-52/53 (same-week) values, for the data-vintage sensitivity analysis.
CASES_WK52 = {
    ("Guerrero", 2022): 900,   ("Guerrero", 2023): 4181,  ("Guerrero", 2024): 6968,  ("Guerrero", 2025): 511,
    ("Yucatan", 2022): 493,    ("Yucatan", 2023): 10460,  ("Yucatan", 2024): 368,    ("Yucatan", 2025): 198,
    ("Mexico City", 2022): 0,  ("Mexico City", 2023): 0,  ("Mexico City", 2024): 0,  ("Mexico City", 2025): 0,
}
DEATHS_WK52 = {
    ("Guerrero", 2022): 4,     ("Guerrero", 2023): 14,    ("Guerrero", 2024): 61,    ("Guerrero", 2025): 6,
    ("Yucatan", 2022): 0,      ("Yucatan", 2023): 21,     ("Yucatan", 2024): 0,      ("Yucatan", 2025): 2,
    ("Mexico City", 2022): 0,  ("Mexico City", 2023): 0,  ("Mexico City", 2024): 0,  ("Mexico City", 2025): 0,
}
# Notified (PROBABLES column, by notifying unit) and severe (DCSA + DG) cases, year-close.
NOTIFIED = {
    ("Guerrero", 2022): 3669,  ("Guerrero", 2023): 21796, ("Guerrero", 2024): 46882, ("Guerrero", 2025): 8416,
    ("Yucatan", 2022): 1922,   ("Yucatan", 2023): 50694,  ("Yucatan", 2024): 5642,   ("Yucatan", 2025): 4053,
    ("Mexico City", 2022): 86, ("Mexico City", 2023): 533, ("Mexico City", 2024): 843, ("Mexico City", 2025): 260,
}
SEVERE = {
    ("Guerrero", 2022): 522,   ("Guerrero", 2023): 3014,  ("Guerrero", 2024): 4602,  ("Guerrero", 2025): 365,
    ("Yucatan", 2022): 240,    ("Yucatan", 2023): 6145,   ("Yucatan", 2024): 223,    ("Yucatan", 2025): 117,
    ("Mexico City", 2022): 0,  ("Mexico City", 2023): 0,  ("Mexico City", 2024): 0,  ("Mexico City", 2025): 0,
}
# Laboratory-confirmed infections in Mexico City RESIDENTS, all assigned to other
# states (imported); DGE open microdata, year-end snapshots.
CDMX_RESIDENT_IMPORTED = {2022: 14, 2023: 160, 2024: 321, 2025: 39}
# National year-close totals (confirmed, notified) for the national confirmation fraction.
NATIONAL = {2022: (12879, 59918), 2023: (56333, 277963), 2024: (126332, 558846), 2025: (22382, 144316)}

# Denominators.
# Primary: CONAPO, Conciliacion Demografica 1950/1970-2019 y Proyecciones de la Poblacion
# de Mexico y de las Entidades Federativas 2020-2070 (published 2023), mid-year (1 July)
# population, as redistributed by SSA-DGIS (Poblacion_Estimada_Mitad_Anio.zip,
# http://www.dgis.salud.gob.mx/descargas/datosabiertos/poblacion/proyecciones_censo/,
# accessed 6 Oct 2026). The CONAPO host itself returned HTTP 403 to scripted download.
# Sensitivity 1: INEGI Censo 2020. Sensitivity 2: the denominators implied by the
# Panorama's own incidence (its footnote cites the older CONAPO 2010-2030 projections).
POP_INEGI = {"Guerrero": 3_540_685, "Yucatan": 2_320_898, "Mexico City": 9_209_944}
POP_CONAPO = {
    ("Guerrero", 2022): 3_599_951, ("Guerrero", 2023): 3_604_215, ("Guerrero", 2024): 3_606_733, ("Guerrero", 2025): 3_607_434,
    ("Yucatan", 2022): 2_420_401,  ("Yucatan", 2023): 2_452_378,  ("Yucatan", 2024): 2_483_400,  ("Yucatan", 2025): 2_513_461,
    ("Mexico City", 2022): 9_237_644, ("Mexico City", 2023): 9_221_637, ("Mexico City", 2024): 9_204_018, ("Mexico City", 2025): 9_183_658,
}
POP_PANORAMA = {
    ("Guerrero", 2022): 3_679_500, ("Guerrero", 2023): 3_689_600, ("Guerrero", 2024): 3_698_300, ("Guerrero", 2025): 3_705_600,
    ("Yucatan", 2022): 2_308_100,  ("Yucatan", 2023): 2_332_400,  ("Yucatan", 2024): 2_356_000,  ("Yucatan", 2025): 2_379_800,
    **{("Mexico City", y): 9_209_944 for y in YEARS},   # no implied value (0 cases); INEGI used
}

# ---------------------------------------------------------------------------
# 2. RESPONSE ACTUALLY DEPLOYED (I1-I6 protocol, S3 Text; sources in S4 Table)
# ---------------------------------------------------------------------------
# 1 = intensified (I4 >= 1.5 x own baseline, or >= 2 of I1,I2,I3,I5,I6); 0 = routine.
# Mexico City: no local vector transmission; coded 0 and flagged.
DEPLOYED = {
    ("Guerrero", 2022): 0, ("Guerrero", 2023): 1, ("Guerrero", 2024): 1, ("Guerrero", 2025): 0,
    ("Yucatan", 2022): 0,  ("Yucatan", 2023): 1,  ("Yucatan", 2024): 0,  ("Yucatan", 2025): 1,
    **{("Mexico City", y): 0 for y in YEARS},
}
# Pre-specified alternative readings, reported as sensitivity analyses:
DEPLOYED_ALT = {
    # I3/I5 counted only when linked to current transmission (the Yucatan 2025 fleet
    # renewal and Wolbachia funding are capacity investments).
    "transmission_linked_I3_I5": {**DEPLOYED, ("Yucatan", 2025): 0},
    # Coding used in the submitted manuscript (no documented protocol; 2025 not coded).
    "submitted_manuscript": {**DEPLOYED, ("Yucatan", 2023): 0, ("Yucatan", 2024): 1},
}
CONFIDENCE = {("Guerrero", 2022): "moderate", ("Guerrero", 2023): "high", ("Guerrero", 2024): "high",
              ("Guerrero", 2025): "moderate", ("Yucatan", 2022): "low-moderate", ("Yucatan", 2023): "moderate-high",
              ("Yucatan", 2024): "moderate", ("Yucatan", 2025): "low-moderate",
              **{("Mexico City", y): "high" for y in YEARS}}

# ---------------------------------------------------------------------------
# 3. CUT-OFFS AND WEIGHTS (unchanged from v1 except mortality, which is new)
# ---------------------------------------------------------------------------
DEFAULT_W = {"urban_diag": 0.5, "no_outbreak": 0.5, "shock": 1.0}
DEFAULT_CUT = {
    "T1": 30.0, "T2": 150.0,       # transmission, annual confirmed incidence per 100,000
    "S1": 10.0, "S2": 200.0,       # social severity
    "B1": 5.0,  "B2": 200.0,       # indirect burden
    "Dmod": 50.0, "Dhigh": 200.0,  # direct cost
    "M1": 0.1, "M2": 1.0,          # mortality: CFR among confirmed cases, %
}

def round_half_up(x): return int(math.floor(x + 0.5))
def clip13(x): return int(min(3, max(1, round_half_up(x))))

def urban_diagnostic_density(state, year): return int(state == "Mexico City")
def no_local_outbreak_signal(state, year):
    """No confirmed autochthonous case in the state-year (Mexico City, all years)."""
    return int(state == "Mexico City" and CASES[(state, year)] == 0)
def compounding_disruption(state, year):
    """Federal disaster declaration in the transmission season: Hurricane Otis
    (CNPC declaration 26 Oct-9 Nov 2023, Acapulco and Coyuca de Benitez)."""
    return int((state, year) == ("Guerrero", 2023))

def score_transmission(inc, cut=None):
    c = cut or DEFAULT_CUT
    return 1 if inc < c["T1"] else (2 if inc < c["T2"] else 3)

def score_mortality_cfr(cases, deaths, cut=None):
    c = cut or DEFAULT_CUT
    if cases <= 0:
        return 1
    cfr = 100.0 * deaths / cases
    return 1 if cfr < c["M1"] else (2 if cfr < c["M2"] else 3)

def score_perception(state, year, w=None):
    w = w or DEFAULT_W
    return clip13(2.0 - w["urban_diag"] * urban_diagnostic_density(state, year)
                  - w["no_outbreak"] * no_local_outbreak_signal(state, year))

def score_social_severity(inc, state, year, w=None, cut=None):
    w, c = w or DEFAULT_W, cut or DEFAULT_CUT
    base = 1 if inc < c["S1"] else (2 if inc <= c["S2"] else 3)
    return clip13(base + w["shock"] * compounding_disruption(state, year))

def score_indirect_burden(inc, cut=None):
    c = cut or DEFAULT_CUT
    return 1 if inc < c["B1"] else (2 if inc <= c["B2"] else 3)

def score_direct_cost(inc, cut=None):
    c = cut or DEFAULT_CUT
    return 3 if inc > c["Dhigh"] else (2 if inc > c["Dmod"] else 1)

def combine(p_pop, p_ind): return min(5, p_pop + p_ind - 1)
TRIGGER_LEVEL = 3

def incidence(cases=None, pop="CONAPO"):
    cases = cases or CASES
    if pop == "CONAPO":
        return {k: v / POP_CONAPO[k] * 1e5 for k, v in cases.items()}
    if pop == "PANORAMA":
        return {k: v / POP_PANORAMA[k] * 1e5 for k, v in cases.items()}
    return {k: v / POP_INEGI[k[0]] * 1e5 for k, v in cases.items()}

INCIDENCE = incidence()

def classify(state, year, inc=None, mort=None, w=None, cut=None, cases=None, deaths=None):
    """Score one state-year. `mort` overrides the mortality level (sensitivity analyses)."""
    cases, deaths = cases or CASES, deaths or DEATHS
    inc = INCIDENCE[(state, year)] if inc is None else inc
    tr = score_transmission(inc, cut)
    mo = score_mortality_cfr(cases[(state, year)], deaths[(state, year)], cut) if mort is None else mort
    pe = score_perception(state, year, w)
    ss = score_social_severity(inc, state, year, w, cut)
    ib = score_indirect_burden(inc, cut)
    dc = score_direct_cost(inc, cut)
    san, soc, eco = combine(tr, mo), combine(ss, pe), combine(ib, dc)
    return dict(state=state, year=year, incidence=inc, transmission=tr, mortality=mo, perception=pe,
                social_severity=ss, indirect_burden=ib, direct_cost=dc, sanitary=san, social=soc, economic=eco,
                epid=int(san >= TRIGGER_LEVEL and soc >= TRIGGER_LEVEL and eco >= TRIGGER_LEVEL))

def score_all(**kw):
    return [classify(s, y, **kw) for (s, y) in STATE_YEARS]

CATEGORICAL = {1: "Low", 2: "Moderate", 3: "High"}
CATEGORICAL_PERCEPTION = {1: "Neutral", 2: "Intermediate", 3: "Negative"}

if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS
    for r in score_all():
        print(f"{r['state']:<12}{r['year']}  inc {r['incidence']:7.1f}  "
              f"{r['transmission']}{r['mortality']}{r['perception']}{r['social_severity']}{r['indirect_burden']}{r['direct_cost']}  "
              f"{r['sanitary']}/{r['social']}/{r['economic']}  EPID={r['epid']}  deployed={DEPLOYED[(r['state'], r['year'])]}")

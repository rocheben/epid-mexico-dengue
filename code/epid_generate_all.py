#!/usr/bin/env python3
"""epid_generate_all.py (v2): every derived table and every number quoted in the text.
Writes to ../results/. Run: python epid_generate_all.py
"""
import itertools, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import epid_scoring as E

if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results"); os.makedirs(OUT, exist_ok=True)
RNG_SEED = 20240501
SY = E.STATE_YEARS
lab = lambda s, y: f"{'Yucatán' if s == 'Yucatan' else s} {y}"

# ---------------------------------------------------------------- 1. primary scores
base = pd.DataFrame(E.score_all())
base["deployed"] = [E.DEPLOYED[k] for k in SY]
base["deployed_transmission_linked"] = [E.DEPLOYED_ALT["transmission_linked_I3_I5"][k] for k in SY]
base["coding_confidence"] = [E.CONFIDENCE[k] for k in SY]
base.to_csv(f"{OUT}/epid_mexico_scores.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 2. S2 categorical table
rows = [("Sanitary—transmission", "transmission", E.CATEGORICAL), ("Sanitary—mortality (CFR)", "mortality", E.CATEGORICAL),
        ("Social—perception", "perception", E.CATEGORICAL_PERCEPTION), ("Social—social severity", "social_severity", E.CATEGORICAL),
        ("Economic—indirect burden", "indirect_burden", E.CATEGORICAL), ("Economic—direct cost", "direct_cost", E.CATEGORICAL)]
s2 = {}
for r in base.itertuples():
    e = {l: m[getattr(r, k)] for l, k, m in rows}
    e.update({"Sanitary dimension (1–5)": r.sanitary, "Social dimension (1–5)": r.social, "Economic dimension (1–5)": r.economic,
              "EPID classification (all three ≥ 3)": "Local EPID" if r.epid else "Below threshold",
              "Response deployed (protocol)": "Intensified" if r.deployed else "Routine"})
    s2[lab(r.state, r.year)] = e
pd.DataFrame(s2).to_csv(f"{OUT}/epid_S2_table.csv", lineterminator="\n")

# ---------------------------------------------------------------- 3. data table (S3 Table)
inc_inegi = E.incidence(pop="INEGI")
tab = []
for k in SY:
    s, y = k; c = E.CASES[k]; nat_c, nat_n = E.NATIONAL[y]
    tab.append(dict(state=s, year=y, confirmed_closure=c, confirmed_wk52=E.CASES_WK52[k], deaths_closure=E.DEATHS[k],
                    deaths_wk52=E.DEATHS_WK52[k], severe_DCSA_DG=E.SEVERE[k], notified=E.NOTIFIED[k],
                    cfr_pct=round(100 * E.DEATHS[k] / c, 2) if c else None,
                    confirmed_over_notified=round(c / E.NOTIFIED[k], 3) if s != "Mexico City" else None,
                    national_confirmed_over_notified=round(nat_c / nat_n, 3),
                    pop_CONAPO=E.POP_CONAPO[k], pop_INEGI2020=E.POP_INEGI[s],
                    incidence_CONAPO=round(E.INCIDENCE[k], 1), incidence_INEGI=round(inc_inegi[k], 1),
                    cdmx_resident_imported_confirmed=E.CDMX_RESIDENT_IMPORTED[y] if s == "Mexico City" else None))
tab = pd.DataFrame(tab); tab.to_csv(f"{OUT}/epid_incidence_table.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 4. rule enumeration (340 rules)
LEVELS = [1, 2, 3, 4, 5, 6]
RULES = [(lg, r) for lg in ("AND", "OR") for r in itertools.product(LEVELS, repeat=3)
         if not (lg == "AND" and 6 in r) and not all(v == 6 for v in r)]
assert len(RULES) == 340
def fires(rule, logic, row):
    hits = [row[i] >= rule[i] for i in range(3) if rule[i] <= 5]
    return (all(hits) if logic == "AND" else any(hits)) if hits else False
dims = base[["sanitary", "social", "economic"]].to_numpy()
def reproducing(dep_vec, idx=None):
    idx = list(range(len(SY))) if idx is None else idx
    tgt = tuple(dep_vec[i] for i in idx)
    return [(lg, r) for lg, r in RULES if tuple(int(fires(r, lg, dims[i])) for i in idx) == tgt]
def inc_threshold_reproduces(dep_vec, incs):
    cand = np.unique(np.concatenate([incs, incs + 1e-9, [1e9]]))
    return bool(any(tuple(int(v >= t and v > 0) for v in incs) == tuple(dep_vec) for t in cand))
dep_primary = [E.DEPLOYED[k] for k in SY]
dep_tl = [E.DEPLOYED_ALT["transmission_linked_I3_I5"][k] for k in SY]
dep_sub = [E.DEPLOYED_ALT["submitted_manuscript"][k] for k in SY]
idx_2224 = [i for i, (s, y) in enumerate(SY) if y <= 2024]
incs = base.incidence.to_numpy()
rule_summary = dict(
    primary_12=len(reproducing(dep_primary)), transmission_linked_12=len(reproducing(dep_tl)),
    primary_2022_2024=len(reproducing(dep_primary, idx_2224)), submitted_coding_2022_2024=len(reproducing(dep_sub, idx_2224)),
    incidence_threshold_reproduces_primary=inc_threshold_reproduces(dep_primary, incs),
    incidence_threshold_reproduces_transmission_linked=inc_threshold_reproduces(dep_tl, incs),
    incidence_threshold_reproduces_EPID=inc_threshold_reproduces(base.epid.tolist(), incs))
pd.DataFrame([dict(logic=lg, sanitary=r[0] if r[0] <= 5 else "never", social=r[1] if r[1] <= 5 else "never",
                   economic=r[2] if r[2] <= 5 else "never") for lg, r in reproducing(dep_tl)]
             ).to_csv(f"{OUT}/epid_rules_reproducing_transmission_linked.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 5. pre-specified sensitivity grid
nat_frac = {y: c / n for y, (c, n) in E.NATIONAL.items()}
adj = {k: (round(E.NOTIFIED[k] * nat_frac[k[1]]) if k[0] != "Mexico City" else 0) for k in SY}
notif = {k: (E.NOTIFIED[k] if k[0] != "Mexico City" else 0) for k in SY}
def mort_from(metric, cases, deaths):
    out = {}
    for k in SY:
        c, d = cases[k], deaths[k]
        if metric == "cluster_v1": out[k] = {"Guerrero": 2, "Yucatan": 2, "Mexico City": 1}[k[0]]
        elif metric == "per_severe":
            v = 100 * d / E.SEVERE[k] if E.SEVERE[k] else 0; out[k] = 1 if v < 0.5 else (2 if v < 1.0 else 3)
        elif metric == "per_100k":
            v = d / E.POP_CONAPO[k] * 1e5; out[k] = 1 if v < 0.1 else (2 if v < 1.0 else 3)
        else: out[k] = E.score_mortality_cfr(c, d)
    return out
def run(name, group, cases=None, deaths=None, pop="CONAPO", mort="cfr", shock=None, cdmx_rule="all_years"):
    cases, deaths = cases or E.CASES, deaths or E.DEATHS
    inc = E.incidence(cases, pop); m = mort_from(mort, cases, deaths)
    old_shock, old_out = E.compounding_disruption, E.no_local_outbreak_signal
    if shock == "v1": E.compounding_disruption = lambda s, y: int(s == "Guerrero" and y in (2023, 2024))
    if shock == "none": E.compounding_disruption = lambda s, y: 0
    if cdmx_rule == "v1": E.no_local_outbreak_signal = lambda s, y: int(s == "Mexico City" and y == 2022)
    try:
        res = [E.classify(s, y, inc=inc[(s, y)], mort=m[(s, y)], cases=cases, deaths=deaths) for (s, y) in SY]
    finally:
        E.compounding_disruption, E.no_local_outbreak_signal = old_shock, old_out
    rows = []
    for r in res:
        k = (r["state"], r["year"])
        rows.append(dict(scenario=name, group=group, state=r["state"], year=r["year"], label=lab(*k), incidence=round(r["incidence"], 1),
                         sanitary=r["sanitary"], social=r["social"], economic=r["economic"], epid=r["epid"],
                         deployed=E.DEPLOYED[k], agrees=int(r["epid"] == E.DEPLOYED[k])))
    return rows
grid = []
grid += run("Primary (closure, CONAPO 2020-2070, CFR)", "Primary")
grid += run("INEGI 2020 denominators", "Denominator", pop="INEGI")
grid += run("Panorama-implied denominators (CONAPO 2010-2030)", "Denominator", pop="PANORAMA")
grid += run("Week-52/53 vintage", "Data vintage", cases=E.CASES_WK52, deaths=E.DEATHS_WK52)
grid += run("Notified × national confirmation fraction", "Case definition", cases=adj)
grid += run("All notified (probable) cases", "Case definition", cases=notif)
grid += run("Mortality: deaths per 100 severe cases", "Mortality metric", mort="per_severe")
grid += run("Mortality: deaths per 100,000", "Mortality metric", mort="per_100k")
grid += run("Mortality: v1 constant cluster", "Mortality metric", mort="cluster_v1")
grid += run("No Otis disruption indicator", "Hand-coded indicators", shock="none")
grid += run("v1 indicators (Guerrero 2024 shock; CDMX 2022-only)", "Hand-coded indicators", shock="v1", cdmx_rule="v1")
grid = pd.DataFrame(grid); grid.to_csv(f"{OUT}/epid_sensitivity_grid.csv", index=False, lineterminator="\n")
grid_sum = grid.groupby("scenario", sort=False).agg(n_EPID=("epid", "sum"), concordance=("agrees", "sum")).reset_index()
grid_sum["changed_vs_primary"] = [
    ", ".join(lab(s, y) for (s, y), e0, e1 in zip(SY, grid[grid.scenario == grid_sum.scenario[0]].epid, grid[grid.scenario == sc].epid) if e0 != e1) or "none"
    for sc in grid_sum.scenario]
grid_sum.to_csv(f"{OUT}/epid_sensitivity_summary.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 6. incidence-error Monte Carlo
rng = np.random.default_rng(RNG_SEED)
mc = {}
for sigma in (0.25, 0.69):
    keep = np.zeros(len(SY))
    for _ in range(5000):
        f = np.exp(rng.normal(0, sigma, len(SY)))
        e = [E.classify(s, y, inc=E.INCIDENCE[(s, y)] * f[i])["epid"] for i, (s, y) in enumerate(SY)]
        keep += np.array(e) == base.epid.to_numpy()
    mc[sigma] = keep / 5000
mc_df = pd.DataFrame({"state": [s for s, _ in SY], "year": [y for _, y in SY], "label": [lab(*k) for k in SY],
                      "p_preserved_sigma0.25": mc[0.25].round(3), "p_preserved_sigma0.69": mc[0.69].round(3)})
mc_df.to_csv(f"{OUT}/epid_incidence_error_mc.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 7. boundary margins
log_f = sorted(np.concatenate([np.linspace(0, np.log10(3000), 12001)[1:], -np.linspace(0, np.log10(3000), 12001)[1:]]), key=abs)
marg = []
for i, (s, y) in enumerate(SY):
    inc0, e0 = E.INCIDENCE[(s, y)], base.epid[i]
    if inc0 == 0:
        grid_inc = np.logspace(-2, 4, 6001)
        hit = next((g for g in grid_inc if E.classify(s, y, inc=g)["epid"] != e0), None)
        marg.append(dict(state=s, year=y, label=lab(s, y), incidence=0.0, epid=e0, fold=None, direction="up",
                         flip_incidence=round(hit, 1) if hit else None)); continue
    fl = next((10 ** lf for lf in log_f if E.classify(s, y, inc=inc0 * 10 ** lf)["epid"] != e0), None)
    marg.append(dict(state=s, year=y, label=lab(s, y), incidence=round(inc0, 1), epid=e0,
                     fold=round(fl if fl > 1 else 1 / fl, 2), direction="up" if fl > 1 else "down", flip_incidence=round(inc0 * fl, 1)))
marg = pd.DataFrame(marg); marg.to_csv(f"{OUT}/epid_boundary_margins.csv", index=False, lineterminator="\n")

# ---------------------------------------------------------------- 8. numbers for text
g23 = base[(base.state == "Guerrero") & (base.year == 2023)].iloc[0]; y23 = base[(base.state == "Yucatan") & (base.year == 2023)].iloc[0]
nums = dict(
    scores={lab(r.state, r.year): [int(r.sanitary), int(r.social), int(r.economic)] for r in base.itertuples()},
    epid={lab(r.state, r.year): int(r.epid) for r in base.itertuples()},
    incidence_CONAPO={lab(r.state, r.year): round(r.incidence, 1) for r in base.itertuples()},
    concordance_primary=f"{int((base.epid == base.deployed).sum())}/12",
    mismatch_primary=[lab(r.state, r.year) for r in base.itertuples() if r.epid != r.deployed],
    concordance_transmission_linked=f"{int((base.epid == base.deployed_transmission_linked).sum())}/12",
    rules=rule_summary,
    epid_equals_incidence_gt_50_for_G_Y=bool(all((r.incidence > 50) == bool(r.epid) for r in base.itertuples() if r.state != "Mexico City")),
    yucatan23_ge_guerrero23=bool(all(a >= b for a, b in zip((y23.sanitary, y23.social, y23.economic), (g23.sanitary, g23.social, g23.economic)))),
    yucatan_2022_2023_rise_pct=round(100 * (E.CASES[("Yucatan", 2023)] / E.CASES[("Yucatan", 2022)] - 1)),
    guerrero_2022_2023_rise_pct=round(100 * (E.CASES[("Guerrero", 2023)] / E.CASES[("Guerrero", 2022)] - 1)),
    yucatan_2023_2024_fall_confirmed_pct=round(100 * (1 - E.CASES[("Yucatan", 2024)] / E.CASES[("Yucatan", 2023)]), 1),
    yucatan_2023_2024_fall_notified_pct=round(100 * (1 - E.NOTIFIED[("Yucatan", 2024)] / E.NOTIFIED[("Yucatan", 2023)]), 1),
    national_confirmed_incidence_CONAPO={y: round(c / p * 1e5, 1) for y, (c, _), p in
                                         zip(E.NATIONAL, E.NATIONAL.values(), [129_960_600, 131_135_337, 132_274_416, 133_367_428])},
    sensitivity=grid_sum.to_dict(orient="records"),
    min_margin=marg.dropna(subset=["fold"]).sort_values("fold").iloc[0][["label", "fold", "direction"]].to_dict(),
    mc_min_preserved_sigma0_69=mc_df.sort_values("p_preserved_sigma0.69").iloc[0][["label", "p_preserved_sigma0.69"]].to_dict(),
)
with open(f"{OUT}/epid_numbers_for_text.json", "w", encoding="utf-8", newline="\n") as fh:
    json.dump(nums, fh, indent=2, default=str)
print(base[["state", "year", "incidence", "sanitary", "social", "economic", "epid", "deployed"]].round(1).to_string(index=False))
print(json.dumps({k: nums[k] for k in ("concordance_primary", "mismatch_primary", "concordance_transmission_linked", "rules",
                                       "epid_equals_incidence_gt_50_for_G_Y", "yucatan23_ge_guerrero23", "min_margin",
                                       "mc_min_preserved_sigma0_69")}, indent=1, default=str))
print(grid_sum.to_string(index=False))

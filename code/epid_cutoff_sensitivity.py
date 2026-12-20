#!/usr/bin/env python3
"""
epid_cutoff_sensitivity.py -- sensitivity of the worked-example classifications to the
illustrative cut-offs (added in revision 1, at the request of the reviewers).

The cut-offs of the worked example (DEFAULT_CUT in epid_scoring.py) were set by the authors
for illustration, without empirical calibration. This script varies them and reports how the
local EPID classification of the 12 state-years changes. Data and scoring rules are unchanged.

  (a) one at a time: each of the 10 cut-offs multiplied by 0.5, 0.75, 1.5 and 2, the other
      nine held at their baseline value (40 scenarios);
  (b) jointly: the two cut-offs of each of the five incidence- or CFR-based parameters
      (transmission, mortality, social severity, indirect burden, direct cost) multiplied by a
      common factor in {0.5, 0.75, 1, 1.5, 2}, all 5^5 = 3125 combinations;
  (c) trigger level: all three dimension scores >= 2, >= 3 (baseline) or >= 4, baseline cut-offs.

Outputs (results/): epid_cutoff_sensitivity_oneatatime.csv, epid_cutoff_sensitivity_joint.csv,
epid_cutoff_sensitivity_trigger.csv, epid_cutoff_sensitivity_summary.json
"""
import csv, itertools, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import epid_scoring as E

OUT = os.environ.get("EPID_RESULTS_DIR") or os.path.join(HERE, "..", "results")
os.makedirs(OUT, exist_ok=True)
FACTORS = [0.5, 0.75, 1.0, 1.5, 2.0]
FAMILIES = {"transmission": ("T1", "T2"), "mortality": ("M1", "M2"), "social_severity": ("S1", "S2"),
            "indirect_burden": ("B1", "B2"), "direct_cost": ("Dmod", "Dhigh")}
LABEL = {s: s.replace("Yucatan", "Yucat\u00e1n") for s in E.STATES}
def lab(s, y): return f"{LABEL[s]} {y}"

def calls(cut=None, level=3):
    out = {}
    for (s, y) in E.STATE_YEARS:
        r = E.classify(s, y, cut=cut)
        out[(s, y)] = int(r["sanitary"] >= level and r["social"] >= level and r["economic"] >= level)
    return out
def agreement(c, coding=None):
    coding = coding or E.DEPLOYED
    return sum(int(c[k] == coding[k]) for k in E.STATE_YEARS)

BASE = calls()
base_set = [lab(*k) for k in E.STATE_YEARS if BASE[k]]
TL = E.DEPLOYED_ALT["transmission_linked_I3_I5"]

# (a) one at a time
rows_a = []
for name, base in E.DEFAULT_CUT.items():
    for f in FACTORS:
        if f == 1.0: continue
        cut = dict(E.DEFAULT_CUT); cut[name] = base * f
        c = calls(cut)
        changed = [lab(*k) for k in E.STATE_YEARS if c[k] != BASE[k]]
        rows_a.append(dict(cutoff=name, baseline=base, factor=f, value=base * f, n_local_EPID=sum(c.values()),
                           agreement_literal=agreement(c), agreement_transmission_linked=agreement(c, TL),
                           changed_vs_baseline="; ".join(changed) or "none"))
with open(os.path.join(OUT, "epid_cutoff_sensitivity_oneatatime.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_a[0])); w.writeheader(); w.writerows(rows_a)

# (b) joint, by parameter family
fam = list(FAMILIES)
count = {k: 0 for k in E.STATE_YEARS}; n = 0; n_same = 0; n_calls_dist = {}
for combo in itertools.product(FACTORS, repeat=len(fam)):
    cut = dict(E.DEFAULT_CUT)
    for fname, f in zip(fam, combo):
        for key in FAMILIES[fname]: cut[key] = E.DEFAULT_CUT[key] * f
    c = calls(cut); n += 1
    for k in E.STATE_YEARS: count[k] += c[k]
    n_same += int(c == BASE)
    n_calls_dist[sum(c.values())] = n_calls_dist.get(sum(c.values()), 0) + 1
rows_b = [dict(state_year=lab(*k), baseline_local_EPID=BASE[k], combinations=n, classified_local_EPID=count[k],
               percent_local_EPID=round(100 * count[k] / n, 1),
               percent_same_as_baseline=round(100 * (count[k] if BASE[k] else n - count[k]) / n, 1))
          for k in E.STATE_YEARS]
with open(os.path.join(OUT, "epid_cutoff_sensitivity_joint.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_b[0])); w.writeheader(); w.writerows(rows_b)

# (c) trigger level
rows_c = []
for level in (2, 3, 4):
    c = calls(level=level)
    rows_c.append(dict(trigger_level=level, n_local_EPID=sum(c.values()),
                       local_EPID="; ".join(lab(*k) for k in E.STATE_YEARS if c[k]) or "none",
                       agreement_literal=agreement(c), agreement_transmission_linked=agreement(c, TL)))
with open(os.path.join(OUT, "epid_cutoff_sensitivity_trigger.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_c[0])); w.writeheader(); w.writerows(rows_c)

n_a_changed = sum(r["changed_vs_baseline"] != "none" for r in rows_a)
summary = dict(baseline_local_EPID=base_set, one_at_a_time_scenarios=len(rows_a),
               one_at_a_time_scenarios_changing_any_classification=n_a_changed,
               one_at_a_time_changes=[dict(cutoff=r["cutoff"], factor=r["factor"], value=r["value"],
                                           changed=r["changed_vs_baseline"], n_local_EPID=r["n_local_EPID"])
                                      for r in rows_a if r["changed_vs_baseline"] != "none"],
               joint_combinations=n, joint_combinations_identical_to_baseline=n_same,
               joint_percent_identical=round(100 * n_same / n, 1),
               joint_distribution_of_number_of_local_EPID={str(k): v for k, v in sorted(n_calls_dist.items())},
               joint_by_state_year={r["state_year"]: r["percent_local_EPID"] for r in rows_b},
               trigger=rows_c)
with open(os.path.join(OUT, "epid_cutoff_sensitivity_summary.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(summary, fh, indent=1, ensure_ascii=False)
if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))

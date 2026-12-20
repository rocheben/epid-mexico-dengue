"""Assert that the regenerated outputs reproduce every number quoted in the manuscript (v3).
Exits non-zero on any mismatch."""
import json, os, sys
import pandas as pd
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = f"{ROOT}/results"; FIG = f"{ROOT}/figures"
with open(f"{OUT}/epid_numbers_for_text.json", encoding="utf-8") as fh:
    n = json.load(fh)
exp_inc = {"Guerrero 2022": 25.4, "Guerrero 2023": 145.7, "Guerrero 2024": 194.9, "Guerrero 2025": 14.2,
           "Yucatán 2022": 21.4, "Yucatán 2023": 427.9, "Yucatán 2024": 15.2, "Yucatán 2025": 8.0}
exp_scores = {"Guerrero 2022": [2, 3, 2], "Guerrero 2023": [4, 4, 3], "Guerrero 2024": [5, 3, 3], "Guerrero 2025": [3, 3, 2],
              "Yucatán 2022": [2, 3, 2], "Yucatán 2023": [4, 4, 5], "Yucatán 2024": [1, 3, 2], "Yucatán 2025": [2, 2, 2]}
fails = []
def check(name, got, exp):
    ok = got == exp
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {got}" + ("" if ok else f" (expected {exp})"))
    if not ok: fails.append(name)
for k, v in exp_inc.items(): check(f"incidence {k}", n["incidence_CONAPO"][k], v)
for k, v in exp_scores.items(): check(f"scores {k}", n["scores"][k], v)
check("EPID calls", sorted(k for k, v in n["epid"].items() if v), ["Guerrero 2023", "Guerrero 2024", "Yucatán 2023"])
check("only state-year where call and response differ (literal protocol)", n["mismatch_primary"], ["Yucatán 2025"])
check("national confirmed incidence", [n["national_confirmed_incidence_CONAPO"][str(y)] if str(y) in n["national_confirmed_incidence_CONAPO"] else n["national_confirmed_incidence_CONAPO"][y] for y in (2022, 2023, 2024, 2025)], [9.9, 43.0, 95.5, 16.8])
sens = pd.read_csv(f"{OUT}/epid_sensitivity_summary.csv")
check("calls under all-notified case definition", int(sens.loc[sens.scenario.str.startswith("All notified"), "n_EPID"].iloc[0]), 7)
check("no call changes under the other ten scenarios", int((sens.changed_vs_primary == "none").sum()), 10)
rt = pd.read_csv(f"{OUT}/epid_realtime_summary.csv")
g = lambda s, y, c: rt.loc[(rt.state == s) & (rt.year == y), c].iloc[0]
check("real-time first call Yucatán 2023 (week)", int(g("Yucatan", 2023, "first_call_week")), 30)
check("real-time first call Guerrero 2023 (week)", int(g("Guerrero", 2023, "first_call_week")), 43)
check("real-time first call Guerrero 2024 (week)", int(g("Guerrero", 2024, "first_call_week")), 14)
check("call minus first dated response (weeks)", [int(g("Yucatan", 2023, "call_minus_response_weeks")), int(g("Guerrero", 2023, "call_minus_response_weeks")), int(g("Guerrero", 2024, "call_minus_response_weeks"))], [-4, 9, 12])
check("real-time calls in below-threshold state-years", int(rt.loc[rt.year_close_call == 0, "weeks_with_call"].sum()), 0)
w = pd.read_csv(f"{OUT}/epid_realtime_weekly.csv")
gw = w[(w.state == "Guerrero") & (w.year == 2024)]
check("Guerrero 2024 first week with year-to-date incidence > 50", int(gw.loc[gw.ytd_incidence > 50, "epi_week"].min()), 6)
cs = json.load(open(f"{OUT}/epid_cutoff_sensitivity_summary.json", encoding="utf-8"))   # revision 1: cut-off sensitivity
check("cut-off sensitivity, one at a time: scenarios changing a classification (of 40)", [cs["one_at_a_time_scenarios"], cs["one_at_a_time_scenarios_changing_any_classification"]], [40, 0])
check("cut-off sensitivity, joint: combinations identical to baseline (of 3125)", [cs["joint_combinations"], cs["joint_combinations_identical_to_baseline"]], [3125, 2875])
check("cut-off sensitivity, joint: Guerrero 2022 classified local EPID (%)", cs["joint_by_state_year"]["Guerrero 2022"], 8.0)
check("trigger level 2 / 3 / 4: local EPIDs", [t["n_local_EPID"] for t in cs["trigger"]], [7, 3, 1])
for f in ["Figure1.pdf", "Figure1.tif", "Figure2.pdf", "Figure2.tif", "FigureS1_continuum.png", "FigureS2_data_provenance.png",
          "FigureS3_confirmation_fraction.png", "FigureS4_sensitivity_grid.png", "FigureS5_boundary_margins.png", "FigureS6_mds.png"]:
    check(f"figure exists {f}", os.path.exists(f"{FIG}/{f}"), True)
print("ALL CHECKS PASSED" if not fails else f"{len(fails)} CHECK(S) FAILED")
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""make_supp_figures.py (v3): appendix figures S2-S6, plotnine (ggplot2 grammar),
theme_minimal, Wes Anderson palettes (hex values from the R package 'wesanderson',
K. Ram & H. Wickham). Requires results/ from epid_generate_all.py.
"""
import os, sys, json, shutil
import matplotlib
matplotlib.rcParams['pdf.fonttype'] = 42
import numpy as np, pandas as pd
from plotnine import *
from mizani.transforms import pseudo_log_trans
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import epid_scoring as E
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = f"{ROOT}/results"; FIG = f"{ROOT}/figures"; os.makedirs(FIG, exist_ok=True)
# --- Wes Anderson palettes ----------------------------------------------------
ZISSOU1 = ["#3B9AB2", "#78B7C5", "#EBCC2A", "#E1AF00", "#F21A00"]   # The Life Aquatic
DARJEELING1 = ["#FF0000", "#00A08A", "#F2AD00", "#F98400", "#5BBCD6"]
DARJEELING2 = ["#ECCBAE", "#046C9A", "#D69C4E", "#ABDDDE", "#000000"]
ROYAL1 = ["#899DA4", "#C93312", "#FAEFD1", "#DC863B"]               # The Royal Tenenbaums
STATE_COL = {"Guerrero": DARJEELING2[1], "Yucatán": DARJEELING1[3], "Mexico City": DARJEELING1[1]}
LEVEL_COL = {"Low": ZISSOU1[0], "Moderate": ZISSOU1[2], "High": ZISSOU1[4],
             "Neutral": ZISSOU1[0], "Intermediate": ZISSOU1[2], "Negative": ZISSOU1[4]}
SCORE_COL = {str(i + 1): c for i, c in enumerate(ZISSOU1)}
BASE = 9
TH = (theme_minimal(base_size=BASE, base_family="DejaVu Sans") + theme(panel_grid_minor=element_blank(), plot_title=element_text(size=BASE, ha="left"),
      legend_title=element_text(size=BASE - 1), legend_text=element_text(size=BASE - 2), axis_text=element_text(size=BASE - 2),
      strip_text=element_text(size=BASE - 1, ha="left"), figure_size=(7.2, 3.0)))

sc = pd.read_csv(f"{OUT}/epid_mexico_scores.csv")
sc["State"] = sc.state.replace({"Yucatan": "Yucatán"})
sc["label"] = sc.State + " " + sc.year.astype(str)
ORDER = [f"{s} {y}" for s in ["Guerrero", "Yucatán", "Mexico City"] for y in E.YEARS]
sc["label"] = pd.Categorical(sc.label, ORDER)
sc["Response"] = np.where(sc.deployed == 1, "Intensified", "Routine")
sc["State"] = pd.Categorical(sc.State, list(STATE_COL))

# ============================== Figure S2: data provenance ======================
nat_frac = {y: c_ / n_ for y, (c_, n_) in E.NATIONAL.items()}
pv = []
for (s, y) in E.STATE_YEARS:
    if s == "Mexico City": continue
    P_ = E.POP_CONAPO[(s, y)]; nm = "Yucatán" if s == "Yucatan" else s
    for src, val in [("Week 52/53 confirmed", E.CASES_WK52[(s, y)]),
                     ("Year-close confirmed (primary)", E.CASES[(s, y)]),
                     ("Notified × national confirmation fraction", E.NOTIFIED[(s, y)] * nat_frac[y]),
                     ("All notified (probable)", E.NOTIFIED[(s, y)])]:
        if val is not None: pv.append(dict(State=nm, year=y, source=src, inc=val / P_ * 1e5))
pv = pd.DataFrame(pv)
SRC = ["Week 52/53 confirmed", "Year-close confirmed (primary)", "Notified × national confirmation fraction", "All notified (probable)"]
pv["source"] = pd.Categorical(pv.source, SRC)
dodge = {s_: (i - 1.5) * 0.11 for i, s_ in enumerate(SRC)}; pv["xd"] = pv.year + pv.source.map(dodge).astype(float)
sf1 = (ggplot(pv, aes("xd", "inc", colour="source", shape="source"))
       + geom_hline(yintercept=50, linetype="dashed", colour="#555555", size=0.4)
       + geom_hline(yintercept=150, linetype="dotted", colour="#888888", size=0.4)
       + geom_point(size=2.2, stroke=0.8)
       + facet_wrap("~State", ncol=2)
       + scale_y_log10(breaks=[1, 10, 30, 100, 300, 1000, 3000])
       + scale_x_continuous(breaks=E.YEARS)
       + scale_colour_manual(values=[DARJEELING2[2], DARJEELING2[1], ZISSOU1[3], ROYAL1[1]], name="")
       + scale_shape_manual(values=["s", "o", "D", "^"], name="")
       + labs(x="", y="Cases per 100,000 (CONAPO, log scale)", title="Case definition matters most in low-confirmation years")
       + labs(colour="", shape="") + TH + theme(legend_position="bottom", figure_size=(7.2, 3.6)) + guides(colour=guide_legend(nrow=2)))
sf1.save(f"{FIG}/FigureS2_data_provenance.png", dpi=300, verbose=False); sf1.save(f"{FIG}/FigureS2_data_provenance.pdf", verbose=False)

# ============================== Figure S3: confirmation fraction =================
cf = []
for y in E.YEARS:
    cf.append(dict(series="National", year=y, frac=E.NATIONAL[y][0] / E.NATIONAL[y][1]))
    for s in ["Guerrero", "Yucatan"]:
        cf.append(dict(series="Yucatán" if s == "Yucatan" else s, year=y, frac=E.CASES[(s, y)] / E.NOTIFIED[(s, y)]))
cf = pd.DataFrame(cf)
sf2 = (ggplot(cf, aes("year", "frac", colour="series")) + geom_line(size=0.9) + geom_point(size=2)
       + scale_colour_manual(values={"Guerrero": STATE_COL["Guerrero"], "Yucatán": STATE_COL["Yucatán"], "National": "#7a7a7a"}, name="")
       + labs(colour="")
       + scale_y_continuous(labels=lambda l: [f"{v:.0%}" for v in l], limits=(0, 0.3))
       + scale_x_continuous(breaks=E.YEARS)
       + labs(x="", y="Confirmed ÷ notified cases", title="Laboratory confirmation fell in Yucatán in 2024 and in both states in 2025")
       + TH + theme(figure_size=(5.0, 3.0)))
sf2.save(f"{FIG}/FigureS3_confirmation_fraction.png", dpi=300, verbose=False); sf2.save(f"{FIG}/FigureS3_confirmation_fraction.pdf", verbose=False)

# ============================== Figure S4: sensitivity grid ======================
g = pd.read_csv(f"{OUT}/epid_sensitivity_grid.csv")
g["label"] = pd.Categorical(g.label, ORDER); g["scenario"] = pd.Categorical(g.scenario, list(dict.fromkeys(g.scenario))[::-1])
g["Classification"] = np.where(g.epid == 1, "Local EPID", "Below threshold")
g["mark"] = np.where(g.agrees == 0, "×", "")
sf3 = (ggplot(g, aes("label", "scenario", fill="Classification")) + geom_tile(colour="white", size=0.6)
       + geom_text(aes(label="mark"), size=8, colour="#1a1a1a")
       + scale_fill_manual(values={"Local EPID": ROYAL1[1], "Below threshold": ROYAL1[2]}, name="")
       + labs(x="", y="", title="Classifications by data choice (× = differs from response)")
       + TH + theme(axis_text_x=element_text(angle=45, ha="right"), panel_grid=element_blank(), legend_position="bottom", figure_size=(7.2, 4.2)))
sf3.save(f"{FIG}/FigureS4_sensitivity_grid.png", dpi=300, verbose=False); sf3.save(f"{FIG}/FigureS4_sensitivity_grid.pdf", verbose=False)

# ============================== Figure S5: boundary margins ======================
m = pd.read_csv(f"{OUT}/epid_boundary_margins.csv"); m = m[m.incidence > 0].copy()
m["State"] = m.state.replace({"Yucatan": "Yucatán"}); m["label"] = pd.Categorical(m.label, [l for l in ORDER if l in set(m.label)][::-1])
m["Classification"] = np.where(m.epid == 1, "Local EPID", "Below threshold")
m["txt"] = [f"{f:.1f}× {'rise' if d == 'up' else 'fall'}" for f, d in zip(m.fold, m.direction)]
sf4 = (ggplot(m, aes("fold", "label", colour="State", shape="Classification")) + geom_segment(aes(x=1, xend="fold", y="label", yend="label"), size=0.5)
       + geom_point(size=3, fill="white", stroke=0.9) + geom_text(aes(label="txt"), nudge_x=0.09, ha="left", size=6.5, show_legend=False)
       + scale_x_log10(limits=(1, 40), breaks=[1, 2, 5, 10, 20])
       + scale_colour_manual(values=STATE_COL) + scale_shape_manual(values={"Local EPID": "o", "Below threshold": "s"}, name="")
       + labs(x="Fold change in incidence needed to change the classification (log scale)", y="",
              title="Every Guerrero and Yucatán classification is within 2–10-fold of a boundary")
       + TH + theme(figure_size=(6.0, 3.4)))
sf4.save(f"{FIG}/FigureS5_boundary_margins.png", dpi=300, verbose=False); sf4.save(f"{FIG}/FigureS5_boundary_margins.pdf", verbose=False)

# ============================== Figure S6: MDS (visual aid) =======================
from sklearn.manifold import MDS
X = sc[["sanitary", "social", "economic"]].to_numpy(float); Xs = (X - X.mean(0)) / X.std(0)
import inspect
# scikit-learn >= 1.8 renamed `dissimilarity` to `metric` and is changing the default `init`; pin the original behaviour
_mds_kw = (dict(metric="euclidean", init="random") if "metric_mds" in inspect.signature(MDS).parameters else dict(dissimilarity="euclidean"))
xy = MDS(n_components=2, random_state=42, n_init=4, normalized_stress="auto", **_mds_kw).fit_transform(Xs)
md = sc.assign(d1=xy[:, 0], d2=xy[:, 1])
md["key"] = md.sanitary.astype(str) + md.social.astype(str) + md.economic.astype(str) + md.deployed.astype(str)
def _merge(g_):
    ls = g_.label.astype(str).tolist()
    if all(l.startswith("Mexico City") for l in ls) and len(ls) > 1: return "Mexico City 2022–2025"
    return " / ".join(ls)
lab_map = md.groupby("key").apply(_merge); md["lab"] = md.key.map(lab_map)
md = md.drop_duplicates("key")
sf5 = (ggplot(md, aes("d1", "d2", colour="State", shape="Response")) + geom_point(size=3, stroke=0.9, fill="white")
       + geom_text(aes(label="lab"), nudge_y=0.12, size=6, show_legend=False)
       + scale_colour_manual(values=STATE_COL) + scale_shape_manual(values={"Intensified": "o", "Routine": "s"})
       + scale_x_continuous(expand=(0.15, 0)) + scale_y_continuous(expand=(0.12, 0))
       + labs(x="MDS 1", y="MDS 2", title="Visual aid only: the 12 state-years in a 2-D projection of their three scores")
       + TH + theme(axis_text=element_blank(), figure_size=(6.0, 4.0)))
sf5.save(f"{FIG}/FigureS6_mds.png", dpi=300, verbose=False); sf5.save(f"{FIG}/FigureS6_mds.pdf", verbose=False)
shutil.copy(f"{ROOT}/data/author_figures/FigureS1_continuum.png", f"{FIG}/FigureS1_continuum.png")  # author-drawn schematic, not generated
print("appendix figures written:", sorted(f for f in os.listdir(FIG) if f.startswith("FigureS")))

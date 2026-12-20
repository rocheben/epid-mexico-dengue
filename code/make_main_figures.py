#!/usr/bin/env python3
"""Main-text figures 1 and 2 as vector PDF (editable text) and 600-dpi TIFF.
Figure 1: the EPID scheme (dimension matrices, schematic visualization, graded action).
Figure 2: local status panel + worked example (incidence, levels/scores, profiles) + real-time rescoring.
plotnine theme_minimal; Wes Anderson palettes (wesanderson R package hex values)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS
import numpy as np, pandas as pd, matplotlib
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42
from plotnine import *
from mizani.transforms import pseudo_log_trans
import pymupdf as fitz
from PIL import Image
import epid_scoring as E, realtime as RT
from panel_status import status_panel

ROOT = os.path.dirname(HERE); FIG = f"{ROOT}/figures"; OUT = f"{ROOT}/results"; os.makedirs(FIG, exist_ok=True)
ZISSOU1 = ["#3B9AB2", "#78B7C5", "#EBCC2A", "#E1AF00", "#F21A00"]
DARJEELING1 = ["#FF0000", "#00A08A", "#F2AD00", "#F98400", "#5BBCD6"]
DARJEELING2 = ["#ECCBAE", "#046C9A", "#D69C4E", "#ABDDDE", "#000000"]
STATE_COL = {"Guerrero": DARJEELING2[1], "Yucatán": DARJEELING1[3], "Mexico City": DARJEELING1[1]}
LEVEL_COL = {"Low": ZISSOU1[0], "Moderate": ZISSOU1[2], "High": ZISSOU1[4]}
SCORE_COL = {str(i + 1): c for i, c in enumerate(ZISSOU1)}
BASE = 8
TH = (theme_minimal(base_size=BASE, base_family="DejaVu Sans") + theme(panel_grid_minor=element_blank(),
      plot_title=element_text(size=BASE + 0.5, ha="left", weight="bold"), legend_title=element_text(size=BASE - 0.5),
      legend_text=element_text(size=BASE - 1), axis_text=element_text(size=BASE - 1), strip_text=element_text(size=BASE - 0.5, ha="left")))
W = 7.4  # inches, full page width

def stitch(layout, name, dpi=600):
    """layout: list of rows; each row a list of (plot, width_in) with a common height. Vector stitch with PyMuPDF."""
    tmp, rows = [], []
    for i, row in enumerate(layout):
        h = row[0][2]; parts = []
        for j, (p, wi, hh) in enumerate(row):
            fn = f"{FIG}/_{name}_{i}_{j}.pdf"; p.save(fn, width=wi, height=hh, verbose=False); tmp.append(fn); parts.append((fn, wi))
        rows.append((parts, h))
    H = sum(h for _, h in rows)
    doc = fitz.open(); page = doc.new_page(width=W * 72, height=H * 72); y = 0
    for parts, h in rows:
        x = 0
        for fn, wi in parts:
            src = fitz.open(fn); page.show_pdf_page(fitz.Rect(x * 72, y * 72, (x + wi) * 72, (y + h) * 72), src, 0); src.close(); x += wi
        y += h
    doc.save(f"{FIG}/{name}.pdf", garbage=4, deflate=True)
    pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
    Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(f"{FIG}/{name}.tif", compression="tiff_lzw", dpi=(dpi, dpi))
    pix2 = doc[0].get_pixmap(dpi=200, alpha=False); pix2.save(f"{FIG}/{name}_preview.png")
    doc.close()
    for fn in tmp: os.remove(fn)

# ============================ FIGURE 1: the scheme ============================
DIMS = [("Health impact", "Transmission", "Mortality", ["Low", "Mod.", "High"], ["Low", "Mod.", "High"]),
        ("Social", "Perception", "Social severity", ["Neutral", "Interm.", "Negative"], ["Low", "Mod.", "High"]),
        ("Economic", "Indirect burden", "Direct cost", ["Low", "Mod.", "High"], ["Low", "Mod.", "High"])]
h, gap = 1.0, 9.0
cells, polys, lvl, names, titles = [], [], [], [], []
for d, (dim, pop, ind, plev, ilev) in enumerate(DIMS):
    ox = d * gap
    for a in (1, 2, 3):
        for b in (1, 2, 3):
            cx, cy, sc = ox + (b - a) * h, (a + b) * h, E.combine(a, b)
            pid = f"{d}{a}{b}"
            polys += [dict(pid=pid, x=cx + dx, y=cy + dy, score=str(sc)) for dx, dy in [(-h, 0), (0, h), (h, 0), (0, -h)]]
            cells.append(dict(x=cx, y=cy, lab=str(sc), score=sc))
    for a in (1, 2, 3):   # population parameter levels along lower-left edge (cells with b = 1)
        cx, cy = ox + (1 - a) * h, (a + 1) * h
        lvl.append(dict(x=cx - 0.95 * h, y=cy - 0.95 * h, lab=plev[a - 1], ha="right"))
    for b in (1, 2, 3):   # individual parameter levels along lower-right edge (cells with a = 1)
        cx, cy = ox + (b - 1) * h, (b + 1) * h
        lvl.append(dict(x=cx + 0.95 * h, y=cy - 0.95 * h, lab=ilev[b - 1], ha="left"))
    names += [dict(x=ox - 3.0 * h, y=0.25 * h, lab=f"{pop}\n(population level)", angle=-45),
              dict(x=ox + 3.0 * h, y=0.25 * h, lab=f"{ind}\n(individual level)", angle=45)]
    titles.append(dict(x=ox, y=7.25 * h, lab=dim))
P, C, L, N, T = map(pd.DataFrame, (polys, cells, lvl, names, titles))
C["tcol"] = np.where(C.score.isin([1, 5]), "white", "#1a1a1a")
f1a = (ggplot() + geom_polygon(P, aes("x", "y", group="pid", fill="score"), colour="white", size=0.8)
       + geom_text(C, aes("x", "y", label="lab"), colour=C.tcol.tolist(), size=BASE + 1)
       + geom_text(L[L.ha == "right"], aes("x", "y", label="lab"), ha="right", va="top", size=BASE - 1.5, colour="#444444")
       + geom_text(L[L.ha == "left"], aes("x", "y", label="lab"), ha="left", va="top", size=BASE - 1.5, colour="#444444")
       + geom_text(N[N.angle < 0], aes("x", "y", label="lab"), angle=-45, size=BASE - 1, colour="#1a1a1a", lineheight=1.0)
       + geom_text(N[N.angle > 0], aes("x", "y", label="lab"), angle=45, size=BASE - 1, colour="#1a1a1a", lineheight=1.0)
       + geom_text(T, aes("x", "y", label="lab"), size=BASE + 1, fontweight="bold")
       + scale_fill_manual(values=SCORE_COL, name="Dimension score")
       + coord_fixed(xlim=(-4.6, 2 * gap + 4.6), ylim=(-1.0, 7.7), expand=False)
       + labs(title="A  Dimensions: two parameters, three levels each, combined into a score from 1 to 5")
       + TH + theme(axis_text=element_blank(), axis_title=element_blank(), panel_grid=element_blank(), legend_position="none"))

rng = np.random.default_rng(42)
pts = pd.concat([pd.DataFrame(dict(x=rng.normal(-1.6, 0.45, 11), y=rng.normal(0, 0.55, 11), cls="Non-EPID")),
                 pd.DataFrame(dict(x=rng.normal(1.3, 0.6, 13), y=rng.normal(0, 0.6, 13), cls="EPID"))])
star = pd.DataFrame(dict(x=[0.9], y=[1.45], cls=["Local context"]))
star = pd.DataFrame(dict(x=[1.0], y=[0.75], cls=["Local context"]))
allp = pd.concat([pts, star])
f1b = (ggplot(allp, aes("x", "y", colour="cls", shape="cls", size="cls")) + geom_point()
       + scale_colour_manual(values={"Non-EPID": "#BDB6A6", "EPID": "#2b2b2b", "Local context": DARJEELING1[0]},
                             breaks=["Non-EPID", "EPID", "Local context"], name="")
       + scale_shape_manual(values={"Non-EPID": "o", "EPID": "o", "Local context": "*"}, breaks=["Non-EPID", "EPID", "Local context"], name="")
       + scale_size_manual(values={"Non-EPID": 2.2, "EPID": 2.2, "Local context": 6}, breaks=["Non-EPID", "EPID", "Local context"], name="")
       + labs(x="Component 1", y="Component 2", title="B  Visualization (schematic)")
       + TH + theme(legend_title=element_blank(), axis_text=element_blank(), panel_grid=element_blank(), legend_position="bottom",
                    panel_border=element_rect(colour="#999999", fill=None, size=0.4)))

acts = pd.DataFrame([("Health impact", "Level 1–2", "Active case\nfinding"), ("Health impact", "Level 3", "Expanded testing,\ncare pathways"),
                     ("Health impact", "Level 4–5", "Unified command,\ntriage protocols"), ("Social", "Level 1–2", "Media monitoring,\npretested messages"),
                     ("Social", "Level 3", "Trusted community\nleaders engaged"), ("Social", "Level 4–5", "Rumor control,\nfrequent updates"),
                     ("Economic", "Level 1–2", "Workplace\nmonitoring"), ("Economic", "Level 3", "Coordinated\nworkforce support"),
                     ("Economic", "Level 4–5", "Crisis-adjusted\nbudgeting")], columns=["dim", "lev", "txt"])
acts["dim"] = pd.Categorical(acts.dim, ["Economic", "Social", "Health impact"]); acts["lev"] = pd.Categorical(acts.lev, ["Level 1–2", "Level 3", "Level 4–5"])
f1c = (ggplot(acts, aes("lev", "dim")) + geom_tile(aes(fill="lev"), colour="white", size=1.5, width=0.97, height=0.92)
       + geom_text(aes(label="txt"), size=BASE - 1, colour="#1a1a1a", lineheight=1.05)
       + scale_fill_manual(values={"Level 1–2": "#D6ECF0", "Level 3": "#A3D1DC", "Level 4–5": "#78B7C5"}, guide=None)
       + labs(x="", y="", title="C  Graduated action (examples from the catalog)")
       + TH + theme(panel_grid=element_blank(), axis_text_x=element_text(size=BASE - 0.5), axis_text_y=element_text(size=BASE - 0.5, colour="#1a1a1a")))
stitch([[(f1a, W, 3.0)], [(f1b, 2.9, 2.6), (f1c, W - 2.9, 2.6)]], "Figure1")

# ======================= FIGURE 2: local status + worked example ==============
sc = pd.read_csv(f"{OUT}/epid_mexico_scores.csv")
sc["State"] = sc.state.replace({"Yucatan": "Yucatán"}); sc["label"] = sc.State + " " + sc.year.astype(str)
ORDER = [f"{s} {y}" for s in ["Guerrero", "Yucatán", "Mexico City"] for y in E.YEARS]
sc["label"] = pd.Categorical(sc.label, ORDER); sc["Response"] = np.where(sc.deployed == 1, "Intensified", "Routine")
sc["State"] = pd.Categorical(sc.State, list(STATE_COL))
f2a = status_panel(sc, STATE_COL, TH, BASE)
f2b = (ggplot(sc, aes("year", "incidence", colour="State", group="State"))
       + geom_hline(yintercept=50, linetype="dashed", colour="#555555", size=0.4)
       + geom_hline(yintercept=150, linetype="dotted", colour="#888888", size=0.4)
       + annotate("text", x=2025.22, y=50 * 1.2, label="50", ha="left", size=BASE - 2, colour="#555555")
       + annotate("text", x=2025.22, y=150 * 1.2, label="150", ha="left", size=BASE - 2, colour="#777777")
       + geom_line(size=0.9) + geom_point(aes(fill="Response"), shape="o", size=2.6, stroke=0.9)
       + scale_fill_manual(values={"Intensified": "#3a3a3a", "Routine": "white"}, name="Documented response")
       + scale_colour_manual(values=STATE_COL, name="State")
       + scale_y_continuous(trans=pseudo_log_trans(sigma=1, base=10), breaks=[0, 10, 30, 100, 300, 1000], limits=(0, 1000))
       + scale_x_continuous(breaks=E.YEARS, limits=(2021.8, 2025.4))
       + labs(x="", y="Confirmed cases per 100 000", title="B  Year-close incidence of locally acquired, confirmed dengue")
       + TH + theme(legend_position="right"))
Pm = [("transmission", "Transmission", E.CATEGORICAL), ("mortality", "Mortality (CFR)", E.CATEGORICAL),
      ("perception", "Perception", E.CATEGORICAL_PERCEPTION), ("social_severity", "Social severity", E.CATEGORICAL),
      ("indirect_burden", "Indirect burden", E.CATEGORICAL), ("direct_cost", "Direct cost", E.CATEGORICAL)]
long = pd.concat([pd.DataFrame(dict(label=sc.label, row=nm, val=[m[v] for v in sc[k]], txt=[m[v][0] if m[v] != "Negative" else "Neg" for v in sc[k]],
                                    block="Parameters")) for k, nm, m in Pm])
long["val"] = long.val.replace({"Neutral": "Low", "Intermediate": "Moderate", "Negative": "High"})
dl = pd.concat([pd.DataFrame(dict(label=sc.label, row=nm, val=sc[k].astype(str), txt=sc[k].astype(str), block="Dimension scores"))
                for k, nm in [("sanitary", "Health impact"), ("social", "Social"), ("economic", "Economic")]])
bb = pd.concat([long, dl])
bb["row"] = pd.Categorical(bb.row, (["Health impact", "Social", "Economic"] + [nm for _, nm, _ in Pm])[::-1])
bb["block"] = pd.Categorical(bb.block, ["Parameters", "Dimension scores"])
f2c = (ggplot(bb, aes("label", "row", fill="val")) + geom_tile(colour="white", size=0.6)
       + geom_text(aes(label="txt"), size=BASE - 1.5, colour="#1a1a1a")
       + facet_grid("block ~ .", scales="free_y", space="free")
       + scale_fill_manual(values={**LEVEL_COL, **SCORE_COL}, breaks=["Low", "Moderate", "High", "1", "2", "3", "4", "5"], name="Level / score")
       + labs(x="", y="", title="C  Parameter levels (L/M/H; perception N/I) and dimension scores")
       + TH + theme(axis_text_x=element_text(angle=45, ha="right", size=BASE - 1.5), panel_grid=element_blank(),
                    strip_text_y=element_text(size=BASE - 1.5, angle=-90)))
pc = pd.concat([pd.DataFrame(dict(label=sc.label.astype(str), State=sc.State, Response=sc.Response, dim=nm, x=i, score=sc[k]))
                for i, (k, nm) in enumerate([("sanitary", "Health impact"), ("social", "Social"), ("economic", "Economic")])])
offs = {l: (i - 5.5) * 0.022 for i, l in enumerate(ORDER)}; pc["y"] = pc.score + pc.label.map(offs)
lab_pts = pc[(pc.x == 2) & pc.label.isin(["Guerrero 2023", "Yucatán 2023", "Yucatán 2025"])].copy()
lab_pts.loc[lab_pts.label == "Guerrero 2023", "label"] = "Guerrero\n2023, 2024"
f2d = (ggplot(pc, aes("x", "y", group="label", colour="State", linetype="Response"))
       + geom_hline(yintercept=3, linetype="dotted", colour="#555555")
       + geom_line(size=0.6, alpha=0.85) + geom_point(size=1.2)
       + geom_text(lab_pts, aes(label="label"), nudge_x=0.08, ha="left", size=BASE - 2, show_legend=False, lineheight=1.0)
       + scale_colour_manual(values=STATE_COL, guide=None)
       + scale_linetype_manual(values={"Intensified": "solid", "Routine": "dashed"}, name="")
       + scale_x_continuous(breaks=[0, 1, 2], labels=["Health\nimpact", "Social", "Economic"], limits=(-0.1, 2.9))
       + scale_y_continuous(breaks=[1, 2, 3, 4, 5], limits=(0.8, 5.3))
       + labs(x="", y="Dimension score", title="D  Dimension profiles")
       + TH + theme(legend_position="bottom"))
rt = RT.weekly(); rs = RT.summary(rt)
keep = [("Guerrero", 2023), ("Guerrero", 2024), ("Yucatan", 2023)]
e = rt[[(s, y) in keep for s, y in zip(rt.state, rt.year)]].copy()
e["State"] = e.state.replace({"Yucatan": "Yucatán"}); e["panel"] = e.State + " " + e.year.astype(str)
e["call"] = np.where(e.epid == 1, "Local EPID", "Below threshold")
vr = pd.DataFrame([dict(panel=f"{s.replace('Yucatan','Yucatán')} {y}", wk=v[0]) for (s, y), v in RT.FIRST_RESPONSE.items()])
f2e = (ggplot(e, aes("epi_week", "ytd_incidence"))
       + geom_hline(yintercept=50, linetype="dashed", colour="#555555", size=0.35)
       + geom_vline(vr, aes(xintercept="wk"), colour=DARJEELING1[0], size=0.6)
       + geom_line(aes(colour="State"), size=0.6)
       + geom_point(aes(colour="State", fill="call"), shape="o", size=1.3, stroke=0.5)
       + facet_wrap("~panel", nrow=1)
       + scale_colour_manual(values={"Guerrero": STATE_COL["Guerrero"], "Yucatán": STATE_COL["Yucatán"]}, guide=None)
       + geom_text(vr.assign(y=[380 if p == "Guerrero 2023" else 4 for p in vr.panel], lab="first dated\nresponse"), aes(x="wk", y="y", label="lab"), ha="left", nudge_x=1.2, va="top", size=BASE - 2.5, colour=DARJEELING1[0], lineheight=1.0)
       + scale_fill_manual(values={"Local EPID": "#3a3a3a", "Below threshold": "white"}, name="Real-time classification")
       + scale_y_continuous(trans=pseudo_log_trans(sigma=1, base=10), breaks=[0, 10, 50, 100, 300], limits=(0, 420))
       + scale_x_continuous(breaks=[1, 13, 26, 39, 52])
       + labs(x="Epidemiological week", y="Year-to-date per 100 000", title="E  Real-time rescoring from each weekly bulletin")
       + TH + theme(legend_position="bottom"))
stitch([[(f2a, W, 2.2)], [(f2b, W, 2.5)], [(f2c, W, 3.2)], [(f2d, 2.9, 2.6), (f2e, W - 2.9, 2.6)]], "Figure2")
print(rs.to_string())

"""Panel A of main-text Figure 1: the local part of the EPID status cycle, with the 12 worked-example
state-years placed by their classification (marker fill = documented response). Imported by make_main_figures.py."""
import pandas as pd
from plotnine import *

def status_panel(sc, STATE_COL, TH, BASE):
    EPID_FILL, EPID_LINE, DESC_FILL, DESC_LINE = "#DDF1EE", "#00A08A", "#F3EFE6", "#8A8A8A"
    boxes = pd.DataFrame(dict(
        lab=["Emergence (EID)", "Endemic", "Local EPID", "Local extinction"],
        x=[1.25, 1.25, 4.35, 4.35], y=[2.75, 0.95, 1.85, 3.55], kind=["d", "d", "e", "d"]))
    bw, bh = 1.05, 0.36
    boxes = boxes.assign(xmin=boxes.x - bw, xmax=boxes.x + bw, ymin=boxes.y - bh, ymax=boxes.y + bh)
    # bidirectional transitions of the local cycle (as in the scheme's continuum figure)
    arr = pd.DataFrame(dict(x=[2.30, 2.30, 2.30, 4.35], y=[2.95, 2.55, 1.15, 3.19],
                            xend=[3.30, 3.30, 3.30, 4.35], yend=[3.40, 2.05, 1.65, 2.21]))
    # right-hand column: state-years by classification
    sy = sc[["State", "year", "epid", "deployed"]].copy(); sy["State"] = sy.State.astype(str)
    rows = []
    def chips(df, y0, x0=7.05, dx=1.62, per_row=3, dy=0.40):
        for k, (_, r) in enumerate(df.iterrows()):
            rows.append(dict(x=x0 + dx * (k % per_row), y=y0 - dy * (k // per_row), State=r.State,
                             lab=f"{r.State} {r.year}", resp="Intensified" if r.deployed else "Routine"))
    chips(sy[(sy.epid == 1)], 3.20)
    chips(sy[(sy.epid == 0) & (sy.State != "Mexico City")], 2.05)
    rows.append(dict(x=7.05, y=0.30, State="Mexico City", lab="Mexico City 2022–25", resp="Routine"))
    ch = pd.DataFrame(rows); ch["State"] = pd.Categorical(ch.State, list(STATE_COL))
    heads = pd.DataFrame(dict(x=[6.85] * 3, y=[3.62, 2.47, 0.72],
                              lab=["Classified as local EPID", "Endemic, below the published threshold",
                                   "No local transmission (imported cases only)"],
                              col=[EPID_LINE, "#555555", "#555555"]))
    leaders = pd.DataFrame(dict(x=[5.45, 2.35], y=[1.85, 0.95], xend=[6.70, 6.70], yend=[3.30, 2.10]))
    p = (ggplot()
         + annotate("rect", xmin=0.05, xmax=5.65, ymin=0.15, ymax=4.15, fill="none", colour="#BBBBBB", linetype="dashed", size=0.4)
         + annotate("text", x=0.18, y=4.0, label="Local scale: one territory", ha="left", va="center", size=BASE - 2.5, colour="#555555")
         + geom_segment(arr, aes("x", "y", xend="xend", yend="yend"), colour="#555555", size=0.45,
                        arrow=arrow(length=0.07, type="closed", ends="both"))
         + geom_rect(boxes[boxes.kind == "d"], aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), fill=DESC_FILL, colour=DESC_LINE, size=0.4)
         + geom_rect(boxes[boxes.kind == "e"], aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), fill=EPID_FILL, colour=EPID_LINE, size=0.9)
         + geom_text(boxes, aes("x", "y", label="lab"), size=BASE - 1.5, colour="#1a1a1a")
         + annotate("text", x=4.35, y=1.85 - 0.62, label="priority status: graded action", size=BASE - 3, colour=EPID_LINE)
         + geom_text(heads, aes("x", "y", label="lab"), ha="left", size=BASE - 2, colour=heads.col.tolist(), fontweight="bold")
         + geom_point(ch, aes("x", "y", colour="State", fill="resp"), shape="o", size=2.6, stroke=0.9, show_legend=False)
         + geom_text(ch, aes("x", "y", label="lab"), nudge_x=0.13, ha="left", size=BASE - 2.5, colour="#1a1a1a")
         + annotate("text", x=11.95, y=0.30, label="filled: response intensified; open: routine", ha="right", size=BASE - 3, colour="#666666")
         + scale_colour_manual(values=STATE_COL) + scale_fill_manual(values={"Intensified": "#3a3a3a", "Routine": "white"})
         + scale_x_continuous(limits=(0, 12), expand=(0, 0)) + scale_y_continuous(limits=(0, 4.2), expand=(0, 0))
         + labs(x="", y="", title="A  Local status cycle of the EPID scheme and the 12 worked-example state-years")
         + TH + theme(axis_text=element_blank(), panel_grid=element_blank(), legend_position="none"))
    return p

"""Real-time (as-published) weekly rescoring of Guerrero and Yucatan, 2022-25.
Each week uses the cumulative confirmed cases and deaths printed in that week's Panorama
edition; year-to-date incidence is scored against the annual cut-offs. The Hurricane Otis
disruption indicator counts only from epidemiological week 43 of 2023 (landfall Oct 25)."""
import os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import epid_scoring as E
HERE = os.path.dirname(os.path.abspath(__file__))
# first dated escalation indicator (I1-I6 protocol; appendix table S3.5)
FIRST_RESPONSE = {("Guerrero", 2023): (34, "2023-08-26", "SGI-SP priority state (I2)"),
                  ("Guerrero", 2024): (2, "2024-01-07", "federal surge in Acapulco (I3, I5)"),
                  ("Yucatan", 2023): (34, "2023-08-26", "SGI-SP priority state (I2)")}

def weekly():
    d = pd.read_csv(f"{os.path.dirname(HERE)}/data/panorama_weekly_asof_guerrero_yucatan.csv")
    d = d[d.year.isin(E.YEARS)].dropna(subset=["cum_confirmed"])
    out = []
    for _, r in d.iterrows():
        k = (r.state, int(r.year)); deaths = 0 if pd.isna(r.cum_deaths) else int(r.cum_deaths)
        inc = r.cum_confirmed / E.POP_CONAPO[k] * 1e5
        w = dict(E.DEFAULT_W)
        if k == ("Guerrero", 2023) and r.epi_week < 43: w["shock"] = 0.0
        c = E.classify(r.state, k[1], inc=inc, w=w, cases={k: int(r.cum_confirmed)}, deaths={k: deaths})
        out.append(dict(state=r.state, year=k[1], epi_week=int(r.epi_week), extract_date=r.extract_date,
                        cum_confirmed=int(r.cum_confirmed), cum_deaths=deaths, ytd_incidence=inc,
                        sanitary=c["sanitary"], social=c["social"], economic=c["economic"], epid=c["epid"]))
    return pd.DataFrame(out).sort_values(["state", "year", "epi_week"])

def summary(rt):
    rows = []
    for (s, y), d in rt.groupby(["state", "year"]):
        e = d[d.epid == 1]; f = e.iloc[0] if len(e) else None
        fr = FIRST_RESPONSE.get((s, y))
        rows.append(dict(state=s, year=y, weeks_with_call=len(e), year_close_call=int(E.classify(s, y)["epid"]),
                         first_call_week=None if f is None else int(f.epi_week),
                         first_call_bulletin=None if f is None else f.extract_date,
                         ytd_incidence_at_first_call=None if f is None else round(f.ytd_incidence, 1),
                         deaths_at_first_call=None if f is None else int(f.cum_deaths),
                         first_response_week=None if fr is None else fr[0], first_response_date=None if fr is None else fr[1],
                         first_response_indicator=None if fr is None else fr[2],
                         call_minus_response_weeks=None if (f is None or fr is None) else int(f.epi_week) - fr[0]))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # console_log.txt in UTF-8 on every OS
    rt = weekly(); s = summary(rt)
    os.makedirs(f"{os.path.dirname(HERE)}/results", exist_ok=True)
    rt.to_csv(f"{os.path.dirname(HERE)}/results/epid_realtime_weekly.csv", index=False, lineterminator="\n")
    s.to_csv(f"{os.path.dirname(HERE)}/results/epid_realtime_summary.csv", index=False, lineterminator="\n")
    print(s.to_string())

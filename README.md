# EPID worked example: dengue in Guerrero, Yucatán, and Mexico City, 2022–25 (replication package v4, revision 1)

This package regenerates every number, table, and figure of the worked example in "Making outbreak escalation auditable: the Escalating Priority Infectious Diseases (EPID) scheme for proportionate public health action" (eClinicalMedicine, eclinm-D-26-05830, revision 1), from sourced inputs.

```bash
pip install -r code/requirements.txt     # Python 3.10 or later; code/requirements-lock.txt for the exact verified versions
bash code/run_all.sh                     # macOS / Linux (uses $PYTHON, else python3, else python)
python code/run_all.py                   # any OS, including Windows
```

Both runners end with "ALL CHECKS PASSED". Scripts are in `code/`; inputs are in `data/`, derived tables in `results/`, and figures in `figures/`. All paths are resolved relative to `code/`, so the package can be moved anywhere and run from any working directory.

## Files

| File | Role |
|---|---|
| `code/epid_scoring.py` | Single source of truth: year-close inputs with provenance (edition, page, extract or access date), CONAPO 2020–70, INEGI 2020 and Panorama-implied denominators, scoring rules and cut-offs, and response coding with the I1–I6 protocol |
| `code/epid_generate_all.py` | Year-close scores and derived tables in `results/`: state-year scores (appendix table S2), input table (S3.1), rule enumeration (S3.10), sensitivity grid (S3.7), incidence-error Monte Carlo (S3.8), boundary margins (S3.9), and `epid_numbers_for_text.json` |
| `code/epid_cutoff_sensitivity.py` | Sensitivity of the 12 classifications to the illustrative cut-offs and to the trigger level (appendix table S3.11): one-at-a-time and joint scaling of the cut-offs by 0·5 to 2, data and rules unchanged. Added in revision 1 |
| `code/realtime.py` | Weekly real-time rescoring of Guerrero and Yucatán from each Panorama edition as published (main text, "Classifications in real time"; appendix section S3.5) |
| `data/panorama_weekly_asof_guerrero_yucatan.csv` | Input to `realtime.py`: cumulative confirmed cases and deaths printed in each weekly edition of the Panorama Epidemiológico de Dengue, 2022–26, with edition file, information date, URL and access date |
| `data/author_figures/FigureS1_continuum.png` | Authors' schematic of the status continuum (appendix figure S1); copied, not generated |
| `code/panel_status.py` | Panel A of main-text figure 2 (local status cycle with the 12 state-years) |
| `code/make_main_figures.py` | Main-text figures 1 and 2, vector PDF with embedded editable fonts and 600 dpi LZW TIFF, 7.4 inches wide |
| `code/make_supp_figures.py` | Appendix figures S2–S6 (PNG 300 dpi and PDF) |
| `code/check_outputs.py` | Asserts that the outputs reproduce every number quoted in the manuscript |
| `code/run_all.sh` / `code/run_all.py` | Run the pipeline in order (bash / cross-platform) |
| `MANIFEST.sha256` | Checksums of every file in the package as released |

## Correspondence with the manuscript

| Manuscript item | Produced by | Output |
|---|---|---|
| Figure 1 (scheme: dimensions, schematic visualization, graded action) | `code/make_main_figures.py` | `figures/Figure1.pdf`, `figures/Figure1.tif` |
| Figure 2A–D (local status; year-close incidence; parameter levels and scores; dimension profiles) | `make_main_figures.py`, `panel_status.py` | `figures/Figure2.pdf`, `figures/Figure2.tif` |
| Figure 2E and "Classifications in real time" | `realtime.py`, `make_main_figures.py` | `results/epid_realtime_weekly.csv`, `results/epid_realtime_summary.csv` |
| Year-close incidence, scores, classifications, sensitivity results quoted in the text | `code/epid_generate_all.py` | `results/epid_numbers_for_text.json` |
| Appendix table S2; tables S3.1, S3.7–S3.10 | `code/epid_generate_all.py` | `results/epid_S2_table.csv`, `epid_incidence_table.csv`, `epid_sensitivity_summary.csv`, `epid_sensitivity_grid.csv`, `epid_incidence_error_mc.csv`, `epid_boundary_margins.csv`, `epid_rules_reproducing_transmission_linked.csv` |
| Appendix table S3.11 (cut-off and trigger-level sensitivity) | `code/epid_cutoff_sensitivity.py` | `results/epid_cutoff_sensitivity_oneatatime.csv`, `epid_cutoff_sensitivity_joint.csv`, `epid_cutoff_sensitivity_trigger.csv`, `epid_cutoff_sensitivity_summary.json` |
| Appendix figure S1 (status continuum) | authors' drawing | `figures/FigureS1_continuum.png` |
| Appendix figures S2–S6 | `code/make_supp_figures.py` | `figures/FigureS2_data_provenance`, `S3_confirmation_fraction`, `S4_sensitivity_grid`, `S5_boundary_margins`, `S6_mds` (.png, .pdf) |

## Specification

The final analytic specification is applied identically to all 12 state-years. Cases are year-close (cierre) laboratory-confirmed counts assigned to the state of probable infection; denominators are the official CONAPO 2020–2070 mid-year projections (SSA-DGIS redistribution), with INEGI 2020 and Panorama-implied values as sensitivity analyses. Mortality is the case fatality ratio among confirmed cases (low below 0·1%, moderate to below 1·0%, high at 1·0% or more). A state-year is a local EPID when all three dimension scores reach 3; this rule is illustrative and is not part of the scheme. Responses are coded with the I1–I6 protocol, with the literal coding rule primary and the transmission-linked coding rule as the alternative.

The real-time rescoring uses only the cumulative confirmed cases and deaths printed in each week's Panorama edition, scores year-to-date incidence against the annual cut-offs, and counts the Hurricane Otis disruption indicator only from epidemiological week 43 of 2023. First dated response indicators are August 26, 2023 (week 34; Guerrero and Yucatán) and January 7, 2024 (week 2; Guerrero), from appendix table S3.5.

The cut-offs (`DEFAULT_CUT` in `epid_scoring.py`) were set by the authors for illustration and were not calibrated empirically; `epid_cutoff_sensitivity.py` reports how the classifications change when they are varied. In the manuscript a "call" is now a "classification"; column and variable names in the code and result files keep the earlier word.

## Known limitation

Social severity, indirect burden, and direct cost are incidence brackets and perception is a national constant, so for Guerrero and Yucatán the illustrative rule is equivalent to confirmed incidence above 50 per 100 000. The example demonstrates traceability, not added discrimination; the response coding has not yet been duplicated by an independent coder.

## Reproducibility notes

Random seeds: 20240501 (incidence-error Monte Carlo); 42 (multidimensional scaling in figure S6 and the schematic points in figure 1B). Figures use plotnine with `theme_minimal` and Wes Anderson palettes (hex values from the R package `wesanderson`). Fonts are DejaVu Sans (bundled with matplotlib), set explicitly in every figure script and embedded in the PDFs. With `requirements-lock.txt`, tables, JSON, and the pixels of all figures are identical on macOS, Linux, and Windows; other library versions can shift the figure layout slightly. Tables and JSON are byte-identical across the versions tested (Python 3.11 and 3.14, scikit-learn 1.5 and 1.9); figure S6 (MDS, a visual aid) can differ marginally across scikit-learn versions (Procrustes disparity 0.01), so use `requirements-lock.txt` for an exact copy. The weekly input file was parsed from the Panorama PDFs listed in its `url` column (accessed October 6, 2026); all other inputs are literals in `epid_scoring.py` with their sources.

## License and citation

Released under the MIT License (see `LICENSE`). If you use this package, please cite the article named at the top of this file.

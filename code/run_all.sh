#!/usr/bin/env bash
# Regenerate every number, table and figure of the EPID worked example (v4, revision 1).
# Uses $PYTHON if set, otherwise python3, otherwise python. On Windows: python run_all.py
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../results ../figures
PY="${PYTHON:-$(command -v python3 || command -v python)}"
"$PY" epid_scoring.py                                     # self-check of inputs and rules
"$PY" epid_generate_all.py > ../results/console_log.txt      # year-close scores, tables, sensitivity analyses
"$PY" realtime.py >> ../results/console_log.txt              # weekly real-time rescoring (main text, figure 2E; appendix S3.5)
"$PY" epid_cutoff_sensitivity.py >> ../results/console_log.txt # sensitivity of the classifications to the illustrative cut-offs (revision 1; appendix table S3.11)
"$PY" make_main_figures.py >> ../results/console_log.txt     # main-text figures 1 and 2 (PDF + 600 dpi TIFF)
"$PY" make_supp_figures.py >> ../results/console_log.txt     # appendix figures S1-S6 (PNG + PDF)
"$PY" check_outputs.py                                    # asserts every number quoted in the manuscript
echo "done: results/ and figures/"

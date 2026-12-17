# 10. Pre-final report: issues to fix before submission

Review of `Nystagmus Research - Final Report.pdf` (48 pages) against the Goal 3
data and the modelling results.

## Chapter 7 (findings)

| Where | Issue | Suggested fix |
|---|---|---|
| §7.1.2 | It says the tracker's first and last reversals mark the start and end, saved in `oscillation_events.csv`. In Goal 3 the labels come from **manual full-video review** at about 1 s resolution (`actual oscillations.csv`). | Describe the manual review and the 1 s resolution. |
| Naming | The report calls this data "Goal 2"; the repository calls it Goal 3. | Pick one name. The new chapters avoid the label ("the eight recordings described in Chapter 7"). |
| Finding 2 (CV) | The per-session differences are small (e.g. 4.78% vs 4.76%). The forecasting check shows CV adds nothing once mean RR is known, because CV = SD ÷ mean RR. | Mention that the effect is likely heart-rate level. |
| Finding 3 (10.5 s) | 10.5 s was picked as the largest gap among 30 time points; picking the peak inflates it. Our onset-aligned scan, corrected for testing many lags, found no lag above chance. | Present it as a hypothesis, or add a multiple-comparison correction. |
| Finding 4 | Replaced by the new forecasting chapter (`../report/model_chapters.tex`). | Delete or shorten §7.3.4. |
| Finding 6 | Uses 5 s RMSSD (about 6 beats), below the 10 s minimum for ultra-short RMSSD (Munoz 2015). | Use ≥ 10 s windows, or state the caveat. |
| Analysis exclusions | Findings 2, 3 and 6 drop clustered oscillations (58, 39 and 58 of 92 kept). | State it, and note that the forecasting chapter keeps all 92. |

## Goal 1 (Chapter 6)

The headline result (100% of 32 events below baseline) and the figures come
from `goal1/tools/generate_simulated_sessions.py`, which forces values below
baseline. The report's own conclusion already notes these were mid-semester
demonstration data. Make sure nothing in the abstract or conclusion presents
them as empirical.

## Bibliography

- **Existing entries to verify** (they could not be matched to real papers
  during the review): Simona et al. 2021 (J Neuro-Ophthalmology), Friedrich et
  al. 2023 (IEEE TNSRE), Khan et al. 2021 (BSPC), Cham et al. 2013 (Vision
  Research), Wiggins et al. 2007 (BJO).
- **New entries:** `../report/bibitems.tex` has 48 entries. About half were
  checked against PubMed or the publisher during this work. Those still marked
  `verification = {pending}` in `../references.bib` must be checked; run
  `scripts/96_bibitems.py` to list them.

## Inserting the new chapters
1. Add `\usepackage{colortbl}` to the preamble.
2. Upload `../report/figures/*.png` to an Overleaf folder named `model_figures/`.
3. Paste `../report/model_chapters.tex` after Chapter 7.
4. Delete the old §8.2 Future Work (the new Future Work chapter replaces it).
5. Paste `../report/bibitems.tex` before `\end{thebibliography}`.

The chapters were not compiled locally (no LaTeX installed); braces and
environments were checked by script.

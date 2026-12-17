# Handover: Goal 3 onset-risk forecasting

Read this before working on the modelling. It is a working handover document,
not part of the report.

**Status (December 2026):** modelling complete, report chapters drafted, study
material written. **Nothing here is committed to git yet.** The authors push to
GitHub themselves (`manan576/Nystagmus-Research`, branch `goal3`).

## 1. The task in one paragraph

Single participant (Manan) with infantile nystagmus and head oscillations;
8 recorded sessions in `goal3_1_recording/private_data/sessions/`. Each session has a Polar
H9 RR log (`rr_intervals.csv`) and manually verified oscillation start/end times
(`actual oscillations.csv`). The goal is a research-grade forecasting model:
every second, estimate the chance that an oscillation starts within the next H
seconds, with every choice research-backed. The authors (Lisha and Manan, NSUT
B.Tech project) own the report; this folder supplies the modelling,
Applications and Future Work chapters as LaTeX, and study/viva material.

## 2. Ground rules from the authors (do not break)

1. **Labels are final.** Every session is fully reviewed, even where
   `session_metadata.json` says `in_progress`. Do not treat those as
   contaminated.
2. **Use only the two CSVs.** No video, no re-running the tracker. The
   candidate detector is out of scope.
3. **Ignore Goal 1.** Its headline results come from a simulator
   (`goal1/tools/generate_simulated_sessions.py`). Do not cite them.
4. **Never remove or reshape data to suit a model.** All 92 oscillations are
   targets, including clustered and overlapping ones.
5. **Horizons and history are dynamic**, not fixed at 1–5 s or 15–60 s.
6. **Every decision must be research-backed** with citations
   (`DECISIONS.md` ↔ `references.bib`).
7. **No null-result framing preferred**, but never manufacture an effect.
   Report chance comparisons alongside every headline number.
8. Plain, understandable writing. Don't copy the old report's style.

## 3. Where everything is

```
goal3_2_model/
├── HANDOVER.md               this file
├── README.md                 pipeline overview and run commands
├── DECISIONS.md              D01–D26: decision → reason → citation key (+ open items)
├── references.bib            all sources; `verification` field = web-checked / pending
├── config.yaml               every tunable value
├── requirements.txt
├── src/                      library code (data, features, labels, models, evaluation, reporting)
├── scripts/                  numbered pipeline steps 00–97 (run in order)
├── tests/                    12 rule tests (causality, labels, metrics, A3 no-leak)
├── exploration/              pre-pipeline analyses that decided what to model (+ logs/)
├── report/
│   ├── model_chapters.tex    3 chapters: Forecasting, Applications, Future Work
│   ├── bibitems.tex          48 \bibitem entries in citation order
│   └── figures/              11 PNG figures (300 dpi)
└── study/                    00_INDEX.md … 10_report_review.md: plain-language study + viva prep
```

Key results: `../goal3_3_results/final/VERDICT.md`, `all_metrics.csv` (every model ×
horizon × operating point × every metric), `headline.csv`, `matched_fa.csv`,
`final_model_card.json`, `final_model_weights.csv`, `example_rows.csv`.

## Folder split (GitHub uploads at most 100 files at a time)

Goal 3 is split into four folders that sit side by side at the repository root:

| Folder | Contents | Files |
|---|---|---|
| `goal3_1_recording/` | recorder code, its tests and README, and the data (`private_data/sessions/`) | 39 |
| `goal3_2_model/` | this folder: model code, scripts, tests, exploration, report, study | 86 |
| `goal3_3_results/` | results: a1, a1r, comparison, final, tables, run logs | 90 |
| `goal3_4_results_a2_a5/` | results: a2, a3, a3_dynamic, a4, a5 | 48 |

Paths are set in `config.yaml` (`sessions`, `results`, `results_extra`).
`src/config.py` routes each result subfolder to the right place
(`results_path`) and searches both result folders (`results_glob`).

## 4. Results at a glance

**Final model: A3-level+hist**, a one-second hazard (elastic-net logistic) on
14 inputs (mean RR over 10–300 s as within-day z-scores, plus 8 event-history
features), converted with P(H) = 1 − (1 − h)^H.

| | Value | Chance / baseline |
|---|---|---|
| Warned at H = 90 s, ≤ 10 FA/h | **82/91 = 90.1%** | random alarm 73.7%, p = 0.037 (62% fewer misses) |
| False alarms/h; alarm on | 9.7; 31.8% | |
| Within-day AUC gain from mean RR over history alone (30 s) | +0.048 [0.014, 0.090], 5/6 days | |
| Heart-rate signal test (49 event-time refits, mean RR alone, 10 s) | real 0.708 vs max surrogate 0.646 | p = 0.02 |
| Calibration slope 30 / 60 / 90 s | 1.02 / 0.86 / 0.75 | 1 = perfect |

**Other findings:**
- Lower heart rate than usual means higher risk; this is a slow level over
  minutes, not variability.
- Findings 2 (CV) and 3 (RR rise) add nothing to forecasting.
- Boosted trees (A2) and MiniRocket (A4) are worse than logistic regression.
- The unsupervised HMM (A5) finds 2.5× more onsets in the lowest-heart-rate
  state.
- History alone is a strong reference; at short horizons it warns as many
  onsets as the heart-rate models.

## 5. Status: what is verified and how

| Item | Status | How verified |
|---|---|---|
| Causality, labels, metrics, A3 no-leak | ✅ | `python -m unittest discover -s tests` (12 tests pass) |
| A0–A5 results | ✅ | produced by scripts 20–90; logs in `../goal3_3_results/*.log` |
| Final model export | ✅ | `scripts/97` reproduces weights and example outputs quoted in study/ |
| Exploration 01–05 | ✅ re-run | rebuilt from original source; reproduce the original numbers (logs in `exploration/logs/`; 01 HR d = −1.25 vs −1.23 because artefacts are now excluded) |
| Figures | ✅ visually inspected | `scripts/95` |
| LaTeX | ⚠️ not compiled | no LaTeX on this machine; braces and environments checked by script |
| References | ⚠️ partial | about half web-checked; `scripts/96_bibitems.py` lists the pending ones |
| Event-time surrogate test for the final model | ❌ not run | stopped: about 1 h per config with history features. Only mean RR alone at 10 s was done |

## 6. How to reproduce (from repository root)

```bash
python3 -m venv .venv && .venv/bin/pip install -r goal3_2_model/requirements.txt
.venv/bin/python goal3_2_model/scripts/00_build_dataset.py        # data summary (seconds)
.venv/bin/python goal3_2_model/scripts/20_a1_logistic.py          # A0 + A1, 6 horizons (~30 min)
.venv/bin/python goal3_2_model/scripts/20_a1_logistic.py A1-level A1-level+hist   # level variants
.venv/bin/python goal3_2_model/scripts/21_a1_signature_check.py   # Findings 2/3 check (~10 min)
.venv/bin/python goal3_2_model/scripts/30_a2_gbm.py               # A2 (~10 min)
.venv/bin/python goal3_2_model/scripts/40_a3_hazard.py            # A3 at 10/30/60 s (~10 min)
.venv/bin/python goal3_2_model/scripts/45_a3_dynamic_horizon.py   # A3 at 5–180 s (~5 min)
.venv/bin/python goal3_2_model/scripts/50_day_recalibration.py    # day-rate variants (~15 min)
.venv/bin/python goal3_2_model/scripts/60_compare.py              # paired comparisons
.venv/bin/python goal3_2_model/scripts/70_a4_minirocket.py        # A4 (~10 min)
.venv/bin/python goal3_2_model/scripts/80_a5_hmm_states.py        # A5 (~3 min)
.venv/bin/python goal3_2_model/scripts/90_final_evaluation.py     # goal3_3_results/final tables
.venv/bin/python goal3_2_model/scripts/95_report_figures.py       # figures
.venv/bin/python goal3_2_model/scripts/96_bibitems.py             # bibliography + pending list
.venv/bin/python goal3_2_model/scripts/97_export_final_model.py   # model card, weights, examples
(cd goal3_2_model && ../../.venv/bin/python -m unittest discover -s tests -v)
```

- **Timings:** on a 10-core Mac.
- **Optional:** `22_a1_surrogates.py` is the slow event-time surrogate test (see §8).
- **Seed:** 20261204 everywhere.

## 7. Traps (each one was hit and fixed; do not "helpfully" undo)

1. **Pooling days inverts effects** (Simpson's paradox). Keep the causal
   within-day z-score (D09).
2. **Heart-rate-only models score ~0.3 pooled AUC but ~0.7 within-day.** This
   is not a bug; it comes from the z-score. Report both AUCs (D15a).
3. **Artefact filter cascade.** The reference median must include rejected
   beats, or a genuine HR shift gets rejected for minutes (685 vs 299 beats).
4. **Causality.** Features use `Packet_Received_s ≤ t`, not just
   `RR_Time_s ≤ t`. Do not simplify.
5. **A3's `__tte__` column** is appended as the last feature only so `fit` can
   build the 1 s label; `predict` drops it. A test guards this. Don't remove the
   column or reorder it.
6. **Thresholds are frozen from training days**, so test FA/h drifts (9.4–15.1).
   Never re-tune on test data except in the explicitly labelled
   `matched_fa.csv` comparison.
7. **Long horizons look great by luck:** a random alarm reaches 80–92% at
   90–180 s. Always quote chance level and p next to event sensitivity.
8. **No resampling or class weights** (D14a). Use thresholds instead.
9. **Results live outside this folder.** Write and read them only through
   `results_path` / `results_glob`, or a2–a5 outputs land in the wrong folder
   and the 100-file upload limit breaks.
10. **LightGBM won't load** on this Mac without Homebrew `libomp`. Use
   scikit-learn's HistGradientBoosting (same algorithm).
11. **HMM:** use the forward-only filtered posterior; `predict_proba` in
    hmmlearn is smoothed and uses the future.
12. **The first oscillation of a day is usually missed.** Don't present the
    3 Dec 12.9-min row as heart rate warning on its own; its out-of-fold risk
    was 8.8% against a 23.8% threshold.
13. **The report's §7.1.2 describes the wrong label source** (tracker vs manual
    review). See `study/10_report_review.md`.

## 8. Open decisions and next steps

**Blocking for submission:**
- Check every `verification = {pending}` reference (`scripts/96_bibitems.py`
  lists them), and the suspect existing ones in `study/10_report_review.md`.
- Compile the LaTeX in Overleaf (insertion steps in `study/10_report_review.md`).
- Decide the primary false-alarm budget (D16a). 10/h is used; 5/h is the
  stricter alternative (83.5% warned, p = 0.010, alarm on 19.5%).

**Informational / optional:**
- Run the event-time surrogate test for the final model
  (`22_a1_surrogates.py` pattern with A3; about 1 h per config).
- Cite `schelter2006significance` and `cook2013implanted` (added to
  `references.bib`) in the evaluation section if the random-alarm basis needs
  more support.
- Ask Manan about activity during sessions, to separate calm from a task as the
  low-heart-rate explanation.
- Fix `goal3_1_recording/README.md`, which says Goal 3 is not intended for prediction. The
  authors say that's wrong. It was left untouched because it is the authors'
  file.

**Do not do without checking back with the authors:**
- Commit or push.
- Change labels or drop events.
- Change the final-model choice or headline numbers.
- Cite Goal 1 results.

## 9. Data change made

`goal3_1_recording/private_data/sessions/SESS_20261122_202328/rr_intervals.csv`, line 12:
`RR_Time_s` `34.31630 9` → `34.316309` (stray space). Approved by the user.
Uncommitted.

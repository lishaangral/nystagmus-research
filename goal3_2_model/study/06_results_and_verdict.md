# 6. Results and verdict

Sources: `../../goal3_3_results/final/all_metrics.csv`, `headline.csv`, `matched_fa.csv`,
`VERDICT.md`, and `../../goal3_3_results/comparison/paired_tests.csv`.

## Master comparison (H = 30 s, unseen days, ≤ 10 false alarms/h set on training days)

| Approach | Inputs | Full AUC | Within-day AUC | PR lift | Brier skill | Warned /91 | Random | p | FA/h |
|---|---|---|---|---|---|---|---|---|---|
| A0 | history | 0.821 | 0.607 | 4.20× | 0.222 | 71 | 54.7% | 0.007 | 11.0 |
| A1 | mean RR | 0.373 | **0.716** | 0.79× | −0.081 | 4 | 3.0% | 0.375 | 5.6 |
| A1 | all six | 0.338 | 0.625 | 0.74× | −0.101 | 4 | 2.8% | 0.361 | 5.2 |
| A1 | mean RR + history | 0.779 | 0.650 | 3.60× | 0.167 | 65 | 43.5% | 0.009 | 11.2 |
| A1 | + day rate + history | 0.783 | 0.633 | 3.62× | 0.163 | 65 | 42.5% | 0.007 | 11.4 |
| A2 | mean RR + history | 0.737 | 0.619 | 2.60× | 0.087 | 60 | 40.6% | 0.017 | 11.0 |
| A2 | all six + history | 0.692 | 0.584 | 2.13× | 0.038 | 50 | 32.0% | 0.013 | 10.1 |
| A3 | history | **0.826** | 0.605 | **4.22×** | **0.223** | **73** | 57.0% | **0.003** | 12.7 |
| **A3** ⭐ | **mean RR + history** | 0.787 | 0.657 | 3.89× | 0.187 | 62 | 41.8% | 0.040 | 11.8 |
| A4 | raw RR | 0.438 | 0.512 | 0.82× | −0.230 | 1 | 4.9% | 0.956 | 9.0 |
| A4 | raw RR + history | 0.620 | 0.551 | 1.35× | −0.049 | 32 | 21.7% | 0.106 | 11.2 |
| A5 | states | 0.377 | 0.602 | 0.79× | −0.080 | 0 | — | — | 0.0 |
| A5 | states + history | 0.799 | 0.621 | 3.83× | 0.190 | 68 | 49.2% | 0.008 | 10.8 |

## What heart rate adds

Within-day AUC, with vs without mean RR, paired by test day; 95% CI from a
day bootstrap:

| Comparison | 10 s | 30 s | 60 s | Days improved |
|---|---|---|---|---|
| A3 mean RR + history vs A0 | +0.047 [0.019, 0.081] | +0.048 [0.014, 0.090] | +0.038 [0.010, 0.067] | 5–6 / 6 |
| A1 mean RR + history vs A0 | +0.049 [0.017, 0.086] | +0.043 [0.013, 0.074] | +0.025 [0.013, 0.038] | 5–6 / 6 |
| A3 with vs without, both + day rate + history | +0.055 | +0.054 | +0.051 | 5–6 / 6 |

Every CI is above zero (`fig_heart_rate_gain.png`).

## The final model at every horizon (A3 mean RR + history, ≤ 10 FA/h)

| H | Warned | Random | Fewer misses | p | FA/h | Alarm on |
|---|---|---|---|---|---|---|
| 10 s | 35 (38.5%) | 18.9% | 24% | 0.023 | 15.1 | 4.8% |
| 20 s | 56 (61.5%) | 35.2% | 41% | 0.030 | 12.4 | 9.2% |
| 30 s | 62 (68.1%) | 41.8% | 45% | 0.040 | 11.8 | 13.8% |
| 45 s | 72 (79.1%) | 53.0% | 56% | 0.017 | 11.3 | 18.4% |
| 60 s | 77 (84.6%) | 62.3% | 59% | 0.010 | 9.4 | 23.0% |
| **90 s** | **82 (90.1%)** | 73.7% | **62%** | 0.037 | 9.7 | 31.8% |
| 120 s | 84 (92.3%) | 82.8% | 55% | 0.13 | 10.0 | 42.0% |
| 180 s | 86 (94.5%) | 92.5% | 27% | 0.455 | 7.9 | 49.2% |

**Useful range: 45–90 s** (`fig_dynamic_horizon.png`; the green zone on the
right panel). Beyond 120 s a random alarm does almost as well.

Per-second scores at 30 / 60 / 90 s: specificity 91.4 / 84.5 / 76.7%, NPV
94.3 / 91.2 / 89.0%, MCC 0.430 / 0.394 / 0.357, calibration 1.02 / 0.86 / 0.75.

## Metrics above 90%, and their honest baselines

| Metric | Value | Baseline |
|---|---|---|
| Oscillations warned at 90 s | 90.1% | random alarm 73.7% (62% fewer misses, p = 0.037) |
| NPV at 30 s | 94.3% | 88.9% with no model, so false all-clears are about halved |
| Specificity at 30 s | 91.4% | — |
| Warned at 120 s | 92.3% | random alarm 82.8% (not significant) |

## Example day (`fig_risk_timeline.png`, 3 Dec, unseen)

Risk is low for 13 minutes, jumps with the first cluster and falls when it
ends. The first oscillation of the day was not warned.

## Verdict
1. **Heart rate carries information about upcoming oscillations.** Lower than
   usual for the day means higher risk. This is shown by supervised models (A1,
   event-time surrogate p = 0.02) and by unsupervised states (A5, 2.5×).
2. **It's a slow heart-rate level over minutes, not short-term
   variability.** Findings 2 and 3 don't help forecasts.
3. **Clustering is the strongest single predictor.** Heart rate improves the
   within-day ranking and the margin over chance at 45–90 s, not the raw
   warning count at short windows.
4. **Simple models win** (logistic regression beats trees and MiniRocket).
5. **Final:** A3 mean RR + history, H = 90 s: 90.1% warned, 62% fewer misses,
   9.7 FA/h.

**Direction note:** lower heart rate with higher risk is the *opposite* of a
simple "stress causes oscillations" story. Present it as an observed
association in this participant. Activity was not logged, so calm cannot be
separated from a particular task such as reading.

## Limitations
- One participant, 8 sessions (Fisher 2018).
- At 90 s the alarm is on 32% of the time.
- The first oscillation of a day is rarely warned.
- Activity was not recorded.
- Not tested live: all results are replays of recorded data.
- The event-time surrogate test (49 refits) was run only for mean RR alone at
  10 s; the alarm-level tests use the random-alarm comparison.

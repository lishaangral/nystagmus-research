# 9. Cheat sheet

## Numbers to memorise

**Data**
- 8 recordings · 291.5 min · 23,916 RR intervals
- 299 artefacts (1.25%) · 12 out of range
- 92 oscillations, 91 scorable · 66/92 follow another within 60 s · median gap 23.5 s
- 16,954 decision seconds · 30 s warm-up
- Positive seconds: 4.9 / 11.1 / 16.8 / 24.2% at 10 / 30 / 60 / 120 s
- Pooled false effect d = −1.23

**Features**
- 6 measures × 6 windows (10/15/30/60/120/300 s) = 36
- 8 history features, τ = 10/30/100/300 s
- Final model: 14 inputs

**Testing**
- 8 outer rounds × 7 inner · A1 grid 3 × 3 = 9 · 512 fits per A1 run
- Seed 20261204 · 12 tests

**Models**
- A2: depth 2–3, rounds 100/300, learning rate 0.05, leaf 100
- A4: 84 × 6 × 3 = 1,512 features
- A5: PC1 71%, K = 4, 11.4 → 28.1 per hour (2.5×)

**Final model**
- C = 0.1 in all 8 folds · intercept −6.09 (baseline 0.23%/s)
- Weights: time since last −0.78 · mean RR +0.44 (about 1.5× per SD)
- P = 1 − (1 − h)^H
- H = 90 s: **82/91 = 90.1%** warned · random 73.7% · p = 0.037 · **62% fewer misses** · 9.7 FA/h · alarm on 31.8%
- H = 30 s: specificity 91.4% · NPV 94.3% (vs 88.9%) · MCC 0.430 · full AUC 0.787 · within-day 0.657 · calibration 1.02
- Heart-rate gain over history: +0.048 [0.014, 0.090] at 30 s, on 5/6 days
- Signal test: p = 0.02 (49 refits)
- Budgets at 90 s: 2/h → 60 warned · 5/h → 76 · 10/h → 82 · 20/h → 86 (not significant)

## Glossary

| Term | Meaning |
|---|---|
| RR interval | time between two heartbeats (ms); longer = lower heart rate |
| Mean RR | average RR over a window |
| CV of RR | SD ÷ mean × 100% (*not* cross-validation) |
| RMSSD | root mean square of successive RR differences: beat-to-beat variability |
| z-score (within-day) | (value − day's average so far) ÷ day's spread so far |
| Horizon H | how far ahead the forecast looks |
| Hazard h | chance of onset in the next second |
| At-risk set | seconds when a new onset could start (not during an oscillation) |
| Censoring | seconds whose answer is unknown because the recording ended |
| Hawkes process | each event temporarily raises the chance of another |
| Logistic regression | weighted sum → sigmoid → probability |
| Elastic net | penalty mixing ridge (shrink) and lasso (drop) |
| C / l1_ratio | inverse penalty strength / ridge–lasso mix |
| Log loss | penalty for wrong probabilities; a proper scoring rule |
| Leave-one-day-out | each day is the test day once |
| Nested | settings and threshold chosen in an inner loop on training days only |
| Landmarking | refitting the prediction at each time point, inputs held at "now" |
| Gradient boosting | trees built in sequence, each fixing earlier mistakes |
| MiniRocket | fixed convolution filters that turn a sequence into features |
| PCA | rotates correlated inputs into a few main directions |
| HMM | infers hidden states from observations over time |
| BIC | chooses model size by balancing fit against complexity |
| Filtered vs smoothed | state estimate from the past only vs past + future |
| TP/FP/FN/TN | warned / unnecessary alarm / missed / correctly quiet |
| Sensitivity / specificity | share of positives caught / negatives left quiet |
| PPV / NPV | trust in an alarm / trust in an all-clear |
| F2 | F-score weighting recall more than precision |
| MCC | correlation of predictions with truth using all four cells |
| ROC-AUC | chance a positive second is ranked above a negative one |
| PR-AUC lift | precision–recall area as a multiple of chance |
| Brier skill | probability error improvement over the base rate |
| Calibration slope | 1 = probabilities mean what they say |
| Event sensitivity | share of oscillations warned in advance |
| Random alarm | the model's alarm pattern shifted to random times; chance level |
| Time in warning | share of seconds the alarm is on |
| False-alarm budget | maximum false alarms per hour allowed when picking the threshold |

# 5. The models, explained from scratch

All approaches except A2 use the same engine, logistic regression. Learn the
engine once; each approach is a small change to it.

## What a "model" is

A model is a recipe that turns numbers in (the 14 inputs) into a probability
out. Its adjustable dials are **weights**.
- **Training** turns the dials until the answers match the past.
- **Testing** uses the frozen recipe on an unseen day.

## The engine: logistic regression

1. **Score** = intercept + w₁x₁ + w₂x₂ + … (a weighted sum).
2. **Probability** = 1 / (1 + e^(−score)), the **sigmoid**. It squeezes any
   score into 0–1; a score of 0 gives 50%.

**The sign of a weight gives its direction:** positive raises risk, negative
lowers it. Inputs are standardised first (mean 0, SD 1, on training days
only), so the weights can be compared.

Training finds the weights with the lowest log loss, using the saga algorithm
for up to 5,000 steps.

### Why logistic regression
1. **It fits the question.** Each second is a yes/no question and we need a
   probability. Asked every second, it is the **discrete-time hazard model**
   from survival analysis (Singer & Willett 1993); refitting every second is
   **landmarking** (van Houwelingen 2007).
2. **Fancier models aren't better on average.** Across 71 clinical studies,
   there was no average advantage of ML over logistic regression; the AUC
   difference at low risk of bias was 0.00 (Christodoulou 2019).
3. **Little data.** About 90 oscillations; the final model has only 15
   numbers to learn.
4. **Honest probabilities.** Calibration slope 1.02 at 30 s.
5. **Readable.** The weights *are* the finding.

We still tested the alternatives (A2 trees, A4 MiniRocket); both did worse.

## The elastic-net penalty

- **The problem:** with few events the model can memorise noise (overfitting),
  like a student who memorises last year's answers.
- **The fix:** total cost = mistakes + a penalty for large weights. A weight
  must earn its size.

| Penalty | Effect | Analogy |
|---|---|---|
| L2 (ridge) | shrinks all weights, none to exactly 0 | a tax on every salary |
| L1 (lasso) | sets weak weights to exactly 0 (drops inputs) | firing those who contribute nothing |
| **Elastic net** (Zou & Hastie 2005) | both | taxes everyone, fires the useless |

**Why the mix:** the six mean-RR windows are nearly the same number. Lasso
alone would pick one at random. Elastic net keeps them together (the L2 part)
and still drops useless inputs (the L1 part).

**The dials:**
- **C:** small = strong penalty. Tried 0.01, 0.1, 1; **0.1 chosen in all 8
  folds**.
- **l1_ratio:** 0 = ridge, 1 = lasso. Tried 0.1, 0.5, 0.9; mostly 0.1 (4
  folds), so mostly ridge, which fits correlated inputs.
- **In the final refit:** `n_onsets_60` got exactly 0 (dropped, because it
  repeats the fading sums), and the six RR windows share the weight.

**Formula (scikit-learn):** minimise C × (log loss) + l1_ratio·Σ|w| +
((1 − l1_ratio)/2)·Σw².

## "Hazard"

**Hazard** is the chance the event happens in the next instant, given it
hasn't happened yet. "Logistic hazard" = logistic regression used once per
second to estimate that risk.

---

## A0: history only (the reference)

- **What:** logistic regression on the 8 event-history features only. Same
  engine and grid as A1, so only the inputs differ.
- **Why:** oscillations cluster. Any heartbeat model must beat this.

| Inputs | Full AUC | Within-day AUC | Warned (of 91, H = 30 s) | Random | p | FA/h |
|---|---|---|---|---|---|---|
| history | 0.821 | 0.607 | 71 | 54.7% | 0.007 | 11.0 |

- **Showed:** clustering alone is the strongest single predictor.
- **Weakness:** it is blind before the first oscillation of a day.

## A1: logistic regression with heartbeat features (one model per horizon)

| Variant | Inputs | Full AUC | Within-day AUC | Warned | Random | p |
|---|---|---|---|---|---|---|
| A1-level | mean RR | 0.373 | **0.716** | 4 | 3.0% | 0.38 |
| A1-physio | all 6 measures | 0.338 | 0.625 | 4 | 2.8% | 0.36 |
| A1-full | all 6 + history | 0.769 | 0.630 | 65 | 40.5% | 0.004 |
| A1-level+hist | mean RR + history | 0.779 | 0.650 | 65 | 43.5% | 0.009 |
| A1-day | day rate only | 0.735 | 0.365 | 66 | 71.6% | — |
| A1-day+hist | day rate + history | 0.816 | 0.578 | 71 | 55.4% | — |
| A1-level+day+hist | mean RR + day rate + history | 0.783 | 0.633 | 65 | 42.5% | 0.007 |

What it showed:
1. **Mean RR is the useful measure.** Best within-day ranking (0.716). Longer
   RR (lower heart rate than usual) means higher risk.
2. **The signal is real.** With event times shifted and the model refitted 49
   times, the real AUC (0.708 at 10 s) beat all 49 (mean 0.510, max 0.646;
   p = 0.02).
3. **The report's signatures add nothing** (`fig_signature_check.png`, step 21):

   | Change | 10 s | 30 s | 60 s |
   |---|---|---|---|
   | + CV (Finding 2) | −0.001 [−0.008, 0.004] | −0.049 [−0.105, −0.010] | −0.057 [−0.121, −0.011] |
   | + RR rise (Finding 3) | −0.001 | −0.006 | +0.001 |
   | all six vs mean RR | −0.026 | −0.090 | −0.097 |

   CV alone scores 0.42–0.49 and rise alone 0.45–0.50 (chance). CV = SD ÷ mean
   RR, so a lower heart rate (longer mean RR) lowers CV by itself. Finding 2
   most likely reflects heart-rate level.
4. **Heart rate alone can't raise alarms on a new day** (4 warned). It knows
   *when within a day* risk is higher, not *how busy* the day is. History
   supplies that.
   > "Heart rate tells us when within a day; history tells us how busy the day
   > is. You need both."
5. **Day rate didn't help.** Within a day it mostly tracks elapsed time,
   because the estimate falls as quiet time accumulates.

## A2: gradient-boosted trees

- **Tree:** a flowchart of yes/no questions.
- **Boosting:** trees are built one after another, each fixing the previous
  ones' mistakes (Friedman 2001), using the histogram method of LightGBM (Ke
  2017).
- **Speciality:** thresholds and interactions ("low HR matters only after a
  recent oscillation").
- **Settings:** depth 2–3, 100/300 rounds, learning rate 0.05, leaf ≥ 100
  seconds, L2 1.0. Kept conservative because an unrestricted version scored
  below chance in exploration.

| Variant | Inputs | Full AUC | Within-day AUC | Warned | Random | p |
|---|---|---|---|---|---|---|
| A2-level | mean RR | 0.341 | 0.558 | 9 | 3.8% | 0.03 |
| A2-level+hist | mean RR + history | 0.737 | 0.619 | 60 | 40.6% | 0.017 |
| A2-full | all 6 + history | 0.692 | 0.584 | 50 | 32.0% | 0.013 |

- **Showed:** worse than logistic regression. With mean RR + history it is
  −0.045 at 10 s and −0.031 at 30 s versus A1 (CIs exclude 0), and level at
  60 s.
- **Why:** about 90 events is too few to learn interactions, and the signal is
  simple.

## A3: the one-second hazard (the final model's family)

**The one change:** A1 trains a model per window. A3 trains **one model** on
"will an oscillation start in the next 1 second?" and calculates any window:

> **P(onset within H s) = 1 − (1 − h)^H**

### Where the formula comes from
- The chance of no onset in one second is 1 − h.
- In H seconds in a row it is (1 − h)^H.
- So the chance of at least one onset is 1 − (1 − h)^H.

**Dice analogy:** the chance of at least one six in 3 throws is
1 − (5/6)³ = 42%.

This is the **discrete-time survival function** (Singer & Willett 1993),
estimated by the **grouped-time proportional hazards model** (Prentice &
Gloeckler 1978), with h held at its current value (**landmarking**, van
Houwelingen 2007).

**Assumptions:**
- the inputs stay at their current values over the window;
- the seconds are treated as separate trials.

The approximation is good at short windows and weaker at long ones: the
calibration slope is 1.02 / 0.86 / 0.75 at 30 / 60 / 90 s. A3 ranks as well as
the per-window A1 models (0.657 vs 0.650 at 30 s), so the conversion loses
nothing in ranking.

**Why A3:**
- one model gives every window, so the horizon is dynamic with no retraining;
- the training target matches the 1 s label resolution.

### Variants (H = 30 s)

| Variant | Inputs | Full AUC | Within-day AUC | Warned | Random | p | Calibration |
|---|---|---|---|---|---|---|---|
| A3-level | mean RR | 0.249 | 0.595 | 2 | 1.5% | 0.38 | — |
| A3-hist | history | 0.826 | 0.605 | 73 | 57.0% | 0.003 | 0.92 |
| **A3-level+hist** ⭐ | mean RR + history | 0.787 | **0.657** | 62 | 41.8% | 0.040 | **1.02** |
| A3-day+hist | day rate + history | 0.819 | 0.577 | 69 | 56.8% | — | — |
| A3-level+day+hist | mean RR + day rate + history | 0.786 | 0.630 | 61 | 42.0% | — | — |

### The two finalists across windows

| Window | A3-level+hist: warned / random / p | A3-hist: warned / random / p |
|---|---|---|
| 10 s | 35 / 18.9% / 0.023 | 45 / 35% |
| 30 s | 62 / 41.8% / 0.040 | 73 / 57% / 0.003 |
| 60 s | 77 / 62.3% / 0.010 | 81 / 73% / 0.027 |
| **90 s** | **82 (90.1%) / 73.7% / 0.037** | 83 / 80% / 0.06 (n.s.) |
| 120 s | 84 / 82.8% / 0.13 | 83 / 86% |

### Why A3-level+hist is final (even though history-only warns a few more)
1. **At 90 s only the heart-rate version beats chance** (p = 0.037 vs 0.06).
2. **It ranks risk best within days:** +0.048 [0.014, 0.090] over history alone
   at 30 s, on 5 of 6 days.
3. **Its probabilities can be trusted** (calibration 1.02).
4. **It uses the study's discovery**, the heart-rate signal.

### Final model specification

| Item | Value |
|---|---|
| Inputs | 14: mean RR over 10, 15, 30, 60, 120, 300 s (within-day z-scores) + 8 history features |
| Target | onset within the next 1 s |
| Engine | elastic-net logistic, saga, ≤ 5,000 steps, standardised inputs |
| Tuned | C ∈ {0.01, 0.1, 1}, l1_ratio ∈ {0.1, 0.5, 0.9}, by inner log loss on the 1 s target |
| Chosen | C = 0.1 in all 8 folds; l1_ratio 0.1 (4), 0.5 (2), 0.9 (2) |
| Output | h per second; any H via 1 − (1 − h)^H |
| Alarm | threshold from training days for ≤ 10 false alarms/hour |
| Recommended | H = 90 s |

### What it learned

From an all-day refit, for interpretation only (`../../goal3_3_results/final/final_model_weights.csv`):

| Input | Weight per SD | Meaning |
|---|---|---|
| log time since last oscillation | **−0.78** | longer quiet means lower risk (strongest effect) |
| mean RR, 6 windows combined | **+0.44** (30 s window +0.34) | heart rate lower than usual means higher risk; e^0.44 ≈ **1.5×** per SD |
| fading sum τ = 10 s | −0.33 | risk dips right after an oscillation… |
| fading sums τ = 30, 100 s | +0.24, +0.19 | …then stays raised for 1–2 min |
| any prior today | +0.21 | |
| onsets last 60 s | 0.000 | dropped by the L1 part |
| intercept | −6.09 | baseline ≈ **0.23% per second** |

- The windows are correlated, so read the RR weights together, not one by one.
- The per-second hazard has a median of 0.17% and a 95th percentile of 2.2%.

### What it outputs

Three outputs: h (from the model), P within H (calculated), and alarm on/off
(decision). Real out-of-fold outputs on 3 Dec (`example_rows.csv`); the alarm
threshold at H = 60 s for that day is 23.8%:

| Row | h (next 1 s) | P 30 s | P 60 s | P 90 s | Alarm (60 s) | Outcome |
|---|---|---|---|---|---|---|
| A, quiet | 0.12% | 3.6% | 7.0% | 10.4% | off | nothing ✔ |
| B, 21 s before the first oscillation | 0.15% | 4.5% | 8.8% | 12.9% | off | **missed** ✘ |
| C, 11 s before the second | **1.11%** | 28.5% | **48.9%** | 63.5% | **ON** | warned ✔ |

- **Row B is the first-of-day limitation.** The lower heart rate raised the risk
  a little (7.0% → 8.8%), but far below the threshold, because history is
  blank.
- **Row C:** history plus low heart rate means about 7× the risk, and the
  alarm turns on.

### Running one second end to end
1. A new beat updates the six mean-RR z-scores.
2. The 8 history numbers are updated.
3. Score → sigmoid gives h.
4. P90 = 1 − (1 − h)^90.
5. If P90 ≥ threshold, the alarm or cue turns on.

## A4: MiniRocket (features learned from raw heartbeats)

- **Input:** the last 300 s of RR, one value per second, z-scored.
- **Filters:** 84 pattern detectors, each 9 points long, with weights −1 and
  three weights +2.
- **Spacings:** 6 (1, 2, 4, 8, 16, 32 s), covering patterns from 9 s to about
  4 min.
- **Pooling:** each filter records the proportion of positions above a
  threshold (PPV), at 3 thresholds.
- **Total:** 1,512 features, then L2 logistic with C ∈ {0.001, 0.01, 0.1}.
- **Why:** a fast, accurate time-series classifier that needs far less data
  than deep learning (Dempster 2021; Ismail Fawaz 2019).

| Variant | Full AUC | Within-day AUC | Warned | Random | p |
|---|---|---|---|---|---|
| A4-raw | 0.438 | 0.512 | 1 | 4.9% | 0.96 |
| A4-raw+hist | 0.620 | 0.551 | 32 | 21.7% | 0.11 |

- **Showed:** near chance.
- **Why:** the information is "is heart rate lower than usual". One mean-RR
  number captures it; 1,512 detectors bury it with about 90 events.
- **Lesson:** a simple targeted feature beats a feature factory on small data.

## A5: heart-rate states without labels (PCA + HMM)

1. **PCA** (Jolliffe & Cadima 2016) reduces the 6 mean-RR windows to 3
   components. PC1 explains 71% of the variation and loads 0.35–0.44 on every
   window, so it is "heart-rate level vs today's normal".
2. **Hidden Markov model** (Rabiner 1989) finds hidden states from the
   PCA numbers over time, without labels. **Weather-from-umbrellas analogy:**
   you can't see the weather, but you can infer it from umbrellas. K ∈ {2, 3, 4}
   was chosen by BIC (Schwarz 1978); **4 states**.
3. **Filtered** (past-only) state probabilities feed the A1 logistic model.
   Smoothed probabilities would use the future.

**Why:** an independent, unsupervised check of the A1 finding.

| State (fast → slow heart rate) | Hours | Onsets | Per hour |
|---|---|---|---|
| 1, fastest | 1.8 | 21 | 11.4 |
| 2 | 1.1 | 19 | 16.9 |
| 3 | 0.2 | 7 | 39.9 (too little time to rely on) |
| 4, slowest | 1.6 | 44 | **28.1** |

| Variant | Full AUC | Within-day AUC | Warned | Random | p |
|---|---|---|---|---|---|
| A5-states | 0.377 | 0.602 | 0 | — | — |
| A5-states+hist | 0.799 | 0.621 | 68 | 49.2% | 0.008 |

- **Showed:** onsets were **2.5× more frequent** in the slowest-heart-rate state
  than the fastest (`fig_hmm_states.png`), which confirms A1 without labels.
- With history it gave the best matched-FA count at 30 s (66).
- **Not final:** two extra fitted stages, no any-window output, and no clear
  win over A3.

## Summary

| | Plain words | Speciality | Verdict |
|---|---|---|---|
| A0 | weighted sum of history | clustering | strong reference |
| A1 | weighted sum of heart rate (+ history) | readable, honest | heart-rate level is real; variability isn't |
| A2 | many small trees | interactions | worse; too little data |
| **A3** ⭐ | A1 engine on "next second", converted to any window | one model, every horizon, best calibrated | **final** |
| A4 | 1,512 automatic detectors on raw RR | learns its own features | near chance |
| A5 | compress → hidden states → weighted sum | unsupervised check | confirms the low-HR state (2.5×) |

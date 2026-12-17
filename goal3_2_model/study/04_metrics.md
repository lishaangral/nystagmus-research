# 4. How success was measured

## Why accuracy is misleading here

At H = 30 s, 11.1% of seconds are positive. A model that **always says "no"**
is right on every negative second, so it scores 88.9% accuracy while catching
nothing.

| Horizon | Positive seconds | "Always no" accuracy |
|---|---|---|
| 5 s | 2.6% | 97.4% |
| 10 s | 4.9% | 95.1% |
| 30 s | 11.1% | 88.9% |

## Two levels of scoring

| Level | Unit | Question |
|---|---|---|
| Per second | 16,954 decision seconds | Was this second's forecast right? |
| **Per oscillation (main)** | 91 scorable oscillations | Was this oscillation warned in advance? |

**Why per-second sensitivity (64%) is lower than event sensitivity (90%) at
90 s:** the 90 seconds before an onset are all positive seconds. The
oscillation counts as warned if the alarm was on for *any* of them, but every
second without the alarm counts as a per-second miss.

## The confusion matrix (per second)

| | Alarm on | Alarm off |
|---|---|---|
| Onset followed | **TP** (warned correctly) | **FN** (missed) |
| No onset followed | **FP** (unnecessary alarm) | **TN** (correctly quiet) |

### Figure: `fig_confusion_final.png`
- Rows are what really happened; columns are what the model did.
- The colour shows each cell's share of its row.
- From 30 → 60 → 90 s, TP grows and FP grows: the trade-off.

### Final model scores at H = 30 s (TP 1,037 · FP 1,276 · FN 818 · TN 13,597)

| Score | Formula | Value | Meaning |
|---|---|---|---|
| Sensitivity | TP/(TP+FN) | 55.9% | pre-onset seconds with the alarm on |
| Specificity | TN/(TN+FP) | **91.4%** | quiet seconds left quiet |
| PPV | TP/(TP+FP) | 44.8% | when the alarm is on, an onset follows |
| NPV | TN/(TN+FN) | **94.3%** | when the alarm is off, nothing follows (88.9% with no model) |
| Accuracy | | 87.5% | misleading here |
| Balanced accuracy | (sens+spec)/2 | 73.7% | 50% = chance |
| F1 / F2 | | 0.498 / 0.533 | F2 weights recall more |
| MCC | uses all 4 cells | 0.430 | −1 to +1, 0 = chance; not fooled by imbalance (Chicco & Jurman 2020) |
| Cohen's κ | | 0.427 | agreement beyond chance |

## Threshold-free scores

### ROC-AUC
Pick one random positive second and one random negative second. **ROC-AUC is
the chance the model gives the positive one the higher risk.**
- 0.5 is a coin flip; 1.0 is perfect.
- The name comes from the area under the ROC curve (caught vs falsely alarmed,
  across all thresholds).

**Full vs within-day:**
- **Full** pools every second from all 8 days.
- **Within-day** scores each day separately and averages the 6 days with
  oscillations. It answers "on a given day, does risk rise before the
  oscillations?"

Heart-rate-only models score high within-day (0.716) but **below 0.5 pooled**
(0.373). Each day is centred on itself, so even a no-oscillation day has
"high-risk" seconds. Adding history fixes the pooled ranking.

### Other threshold-free scores
- **PR-AUC lift:** area under the precision–recall curve, as a multiple of
  chance. It is more informative than ROC when positives are rare (Saito &
  Rehmsmeier 2015). Final model: 3.9× at 30 s.
- **Brier skill:** squared probability error, compared with predicting the base
  rate. 0 = no better. Final model: +0.187 at 30 s.
- **Calibration slope:** do the probabilities mean what they say? 1.00 is
  perfect. Final model: 1.02 / 0.86 / 0.75 at 30 / 60 / 90 s (Van Calster 2019).

## Event-level scores (main result)

- **Warned oscillation:** the alarm was on at some point between H seconds and
  1 second before the onset. The 1 s minimum equals the label resolution.
- **False alarm** (Winterhalder 2003): when the alarm turns on, it "raises" a
  claim that an onset will come within H s. While it stays on, a new claim is
  counted every H s. A claim is false if no onset follows within its H s.
- Also reported: false alarms per hour, time in warning, lead time.

## Why "maximise warned oscillations" alone isn't enough

An always-on alarm warns 100% of oscillations and is useless. Warning
systems therefore **maximise warnings subject to a false-alarm limit**:
- seizure prediction reports sensitivity at a fixed false-prediction rate
  (Winterhalder 2003);
- too many alarms get ignored, known as alarm fatigue (Sendelbach & Funk 2013).

So the rule is: **the lowest threshold that keeps false alarms ≤ 10 per hour
on the training days.**

## Why 10 false alarms per hour (not "10%")

What we fixed is the **budget** (false alarms per hour), not a risk level. The
risk threshold is then found per training round.

- **In proportion to the events:** the participant had about 19 oscillations
  per hour; 10 per hour is about one unnecessary alarm every 6 minutes.
- **Seizure budgets don't transfer:** seizure studies use about 0.15/h because
  seizures are rare. That would leave our alarm almost never on.
- **It's a use-case setting**, logged as open decision D16a. We also ran 2, 5
  and 20 per hour.

Final model at H = 90 s, by budget:

| Budget (/h) | Warned (of 91) | Random alarm | p | Alarm on |
|---|---|---|---|---|
| 2 | 60 (65.9%) | 38.8% | 0.010 | 8.8% |
| 5 | 76 (83.5%) | 56.4% | 0.010 | 19.5% |
| **10** | **82 (90.1%)** | 73.7% | 0.037 | 31.8% |
| 20 | 86 (94.5%) | 88.8% | 0.25 (n.s.) | 49.3% |

**10 per hour is the highest budget that still clearly beats chance.** 5 per
hour is a defensible stricter alternative.

## The random alarm

**Problem:** an alarm on 32% of the time catches oscillations by luck.

**How it works:**
1. Take the model's real on/off alarm pattern for a day.
2. **Slide it to a random position** in the same day, wrapping round the end.
   It keeps the same total on-time and the same on/off lengths; only the
   timing is wrong.
3. Count how many oscillations it warns.
4. Repeat 1,000 times (300 in the horizon sweep). The average is the **chance
   level**.

- **p-value:** the share of shifts that warned at least as many as the real
  model.
- **Fewer misses:** 1 − (model's miss rate ÷ random miss rate). At 90 s that is
  1 − 9.9/26.3 = **62%**.

**Research basis:**
- **Snyder et al. 2008** (J Neural Eng 5:392–401, web-checked): a warning
  system must beat a chance predictor with the same time in warning.
- **Winterhalder 2003:** the evaluation framework and comparison with random
  predictors.
- **Schelter et al. 2006** (Chaos 16:013108, web-checked): per-patient
  significance tests against random predictors.
- **Andrzejak 2003:** the surrogate (shifting) technique.
- **Cook et al. 2013:** the first implanted seizure-warning trial required
  better-than-chance prediction; details not web-checked.

Our shifting method is **stricter** than Snyder's formula, because it keeps the
real alarm lengths and clustering.

**Don't confuse it with the second test:**

| Test | What is randomised | What it proves |
|---|---|---|
| Random alarm | the alarm pattern (shifted) | the alarms are well *timed* |
| Random event times | each day's oscillation times, all shifted together, then the **whole model refitted** 49 times | the heart-rate **signal** is real (p = 0.02) |

## Matched false-alarm comparison (models vs each other only)

Each model's test-day false-alarm rate differs slightly. Only for comparing
models, each was also set to exactly ≤ 10/h on the test predictions
(`../../goal3_3_results/final/matched_fa.csv`). This uses test data, so it is **not** a
performance claim.

At 30 s: A5 + history warned 66, A0 65, A3 final 55.

## Which metric answers which user question

| Question | Metric |
|---|---|
| Will I be warned? | event sensitivity (90.1% at 90 s) |
| Better than a random buzzer? | random-alarm comparison, p, fewer misses (62%) |
| How often for nothing? | false alarms per hour (9.7), time in warning (31.8%) |
| Can I trust the all-clear? | NPV (94.3% at 30 s vs 88.9%) |
| Is 30% really 30%? | calibration slope, Brier skill |
| Does it rank risky moments higher? | ROC-AUC (within-day and full), PR-AUC lift |
| Overall quality despite rare events? | MCC, balanced accuracy |

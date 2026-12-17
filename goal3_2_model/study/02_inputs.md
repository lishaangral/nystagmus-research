# 2. What the model is fed (inputs)

The models get a table with **one row per decision second (16,954 rows)**. Each
row holds input numbers plus the answer used for training.

## Heartbeat features

**Six measures**, each over **six windows ending at "now"** (10, 15, 30, 60, 120
and 300 s): 6 × 6 = **36** features.

| Measure | Plain meaning | Why |
|---|---|---|
| **Mean RR** | average gap between beats (longer = slower heart) | heart-rate level. **The only useful one.** |
| SD of RR | how spread out the gaps are | classic variability |
| **CV of RR** | SD ÷ mean × 100% | tests **Finding 2** |
| ln RMSSD | typical beat-to-beat jump, on a log scale (Plews 2013) | standard short-term HRV |
| RR slope | are gaps getting longer or shorter? | trend |
| **RR rise** | last 5 s of the window minus its first 5 s | tests **Finding 3** |

- **SD vs RMSSD:** SD compares each gap with the average; RMSSD compares each
  gap with the *previous* gap.
- **Why the log on RMSSD:** RMSSD values are right-skewed; the log spreads them
  out.

**Why these windows:**
- **300 s** is the standard short-term HRV length (Task Force 1996).
- **15 s** repeats Finding 2's window exactly.
- **10 s** is the shortest useful window.
- The model picks which windows matter; that is the "dynamic history".

**Small rules:** a window needs at least 3 beats, and RMSSD never jumps across
a removed beat or a clock reset.

## The within-day z-score

Resting heart rate differed between days. Pooling the days created a false
effect (`exploration/01`):
- **Pooled:** heart rate before onset looked much lower (d = −1.23).
- **Within each day:** the sign was inconsistent.

This is **Simpson's paradox**. The fix is to compare each value with **that
day's own past**:

> z = (value now − day's average so far) ÷ day's spread so far

- It is a **running** average, so it uses only the past.
- It starts after at least 30 values.
- It separates within-day change from between-day level (Enders & Tofighi 2007).
- **Side effect (important later):** a heartbeat-only model can't tell a
  56-oscillation day from a 0-oscillation day.

## Event-history features (8)

Oscillations cluster: 66 of 92 follow another within 60 s.

| Feature | Meaning |
|---|---|
| `log_since_last_end` | log(1 + seconds since the last oscillation ended). Before the first oscillation it's fixed at log(3601) = 8.19 |
| `any_prior` | 1 if an oscillation has happened yet today |
| `n_onsets_60`, `n_onsets_300` | onsets in the last 60 s and 300 s |
| `hawkes_10/30/100/300` | fading sums: each past onset adds e^(−age/τ), with τ = 10, 30, 100, 300 s |

**Hawkes process (1971):** each event briefly raises the chance of another,
like aftershocks after an earthquake. τ is the fading time: after τ seconds an
onset's contribution is about 0.37.

**Weakness:** all history features are zero before the first oscillation of a
day.

## Feature sets used in the results

| Name | Contents | Count |
|---|---|---|
| history | 8 history features | 8 |
| mean RR ("level") | mean RR over 6 windows | 6 |
| all six measures ("physio") | every heartbeat feature | 36 |
| mean RR + history | the **final model's inputs** | **14** |
| + day rate | log((onsets so far today + 0.5) ÷ hours so far) | +1 |
| A4 raw | last 300 s of RR, one value per second, z-scored, turned into 1,512 MiniRocket features | — |
| A5 states | HMM state probabilities (2 of 3 passed in, since they sum to 1) | 2 |

## Three real rows (3 December recording)

From `../../goal3_3_results/final/example_rows.csv`. The model gets the z-score; the raw
mean RR in ms is shown in brackets for understanding only.

| Input | A: 3.3 min, quiet, next onset 10 min away | B: 12.9 min, 21 s before the first oscillation | C: 13.4 min, 11 s before the second |
|---|---|---|---|
| mean RR 10 s | −0.18 (721 ms) | +1.45 (799) | +0.30 (748) |
| mean RR 15 s | +0.51 (737) | +1.73 (807) | +0.64 (762) |
| mean RR 30 s | +0.75 (741) | +1.82 (795) | +0.75 (760) |
| mean RR 60 s | +0.48 (735) | +2.51 (794) | +1.67 (776) |
| mean RR 120 s | −0.26 (722) | +2.27 (758) | +3.69 (784) |
| mean RR 300 s | −0.28 (723) | +1.90 (744) | +2.34 (751) |
| log time since last | 8.19 | 8.19 | 1.98 (about 6 s ago) |
| any prior | 0 | 0 | 1 |
| onsets last 60 / 300 s | 0 / 0 | 0 / 0 | 1 / 1 |
| fading τ = 10 / 30 / 100 / 300 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0.49 / 0.79 / 0.93 / 0.98 |
| **Answer at H = 90 s** | 0 | 1 | 1 |

The model's output for these rows is in `05_models_explained.md`. Row B is
the **first-of-day limitation**: heart rate had risen, but not enough to raise
an alarm.

## Two steps inside the model
1. **Standardising:** each column is rescaled to mean 0, SD 1, using training
   days only.
2. **Excluded seconds:** during oscillations, the first 30 s of each
   recording, and censored ends.

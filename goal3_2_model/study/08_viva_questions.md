# 8. Viva questions and short answers

## Purpose and use case
| Question | Answer |
|---|---|
| Why prediction, not detection? | The camera already detects, and detecting after onset is too late. Heartbeats can't detect onset anyway (Chapter 7, about chance). Only prediction gives time to act. |
| Why a probability, not yes/no? | Risk built up over minutes, so a probability is more honest. An alarm is made from it with a threshold. Seizure forecasting does the same (Kuhlmann 2018). |
| Why heart rate? | It reflects the autonomic nervous system, which earlier work linked to nystagmus intensity. It is cheap, comfortable and continuous. |
| What's the use case? | A just-in-time cue (breathing, posture) before an oscillation (Nahum-Shani 2018), like freezing-of-gait prediction in Parkinson's (Mazilu 2015). Also social situations, a research tool, and a *hypothetical* medical need. |
| One person: what's the value? | A proof of method. Personal models are standard in seizure prediction. We state that it doesn't generalise; more participants is the first next step. |
| Clinically useful today? | Not yet. It hasn't been tested live, and the alarm is on 32% of the time at 90 s. |

## Data and setup
| Question | Answer |
|---|---|
| What is an RR interval? | The time between beats in ms. Heart rate = 60,000 ÷ RR. A longer RR means a lower heart rate. |
| Why one decision per second? | It matches the 1 s label resolution and live use, and it uses all the data (not 36 hand-picked examples). |
| Why keep overlapping oscillations? | 66 of 92 follow another within 60 s; clustering *is* the behaviour. We skip only the seconds during an oscillation (the recurrent-event at-risk set). |
| How did you avoid leakage? | Beats count only once received; oscillations only once started; artefact filter looks backwards only; split by day. Unit tests check this. |
| Why 91, not 92? | One onset came before 30 s of heartbeat history existed. |
| What is censoring? | At the end of a recording we don't know if an onset would have followed, so those seconds are left out, not counted as "no". |

## Inputs
| Question | Answer |
|---|---|
| What exactly goes in? | 14 numbers per second: mean RR over 10, 15, 30, 60, 120, 300 s, each as a within-day z-score, plus 8 history features (time since last, any prior, counts in the last 60/300 s, 4 fading sums). |
| Why these six measures? | They're the standard time-domain HRV measures; CV and RR rise test Findings 2 and 3. |
| Why not frequency-domain HRV (LF/HF)? | It needs 2–5 minutes of stable data, and the median gap between oscillations is 23.5 s. |
| What's the z-score for? | Resting heart rate differs by day. Pooling created a false effect (Simpson's paradox). It's a running past-only average, so a live device could compute it. |
| What's a Hawkes process? | Each event briefly raises the chance of another, like aftershocks. Our fading sums use τ = 10–300 s. |
| Isn't using history cheating? | No: a live system genuinely knows earlier oscillations. Leaving it out would overstate what heart rate contributes. |

## Models
| Question | Answer |
|---|---|
| What models? | A0 history-only logistic; A1 elastic-net logistic with heart rate; A2 gradient-boosted trees; A3 one-second hazard; A4 MiniRocket; A5 PCA + HMM states. Each changes one thing. |
| Why logistic regression? | Yes/no question with a probability; it's the discrete-time hazard model; ML has no average advantage in 71 clinical studies (Christodoulou 2019); few events; calibrated; readable. |
| What is elastic net? | A penalty on large weights mixing ridge (shrink) and lasso (drop). The six RR windows are correlated, so lasso alone would pick one at random. |
| What did you tune? | Logistic: C {0.01, 0.1, 1}, l1_ratio {0.1, 0.5, 0.9}. Trees: depth {2, 3}, rounds {100, 300}. MiniRocket: C {0.001–0.1}. HMM: K {2–4} by BIC. Plus the alarm threshold. |
| What was chosen? | C = 0.1 in all 8 folds for the final model; l1_ratio mostly 0.1. |
| Final model's output? | h, the chance of onset in the next second; P(within H) = 1 − (1 − h)^H; alarm when P is above the threshold. |
| Where does that formula come from? | Probability of at least one event in H one-second trials: the discrete-time survival function (Singer & Willett; Prentice & Gloeckler), holding h at its current value (landmarking). Calibration 1.02 at 30 s, 0.75 at 90 s. |
| Why A3 over A1? | One model serves every window (dynamic horizon), with equal ranking and the best calibration. |
| Why A3 with heart rate over history-only, which warns more? | At 90 s only the heart-rate version beats chance (p = 0.037 vs 0.06); it ranks better within days (+0.048); it's better calibrated. |
| What did the model learn? | Long quiet lowers risk (−0.78); recent oscillations raise it for 1–2 min; heart rate 1 SD lower than usual is about 1.5× the risk. |
| Why didn't trees win? | About 90 events is too few for reliable interactions, and the signal is simple. Matches Christodoulou 2019. |
| Why not deep learning? | Too few events; even data-efficient MiniRocket was near chance. |
| What is an HMM; why filtered? | It infers hidden states from observations (weather from umbrellas). Filtered uses only the past; smoothed would use the future. |

## Training and testing
| Question | Answer |
|---|---|
| How did you train? | Nested leave-one-day-out: 8 rounds; in each, an inner loop on 7 days picks settings by log loss and the threshold by the false-alarm budget, then we retrain and predict the held-out day once. |
| Why not a random split? | Neighbouring seconds are nearly identical, which leaks test data into training. |
| Why log loss? | A proper scoring rule: it rewards honest probabilities. |
| Why no SMOTE? | It inflates risk without improving discrimination (van den Goorbergh 2022); the threshold gives the same sensitivity. |
| Why did test false alarms exceed 10/h sometimes? | The threshold is frozen from training days; a new day differs. That drift shows we didn't tune on the test day. |

## Metrics
| Question | Answer |
|---|---|
| Why not accuracy? | "Always no" is 89–97% accurate. |
| What's ROC-AUC? | The chance a random positive second gets a higher risk than a random negative one; 0.5 is chance. |
| Full vs within-day AUC? | Full pools days; within-day scores each day separately. Heart-rate-only models can't compare days, so their full AUC is low. |
| What's CV? | Coefficient of variation of RR: SD ÷ mean × 100%. It is *not* cross-validation. |
| Why not just maximise sensitivity? | An always-on alarm reaches 100%. Report it at a fixed false-alarm rate (Winterhalder 2003). |
| Why 10 false alarms per hour? | About one every 6 min against about 19 oscillations per hour. Seizure budgets (0.15/h) don't transfer. It's the highest budget that still clearly beats chance. 2, 5 and 20 were also run. |
| What's the random alarm, and its basis? | The model's own alarm pattern, slid to random positions in the day 1,000 times: same on-time, wrong timing. Basis: Snyder et al. 2008 (must beat a chance predictor with the same time in warning); Winterhalder 2003; Schelter 2006. |
| Is 90% luck? | Random alarm 73.7% vs ours 90.1%, p = 0.037, 62% fewer misses. |
| What is MCC? | Correlation using all four cells, −1 to +1. It isn't inflated by imbalance. Ours is 0.43. |
| Is 94% NPV impressive? | Only versus its 88.9% no-model baseline: false all-clears roughly halve. |
| Your two chance tests? | Random alarm tests alarm *timing*; shifted event times with a full refit test that the heart-rate *signal* is real (p = 0.02). |

## Findings and report
| Question | Answer |
|---|---|
| Did Findings 2 and 3 help? | No. Adding CV changed AUC by −0.001 to −0.057; CV and rise alone are at chance. CV falls when heart rate is lower, so Finding 2 likely reflects heart-rate level. |
| Lower HR means more oscillations: doesn't that contradict stress? | It's what this participant's data shows. We report it as an association; activity wasn't logged, so calm can't be separated from a task such as reading. |
| Biggest weakness? | One person; the first oscillation of a day is hard to warn; not tested live. |

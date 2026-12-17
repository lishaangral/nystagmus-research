# 3. How the models were trained and tested

- **Training** adjusts the model's weights so that its answers match the past.
- **Testing** uses the frozen model on data it never saw. Only test results
  count.

## Split by day, not randomly

Second 500 and second 501 of a recording are almost identical. A random split
would put near-copies of the test data into training (**data leakage**). So a
whole day is either training or test.

Days are also the natural unit: a real device is trained on past days and used
on a new one. Personal models tested across one patient's recordings are
standard in heartbeat-based seizure prediction (Billeci 2018).

## Leave-one-day-out (outer loop)

8 rounds. Each round holds out one day as the test day and trains on the other
7. In the end, every second has a prediction from a model that never saw its
day. The two days with no oscillations stay in, where they show false alarms.

## Nested: the inner loop

Settings (hyperparameters) and the alarm threshold must be chosen **without
the test day**. The old attempt chose the best of 36 settings on its test
examples, which inflates results (Varma & Simon 2006; Cawley & Talbot 2010).

In each outer round, on the 7 training days:
1. Hold out one of the 7, train on 6, predict it; repeat for all 7. That gives
   "inner" predictions.
2. Choose the hyperparameters with the lowest **log loss** on those
   predictions.
3. Choose the **alarm threshold** from the same predictions: the lowest one
   with ≤ 10 false alarms per hour (also recorded: 2, 5, 20 per hour, and an
   F2-optimal threshold).
4. Retrain on all 7 days with the chosen settings.
5. Predict the test day **once**.

**Log loss** gives a small penalty for confident right answers and a big one
for confident wrong ones. It is a **proper scoring rule** (Gneiting & Raftery
2007): it rewards honest probabilities, which a forecast needs.

### Figure: `fig_validation.png`
- **Top row:** the 8 days. Day 4 is in red and marked TEST, locked away.
- **Bottom row:** the inner loop on the 7 training days. The orange box is the
  inner validation day; there is no box under the test day.
- **Red line:** the test day is used once, at the end, and never for any
  choice.

**How to present it:** "This day is locked away. All tuning happens down here.
Then we predict it once, and repeat eight times."

## No rebalancing

Positive seconds are rare (4.9% at 10 s). We did **not** oversample,
undersample or use SMOTE: those tricks inflate the predicted risk without
improving discrimination (van den Goorbergh 2022). Rarity is handled by the
alarm threshold instead.

## Why the false-alarm rate on a test day isn't exactly 10 per hour

The threshold is frozen from the training days, and a new day differs a
little. The final model ran at 9.4–15.1 false alarms per hour across
horizons. That drift is evidence that nothing was tuned on the test day.

## Specification of every model

- **C** is the inverse of the penalty strength: a small C means a strong
  penalty, so a simpler model.
- **l1_ratio** sets the mix: 0 = ridge, 1 = lasso, in between = elastic net.

| Approach | Model | Tuned in the inner loop | Fixed |
|---|---|---|---|
| A0 | logistic, history only | C ∈ {0.01, 0.1, 1}, l1_ratio ∈ {0.1, 0.5, 0.9} | saga solver, ≤ 5,000 iterations, standardised inputs |
| A1 | elastic-net logistic, one model per horizon | same 9 combinations | same |
| A2 | histogram gradient-boosted trees | depth ∈ {2, 3}, rounds ∈ {100, 300} | learning rate 0.05, min leaf 100 seconds, L2 1.0, no early stopping, no class weights |
| A3 | elastic-net logistic on the 1 s target, converted to any H | same 9, chosen by log loss on the 1 s target | same as A1 |
| A4 | MiniRocket transform + L2 logistic | C ∈ {0.001, 0.01, 0.1} | 84 kernels × dilations {1,2,4,8,16,32} × 3 bias quantiles = 1,512 features from the last 300 s of RR; biases fitted on training days |
| A5 | PCA → Gaussian HMM → A1 logistic | HMM states K ∈ {2, 3, 4} by BIC; then the A1 grid | PCA 3 components, full covariance, 100 EM iterations, forward-only (filtered) state probabilities |

- **Fitted on training days only:** everything learned from data
  (standardisation, MiniRocket biases, PCA, the HMM, weights, thresholds).
- **Compute:** A1 at one horizon is 9 combinations × 7 inner fits + 1 final fit
  = 64 fits per round, × 8 rounds = 512 fits.
- **Software:** Python 3.12, scikit-learn 1.9, hmmlearn 0.3.3, numpy 2.5,
  pandas 2.3.
- **Reproducibility:** seed 20261204; 12 automated tests in `../tests/`.

**What the final model chose (A3, H = 30 s run):** C = 0.1 in all 8 folds;
l1_ratio 0.1 in 4 folds, 0.5 in 2, 0.9 in 2. See
`../../goal3_3_results/final/final_model_fold_params.csv`.

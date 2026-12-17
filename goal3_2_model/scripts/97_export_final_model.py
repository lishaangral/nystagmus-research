"""Step 97: export the final model (A3, mean RR + event history) for study and reuse.

Writes results/final/:
  final_model_card.json      inputs, target, settings, chosen hyperparameters per fold,
                             intercept, scaler and weights of a refit on all 8 days
  final_model_weights.csv    one row per input: weight on the standardised scale,
                             training mean and SD used for standardisation
  final_model_fold_params.csv  hyperparameters chosen in each outer fold (H = 30 s run)
  example_rows.csv           three real decision seconds from 3 Dec: the 14 inputs,
                             the out-of-fold one-second risk h, risk at 30/60/90 s,
                             and the alarm decision at H = 60 s

The all-day refit is for INTERPRETATION ONLY. Every reported score comes from the
out-of-fold predictions written by steps 40 and 45, never from this refit.
"""

import json
import warnings
from collections import Counter

import numpy as np
import pandas as pd
from _common import setup
from src.config import results_path  # noqa: E402

from src.dataset import FEATURE_SETS
from src.features.hrv import window_features
from src.models.a3_hazard import TTE_COLUMN, OneSecondHazard

warnings.filterwarnings("ignore")
EXAMPLE_SESSION = "SESS_20261203_105622"


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    final = out / "final"
    final.mkdir(exist_ok=True)
    cols = FEATURE_SETS["rr_level+history"](cfg)

    log = json.loads((results_path(cfg, "a3") / "folds_a3_H30.json").read_text())
    folds = [f for r in log if r["model"] == "A3-level+hist" for f in r["folds"]]
    pd.DataFrame([{"test_session": f["test_session"], **f["params"]} for f in folds]).to_csv(
        final / "final_model_fold_params.csv", index=False)
    best = dict(Counter(tuple(sorted(f["params"].items())) for f in folds).most_common(1)[0][0])

    m = OneSecondHazard(1, best["C"], best["l1_ratio"], cfg["a1"]["max_iter"]).fit(
        table[cols + [TTE_COLUMN]].values, None)
    scaler, lr = m.model_[0], m.model_[-1]
    w = pd.DataFrame({"input": cols, "weight_per_SD": lr.coef_[0],
                      "train_mean": scaler.mean_, "train_sd": scaler.scale_})
    w["risk_multiplier_per_SD"] = np.exp(w.weight_per_SD)
    w.to_csv(final / "final_model_weights.csv", index=False)
    h_all = m.hazard(table[cols + [TTE_COLUMN]].values)

    card = {
        "name": "A3-level+hist (one-second hazard, mean RR + event history)",
        "inputs": cols, "n_inputs": len(cols),
        "target": "onset of a verified oscillation within the next 1 s",
        "horizon_conversion": "P(onset within H s) = 1 - (1 - h)^H",
        "learner": "elastic-net logistic regression (sklearn, solver saga), inputs standardised",
        "grid": {"C": cfg["a1"]["C"], "l1_ratio": cfg["a1"]["l1_ratio"]},
        "selection": "inner leave-one-day-out log loss on the 1 s target",
        "chosen_most_often": best,
        "refit_all_days": {"intercept": float(lr.intercept_[0]),
                           "baseline_hazard_per_s": float(1 / (1 + np.exp(-lr.intercept_[0]))),
                           "hazard_percentiles_5_50_95_99": np.percentile(h_all, [5, 50, 95, 99]).round(5).tolist(),
                           "sum_mean_rr_weights": float(w[w.input.str.startswith("mean_rr")].weight_per_SD.sum())},
        "recommended_operating_point": {"H_s": 90, "false_alarm_budget_per_h": 10},
        "note": "Refit on all days is for interpretation only; scores come from out-of-fold predictions.",
    }
    (final / "final_model_card.json").write_text(json.dumps(card, indent=2))

    # three real example seconds, with out-of-fold outputs
    s = [x for x in sessions if x.sid == EXAMPLE_SESSION][0]
    tt = table[table.session == EXAMPLE_SESSION].set_index("t")
    picks = [np.floor(s.events.start.iloc[0]) - 600, np.floor(s.events.start.iloc[0]) - 20,
             np.floor(s.events.start.iloc[1]) - 10]
    raw = window_features(s.beats, np.array(picks), cfg["features"]["windows_s"], cfg["features"]["rise_edge_s"],
                          cfg["features"]["min_beats"])
    pred = pd.read_csv(results_path(cfg, "a3") / "predictions_H60_A3-level+hist.csv")
    pred = pred[pred.session == EXAMPLE_SESSION].set_index("t")
    log60 = json.loads((results_path(cfg, "a3") / "folds_a3_H60.json").read_text())
    thr = [f for r in log60 if r["model"] == "A3-level+hist" for f in r["folds"]
           if f["test_session"] == EXAMPLE_SESSION][0]["thresholds"]["FA<=10/h"]
    rows = []
    for k, t in enumerate(picks):
        r = tt.loc[t]
        h = 1 - (1 - pred.loc[t, "p"]) ** (1 / 60)
        row = {"session": EXAMPLE_SESSION, "t_s": t, "minutes": round(t / 60, 1),
               "seconds_to_next_onset": round(float(r.tte), 1)}
        row.update({c: round(float(r[c]), 3) for c in cols})
        row.update({f"raw_{c}_ms": round(float(raw[c].iloc[k]), 1) for c in cols if c.startswith("mean_rr")})
        row.update({"h_next_1s": round(h, 5), "P_30s": round(1 - (1 - h) ** 30, 4),
                    "P_60s": round(1 - (1 - h) ** 60, 4), "P_90s": round(1 - (1 - h) ** 90, 4),
                    "alarm_threshold_H60": round(thr, 4), "alarm_H60": bool(pred.loc[t, "p"] >= thr),
                    "onset_within_60s": bool(r.tte <= 60)})
        rows.append(row)
    pd.DataFrame(rows).to_csv(final / "example_rows.csv", index=False)

    print(w.round(3).to_string(index=False))
    print(json.dumps(card["refit_all_days"], indent=1))
    print(pd.DataFrame(rows)[["minutes", "seconds_to_next_onset", "h_next_1s", "P_60s", "alarm_H60"]].to_string(index=False))


if __name__ == "__main__":
    main()

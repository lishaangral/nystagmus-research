"""Step 90: full evaluation of every approach and variant.

Reads every summary and prediction file under results/ and writes
results/final/:

  all_metrics.csv          one row per model x horizon x operating point:
                           full confusion matrix (TP FP FN TN), accuracy,
                           balanced accuracy, sensitivity, specificity, PPV,
                           NPV, F1, F2, MCC, kappa; pooled ROC-AUC, PR-AUC and
                           lift, within-day ROC-AUC, Brier, Brier skill,
                           calibration intercept/slope, log loss; event level:
                           warned/missed onsets, event sensitivity, chance
                           sensitivity, missed-onset reduction vs chance,
                           false alarms per hour, time in warning, lead time.
  matched_fa.csv           every model's warned onsets at the SAME false-alarm
                           rate on the held-out days. The threshold is set on
                           the test predictions, so this is only a comparison
                           between models at equal cost, not a performance
                           claim (the deployable numbers are in all_metrics).
  headline.csv             the operating points reported in the paper.
"""

import glob
from pathlib import Path

import numpy as np
import pandas as pd
from _common import MODEL_ROOT

from src.evaluation.event_metrics import event_metrics
from src.evaluation.sample_metrics import threshold_metrics

from src.config import load_config, results_glob, results_path  # noqa: E402
CFG = load_config()
R = CFG["paths"]["results"]
FINAL = R / "final"
APPROACH = {"A0": "A0 reference", "A1": "A1 logistic hazard", "A2": "A2 boosted trees",
            "A3": "A3 one-second hazard", "A4": "A4 raw-RR MiniRocket", "A5": "A5 HMM states"}


def approach_of(model):
    return APPROACH.get(model[:2], model[:2])


def load_onsets():
    import sys
    sys.path.insert(0, str(MODEL_ROOT))
    from src.config import load_config
    from src.data import load_all
    cfg = load_config()
    return {s.sid: s.events.start.values for s in load_all(cfg)}, cfg


def matched_fa(onsets, cfg, budget=10.0):
    rows = []
    for f in sorted(results_glob(CFG, "a*/predictions_H*_*.csv")):
        stem = Path(f).stem
        H = int(stem.split("_")[1][1:])
        model = stem.split("_", 2)[2]
        if H not in (10, 30, 60) or model == "A0-prevalence":
            continue
        p = pd.read_csv(f)
        best = None
        for q in np.unique(np.quantile(p.p, np.linspace(0.6, 1.0, 120))):
            e = event_metrics(p, onsets, q, H, cfg["labels"]["min_lead_s"])
            if e["FA_per_h"] <= budget and (best is None or e["warned_onsets"] > best[1]["warned_onsets"]):
                best = (q, e)
        if best:
            e = best[1]
            rows.append({"approach": approach_of(model), "model": model, "H_s": H,
                         "warned_onsets": e["warned_onsets"], "scorable_onsets": e["scorable_onsets"],
                         "event_sensitivity": e["event_sensitivity"], "FA_per_h": e["FA_per_h"],
                         "time_in_warning": e["time_in_warning"]})
    return pd.DataFrame(rows)


def main():
    FINAL.mkdir(exist_ok=True)
    onsets, cfg = load_onsets()
    P = pd.concat([pd.read_csv(f) for f in results_glob(CFG, "a*/summary_probability*.csv")])
    O = pd.concat([pd.read_csv(f) for f in results_glob(CFG, "a*/summary_operating_points*.csv")])
    P = P.drop_duplicates(["model", "H_s"], keep="last")
    O = O.drop_duplicates(["model", "H_s", "operating_point"], keep="last")
    O["NPV"] = O.TN / (O.TN + O.FN)
    O["missed_reduction_vs_chance"] = 1 - (1 - O.event_sensitivity) / (1 - O.chance_sensitivity)
    keep = ["model", "H_s", "ROC_AUC", "ROC_AUC_mean_session", "PR_AUC", "PR_AUC_lift", "prevalence",
            "brier", "brier_skill", "cal_intercept", "cal_slope", "log_loss"]
    A = O.merge(P[keep], on=["model", "H_s"], how="left")
    A.insert(0, "approach", A.model.map(approach_of))
    A = A.rename(columns={"ROC_AUC": "ROC_AUC_full", "ROC_AUC_mean_session": "ROC_AUC_within_day"})
    A = A.sort_values(["approach", "model", "H_s", "operating_point"])
    A.to_csv(FINAL / "all_metrics.csv", index=False)

    M = matched_fa(onsets, cfg)
    M.to_csv(FINAL / "matched_fa.csv", index=False)

    head = A[(A.operating_point == "FA<=10/h") & A.H_s.isin([10, 30, 60, 90, 120])]
    cols = ["approach", "model", "H_s", "TP", "FP", "FN", "TN", "accuracy", "balanced_accuracy", "sensitivity",
            "specificity", "PPV", "NPV", "F1", "F2", "MCC", "kappa", "ROC_AUC_full", "ROC_AUC_within_day",
            "PR_AUC", "PR_AUC_lift", "brier_skill", "cal_slope", "warned_onsets", "scorable_onsets",
            "event_sensitivity", "chance_sensitivity", "missed_reduction_vs_chance", "p_vs_chance",
            "FA_per_h", "time_in_warning", "median_lead_s"]
    head[cols].to_csv(FINAL / "headline.csv", index=False)
    pd.set_option("display.width", 260)
    print(head[(head.H_s == 30)][["model", "ROC_AUC_full", "ROC_AUC_within_day", "PR_AUC_lift", "brier_skill",
                                  "TP", "FP", "FN", "TN", "specificity", "NPV", "MCC", "warned_onsets",
                                  "chance_sensitivity", "FA_per_h"]].round(3).to_string(index=False))
    print("\nmatched false-alarm rate (<=10/h), warned of 91:")
    print(M.pivot_table(index="model", columns="H_s", values="warned_onsets").to_string())


if __name__ == "__main__":
    main()

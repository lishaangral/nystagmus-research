"""Step 80: A5 unsupervised autonomic states (D26).

Per outer fold: PCA (3 components) on the six mean-RR features, Gaussian HMM
with K in {2, 3, 4} chosen by BIC, fitted on the training sessions' full
second-by-second sequences without labels. Causal filtered state probabilities
for every second feed the A1 logistic. Variants: A5-states, A5-states+hist.

Also writes a descriptive table (results/a5/state_onset_rates.csv): an HMM
fitted on all sessions, onsets per hour in each filtered most-likely state.
Writes results/a5/.
"""

import json

import numpy as np
import pandas as pd
from _common import setup
from src.config import results_path  # noqa: E402

from src.dataset import FEATURE_SETS
from src.fold_features import run_fold_features
from src.models.a1_logistic import make_factory
from src.models.a5_hmm import AutonomicStates
from src.reporting.evaluate import evaluate_run


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = results_path(cfg, "a5")
    out.mkdir(exist_ok=True)
    level = FEATURE_SETS["rr_level"](cfg)
    warm = cfg["warmup_s"]
    seqs = {s.sid: physio[s.sid][physio[s.sid].t >= s.t_first + warm] for s in sessions}

    def states_table(model):
        parts = []
        for sid, g in seqs.items():
            P = model.filtered(g[level].values)
            parts.append(pd.DataFrame({"session": sid, "t": g.t.values,
                                       **{f"state_{k}": P[:, k] for k in range(P.shape[1])}}))
        return pd.concat(parts, ignore_index=True)

    def make_fold_table(train_ids):
        m = AutonomicStates(seed=cfg["evaluation"]["seed"]).fit([seqs[s][level].values for s in train_ids])
        st = states_table(m)
        cols = [c for c in st.columns if c.startswith("state_")][1:]      # drop one: probabilities sum to 1
        return st, cols

    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    factory = make_factory(a1["max_iter"])
    hist = FEATURE_SETS["history"](cfg)
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    probs, ops, log = [], [], []
    for name, extra in (("A5-states", []), ("A5-states+hist", hist)):
        res = run_fold_features(table, make_fold_table, cfg["labels"]["horizons_main_s"], factory, grid,
                                onsets, cfg, extra, n_jobs=8)
        for H, (pred, folds) in res.items():
            pred.to_csv(out / f"predictions_H{H}_{name}.csv", index=False)
            label = {"model": name, "features": "hmm_states" + ("+history" if extra else ""), "H_s": H}
            p, o = evaluate_run(pred, folds, onsets, H, cfg, rng, label)
            probs.append(p); ops += o; log.append({**label, "folds": folds})
            print(f"H={H:>3}s {name:15s} pooled AUC={p.get('ROC_AUC', float('nan')):.3f} "
                  f"within-day AUC={p['ROC_AUC_mean_session']:.3f}", flush=True)
    pd.DataFrame(probs).to_csv(out / "summary_probability_a5.csv", index=False)
    pd.DataFrame(ops).to_csv(out / "summary_operating_points_a5.csv", index=False)
    (out / "folds_a5.json").write_text(json.dumps(log, indent=1, default=float))

    # descriptive: which unsupervised state do onsets occur in?
    m = AutonomicStates(seed=cfg["evaluation"]["seed"]).fit([g[level].values for g in seqs.values()])
    st = states_table(m)
    st["state"] = st[[c for c in st.columns if c.startswith("state_")]].values.argmax(1)
    st = st.merge(table[["session", "t"]], on=["session", "t"])          # at-risk decision seconds
    pre = []                                    # state at the last decision second before each onset
    for sid, g in st.groupby("session"):
        for o in onsets[sid]:
            before = g[g.t < o]
            if len(before):
                pre.append(int(before.state.iloc[-1]))
    rows = []
    for k, g in st.groupby("state"):
        n_on = pre.count(k)
        rows.append({"state": k, "hours": len(g) / 3600, "onsets": n_on, "onsets_per_h": n_on / (len(g) / 3600),
                     "pc1_mean_of_state": float(m.hmm_.means_[m.order_[k], 0]), "K_selected": m.k_})
    pd.DataFrame(rows).to_csv(out / "state_onset_rates.csv", index=False)
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()

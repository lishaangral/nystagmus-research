"""Step 45: A3 with a dynamic horizon (D23, D11).

The one-second hazard is fitted ONCE per outer fold (hyperparameters chosen by
inner leave-one-session-out log loss on the 1 s target). Its forecast for any
horizon H is P = 1 - (1 - h)^H, so every horizon below comes from the same
fitted models; nothing is retrained per horizon.

For each H, alarm thresholds (false-alarm budgets and F2-optimal) are chosen
on the inner out-of-fold forecasts at that H and applied to the held-out day.
Because P is monotone in h, the alarm sequence at a given threshold rank is
the same at every H; only the window an alarm claims changes.

Variants: A3-hist (event history only) and A3-level+hist (+ mean RR).
Writes results/a3_dynamic/.
"""

import itertools

import numpy as np
import pandas as pd
from _common import setup
from src.config import results_path  # noqa: E402
from joblib import Parallel, delayed
from sklearn.metrics import log_loss

from src.dataset import FEATURE_SETS
from src.evaluation.event_metrics import event_metrics
from src.evaluation.sample_metrics import threshold_metrics
from src.evaluation.splits import loso
from src.labels import horizon_label
from src.models.a3_hazard import TTE_COLUMN, OneSecondHazard
from src.reporting.evaluate import evaluate_run

H_SWEEP = [5, 10, 15, 20, 30, 45, 60, 90, 120, 180]


def fit_fold(df, cols, grid, train, test, max_iter):
    inner = df[df.session.isin(train)].reset_index(drop=True)
    X = inner[cols + [TTE_COLUMN]].values
    y1 = (inner[TTE_COLUMN].values <= 1).astype(int)
    best = None
    for C, r in itertools.product(grid["C"], grid["l1_ratio"]):
        oof = np.empty(len(inner))
        for tr, te in loso(train):
            a, b = inner.session.isin(tr).values, (inner.session == te).values
            oof[b] = OneSecondHazard(1, C, r, max_iter).fit(X[a], None).hazard(X[b])
        loss = log_loss(y1, np.clip(oof, 1e-9, 1 - 1e-9), labels=[0, 1])
        if best is None or loss < best[0]:
            best = (loss, C, r, oof)
    _, C, r, oof = best
    m = OneSecondHazard(1, C, r, max_iter).fit(X, None)
    te = df[df.session == test]
    return (inner[["session", "t", "tte", "t_end"]].assign(h=oof),
            te[["session", "t", "tte", "t_end"]].assign(h=m.hazard(te[cols + [TTE_COLUMN]].values)),
            {"C": C, "l1_ratio": r})


def thresholds_at(inner, H, onsets, cfg):
    y, obs = horizon_label(inner.tte.values, inner.t.values, inner.t_end.values, H)
    d = inner[obs].assign(y=y[obs], p=1 - (1 - inner.h[obs]) ** H)
    lead = cfg["labels"]["min_lead_s"]
    cand = np.unique(np.quantile(d.p, np.linspace(0.5, 1.0, 60)))
    fa = np.array([event_metrics(d, onsets, q, H, lead)["FA_per_h"] for q in cand])
    out = {}
    for b in cfg["evaluation"]["fa_budgets_per_h"]:
        ok = cand[fa <= b]
        out[f"FA<={b}/h"] = float(ok.min()) if len(ok) else float(np.inf)
    f2 = [threshold_metrics(d.y.values, d.p.values, q)["F2"] for q in cand]
    out["F2-optimal"] = float(cand[int(np.argmax(f2))])
    return out


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = results_path(cfg, "a3_dynamic")
    out.mkdir(exist_ok=True)
    cfg["evaluation"]["n_alarm_surrogates"] = 300
    grid = {"C": cfg["a1"]["C"], "l1_ratio": cfg["a1"]["l1_ratio"]}
    ids = list(dict.fromkeys(table.session))
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    probs, ops = [], []
    for name, fs in (("A3-hist", "history"), ("A3-level+hist", "rr_level+history")):
        cols = FEATURE_SETS[fs](cfg)
        fits = Parallel(n_jobs=-1)(delayed(fit_fold)(table, cols, grid, tr, te, cfg["a1"]["max_iter"])
                                   for tr, te in loso(ids))
        for H in H_SWEEP:
            preds, folds = [], []
            for (inner, test, params), te_id in zip(fits, ids):
                y, obs = horizon_label(test.tte.values, test.t.values, test.t_end.values, H)
                preds.append(test[obs].assign(y=y[obs], p=1 - (1 - test.h[obs]) ** H)[["session", "t", "y", "p"]])
                folds.append({"test_session": te_id, "params": params, "thresholds": thresholds_at(inner, H, onsets, cfg)})
            pred = pd.concat(preds, ignore_index=True)
            label = {"model": name, "features": fs, "H_s": H}
            p, o = evaluate_run(pred, folds, onsets, H, cfg, rng, label)
            probs.append(p); ops += o
            e = [r for r in o if r["operating_point"] == "FA<=10/h"][0]
            print(f"{name:14s} H={H:>3}s pooled AUC={p['ROC_AUC']:.3f} within-day={p['ROC_AUC_mean_session']:.3f} "
                  f"warned={e['warned_onsets']}/{e['scorable_onsets']} chance={e['chance_sensitivity']:.2f} "
                  f"FA/h={e['FA_per_h']:.1f}", flush=True)
    pd.DataFrame(probs).to_csv(out / "summary_probability_a3dyn.csv", index=False)
    pd.DataFrame(ops).to_csv(out / "summary_operating_points_a3dyn.csv", index=False)


if __name__ == "__main__":
    main()

"""Step 95: figures for the report chapters (written to report/figures/, 300 dpi).

Every figure is drawn from files written by steps 00-90, except the three
schematic diagrams (decision timeline, approach ladder, validation, application
loop), which illustrate the method.
"""

import glob
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
import pandas as pd                                 # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from _common import MODEL_ROOT                      # noqa: E402

from src.evaluation.sample_metrics import probability_metrics  # noqa: E402

from src.config import load_config, results_glob, results_path  # noqa: E402
CFG = load_config()
R = CFG["paths"]["results"]
F = MODEL_ROOT / "report" / "figures"
F.mkdir(parents=True, exist_ok=True)

NAVY, CRIMSON, GREEN, GRAY, LIGHT, ORANGE = "#002060", "#B41414", "#228B22", "#464646", "#F6F7FA", "#E07B00"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GRAY, "axes.labelcolor": GRAY,
                     "xtick.color": GRAY, "ytick.color": GRAY, "savefig.dpi": 300, "savefig.bbox": "tight"})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=9, bold=False, tc="black"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            weight="bold" if bold else "normal", wrap=True)


def arrow(ax, a, b, color=NAVY):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, lw=1.4, color=color))


# ------------------------------------------------------------------ schematics
def fig_decision_timeline():
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.set_xlim(-330, 135); ax.set_ylim(-2.2, 3.2); ax.axis("off")
    ax.annotate("", xy=(125, 0), xytext=(-325, 0), arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=1.2))
    ax.text(125, -0.35, "time (s)", ha="right", fontsize=8, color=GRAY)
    for i, W in enumerate([10, 15, 30, 60, 120, 300]):
        y = 0.35 + 0.37 * i
        ax.add_patch(Rectangle((-W, y), W, 0.3, fc=NAVY, alpha=0.25 + 0.12 * i, ec="none"))
        ax.text(-W - 4, y + 0.15, f"{W} s", ha="right", va="center", fontsize=8, color=NAVY)
    ax.text(-165, 2.75, "Heartbeat history the model sees (6 windows, 10–300 s)", ha="center", color=NAVY, weight="bold")
    ax.plot([0, 0], [-0.5, 2.6], color="black", lw=2)
    ax.text(-4, -0.75, "decision second t", ha="right", va="top", fontsize=9, weight="bold")
    ax.add_patch(Rectangle((0, -0.25), 90, 0.5, fc=CRIMSON, alpha=0.18, ec=CRIMSON, lw=1))
    ax.text(45, 1.05, "forecast horizon H\n“will an onset start\nin the next H s?”", ha="center", color=CRIMSON, fontsize=8.5)
    ax.plot([62, 62], [-0.3, 0.3], color=GREEN, lw=3)
    ax.text(62, 0.32, "onset", ha="center", va="bottom", color=GREEN, fontsize=8)
    ax.add_patch(Rectangle((62, -0.25), 12, 0.5, fc=GREEN, alpha=0.45, ec="none"))
    ax.text(68, -1.05, "the oscillation itself:\nnot a decision point", ha="center", va="top", color=GREEN, fontsize=7.5)
    ax.text(-325, -1.95, "A decision is made every second. Only heartbeats already received by the laptop are used; "
            "seconds during an oscillation are skipped.", fontsize=7.5, color=GRAY, va="center")
    fig.savefig(F / "fig_decision_timeline.png"); plt.close(fig)


def fig_approach_ladder():
    steps = [("A0", "Reference", "event history only\n(clustering)", GRAY),
             ("A1", "Logistic\nhazard", "adds heart-rate\nfeatures", NAVY),
             ("A2", "Boosted\ntrees", "changes the\nlearner", NAVY),
             ("A3", "One-second\nhazard", "changes the\ntarget", CRIMSON),
             ("A4", "MiniRocket", "learns features from\nraw heartbeats", NAVY),
             ("A5", "HMM\nstates", "finds states\nwithout labels", NAVY)]
    fig, ax = plt.subplots(figsize=(11, 2.8))
    ax.set_xlim(0, 12); ax.set_ylim(0, 2.6); ax.axis("off")
    for i, (k, name, change, c) in enumerate(steps):
        x = 0.15 + i * 1.98
        box(ax, x, 1.05, 1.65, 1.2, f"{k}\n{name}", ec=c, fs=9.5, bold=True, tc=c)
        ax.text(x + 0.82, 0.62, change, ha="center", va="center", fontsize=8, color=GRAY)
        if i:
            arrow(ax, (x - 0.33, 1.65), (x - 0.02, 1.65))
    ax.text(6, 0.08, "Each approach changes one thing, so any difference in results can be traced to that change. "
            "Same seconds, same folds, same metrics.", ha="center", fontsize=8, color=GRAY, style="italic")
    fig.savefig(F / "fig_approach_ladder.png"); plt.close(fig)


def fig_validation():
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.set_xlim(0, 9.6); ax.set_ylim(0, 3.4); ax.axis("off")
    for i in range(8):
        c = CRIMSON if i == 3 else NAVY
        box(ax, 0.3 + i * 1.12, 2.2, 0.95, 0.7, f"Day {i + 1}\n{'TEST' if i == 3 else 'train'}",
            fc="#FBE9E9" if i == 3 else LIGHT, ec=c, fs=8, tc=c)
    ax.text(4.8, 3.15, "Outer loop: each recording day is held out once (8 folds)", ha="center", weight="bold", color=NAVY)
    for i, j in enumerate([0, 1, 2, 4, 5, 6, 7]):
        c = ORANGE if i == 0 else GRAY
        ax.add_patch(Rectangle((0.3 + j * 1.12, 1.25), 0.95, 0.45, fc="#FFF1DF" if i == 0 else "white", ec=c))
        ax.text(0.3 + j * 1.12 + 0.47, 1.47, "inner val." if i == 0 else "inner train", ha="center", va="center",
                fontsize=7, color=c)
    ax.text(4.8, 0.85, "Inner loop on the 7 training days: chooses the settings (by log loss) and the alarm "
            "threshold (false-alarm budget).", ha="center", fontsize=8, color=GRAY)
    ax.text(4.8, 0.4, "The test day is used once, at the end, and never for any choice.", ha="center",
            fontsize=8.5, color=CRIMSON, weight="bold")
    fig.savefig(F / "fig_validation.png"); plt.close(fig)


def fig_application_loop():
    fig, ax = plt.subplots(figsize=(10, 3.3))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.3); ax.axis("off")
    items = [(0.2, "Chest strap\nRR interval\nevery beat"), (2.2, "Risk model\nP(onset within H s)\nupdated each second"),
             (4.2, "Alarm rule\nrisk ≥ threshold\n(false-alarm budget)"), (6.2, "Cue\nbreathing / posture /\nvisual break"),
             (8.2, "Person\nbefore the\noscillation")]
    for x, t in items:
        box(ax, x, 1.5, 1.6, 1.25, t, fs=8.5)
    for x, _ in items[:-1]:
        arrow(ax, (x + 1.62, 2.12), (x + 1.98, 2.12))
    ax.add_patch(FancyArrowPatch((9.0, 1.48), (1.0, 1.48), connectionstyle="arc3,rad=0.35", arrowstyle="-|>",
                                 mutation_scale=14, lw=1.3, color=GREEN))
    ax.text(5, 0.3, "Feedback: the person's response changes heart rate and the next forecast "
            "(just-in-time adaptive intervention)", ha="center", fontsize=8, color=GREEN)
    fig.savefig(F / "fig_application_loop.png"); plt.close(fig)


# ------------------------------------------------------------------ results
def fig_signature_check():
    d = pd.read_csv(R / "a1" / "signature_check.csv")
    order = ["L1 level", "L2 +CV (F2)", "L3 +rise (F3)", "L4 all RR", "S2 CV only", "S3 rise only"]
    labels = ["Mean RR\nonly", "+ CV\n(Finding 2)", "+ RR rise\n(Finding 3)", "All six\nmeasures", "CV\nalone", "RR rise\nalone"]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    w = 0.26
    for k, (H, c) in enumerate(zip([10, 30, 60], [NAVY, CRIMSON, GREEN])):
        v = [d[(d.H_s == H) & (d.feature_set == o)].mean_session_AUC.iloc[0] for o in order]
        ax.bar(np.arange(6) + (k - 1) * w, v, w, color=c, label=f"H = {H} s")
    ax.axhline(0.5, color=GRAY, ls="--", lw=1); ax.text(5.55, 0.505, "chance", fontsize=8, color=GRAY, ha="right")
    ax.set_xticks(range(6)); ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0.35, 0.78); ax.set_ylabel("ROC-AUC on unseen days\n(average per day)")
    ax.legend(frameon=False, ncol=3, fontsize=8, loc="upper right")
    fig.savefig(F / "fig_signature_check.png"); plt.close(fig)


def load_all():
    P = pd.concat([pd.read_csv(f) for f in results_glob(CFG, "a*/summary_probability*.csv")]).drop_duplicates(["model", "H_s"], keep="last")
    return P


MAIN = [("A0-history", "A0 history"), ("A1-level", "A1 mean RR"), ("A1-level+hist", "A1 mean RR + history"),
        ("A2-level+hist", "A2 trees: mean RR + history"), ("A3-level+hist", "A3 hazard: mean RR + history"),
        ("A4-raw+hist", "A4 MiniRocket + history"), ("A5-states+hist", "A5 HMM states + history")]


def fig_model_comparison():
    P = load_all()
    P = P[P.H_s == 30].set_index("model")
    fig, ax = plt.subplots(figsize=(8.5, 4))
    y = np.arange(len(MAIN))[::-1]
    full = [P.loc[m, "ROC_AUC"] for m, _ in MAIN]; wd = [P.loc[m, "ROC_AUC_mean_session"] for m, _ in MAIN]
    ax.barh(y + 0.2, full, 0.38, color=NAVY, label="all days pooled (full)")
    ax.barh(y - 0.2, wd, 0.38, color=CRIMSON, label="average per day (within-day)")
    for yy, a, b in zip(y, full, wd):
        ax.text(a + 0.005, yy + 0.2, f"{a:.2f}", va="center", fontsize=7.5)
        ax.text(b + 0.005, yy - 0.2, f"{b:.2f}", va="center", fontsize=7.5)
    ax.axvline(0.5, color=GRAY, ls="--", lw=1)
    ax.set_yticks(y); ax.set_yticklabels([n for _, n in MAIN], fontsize=8.5)
    lbl = ax.get_yticklabels()[[m for m, _ in MAIN].index("A3-level+hist")]
    lbl.set_weight("bold"); lbl.set_color(CRIMSON)
    ax.set_xlim(0.3, 0.9); ax.set_xlabel("ROC-AUC on unseen days, H = 30 s")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.savefig(F / "fig_model_comparison.png"); plt.close(fig)


def session_auc(f):
    p = pd.read_csv(f)
    return {s: probability_metrics(g.y.values, g.p.values)["ROC_AUC"] for s, g in p.groupby("session") if 0 < g.y.sum() < len(g)}


def fig_heart_rate_gain():
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
    for ax, H in zip(axes, [10, 30, 60]):
        a = session_auc(R / "a1" / f"predictions_H{H}_A0-history.csv")
        b = session_auc(R / "a1" / f"predictions_H{H}_A1-level+hist.csv")
        for i, s in enumerate(sorted(a)):
            c = GREEN if b[s] > a[s] else CRIMSON
            ax.plot([0, 1], [a[s], b[s]], color=c, marker="o", lw=1.5)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["history\nonly", "history +\nmean RR"], fontsize=8.5)
        ax.set_title(f"H = {H} s", fontsize=9.5, color=NAVY)
        ax.set_xlim(-0.3, 1.3)
    axes[0].set_ylabel("ROC-AUC on that unseen day")
    fig.text(0.5, -0.04, "Each line is one recording day with oscillations. Green: adding mean RR helped that day.",
             ha="center", fontsize=8, color=GRAY)
    fig.savefig(F / "fig_heart_rate_gain.png"); plt.close(fig)


def fig_dynamic_horizon():
    O = pd.read_csv(results_path(CFG, "a3_dynamic") / "summary_operating_points_a3dyn.csv")
    O = O[O.operating_point == "FA<=10/h"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.7))
    for m, c, lab in [("A3-level+hist", CRIMSON, "A3: mean RR + history"), ("A3-hist", NAVY, "A3: history only")]:
        g = O[O.model == m].sort_values("H_s")
        ax.plot(g.H_s, 100 * g.event_sensitivity, "-o", color=c, label=lab, ms=4)
        ax.plot(g.H_s, 100 * g.chance_sensitivity, ":", color=c, lw=1.3, label=f"random alarm ({lab[4:]})")
        ax2.plot(g.H_s, 100 * (1 - (1 - g.event_sensitivity) / (1 - g.chance_sensitivity)), "-o", color=c, ms=4, label=lab)
    ax.axhline(90, color=GREEN, lw=1, ls="--"); ax.text(2, 91.5, "90%", color=GREEN, fontsize=8, ha="left")
    ax.set_xlabel("forecast horizon H (s)"); ax.set_ylabel("oscillations warned in advance (%)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right"); ax.set_ylim(0, 100)
    ax2.set_xlabel("forecast horizon H (s)"); ax2.set_ylabel("fewer missed oscillations\nthan a random alarm (%)")
    ax2.axvspan(45, 90, color=GREEN, alpha=0.08); ax2.text(67, 5, "useful\nrange", ha="center", fontsize=8, color=GREEN)
    ax2.legend(frameon=False, fontsize=7.5); ax2.set_ylim(0, 70)
    fig.tight_layout(); fig.savefig(F / "fig_dynamic_horizon.png"); plt.close(fig)


def fig_confusion_final():
    A = pd.read_csv(R / "final" / "all_metrics.csv")
    A = A[(A.model == "A3-level+hist") & (A.operating_point == "FA<=10/h")].drop_duplicates("H_s").set_index("H_s")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3))
    for ax, H in zip(axes, [30, 60, 90]):
        r = A.loc[H]
        M = np.array([[r.TP, r.FN], [r.FP, r.TN]], dtype=float)
        ax.imshow(M / M.sum(1, keepdims=True), cmap="Blues", vmin=0, vmax=1)
        for (i, j), v in np.ndenumerate(M):
            ax.text(j, i, f"{['TP', 'FN', 'FP', 'TN'][2 * i + j]}\n{int(v):,}", ha="center", va="center",
                    fontsize=9, color="white" if M[i] [j] / M[i].sum() > 0.5 else "black")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["alarm", "no alarm"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["onset\nfollowed", "no onset\nfollowed"])
        ax.set_title(f"H = {H} s: {int(r.warned_onsets)}/{int(r.scorable_onsets)} oscillations warned", fontsize=9, color=NAVY)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.5, -0.03, "Per-second decisions on unseen days, threshold chosen for ≤ 10 false alarms per hour.",
             ha="center", fontsize=8, color=GRAY)
    fig.tight_layout(); fig.savefig(F / "fig_confusion_final.png"); plt.close(fig)


def fig_hmm_states():
    d = pd.read_csv(results_path(CFG, "a5") / "state_onset_rates.csv").sort_values("pc1_mean_of_state")
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    labels = [f"State {i + 1}\n{h:.1f} h, {int(n)} onsets" for i, (h, n) in enumerate(zip(d.hours, d.onsets))]
    bars = ax.bar(range(len(d)), d.onsets_per_h, color=[NAVY, NAVY, ORANGE, CRIMSON][:len(d)])
    for b, v in zip(bars, d.onsets_per_h):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}/h", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(d))); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("onsets per hour in the state")
    ax.annotate("", xy=(len(d) - 0.6, -0.27), xytext=(-0.4, -0.27), xycoords=("data", "axes fraction"),
                arrowprops=dict(arrowstyle="-|>", color=GRAY))
    ax.text((len(d) - 1) / 2, -0.36, "longer RR intervals (lower heart rate) →", ha="center",
            transform=ax.get_xaxis_transform(), fontsize=8, color=GRAY)
    fig.savefig(F / "fig_hmm_states.png"); plt.close(fig)


def fig_risk_timeline(sid="SESS_20261203_105622", H=60, model="A3-level+hist"):
    p = pd.read_csv(results_path(CFG, "a3") / f"predictions_H{H}_{model}.csv")
    p = p[p.session == sid]
    log = json.loads((results_path(CFG, "a3") / f"folds_a3_H{H}.json").read_text())
    thr = [f for run in log if run["model"] == model for f in run["folds"] if f["test_session"] == sid][0]["thresholds"]["FA<=10/h"]
    ev = pd.read_csv(CFG["paths"]["sessions"] / sid / "actual oscillations.csv")
    fig, ax = plt.subplots(figsize=(10.5, 3.2))
    m = (p.t.values / 60)
    ax.plot(m, 100 * p.p, color=NAVY, lw=0.8, label=f"forecast risk: onset within {H} s")
    ax.fill_between(m, 0, 100, where=p.p >= thr, color=CRIMSON, alpha=0.12, label="alarm on")
    ax.axhline(100 * thr, color=CRIMSON, ls="--", lw=1, label="alarm threshold (set on other days)")
    for s in ev.Start_Session_Time_s:
        ax.axvline(s / 60, color=GREEN, lw=1.1, alpha=0.9)
    ax.plot([], [], color=GREEN, label="verified onset")
    ax.set_xlabel("minutes from session start"); ax.set_ylabel("risk (%)")
    ax.set_ylim(0, max(100 * p.p.max() * 1.15, 100 * thr * 1.5))
    ax.legend(frameon=False, fontsize=7.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    fig.savefig(F / "fig_risk_timeline.png"); plt.close(fig)


if __name__ == "__main__":
    for f in [fig_decision_timeline, fig_approach_ladder, fig_validation, fig_application_loop, fig_signature_check,
              fig_model_comparison, fig_heart_rate_gain, fig_dynamic_horizon, fig_confusion_final, fig_hmm_states,
              fig_risk_timeline]:
        f()
        print("wrote", f.__name__)

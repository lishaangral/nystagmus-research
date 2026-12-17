# Goal 3: forecasting head-oscillation onset from heartbeat intervals

This folder trains and evaluates models that estimate, every second, the
probability that a verified head oscillation will begin within the next H
seconds. It uses only the Goal 3 recordings:

- `goal3_1_recording/private_data/sessions/*/rr_intervals.csv` (every RR interval)
- `goal3_1_recording/private_data/sessions/*/actual oscillations.csv` (manually verified
  start and end of every oscillation)

**Start here:** [`HANDOVER.md`](HANDOVER.md) (status, traps, how to reproduce),
[`../goal3_3_results/final/VERDICT.md`](../goal3_3_results/final/VERDICT.md) (results), and
[`study/00_INDEX.md`](study/00_INDEX.md) (plain-language study and viva guide).

Every choice is recorded with its reason and sources in
[`DECISIONS.md`](DECISIONS.md); the sources are in
[`references.bib`](references.bib).

## Why forecasting

Exploration of the eight sessions found no sharp heartbeat change in the
seconds before onset, but a slower state: lower heart rate over the preceding
minutes made an onset in the next 30 s more likely, within held-out sessions.
A risk that rises and falls with that state fits a forecast better than a
fixed-time alarm (D01). The intended use is a just-in-time cue when risk rises
(D01a).

## Approaches

Each approach changes one thing from the one before it, so a difference in
results can be traced to that change. All use the same decision seconds, the
same folds and the same metrics.

| ID | Model | What changes | Question it answers |
|---|---|---|---|
| A0 | Base rate; event history only | (reference) | How much is forecastable from clustering alone? |
| A1 | Elastic-net logistic hazard on multi-scale RR features | introduces physiology | Do RR features forecast onset, at which history lengths and horizons? Do the report's signatures add anything? |
| A2 | Gradient-boosted trees | learner becomes non-linear | Do interactions and thresholds help beyond A1? |
| A3 | One-second hazard, P(H) = 1 − (1 − h)^H | target becomes "onset in the next 1 s" | Can one model serve every horizon? (**final model**: mean RR + history) |
| A4 | MiniRocket on raw RR sequences | features become learned | Do the hand-built features miss information in the raw beats? |
| A5 | Hidden-Markov autonomic states | unsupervised structure first | Does an autonomic state found without labels explain when oscillations occur? |

Status: all approaches (A0–A5, day recalibration, A3 dynamic horizon) implemented and run. Step 90 writes the full evaluation; the verdict is in `../goal3_3_results/final/VERDICT.md`.

## Folder split (GitHub uploads at most 100 files at a time)

Goal 3 is split into four folders that sit side by side at the repository root:

| Folder | Contents | Files |
|---|---|---|
| `goal3_1_recording/` | recorder code, its tests and README, and the data (`private_data/sessions/`) | 39 |
| `goal3_2_model/` | this folder: model code, scripts, tests, exploration, report, study | 86 |
| `goal3_3_results/` | results: a1, a1r, comparison, final, tables, run logs | 90 |
| `goal3_4_results_a2_a5/` | results: a2, a3, a3_dynamic, a4, a5 | 48 |

Paths are set in `config.yaml` (`sessions`, `results`, `results_extra`).
`src/config.py` routes each result subfolder to the right place
(`results_path`) and searches both result folders (`results_glob`).

## Layout

```
goal3_2_model/
├── config.yaml            every tunable value (each tied to a decision ID)
├── DECISIONS.md           decision → reason → source
├── references.bib         bibliography with verification status
├── requirements.txt
├── src/
│   ├── data/loader.py     load sessions, causal RR artefact filter
│   ├── features/hrv.py    causal multi-scale RR features, within-session z-scores
│   ├── features/history.py event-history (self-excitation) features
│   ├── labels/targets.py  at-risk set, time to next onset, horizon labels
│   ├── dataset.py         per-second decision table
│   ├── pipeline.py        nested leave-one-session-out runner
│   ├── fold_features.py   runner for features learned per fold (A4, A5)
│   ├── models/            A0 baselines, A1 logistic, A2 trees, A3 hazard, A4 MiniRocket, A5 HMM
│   ├── evaluation/        confusion-matrix, probability and event-level metrics,
│   │                      chance and surrogate tests, splits
│   └── reporting/         metric tables from predictions
├── scripts/               numbered steps 00–97, run in order (full list in HANDOVER.md §6)
├── tests/                 causality, labelling and metric rules
├── exploration/           analyses run before the pipeline, that decided what to model
├── report/                LaTeX chapters, bibliography entries, figures for the report
└── study/                 plain-language study material and viva preparation
```

## Running

From the repository root:

```bash
python -m venv .venv
.venv/bin/pip install -r goal3_2_model/requirements.txt
.venv/bin/python goal3_2_model/scripts/00_build_dataset.py   # data summary
.venv/bin/python goal3_2_model/scripts/20_a1_logistic.py     # A0 + A1, about 30 min on 10 cores
(cd goal3_2_model && ../../.venv/bin/python -m unittest discover -s tests -v)
```

## Rules every script follows

- **Causal.** A decision at second t uses only beats whose Bluetooth packet had
  arrived by t, and only onsets that had begun by t (D06, D10).
- **No events removed.** Clustered and overlapping oscillations are all targets;
  only the seconds during an oscillation are left out, because a new onset
  cannot start while the head is already oscillating (D13).
- **No tuning on test data.** Hyperparameters and alarm thresholds are chosen
  inside the training sessions only (D15).
- **No resampling.** Rare onsets are handled by the threshold, not by
  rebalancing (D14a).
- **Single participant.** Results describe this participant's sessions and do
  not generalise to other people (D15).

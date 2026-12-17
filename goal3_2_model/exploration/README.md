# Exploration scripts (before the main pipeline)

These scripts were run while deciding *what* to model, before `src/` and
`scripts/` existed. They are kept so that every exploratory number quoted in
`../study/` and `../HANDOVER.md` can be reproduced.

**No reported result comes from here.** The modelling chapter's numbers all
come from `../scripts/`. These scripts differ from the main pipeline:
- the artefact filter is centred, so it uses future beats;
- heart rate is interpolated rather than taken from received beats;
- class weights were used.

Those shortcuts are acceptable for exploration but not for forecasting, and the
main pipeline fixes all of them.

Run from this folder: `../../../.venv/bin/python 01_preonset_vs_control.py`

| Script | Question | Answer it gave |
|---|---|---|
| `01_preonset_vs_control.py` | Does heart rate before onset differ from quiet periods? | Pooled: yes (HR d = −1.23). Within sessions: inconsistent. **Simpson's paradox**, so always compare a day with itself. 66 of 92 onsets follow another within 60 s. |
| `02_gap_distribution.py` | Are there natural "bouts"? | No. Gap distribution is single-mode (BIC 171.8 for 1 group vs 179.3 for 2), median 23.5 s. Keep every onset. |
| `03_event_triggered_hr.py` | Is there a sharp heartbeat change just before onset? | No lag from −180 to +90 s beats the family-wise chance band. Frame as a slow-state forecast. |
| `04_prediction_feasibility.py` | Is forecasting possible at all? | Yes: physiology-only within-session AUC about 0.63–0.67, above the null 95th percentile (about 0.60). |
| `05_feature_drivers.py` | Which feature family, and is it time drift? | Heart-rate **level** (5-min mean HR AUC 0.754). Not time in session (0.497). Survives detrending (0.700). Lower HR, higher risk. |

`load.py` and `feat.py` are the shared exploration loaders.

These were rebuilt from the original session scripts after the temporary
folder holding them was cleared. The logic is unchanged and only the data path
is now relative. All five were re-run after the rebuild (outputs in `logs/`)
and reproduce the original numbers. The one small difference is in 01: the
pooled HR effect is d = −1.25 instead of −1.23, because artefact beats are now
excluded there.

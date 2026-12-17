"""Step 00: build the decision table and the data summary.

Writes results/tables/data_summary.csv and results/tables/scorable_onsets.csv.
Run from the repository root:  .venv/bin/python goal3_2_model/scripts/00_build_dataset.py
"""

from _common import setup

import pandas as pd

from src.pipeline import label_table


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    (out / "tables").mkdir(exist_ok=True)

    rows = []
    for s in sessions:
        b = s.beats
        tt = table[table.session == s.sid]
        rows.append({"session": s.sid, "rr_rows": len(b), "out_of_range": int((~b.in_range).sum()),
                     "artefacts": int(b.artefact.sum()), "kept_beats": int(b.keep.sum()),
                     "timing_resets": int(b.seg.max()), "recording_min": round((s.t_last - s.t_first) / 60, 1),
                     "verified_onsets": len(s.events), "decision_seconds": len(tt)})
    summary = pd.DataFrame(rows)
    summary.loc["total"] = summary.sum(numeric_only=True)
    summary.loc["total", "session"] = "TOTAL"
    summary.to_csv(out / "tables" / "data_summary.csv", index=False)
    print(summary.to_string(index=False))

    sc = []
    for H in cfg["labels"]["horizons_s"]:
        d = label_table(table, H)
        sc.append({"H_s": H, "decision_rows": len(d), "positive_rows": int(d.y.sum()),
                   "prevalence": round(d.y.mean(), 4)})
    sc = pd.DataFrame(sc)
    sc.to_csv(out / "tables" / "horizon_prevalence.csv", index=False)
    print("\n" + sc.to_string(index=False))


if __name__ == "__main__":
    main()

"""Step 50: per-day recalibration (D24).

A1-level ranked pre-onset seconds best within a day but could not set the alarm
level for a new day, because event rates differ between days (0 to 56). Here
each model also sees a causal estimate of today's onset rate so far.

Comparison that matters: does mean RR add to day rate + event history?
  A1-day            day rate only
  A1-day+hist       day rate + event history          (strongest no-physiology model)
  A1-level+day      mean RR + day rate
  A1-level+day+hist mean RR + day rate + event history
  A3-day+hist, A3-level+day+hist   same with the one-second hazard
Writes results/a1r/.
"""

from _common import run_suite, setup

from src.models import a1_logistic, a3_hazard


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    f1 = a1_logistic.make_factory(a1["max_iter"])
    for H in cfg["labels"]["horizons_main_s"]:
        f3 = a3_hazard.make_factory(H, a1["max_iter"])
        runs = [("A1-day", "dayrate", f1, grid, []),
                ("A1-day+hist", "dayrate+history", f1, grid, []),
                ("A1-level+day", "rr_level+dayrate", f1, grid, []),
                ("A1-level+day+hist", "rr_level+dayrate+history", f1, grid, []),
                ("A3-day+hist", "dayrate+history", f3, grid, [a3_hazard.TTE_COLUMN]),
                ("A3-level+day+hist", "rr_level+dayrate+history", f3, grid, [a3_hazard.TTE_COLUMN])]
        run_suite(runs, [H], out / "a1r", cfg, table, onsets, f"a1r_H{H}")


if __name__ == "__main__":
    main()

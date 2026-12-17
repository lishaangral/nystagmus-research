"""Step 40: A3 one-second hazard model (only the target changes from A1).

One model is trained on the 1 s target and converted to every horizon H with
P = 1 - (1 - h)^H. It is refitted inside each horizon's run only so that the
censoring rule and the threshold selection are identical to A1; the learned
hazard does not depend on H.
Writes results/a3/.
"""

from _common import run_suite, setup
from src.config import results_path  # noqa: E402

from src.models.a3_hazard import TTE_COLUMN, make_factory



def main():
    cfg, sessions, physio, table, onsets, out = setup()
    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    for H in cfg["labels"]["horizons_main_s"]:
        f = make_factory(H, a1["max_iter"])
        runs = [("A3-level", "rr_level", f, grid, [TTE_COLUMN]),
                ("A3-level+hist", "rr_level+history", f, grid, [TTE_COLUMN])]
        run_suite(runs, [H], results_path(cfg, "a3"), cfg, table, onsets, f"a3_H{H}")


if __name__ == "__main__":
    main()

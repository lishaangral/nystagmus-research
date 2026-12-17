"""Step 30: A2 gradient-boosted trees (only the learner changes from A1).

Feature sets: rr_level (best A1 set), rr_level+history, physio+history.
Grid (nested): max_depth x max_iter from config.yaml `a2`.
Writes results/a2/.
"""

from _common import run_suite, setup
from src.config import results_path  # noqa: E402

from src.models.a2_gbm import make_factory


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    a2 = cfg["a2"]
    grid = {"max_depth": a2["max_depth"], "max_iter": a2["max_iter"]}
    f = make_factory(cfg)
    runs = [("A2-level", "rr_level", f, grid, []),
            ("A2-level+hist", "rr_level+history", f, grid, []),
            ("A2-full", "physio+history", f, grid, [])]
    run_suite(runs, cfg["labels"]["horizons_main_s"], results_path(cfg, "a2"), cfg, table, onsets, "a2")


if __name__ == "__main__":
    main()

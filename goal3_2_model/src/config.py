"""Load config.yaml and resolve paths relative to goal3_2_model/.

Results are split over two folders so that each stays under GitHub's
100-files-per-upload limit:
  goal3_3_results/        a1, a1r, comparison, final, tables, logs
  goal3_4_results_a2_a5/  a2, a3, a3_dynamic, a4, a5
Use results_path() to get a result subfolder and results_glob() to search both.
"""

from __future__ import annotations

from pathlib import Path

import yaml

MODEL_ROOT = Path(__file__).resolve().parents[1]
EXTRA_SUBFOLDERS = {"a2", "a3", "a3_dynamic", "a4", "a5"}


def load_config(path: Path | None = None) -> dict:
    path = path or MODEL_ROOT / "config.yaml"
    with open(path) as fh:
        cfg = yaml.safe_load(fh)
    for key in ("sessions", "results", "results_extra"):
        cfg["paths"][key] = (MODEL_ROOT / cfg["paths"][key]).resolve()
    return cfg


def results_path(cfg: dict, sub: str) -> Path:
    root = cfg["paths"]["results_extra"] if sub in EXTRA_SUBFOLDERS else cfg["paths"]["results"]
    p = Path(root) / sub
    p.mkdir(parents=True, exist_ok=True)
    return p


def results_glob(cfg: dict, pattern: str) -> list[str]:
    out = []
    for root in (cfg["paths"]["results"], cfg["paths"]["results_extra"]):
        out += [str(p) for p in Path(root).glob(pattern)]
    return sorted(out)

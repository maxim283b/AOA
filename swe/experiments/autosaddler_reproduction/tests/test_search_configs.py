from pathlib import Path

import yaml
from autosaddler.v2.config.models import RunConfig


def test_search_configs_differ_only_in_reflection_flag():
    root = Path(__file__).resolve().parents[3]
    configs = []
    for label in ("H1", "H2"):
        path = root / "improved_v2" / f"{label}.yaml"
        config = RunConfig.load(path)
        assert config.storage.run_root == root / "results/autosaddler_reproduction/improved_v2_runs"
        raw = yaml.safe_load(path.read_text())
        assert raw["scenario"]["settings"].pop("improved_autosaddler_v2") == (label == "H2")
        configs.append(raw)
    assert configs[0] == configs[1]

from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
TARGETS_FILE = ROOT / "targets.yaml"


def load_targets(path: Path = TARGETS_FILE) -> dict:
    """Read targets.yaml: the sites, specs and limits the agents work with."""
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

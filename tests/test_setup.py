from pathlib import Path

import investigator

ROOT = Path(__file__).parent.parent


def test_package_imports():
    assert investigator.__version__


def test_evidence_and_answer_keys_are_separate():
    # The agent reads data/. The answer keys in truth/ must never sit inside it,
    # or the agent could read the answer and the score would mean nothing.
    assert (ROOT / "data" / "incidents").is_dir()
    assert (ROOT / "truth").is_dir()
    assert not (ROOT / "data" / "truth").exists()

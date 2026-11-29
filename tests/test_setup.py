import behavioral_qa
from behavioral_qa.config import ROOT, load_targets


def test_package_imports():
    assert behavioral_qa.__version__


def test_targets_file_has_limits_and_sites():
    targets = load_targets()
    assert targets["limits"]["max_steps"] > 0
    assert isinstance(targets["sites"], list)


def test_answer_keys_stay_out_of_targets():
    # Agents read targets.yaml. If known bugs were listed there, an agent could
    # "find" them without testing anything, and the score would be fake.
    assert (ROOT / "truth").is_dir()
    for site in load_targets()["sites"]:
        assert "known_bugs" not in site, f"move known bugs for {site['name']} to truth/"

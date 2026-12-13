"""Experiment 4 (detection threshold): effective R by hand and the fixture network."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from seir_ward.experiments import exp4_detection_threshold as exp4
from seir_ward.experiments.common import ExperimentConfig, load_network
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NO_INFECTOR
from tests.conftest import MINI_CONTACTS


def events(pairs: list[tuple[int, int]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": np.arange(len(pairs), dtype=float),
            "infector": [a for a, _ in pairs],
            "infectee": [b for _, b in pairs],
        }
    )


# Run 0: index 1 infects 2 and 3 (first generation); 2 infects 4, 4 infects 5 (third generation).
# Run 1: index 7 infects 8; 8 infects nobody.
# Run 2: index 9 infects nobody.
RUNS = [
    events([(NO_INFECTOR, 1), (1, 2), (1, 3), (2, 4), (4, 5)]),
    events([(NO_INFECTOR, 7), (7, 8)]),
    events([(NO_INFECTOR, 9)]),
]


@pytest.fixture(scope="module")
def network() -> TemporalNetwork:
    return load_network(path=MINI_CONTACTS)


def test_generations_of_one_run() -> None:
    assert exp4.generations(RUNS[0]) == (2, 1)
    assert exp4.generations(RUNS[1]) == (1, 0)
    assert exp4.generations(RUNS[2]) == (0, 0)


def test_generations_need_one_index_case() -> None:
    with pytest.raises(ValueError, match="exactly one index case"):
        exp4.generations(events([(NO_INFECTOR, 1), (NO_INFECTOR, 2)]))


def test_effective_r_on_hand_made_events() -> None:
    r = exp4.effective_r(RUNS, n_bootstrap=300, rng=np.random.default_rng(0))

    # Index cases infected 2, 1 and 0 people.
    assert r["r_index"] == pytest.approx(1.0)
    # The 3 first-generation cases (2, 3 and 8) infected 1 person.
    assert r["r_gen1"] == pytest.approx(1 / 3)
    assert r["first_generation_cases"] == 3
    assert r["r_index_q2.5"] <= r["r_index"] <= r["r_index_q97.5"]
    assert r["r_gen1_q2.5"] <= r["r_gen1"] <= r["r_gen1_q97.5"]


def test_effective_r_without_a_first_generation() -> None:
    r = exp4.effective_r([RUNS[2], RUNS[2]], n_bootstrap=50, rng=np.random.default_rng(0))

    assert r["r_index"] == 0
    assert math.isnan(r["r_gen1"])
    assert math.isnan(r["r_gen1_q2.5"])


def test_contacts_kept_never_grows_with_the_threshold(network: TemporalNetwork) -> None:
    kept = [exp4.contacts_kept(network, network.with_min_duration(t)) for t in (20, 40, 60, 120)]

    for measure in ("windows_kept", "pairs_kept", "mean_degree"):
        values = [row[measure] for row in kept]
        assert values == sorted(values, reverse=True)
    # Fixture: 21 windows and 8 pairs; at 120 s only the 201-301 episode (6 windows) remains.
    assert kept[0] == {
        "windows_kept": 1.0,
        "pairs_kept": 1.0,
        "mean_degree": 2.0,
        "isolated_people": 0,
    }
    assert kept[3]["windows_kept"] == pytest.approx(6 / 21)
    assert kept[3]["pairs_kept"] == pytest.approx(1 / 8)
    assert kept[3]["isolated_people"] == 6


def test_run_and_main_on_the_fixture(network: TemporalNetwork, tmp_path: Path) -> None:
    table = exp4.run(network, ExperimentConfig.FAST)["threshold"]

    assert table["threshold_s"].tolist() == list(ExperimentConfig.FAST.thresholds_s)
    assert table["beta_window"].nunique() == 1
    assert table.loc[0, "windows_kept"] == 1.0
    assert (table["n_runs"] == ExperimentConfig.FAST.n_runs).all()

    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--fast",
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]
    assert exp4.main(arguments) == 0
    assert (tmp_path / "results" / "exp4" / "threshold.csv").is_file()
    assert (tmp_path / "figures" / "exp4_threshold.pdf").read_bytes().startswith(b"%PDF")

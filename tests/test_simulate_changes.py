"""Scan B with planted changes (simulate_changes.py). Run with:  python -m pytest tests

Only made-up scenes from datasets/ are used here.
"""

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pytest

from datasets import generate
from datasets.sonar import ScanSettings
from simulate_changes import (KINDS, PRESETS, KindSettings, SimSettings, SurveySettings, _defaults, analyse,
                              benchmark, describe_site, run_once, score_simulation, simulate)

QUIET = SurveySettings(resurvey=True, keep=1.0, strays=0.0, cut_end=0.0, holes=0, rotation=0.0, shift=0.0)


def scan_a(key, n=None, seed=2):
    settings = ScanSettings(n_points=n, seed=seed) if n else None
    return np.asarray(generate(key, settings).a.points)


def only(kind, count=1, size=(1.0, 3.0), amount=(0.2, 0.4), extra=0.0, survey=QUIET, seed=1):
    kinds = _defaults()
    for key in kinds:
        kinds[key].enabled = False
    kinds[kind] = KindSettings(True, count, size, amount, extra)
    return SimSettings(kinds, survey, seed=seed, preset="custom")


@pytest.fixture(scope="module")
def wall():
    points = scan_a("harbour_wall_scour")
    return points, analyse(points)


@pytest.fixture(scope="module")
def toe():
    points = scan_a("quay_toe_blocks", 80_000)
    return points, analyse(points)


def test_the_site_is_read(wall, toe):
    _, site = wall
    summary = site.summary()
    assert 0.02 < summary["spacing"] < 0.2
    assert 0.005 < summary["noise"] < 0.05  # the scene is made with about 1-2 cm of noise
    assert summary["walls"] == 1 and summary["seabed"] > 0.3
    assert "hard to find" in describe_site(summary)
    assert toe[1].summary()["objects"] >= 4  # the blocks at the foot of the quay


def test_the_same_seed_gives_the_same_scan(wall):
    points, site = wall
    first = simulate(points, PRESETS["harbour"](), site=site)
    again = simulate(points, PRESETS["harbour"](), site=site)
    other = simulate(points, replace(PRESETS["harbour"](), seed=2), site=site)
    assert np.array_equal(first.points_b, again.points_b)
    assert first.changes == again.changes
    assert not np.array_equal(first.points_b[:100], other.points_b[:100])


def test_reading_the_scan_again_gives_the_same_scan_b():
    points = scan_a("quay_toe_blocks", 60_000)
    first = simulate(points, PRESETS["harbour"]())
    for _ in range(3):  # the part finder's plane search must not depend on threads
        assert np.array_equal(simulate(points, PRESETS["harbour"]()).points_b, first.points_b)


def test_nothing_is_planted_where_b_has_no_coverage(toe):
    points, site = toe
    for seed in (1, 2, 3):
        settings = replace(PRESETS["harbour"](), seed=seed)
        settings.survey = replace(settings.survey, cut_end=0.2, holes=2, hole_size=4.0)
        sim = simulate(points, settings, site=site)
        b_in_gaps = 0
        for gap in sim.gaps:
            if "cut" in gap:
                for change in sim.changes:
                    low, high = change["low"][gap["cut"]], change["high"][gap["cut"]]
                    assert (low > gap["at"]) if gap["keep"] == "above" else (high < gap["at"])
        unmoved = (sim.points_b - sim.pose[:3, 3]) @ np.linalg.inv(sim.pose[:3, :3]).T
        for gap in sim.gaps:
            if "hole" in gap:
                b_in_gaps += int((np.linalg.norm(unmoved[:, :2] - gap["hole"], axis=1) < gap["radius"] - 0.05).sum())
        assert b_in_gaps == 0  # not even stray echoes


def test_settings_survive_json():
    settings = PRESETS["small"]()
    settings.kinds["moved"].extra = 12.0
    settings.survey.drift = 0.02
    again = SimSettings.from_json(settings.to_json())
    assert again.to_json() == settings.to_json()
    assert set(again.kinds) == set(KINDS)


def test_a_new_survey_alone_is_not_a_change(wall):
    points, site = wall
    for seed in (1, 2):
        settings = replace(PRESETS["survey"](), seed=seed)
        settings.survey = replace(settings.survey, cut_end=0.0, holes=0, drift=0.0)
        sim, result, score, error = run_once(points, settings, site=site)
        assert sim.changes == [] and not sim.truth_a.any() and not sim.truth_b.any()
        assert score.extra == 0, [a.peak for a in result.areas]
        assert error < 0.03  # Align put B back within 3 cm


def test_b_is_a_new_survey_not_a_copy(wall):
    points, site = wall
    sim = simulate(points, replace(PRESETS["survey"](), survey=QUIET), site=site)
    assert len(sim.points_b) == len(points)
    moved = np.linalg.norm(sim.points_b - points, axis=1)
    assert np.median(moved) > 0.2 * site.spacing  # new sample positions and new noise
    assert np.median(moved) < 2 * site.spacing + 3 * site.noise


def test_where_b_ends_is_not_counted_as_a_miss(toe):
    points, site = toe
    settings = replace(PRESETS["survey"](), survey=replace(QUIET, cut_end=0.1, holes=2))
    sim, _, score, _ = run_once(points, settings, site=site, moves=False)
    assert len(sim.gaps) == 3
    assert score.extra == score.extra_at_edge  # false areas only where B's coverage ends


@pytest.mark.parametrize("kind, scene, size, amount", [
    ("scour", "harbour_wall_scour", (2.0, 4.0), (0.3, 0.5)),
    ("silt", "harbour_basin_siltation", (5.0, 8.0), (0.3, 0.5)),
    ("dent", "harbour_wall_scour", (0.8, 1.5), (0.15, 0.25)),
    ("bulge", "quay_wall_bulge", (2.0, 4.0), (0.2, 0.3)),
    ("dropped", "harbour_wall_scour", (1.0, 3.0), (0.0, 0.0)),
    ("debris", "harbour_basin_siltation", (3.0, 6.0), (0.4, 0.6)),
    ("growth", "harbour_wall_scour", (1.5, 2.5), (0.2, 0.3)),
])
def test_clear_changes_are_planted_where_they_belong_and_found(kind, scene, size, amount):
    points = scan_a(scene)
    site = analyse(points)
    for seed in (1, 2):
        sim, _, score, _ = run_once(points, only(kind, 1, size, amount, survey=replace(QUIET, rotation=2.0, shift=0.3),
                                                 seed=seed), site=site, moves=False)
        assert len(sim.changes) == 1, sim.skipped
        change = sim.changes[0]
        assert change["kind"] == kind
        if KINDS[kind]["where"] == "wall":
            assert change["where"].startswith("wall")
        assert score.found == 1, (kind, seed, change)
        assert score.extra == 0
        # Inside the scan, and the truth lies in the change's box
        low, high = points.min(axis=0) - 1.0, points.max(axis=0) + 1.0
        assert np.all(np.asarray(change["low"]) >= low) and np.all(np.asarray(change["high"]) <= high)
        marked = points[sim.truth_a]
        assert len(marked) and np.all(marked >= np.asarray(change["low"]) - 0.3)
        assert np.all(marked <= np.asarray(change["high"]) + 0.3)


def test_signs_and_volumes(wall):
    points, site = wall
    scour = simulate(points, only("scour", 1, (3.0, 3.0), (0.4, 0.4)), site=site).changes[0]
    assert scour["change"] == "removed" and scour["peak"] == pytest.approx(-0.4)
    # A bowl of 3 m x ~2 m, 0.4 m deep with tapered sides: well under the box volume, well over nothing
    assert 0.2 < scour["volume_removed"] < 3 * 2 * 0.4 and scour["volume_added"] == 0
    dropped = simulate(points, only("dropped", 1, (2.0, 2.0)), site=site).changes[0]
    assert dropped["change"] == "added" and dropped["volume_added"] > 0.01  # a thin pipe holds little


def test_strength_scales_the_depths(wall):
    points, site = wall
    normal = simulate(points, only("scour", 1, (3.0, 3.0), (0.2, 0.2)), site=site).changes[0]
    stronger = simulate(points, replace(only("scour", 1, (3.0, 3.0), (0.2, 0.2)), strength=2.0), site=site).changes[0]
    assert stronger["peak"] == pytest.approx(2 * normal["peak"])


def test_moved_and_missing_objects(toe):
    points, site = toe
    moved_found = 0
    for seed in (1, 2, 3):
        sim, result, score, _ = run_once(points, only("moved", 1, (0.5, 6.0), (1.0, 2.5), 20.0, seed=seed), site=site)
        assert len(sim.changes) == 1, sim.skipped
        change = sim.changes[0]
        assert change["change"] == "moved" and 1.0 <= change["peak"] <= 2.5
        assert score.found == 1
        moved_found += score.moves[0]
    assert moved_found >= 2  # recognised as one moved object, not a hole plus a bump
    sim, _, score, _ = run_once(points, only("missing", 1, (0.5, 6.0)), site=site, moves=False)
    assert sim.changes and sim.changes[0]["change"] == "removed" and score.found == 1


def test_kinds_without_a_place_are_skipped_with_a_reason():
    points = scan_a("harbour_basin_siltation")  # a basin: seabed only
    sim = simulate(points, only("dent"))
    assert sim.changes == [] and "no walls" in sim.skipped[0]
    sim = simulate(points, only("moved", amount=(1.0, 2.0)))
    assert sim.changes == [] and "free-standing" in sim.skipped[0]
    sim = simulate(points, only("scour", size=(0.01, 0.02)))
    assert sim.changes == [] and "spacing" in sim.skipped[0]


def test_changes_keep_apart(toe):
    points, site = toe
    sim = simulate(points, replace(PRESETS["harbour"](), gap=1.0), site=site)
    centers = [np.add(c["low"], c["high"])[:2] / 2 for c in sim.changes]
    assert len(sim.changes) >= 5
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            assert np.linalg.norm(centers[i] - centers[j]) > 1.0


def test_scoring_counts_misses_and_extras():
    class Area:
        def __init__(self, low, high, peak):
            self.low, self.high, self.peak = np.asarray(low, float), np.asarray(high, float), peak

    changes = [{"name": "Scour 1", "kind": "scour", "change": "removed", "peak": -0.3, "volume_added": 0.0,
                "volume_removed": 1.0, "low": [0, 0, -1], "high": [2, 2, 0]},
               {"name": "Scour 2", "kind": "scour", "change": "removed", "peak": -0.05, "volume_added": 0.0,
                "volume_removed": 0.1, "low": [10, 0, -1], "high": [11, 1, 0]}]
    areas = [Area([0.5, 0.5, -0.4], [1.5, 1.5, 0], -0.28), Area([20, 20, 0], [21, 21, 1], 0.5)]
    score = score_simulation(areas, changes, gaps=[{"cut": 0, "at": 20.5, "keep": "below"}])
    assert (score.found, score.total, score.missed) == (1, 2, ["Scour 2"])
    assert score.extra == 1 and score.extra_at_edge == 1
    assert score.by_kind == {"scour": [1, 2]} and score.by_size == {"large": [1, 1], "small": [0, 1]}
    assert score.depth_error == pytest.approx(0.02)


def test_benchmark_reports_only_counts(wall):
    points, _ = wall
    result = benchmark(points, PRESETS["harbour"](), runs=2)
    assert result.runs == 2 and result.total >= 6
    assert result.found >= 0.8 * result.total
    table = result.table()
    assert "random versions" in table and "found" in table

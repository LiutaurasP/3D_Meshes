"""Scans that start farther apart than ICP can reach, and the limit on moved-object fitting."""

import numpy as np
import open3d as o3d
import pytest

import displaced
from change_detection import ChangeArea, ChangeResult
from viewer.pipeline import NO_MATCH, align_scans, icp_steps


def surface(n=60_000, seed=0):
    """A wall and the ground in front of it, with mounds so that no two places look alike."""
    random, mounds = np.random.default_rng(seed), np.random.default_rng(7)
    x, t = random.uniform(0, 40, n), random.uniform(0, 1, n)
    wall = t < 0.6
    y = np.where(wall, 0.0, (t - 0.6) * 20)
    z = np.where(wall, -8 + t / 0.6 * 8, -8.0)
    for cx, cz, radius, height in zip(mounds.uniform(0, 40, 60), mounds.uniform(-8, 6, 60),
                                      mounds.uniform(0.4, 1.4, 60), mounds.uniform(0.2, 0.8, 60)):
        up = z if cz < 0 else y
        bump = height * np.clip(1 - ((x - cx) ** 2 + (up - cz) ** 2) / radius ** 2, 0, None)
        if cz < 0:
            y = y + np.where(wall, bump, 0)
        else:
            z = z + np.where(~wall, bump, 0)
    return np.column_stack([x, y, z]) + random.normal(0, 0.01, (n, 3))


def cloud(points):
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))


def off_by(shifted, original, matrix):
    back = shifted @ matrix[:3, :3].T + matrix[:3, 3]
    return float(np.median(np.linalg.norm(back - original, axis=1)))


def check(shift, turn=0.0):
    a, b = surface(seed=1), surface(seed=2)
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    moved = b @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T + shift
    steps, searched = align_scans(cloud(moved), cloud(a), max_iterations=100, max_points=30_000)
    assert np.allclose(steps[0].transformation, np.eye(4))  # the animation starts where the scans were
    assert off_by(moved, b, steps[-1].transformation) < 0.03
    return searched


def test_plain_icp_cannot_reach_scans_far_apart():
    a, b = surface(seed=1), surface(seed=2) + [30, 9, 0]
    assert icp_steps(cloud(b), cloud(a), max_iterations=20)[-1].fitness < NO_MATCH


def test_scans_close_together_are_left_to_icp():
    assert not check([0.1, 0.05, 0.0])


def test_scans_that_barely_match_at_the_start_are_searched_for():
    assert check([0.0, 0.0, 6.0])


@pytest.mark.parametrize("method", ["point-to-point", "point-to-plane"])
def test_partly_overlapping_scans_are_left_to_icp(method):
    """They start in place: the search must not trade that for a position where more happens to overlap."""
    a, b = surface(seed=1), surface(seed=2)
    a, b = a[a[:, 0] < 30], b[b[:, 0] > 8]
    options = dict(max_iterations=300, max_points=30_000, method=method)
    steps, searched = align_scans(cloud(b), cloud(a), **options)
    plain = icp_steps(cloud(b), cloud(a), **options)
    assert not searched
    assert np.allclose(steps[-1].transformation, plain[-1].transformation)


def test_scans_far_apart_and_turned():
    assert check([300.0, 90.0, 5.0], turn=40)


@pytest.mark.parametrize("keep_a, keep_b", [(34, 4), (30, 8)])
def test_scans_far_apart_that_overlap_only_partly(keep_a, keep_b):
    a, b = surface(seed=1), surface(seed=2)
    a, b = a[a[:, 0] < keep_a], b[b[:, 0] > keep_b]
    moved = b + [300.0, 90.0, 5.0]
    steps, _ = align_scans(cloud(moved), cloud(a), max_iterations=100, max_points=30_000, method="point-to-plane")
    assert off_by(moved, b, steps[-1].transformation) < 0.03


def test_too_little_overlap_is_never_a_confident_wrong_answer():
    a, b = surface(seed=1), surface(seed=2)
    a, b = a[a[:, 0] < 26], b[b[:, 0] > 14]
    moved = b + [300.0, 90.0, 5.0]
    steps, _ = align_scans(cloud(moved), cloud(a), max_iterations=100, max_points=30_000, method="point-to-plane")
    assert steps[-1].fitness < NO_MATCH or off_by(moved, b, steps[-1].transformation) < 0.03


def test_nothing_in_common_stays_unaligned():
    random = np.random.default_rng(3)
    plane = np.column_stack([random.uniform(0, 40, 20_000), random.uniform(0, 40, 20_000), np.zeros(20_000)])
    line = np.column_stack([random.uniform(0, 0.5, (20_000, 2)) + 500, random.uniform(0, 40, 20_000)])
    steps, _ = align_scans(cloud(line), cloud(plane), max_iterations=20)
    assert steps[-1].fitness < 0.3


def test_moved_object_fitting_is_limited(monkeypatch):
    tried = []
    monkeypatch.setattr(displaced, "_try_move", lambda areas, r, d, *rest: tried.append((r, d)))
    areas = []
    for i in range(60):  # 30 removed and 30 added areas all within reach of each other: 900 pairs
        area = ChangeArea(np.arange(10), np.arange(10), np.zeros(3), np.ones(3), -1.0 if i < 30 else 1.0, 20 + i)
        areas.append(area)
    nothing = np.zeros(10)
    result = ChangeResult(nothing, nothing, nothing > 0, nothing > 0, 0.05, 0.05, areas)
    points = np.random.default_rng(0).uniform(0, 5, (500, 3))
    assert displaced.find_moves(result, points, points) == []
    assert len(tried) == displaced.MAX_FITS

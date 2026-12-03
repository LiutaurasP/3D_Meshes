import argparse
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from plyfile import PlyData

from datasets import generate_scene
from datasets.huge_quay import QuayToeBlocks
from datasets.more_scenes import PipelineFreeSpan, SeabedDebris
from datasets.scenes import BridgePierScour, HarbourWallScour, QuayWallDroppedObject
from datasets.sonar import ScanSettings
from datasets.tutorial import TutorialSeafloor
from datasets.wind_turbine import WindTurbineFoundation
from dc3dcd.data.sonar_features import geometric_features, paired_displacement


class WindTurbineScour(WindTurbineFoundation):
    key = "wind_turbine_scour"
    growth_by_scan = WindTurbineFoundation.growth_by_scan[:2]


class QuayToeDebris(QuayToeBlocks):
    key = "quay_toe_debris"

    def build_world(self, rng):
        super().build_world(rng)
        for block in self.blocks:
            block.moved_to = None
            block.gone = False


LABELS = ("unchanged", "scour", "debris")
SPLITS = {
    "Train": ((HarbourWallScour, 1), (WindTurbineScour, 1),
              (QuayWallDroppedObject, 2), (TutorialSeafloor, 2)),
    "Val": ((BridgePierScour, 1), (SeabedDebris, 2)),
    "Test": ((PipelineFreeSpan, 1), (QuayToeDebris, 2)),
}


def scan_pair(factory, seed, points, changed):
    scene = factory()
    if not changed:
        original_sample = scene.sample
        scene.sample = lambda rng, count, state: original_sample(rng, count, "a")
        timeline = getattr(scene, "growth_by_scan", None)
        if timeline:
            scene.growth_by_scan = timeline[:1]
    return generate_scene(scene, ScanSettings(seed=seed, n_points=points))


def write_ply(path, points, labels, features=None):
    fields = [("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("label_ch", "<i4")]
    names = [f"f{index}" for index in range(features.shape[1])] if features is not None else []
    rows = np.empty(len(points), dtype=fields + [(name, "<f4") for name in names])
    rows["x"], rows["y"], rows["z"] = np.asarray(points).T
    rows["label_ch"] = labels
    for index, name in enumerate(names):
        rows[name] = features[:, index]
    header = "\n".join((
        "ply",
        "format binary_little_endian 1.0",
        f"element params {len(rows)}",
        "property float x",
        "property float y",
        "property float z",
        "property int label_ch",
        *(f"property float {name}" for name in names),
        "end_header",
        "",
    ))
    with path.open("wb") as file:
        file.write(header.encode("ascii"))
        rows.tofile(file)


def export_pairs(output, points):
    audit = {split: [] for split in SPLITS}
    for split_index, (split, families) in enumerate(SPLITS.items()):
        for family_index, (factory, label) in enumerate(families):
            for case in range(16):
                start = time.monotonic()
                changed = case < 12
                seed = 73100 + 1000 * split_index + 100 * family_index + case
                pair = scan_pair(factory, seed, points, changed)
                a, b = np.asarray(pair.a.points), np.asarray(pair.b.points)
                truth = pair.changed_b.astype(np.int32) * label if changed else np.zeros(len(b), dtype=np.int32)
                if changed and not truth.any():
                    raise ValueError(f"{split} {factory.key} {seed} has no change points")

                feats_a, feats_b = geometric_features(a, b), geometric_features(b, a)
                distance_a, distance_b = paired_displacement(a, b, feats_a[:, :3], feats_b[:, :3])
                arrays = ((a, np.column_stack((feats_a, distance_a))),
                          (b, np.column_stack((feats_b, distance_b))))
                folder = output / split / f"{factory.key}_{seed}"
                folder.mkdir(parents=True)
                for scan, (cloud, features) in enumerate(arrays):
                    if len(cloud) != points or not np.isfinite(features).all():
                        raise ValueError(f"{folder} has an invalid scan at date {scan}")
                    path = folder / f"pointCloud{scan}featuresRad5KNN10.ply"
                    write_ply(path, cloud, truth if scan else 0, features)
                counts = np.bincount(truth, minlength=len(LABELS))
                audit[split].append({
                    "structure": factory.key,
                    "seed": seed,
                    "changed": changed,
                    "later_scan_points": counts.tolist(),
                })
                print(f"{split}/{folder.name} {counts.tolist()} in {time.monotonic() - start:.1f}s", flush=True)
    return audit


def threshold_from_validation(distance, changed, positive_only=False):
    order = np.argsort(distance)[::-1]
    sorted_distance = distance[order]
    predicted = np.r_[np.flatnonzero(sorted_distance[:-1] != sorted_distance[1:]), len(order) - 1]
    if positive_only:
        predicted = predicted[sorted_distance[predicted] > 0]
        if not len(predicted):
            return float(np.nextafter(0.0, np.inf))
    true_positive = np.cumsum(changed[order])[predicted]
    f1 = 2 * true_positive / (predicted + 1 + changed.sum())
    return float(sorted_distance[predicted[f1.argmax()]])


def binary_score(predicted, truth):
    tp = np.count_nonzero(predicted & truth)
    fp = np.count_nonzero(predicted & ~truth)
    fn = np.count_nonzero(~predicted & truth)
    return {
        "points": len(truth),
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(tp + fn, 1),
        "f1": 2 * tp / max(2 * tp + fp + fn, 1),
        "false_positive_rate": fp / max(np.count_nonzero(~truth), 1),
    }


def distance_rows(directory):
    paths = sorted(directory.glob("*/pointCloud1featuresRad5KNN10.ply"))
    arrays = [PlyData.read(path)["params"].data for path in paths]
    return np.concatenate([np.column_stack((rows["f10"], rows["f11"], rows["label_ch"] > 0)) for rows in arrays])


def score_distances(directory):
    validation = distance_rows(directory / "Val")
    thresholds = [threshold_from_validation(validation[:, index], validation[:, 2].astype(bool))
                  for index in (0, 1)]
    test = distance_rows(directory / "Test")
    results = {}
    for index, name in enumerate(("nearest_surface", "m3c2_style_cylinder")):
        threshold = thresholds[index]
        results[name] = {
            "threshold_m": threshold,
            "validation": binary_score(validation[:, index] >= threshold, validation[:, 2].astype(bool)),
            "test": binary_score(test[:, index] >= threshold, test[:, 2].astype(bool)),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description="Generate the held-out whole-scan sonar dataset and distance controls.")
    parser.add_argument("output", type=Path)
    parser.add_argument("--points", type=int, default=30000)
    args = parser.parse_args()
    if args.points < 10 or args.output.exists():
        parser.error("Use a new output directory and at least ten points per scan")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        staged = Path(temp) / "dataset"
        audit = export_pairs(staged, args.points)
        for name, value in (("labels", dict(enumerate(LABELS))), ("scan-audit", audit),
                            ("distance-baselines", score_distances(staged))):
            (staged / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        staged.rename(args.output)


if __name__ == "__main__":
    main()

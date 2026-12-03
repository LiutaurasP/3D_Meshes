import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from plyfile import PlyData, PlyElement
from scipy.spatial import cKDTree


SOURCE = Path("/dc3dcd/HandCrafedFeaturesExtraction")
SPLITS = {"Train": 10, "Val": 2, "Test": 3}
COORDINATES = ("x", "y", "z")
FEATURE_NAMES = tuple(f"f{index}" for index in range(10))


def describe_features(points, other, extractor, workers):
    pca_normals = extractor.getFeaturesfromPDAL(points)
    if not np.array_equal(pca_normals[:, :3], points):
        raise ValueError("PDAL returned coordinates in a different order")
    terrain = extractor.pdalDTM(points)
    xmin, _, _, ymax = extractor.getBB(points)
    _, indices = cKDTree(points).query(points, k=10, workers=workers)
    other_3d = cKDTree(other)
    other_xy = cKDTree(other[:, :2])
    features = np.empty((len(points), 10))
    features[:, :3] = pca_normals[:, 3:6]

    for start in range(0, len(points), 16384):
        stop = min(start + 16384, len(points))
        window = points[start:stop]
        neighbors = points[indices[start:stop]]
        pca_points = neighbors[:, 1:, :]
        centered = pca_points - pca_points.mean(axis=1, keepdims=True)
        largest, middle, smallest = (np.linalg.svd(centered, compute_uv=False) ** 2 / 8).T
        features[start:stop, 3] = 1 - middle / largest
        features[start:stop, 4] = (middle - smallest) / largest
        features[start:stop, 5] = np.cbrt(largest * middle * smallest)
        height = neighbors[:, :, 2]
        features[start:stop, 6] = np.argmax(height.argsort(axis=1) == 0, axis=1) + 1
        features[start:stop, 7] = np.ptp(height, axis=1)
        x = np.minimum(np.rint(np.abs(window[:, 0] - xmin)).astype(int), terrain.shape[1] - 1)
        y = np.minimum(np.rint(np.abs(window[:, 1] - ymax)).astype(int), terrain.shape[0] - 1)
        features[start:stop, 8] = window[:, 2] - terrain[y, x]
        near_3d = other_3d.query_ball_point(window, 5, return_length=True, workers=workers)
        near_xy = other_xy.query_ball_point(window[:, :2], 5, return_length=True, workers=workers)
        features[start:stop, 9] = 100 * near_3d / np.maximum(near_xy, 0.1)

    references = np.linspace(0, len(points) - 1, num=min(128, len(points)), dtype=int)
    check_points = points[references]
    near_3d = other_3d.query_ball_point(check_points, 5)
    near_xy = other_xy.query_ball_point(check_points[:, :2], 5)
    extractor.setInit(points, indices, terrain, xmin, ymax, 1,
                      dict(zip(references, near_3d)), dict(zip(references, near_xy)), 5, other)
    expected = []
    for local_index in references:
        result = extractor.mpPointFeat(local_index)
        expected.append([*result[1:6], *result[8:10]])
    np.testing.assert_allclose(features[references, 3:], expected, rtol=1e-6, atol=1e-8)
    if not np.isfinite(features).all():
        raise ValueError("Non-finite features produced by the extractor")
    return features


def verify_features(source, target):
    rows = PlyData.read(target)["params"].data
    for field in (*COORDINATES, "label_ch"):
        if not np.array_equal(source[field], rows[field]):
            raise ValueError(f"{target}: source {field} changed")
    if not all(name in rows.dtype.names and np.isfinite(rows[name]).all() for name in FEATURE_NAMES):
        raise ValueError(f"{target}: missing or non-finite features")
    return {
        "points": len(rows),
        "labels": np.bincount(rows["label_ch"].astype(int), minlength=7).tolist(),
    }


def save_features(source, target, features):
    fields = (*COORDINATES, "label_ch", *FEATURE_NAMES)
    rows = np.empty(len(source), dtype=[(name, "i4" if name == "label_ch" else "f4") for name in fields])
    for name in (*COORDINATES, "label_ch"):
        rows[name] = source[name]
    for name, values in zip(FEATURE_NAMES, features.T):
        rows[name] = values
    partial = target.with_suffix(".partial")
    PlyData([PlyElement.describe(rows, "params")], byte_order=">").write(partial)
    report = verify_features(source, partial)
    partial.replace(target)
    return report


def export(source, output, workers):
    sys.path.insert(0, str(SOURCE))
    import FeatureExtract as extractor

    split_folders = {split: sorted(folder for folder in (source / split).iterdir() if folder.is_dir())
                     for split in SPLITS}
    for split, expected in SPLITS.items():
        if len(split_folders[split]) != expected:
            raise ValueError(f"Expected {expected} original tiles in {split}")

    audit = {}
    for split, folders in split_folders.items():
        for folder in folders:
            destination = output / split / folder.name
            destination.mkdir(parents=True, exist_ok=True)
            rows = [PlyData.read(folder / f"pointCloud{scan}.ply")["params"].data for scan in (0, 1)]
            clouds = [np.column_stack([scan[name] for name in COORDINATES]).astype(np.float64) for scan in rows]
            for scan in (0, 1):
                start = time.monotonic()
                target = destination / f"pointCloud{scan}featuresRad5KNN10.ply"
                if target.is_file():
                    report = verify_features(rows[scan], target)
                else:
                    features = describe_features(clouds[scan], clouds[1 - scan], extractor, workers)
                    report = save_features(rows[scan], target, features)
                relative = target.relative_to(output).as_posix()
                audit[relative] = report
                print(f"{relative} {report['points']:,} verified points in {time.monotonic() - start:.1f}s", flush=True)

    labels = json.loads((source / "labels.json").read_text(encoding="utf-8"))
    (output / "labels.json").write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")
    partial = output / "feature-audit.partial"
    partial.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    partial.replace(output / "feature-audit.json")


def main():
    parser = argparse.ArgumentParser(description="Extract the original DC3DCD features for both dates of the IEEE tiles.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve() or args.workers < 1:
        parser.error("Use a separate output directory and at least one worker")
    export(args.source, args.output, args.workers)


if __name__ == "__main__":
    main()

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from dc3dcd.inference.cluster_votes import summarize, voxel_evidence
from dc3dcd.inference.cluster_examples import write_examples
from dc3dcd.data.sonar_features import directional_displacement, geometric_features, paired_displacement


def sonar_features(a, b):
    a_features = geometric_features(a, b)
    b_features = geometric_features(b, a)
    distances = paired_displacement(a, b, a_features[:, :3], b_features[:, :3], include_cylinder=False)
    points = tuple(cloud.astype(np.float32) for cloud in (a, b))
    a_features, b_features = (values.astype(np.float32) for values in (a_features, b_features))
    directions = directional_displacement(
        *(cloud.astype(float) for cloud in points), a_features[:, :3], b_features[:, :3],
    )
    features = tuple(np.column_stack((base, distance.astype(np.float32), direction.astype(np.float32)))
                     for base, distance, direction in zip((a_features, b_features), distances, directions))
    return points, features


def process(job, labeler, whole=False, progress=print):
    start = perf_counter()
    with np.load(job / "areas.npz", allow_pickle=False) as data:
        indices = data["indices"]
        offsets = data["offsets"]
    a, b = [np.load(job / f"scan_{side}.npy", mmap_mode="r") for side in ("a", "b")]
    if any(cloud.ndim != 2 or cloud.shape[1] != 3 or len(cloud) < 11 or not np.isfinite(cloud).all()
           for cloud in (a, b)):
        raise ValueError("Each aligned scan must contain at least 11 finite XYZ points.")
    if len(indices) and (indices.min() < 0 or indices.max() >= len(b)):
        raise ValueError("The change result does not match the later scan.")
    parts = [indices[lo:hi] for lo, hi in zip(offsets[:-1], offsets[1:])]
    defaults = [labeler.names[label].capitalize() if label else "" for label in labeler.mapping]
    areas, library = [], None
    if whole or len(indices):
        progress("Preparing the sonar geometry features")
        points, features = sonar_features(a, b)
        requested = None if whole else np.unique(indices)
        assignments = np.arange(len(b)) if whole else requested
        predictions = labeler.predict_clusters(points, features, later_indices=requested, progress=progress,
                                               vote_path=job / "votes.dat")
        later = np.full(len(b), -1, dtype=np.int16)
        later[assignments] = predictions
        gate = features[1][:, 10] >= labeler.threshold
        progress("Preparing paired cluster previews")
        library = write_examples(job, points, later, assignments, gate[assignments] & (predictions >= 0),
                                 labeler.scored_voxels, parts)
        evidence_arrays = {}
        for number, ids in enumerate(parts):
            evidence, voxels, predicted = voxel_evidence(
                points[1][ids], later[ids], gate[ids] & (later[ids] >= 0), labeler.grid_size,
            )
            areas.append(summarize(evidence, voxels, predicted, defaults))
            evidence_arrays[str(number)] = evidence
        if evidence_arrays:
            np.savez_compressed(job / "review" / "votes.npz", **evidence_arrays)
    else:
        areas = [summarize(None, 0, 0, defaults) for _ in parts]
    return {"checkpoint": labeler.checkpoint_id, "fingerprint": labeler.fingerprint,
            "areas": areas, "library": library, "defaults": defaults, "whole": whole,
            "cylinders": labeler.cylinders, "elapsed_seconds": perf_counter() - start}


def main(argv=None):
    from dc3dcd.inference.native import NativeLabeler

    parser = argparse.ArgumentParser(description="Suggest DC3DCD labels for a single aligned pair.")
    parser.add_argument("job", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("--whole", action="store_true")
    args = parser.parse_args(argv)
    try:
        with (args.job / "progress.txt").open("w", encoding="utf-8", buffering=1) as log:
            report = process(args.job, NativeLabeler(args.model), args.whole, lambda text: print(text, file=log))
        (args.job / "suggestions.json").write_text(json.dumps(report), encoding="utf-8")
    except Exception as error:
        (args.job / "error.txt").write_text(str(error), encoding="utf-8")
        raise


if __name__ == "__main__":
    main()

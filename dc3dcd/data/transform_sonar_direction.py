import argparse
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import numpy as np
from plyfile import PlyData

from dc3dcd.data.prepare_sonar_transfer import LABELS, SPLITS, binary_score, threshold_from_validation, write_ply
from dc3dcd.data.sonar_features import directional_displacement


def transform_pair(source, destination):
    names = [f"pointCloud{scan}featuresRad5KNN10.ply" for scan in (0, 1)]
    rows = [PlyData.read(source / name)["params"].data for name in names]
    points = [np.column_stack([scan[name] for name in "xyz"]).astype(float) for scan in rows]
    features = [np.column_stack([scan[f"f{index}"] for index in range(11)]) for scan in rows]
    directions = directional_displacement(*points, *(scan[:, :3] for scan in features))
    destination.mkdir(parents=True)
    for path, xyz, scan, existing, direction in zip(names, points, rows, features, directions):
        labels = scan["label_ch"]
        if not np.isfinite(direction).all():
            raise ValueError(f"{source / path} produced a non-finite directional feature")
        target = destination / path
        write_ply(target, xyz, labels, np.column_stack((existing, direction)))
        saved = PlyData.read(target)["params"].data
        if not all(np.array_equal(scan[name], saved[name]) for name in ("x", "y", "z", "label_ch",
                                                                        *(f"f{i}" for i in range(11)))):
            raise ValueError(f"{target} changed a source field")
    return np.column_stack((directions[1].astype(np.float32), rows[1]["label_ch"]))


def evaluate(values, thresholds):
    distances, truth = values.T
    predicted = np.where(distances <= -thresholds[0], 1, np.where(distances >= thresholds[1], 2, 0))
    iou = {label: float(np.count_nonzero((truth == number) & (predicted == number)) /
                        np.count_nonzero((truth == number) | (predicted == number)))
           for number, label in enumerate(LABELS) if number}
    return {
        "iou": iou,
        "mean_iou_change": sum(iou.values()) / len(iou),
        **binary_score(predicted > 0, truth > 0),
    }


def transform(source, output):
    manifest = json.loads((source / "scan-audit.json").read_text(encoding="utf-8"))
    evaluation = {}
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "dataset"
        for split in SPLITS:
            folders = sorted(path for path in (source / split).iterdir() if path.is_dir())
            if len(folders) != len(manifest[split]):
                raise ValueError(f"{split} does not match the scan manifest")
            rows = []
            for folder in folders:
                values = transform_pair(folder, staged / split / folder.name)
                if split != "Train":
                    rows.append(values)
            if rows:
                evaluation[split] = np.concatenate(rows)
            print(f"{split}: {len(folders)} pairs written and verified", flush=True)

        validation = evaluation["Val"]
        thresholds = [threshold_from_validation(sign * validation[:, 0], validation[:, 1] == label, positive_only=True)
                      for sign, label in ((-1, 1), (1, 2))]
        report = {"thresholds": dict(zip(LABELS[1:], thresholds)),
                  "validation": evaluate(validation, thresholds), "test": evaluate(evaluation["Test"], thresholds)}
        (staged / "direction-baseline.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for name in ("labels.json", "scan-audit.json"):
            copyfile(source / name, staged / name)
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description="Add directional surface change to existing matched sonar pairs.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Use a new output directory under an existing parent")
    transform(args.source, args.output)


if __name__ == "__main__":
    main()

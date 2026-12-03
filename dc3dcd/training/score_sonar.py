import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from omegaconf import OmegaConf
from plyfile import PlyData
from scipy.spatial import cKDTree

from torch_points3d.trainer_deepCluster import Trainer


def collect_votes(trainer, stage, class_count, distance_threshold=None):
    loader = trainer._dataset.val_dataloader if stage == "val" else trainer._dataset.test_dataloaders
    trainer._test_epoch(trainer._checkpoint.start_epoch, stage, loader, track=False)
    tracker = trainer._tracker
    cluster_count = trainer._cfg.deepclustering.nb_cluster_cd
    counts = np.zeros((cluster_count, class_count), dtype=np.int64)
    voxel_counts = np.zeros_like(counts)
    gated_counts = np.zeros((cluster_count + 1, class_count), dtype=np.int64) if distance_threshold is not None else None
    covered = 0
    sampled = 0
    scene_counts = {}
    for index, (path, area) in enumerate(zip(tracker._ds.filesPC1, tracker._areas)):
        if area is None:
            raise RuntimeError(f"No predictions for {path}")
        active = (area.prediction_count > 0).cpu().numpy()
        covered += int(active.sum())
        sampled += len(active)
        if not active.any():
            raise RuntimeError(f"No point votes for {path}")
        sampled_points = area.pos_target.cpu().numpy()[active]
        sampled_clusters = area.votes.argmax(dim=1).cpu().numpy()[active]
        sampled_labels = area.y.cpu().numpy()[active]
        np.add.at(voxel_counts, (sampled_clusters, sampled_labels), 1)
        _, original, labels = tracker._ds.clouds_loader(index)
        nearest = cKDTree(sampled_points).query(original.numpy(), k=1)[1]
        cluster = sampled_clusters[nearest]
        truth = labels.numpy()
        matrix = np.zeros_like(counts)
        np.add.at(matrix, (cluster, truth), 1)
        scene = Path(path).parent.name.rsplit("_", 1)[0]
        scene_counts.setdefault(scene, np.zeros_like(counts))[:] += matrix
        counts += matrix
        if gated_counts is not None:
            rows = PlyData.read(path)["params"].data
            if "f10" not in rows.dtype.names or len(rows) != len(truth):
                raise ValueError(f"{path} has no aligned nearest-surface distances")
            candidate_clusters = np.where(rows["f10"] >= distance_threshold, cluster, cluster_count)
            np.add.at(gated_counts, (candidate_clusters, truth), 1)
    return counts, scene_counts, covered / sampled, voxel_counts, gated_counts


def binary_metrics(matrix):
    tp = int(matrix[1:, 1:].sum())
    fp = int(matrix[0, 1:].sum())
    fn = int(matrix[1:, 0].sum())
    return {
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(tp + fn, 1),
        "f1": 2 * tp / max(2 * tp + fp + fn, 1),
        "false_positive_rate": fp / max(int(matrix[0].sum()), 1),
    }


def confusion(counts, cluster_labels):
    matrix = np.zeros((counts.shape[1], counts.shape[1]), dtype=np.int64)
    for cluster, label in enumerate(cluster_labels):
        matrix[:, label] += counts[cluster]
    return matrix


def fit_cluster_labels(counts):
    changed = counts[:, 1:].sum(axis=1)
    rates = changed / np.maximum(counts.sum(axis=1), 1)
    types = counts[:, 1:].argmax(axis=1) + 1
    candidates = [np.where(rates >= threshold, types, 0) for threshold in np.unique(rates[rates > 0])]
    candidates.append(np.zeros(len(rates), dtype=np.int64))
    return max(candidates, key=lambda labels: binary_metrics(confusion(counts, labels))["f1"])


def metrics(counts, cluster_labels, label_names):
    matrix = confusion(counts, cluster_labels)
    support = matrix.sum(axis=1)
    intersection = matrix.diagonal()
    union = support + matrix.sum(axis=0) - intersection
    iou = intersection / np.maximum(union, 1)
    present_change = iou[1:][support[1:] > 0]
    return {
        "points": int(matrix.sum()),
        **binary_metrics(matrix),
        "mean_iou": float(iou[union > 0].mean()) if union.any() else 0.0,
        "mean_iou_change": float(iou[1:].mean()) if len(iou) > 1 else None,
        "mean_iou_change_present": float(present_change.mean()) if present_change.size else None,
        "iou": {name: float(iou[index]) if union[index] else None for index, name in enumerate(label_names)},
        "confusion": matrix.tolist(),
    }


def cluster_purity(counts, cluster_labels, label_names):
    results = []
    for cluster, row in enumerate(counts):
        support = int(row.sum())
        if not support:
            continue
        majority = int(row.argmax())
        frozen = cluster_labels[cluster]
        results.append({
            "cluster": cluster,
            "points": support,
            "majority_label": label_names[majority],
            "purity": float(row[majority] / support),
            "validation_label": label_names[frozen],
            "validation_label_purity": float(row[frozen] / support),
            "label_counts": row.tolist(),
        })
    return results


def checkpoint_directory(run, cfg, directory, data_overrides=None):
    name = f"{cfg.model_name}.pt"
    checkpoint = torch.load(run / name, map_location="cpu")
    data = checkpoint["run_config"]["data"]
    defaults = {
        "nb_cluster_kmeans_cd": cfg.deepclustering.nb_cluster_cd,
        "nb_cluster_kmeans_seg": cfg.deepclustering.nb_cluster_seg,
    }
    if not data_overrides and defaults.keys() <= data.keys():
        return str(run)
    for key, value in defaults.items():
        data.setdefault(key, value)
    if data_overrides:
        data.update(data_overrides)
    destination = Path(directory) / "checkpoint"
    destination.mkdir()
    torch.save(checkpoint, destination / name)
    return str(destination)


def score(run, device, batch_size=None, validation_dir=None, calibration_cache=None, mapping="binary-f1",
          distance_threshold=None):
    cfg = OmegaConf.load(run / ".hydra" / "config.yaml")
    OmegaConf.set_struct(cfg, False)
    cfg.training.cuda = 0 if device == "cuda" else -1
    cfg.training.num_workers = 0
    if batch_size is not None:
        cfg.training.batch_size = batch_size
    cfg.tracker_options.full_pc = True
    cfg.visualization.activate = False
    cfg.enable_dropout = False
    data_overrides = None
    if validation_dir is not None:
        validation_dir = validation_dir.resolve()
        calibration_cache = calibration_cache.resolve()
        if validation_dir in (Path(cfg.data.dataTestFile).resolve(), Path(cfg.data.dataTrainFile).resolve()):
            raise ValueError("Calibration must use a separate validation split")
        if calibration_cache == Path(cfg.data.preprocessed_dir).resolve():
            raise ValueError("Calibration requires a separate preprocessing cache")
        data_overrides = {"dataValFile": str(validation_dir), "preprocessed_dir": str(calibration_cache)}
        cfg.data.merge_with(data_overrides)
    labels = json.loads((Path(cfg.data.dataTrainFile).parent / "labels.json").read_text())
    names = [labels[str(index)] for index in range(len(labels))]

    original_directory = Path.cwd()
    with TemporaryDirectory() as temp:
        cfg.training.checkpoint_dir = checkpoint_directory(run, cfg, temp, data_overrides)
        os.chdir(temp)
        try:
            trainer = Trainer(cfg)
            if trainer._device.type != device:
                raise RuntimeError(f"Requested {device}, got {trainer._device}")
            val, val_scenes, val_coverage, _, gated_val = collect_votes(trainer, "val", len(names), distance_threshold)
            cluster_labels = val.argmax(axis=1) if mapping == "majority" else fit_cluster_labels(val)
            if gated_val is not None:
                gated_labels = gated_val.argmax(axis=1)
                gated_labels[-1] = 0
            test, scenes, test_coverage, test_voxels, gated_test = collect_votes(trainer, "test", len(names),
                                                                              distance_threshold)
        finally:
            os.chdir(original_directory)
    report = {
        "device": device,
        "validation_dir": str(cfg.data.dataValFile),
        "validation_mapping": mapping,
        "labels": names,
        "cluster_labels": cluster_labels.tolist(),
        "validation": {"voxel_vote_coverage": val_coverage, **metrics(val, cluster_labels, names)},
        "test": {"voxel_vote_coverage": test_coverage, **metrics(test, cluster_labels, names)},
        "test_scenes": {scene: metrics(counts, cluster_labels, names) for scene, counts in sorted(scenes.items())},
        "test_cluster_purity_by_scene": {
            scene: cluster_purity(counts, cluster_labels, names) for scene, counts in sorted(scenes.items())
        },
        "diagnostics": {
            "validation_cluster_counts": val.tolist(),
            "validation_cluster_counts_by_scene": {scene: counts.tolist() for scene, counts in sorted(val_scenes.items())},
            "test_cluster_counts": test.tolist(),
            "test_with_validation_majority_mapping": metrics(test, val.argmax(axis=1), names),
            "test_with_test_voxel_majority_mapping": metrics(test, test_voxels.argmax(axis=1), names),
            "test_binary_f1_ceiling_using_test_labels": binary_metrics(confusion(test, fit_cluster_labels(test)))["f1"],
        },
    }
    if gated_val is not None:
        report["distance_gated"] = {
            "threshold_m": distance_threshold,
            "cluster_labels": gated_labels[:-1].tolist(),
            "validation": metrics(gated_val, gated_labels, names),
            "test": metrics(gated_test, gated_labels, names),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description="Fit cluster labels on validation data and score held-out sonar scenes.")
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--batch-size", type=int)
    parser.add_argument("--validation-dir", type=Path)
    parser.add_argument("--calibration-cache", type=Path)
    parser.add_argument("--mapping", choices=("binary-f1", "majority"), default="binary-f1")
    parser.add_argument("--distance-threshold", type=float)
    args = parser.parse_args()
    if args.batch_size is not None and args.batch_size < 1:
        parser.error("--batch-size must be positive")
    if args.distance_threshold is not None and (not np.isfinite(args.distance_threshold) or args.distance_threshold < 0):
        parser.error("--distance-threshold must be finite and nonnegative")
    if (args.validation_dir is None) != (args.calibration_cache is None):
        parser.error("--validation-dir and --calibration-cache must be supplied together")
    if args.validation_dir is not None and not args.validation_dir.is_dir():
        parser.error(f"validation directory does not exist: {args.validation_dir}")
    report = score(args.run.resolve(), args.device, args.batch_size, args.validation_dir,
                   args.calibration_cache, args.mapping, args.distance_threshold)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()

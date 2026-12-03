import argparse
import json
import logging
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
from omegaconf import OmegaConf

from torch_points3d.trainer_deepCluster import Trainer


def container_memory():
    cgroup = Path("/sys/fs/cgroup")
    values = {}
    for metric in ("memory.current", "memory.peak", "memory.max"):
        path = cgroup / metric
        if path.is_file():
            value = path.read_text().strip()
            values[metric] = int(value) if value.isdigit() else None
    return values


class AuditedTrainer(Trainer):
    def __init__(self, cfg):
        super().__init__(cfg)
        if cfg.data.get("feature_count"):
            self.audit_voxels()

    def audit_voxels(self):
        data_root = Path(self._cfg.data.dataTrainFile).parent
        names = json.loads((data_root / "labels.json").read_text(encoding="utf-8"))
        audit = {}
        datasets = {
            "Train": self._dataset.train_data,
            "Val": self._dataset.val_data,
            "Test": self._dataset.test_data,
        }
        for split, dataset in datasets.items():
            counts = np.zeros(len(names), dtype=np.int64)
            for index in range(len(dataset.filesPC1)):
                _, _, labels, _, _ = dataset._preproc_clouds_loader(index)
                counts += np.bincount(labels.numpy(), minlength=len(names))
            audit[split] = {names[str(index)]: int(count) for index, count in enumerate(counts)}
            if not counts.all():
                raise ValueError(f"{split} lost a class during voxel sampling: {audit[split]}")
        Path("voxel-audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")

    def run_mini_batch_kmeans(self, epoch, *args, **kwargs):
        self.epoch_started = time.perf_counter()
        if self._device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        print(f"Starting epoch {epoch} of {self._cfg.training.epochs}", flush=True)
        return super().run_mini_batch_kmeans(epoch, *args, **kwargs)

    def _train_epoch(self, epoch, train_loader=None):
        start = time.perf_counter()
        before = self._model._num_batches
        super()._train_epoch(epoch, train_loader)
        steps = self._model._num_batches - before
        loss = float(self._model.loss.detach())
        if steps != len(train_loader) or not math.isfinite(loss):
            raise RuntimeError(f"Epoch {epoch} ended with {steps}/{len(train_loader)} batches and loss {loss}")

        checkpoint = Path(f"{self._cfg.model_name}.pt")
        if epoch in (1, self._cfg.training.epochs):
            saved = torch.load(checkpoint, map_location="cpu", weights_only=False)
            if saved["stats"]["train"][-1]["epoch"] != epoch or "latest" not in saved["models"]:
                raise RuntimeError(f"{checkpoint} does not contain the completed epoch {epoch}")
            del saved

        now = time.perf_counter()
        report = {
            "epoch": epoch,
            "batches": steps,
            "final_batch_loss": loss,
            "cluster_seconds": start - getattr(self, "epoch_started", start),
            "train_seconds": now - start,
            "checkpoint_bytes": checkpoint.stat().st_size,
            "container_memory": container_memory(),
        }
        if self._device.type == "cuda":
            report["cuda_peak_reserved_bytes"] = torch.cuda.max_memory_reserved()
            report["cuda_total_bytes"] = torch.cuda.get_device_properties(self._device).total_memory
        with Path("epoch-progress.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(report) + "\n")
        print(f"Epoch {epoch} complete with {steps} batches, loss {loss:.5f}, "
              f"elapsed {report['cluster_seconds'] + report['train_seconds']:.1f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Run the DC3DCD sonar configuration and time training.")
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preprocessed-dir", type=Path)
    parser.add_argument("--batch-size", type=int, default=24)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--features", action="store_true")
    parser.add_argument("--feature-count", type=int)
    parser.add_argument("--augment", action="store_true")
    parser.add_argument("--epoch-audit", action="store_true")
    parser.add_argument("--resume-from", type=Path)
    args = parser.parse_args()
    if args.batch_size < 1 or args.workers < 0 or args.epochs < 1:
        parser.error("batch size and epochs must be positive, and workers must be nonnegative")
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA is unavailable inside this container")
    if args.feature_count is not None and (not args.features or args.feature_count < 1):
        parser.error("--feature-count needs --features and a positive count")

    cfg = OmegaConf.load(args.config)
    OmegaConf.set_struct(cfg, False)
    cfg.training.cuda = 0 if args.device == "cuda" else -1
    cfg.training.batch_size = args.batch_size
    cfg.training.num_workers = args.workers
    cfg.training.epochs = args.epochs
    cfg.training.checkpoint_dir = str(args.resume_from.resolve()) if args.resume_from else ""
    cfg.tracker_options.rd_eq_sampling = False
    cfg.visualization.deterministic_seed = 0
    cache = args.preprocessed_dir or args.output / "preprocessed"
    cfg.data.preprocessed_dir = str(cache.resolve())
    cfg.data.load_preprocessed = True
    cfg.data.load_trees = True
    cfg.data.nb_cluster_kmeans_cd = cfg.deepclustering.nb_cluster_cd
    cfg.data.nb_cluster_kmeans_seg = cfg.deepclustering.nb_cluster_seg
    if args.features:
        cfg.data["class"] = "Urb3DCD_TranFeats_deepCluster.Urb3DCDDataset_deepCluster"
        cfg.data.feature_count = args.feature_count or cfg.data.get("feature_count", 10)
        cfg.models[cfg.model_name].define_constants.FEAT = cfg.data.feature_count
        cfg.data.DA = args.augment
    elif args.augment:
        cfg.data.DA = True
    for name in ("num_points", "tau_1", "tau_2", "trans_thresh", "rot_thresh"):
        cfg.data.setdefault(name, None)

    if args.resume_from:
        checkpoint = args.resume_from / f"{cfg.model_name}.pt"
        if not checkpoint.is_file():
            parser.error(f"checkpoint does not exist: {checkpoint}")

    args.output.mkdir(parents=True, exist_ok=False)
    os.chdir(args.output)
    Path(".hydra").mkdir()
    OmegaConf.save(cfg, ".hydra/config.yaml")
    if args.epoch_audit:
        OmegaConf.save(cfg, "resolved-config.yaml", resolve=True)
    torch.manual_seed(1)
    np.random.seed(1)
    random.seed(1)
    logging.basicConfig(level=logging.INFO, filename="train.log")
    trainer_type = AuditedTrainer if args.epoch_audit else Trainer
    trainer = trainer_type(cfg)
    if trainer._device.type != args.device:
        raise RuntimeError(f"Requested {args.device}, got {trainer._device}")
    first_epoch = trainer._checkpoint.start_epoch
    if first_epoch > args.epochs:
        parser.error(f"checkpoint already completed epoch {first_epoch - 1}")
    if args.resume_from:
        model = trainer._model
        optimizer = model.optimizer
        schedulers = dict(model.schedulers)
        model.instantiate_optimizers(cfg, args.device == "cuda")
        model.optimizer = optimizer
        model.schedulers = schedulers
        if "bn_scheduler" in schedulers:
            scheduler = schedulers["bn_scheduler"]
            scheduler.step(scheduler.last_epoch)
        for parameter, state in optimizer.state.items():
            for name, value in state.items():
                if torch.is_tensor(value):
                    state[name] = value.to(parameter.device)
        print(f"Resuming from epoch {first_epoch - 1} through epoch {args.epochs}")
    if args.device == "cuda":
        torch.cuda.synchronize()
    start = time.perf_counter()
    trainer.train_deepCluster()
    if args.device == "cuda":
        torch.cuda.synchronize()
        print(f"Peak allocated VRAM: {torch.cuda.max_memory_allocated() / 1024**3:.2f} GiB")
    print(f"{args.device} training: batch={args.batch_size}, workers={args.workers}, "
          f"elapsed={time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()

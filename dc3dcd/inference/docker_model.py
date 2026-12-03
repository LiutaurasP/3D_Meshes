import argparse
import hashlib
import json
import resource
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from omegaconf import OmegaConf
from scipy.spatial import cKDTree
from sklearn.neighbors import KDTree
from torch_geometric.data import Data
from torch_points3d.core.data_transform import CylinderSampling, GridSampling3D
from torch_points3d.datasets.change_detection.pair import Pair, PairBatch
from torch_points3d.models.model_factory import instantiate_model

from dc3dcd.inference.job import process


class SonarLabeler:
    def __init__(self, run, device="cuda"):
        self.device = torch.device(device)
        if self.device.type == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("The DC3DCD container cannot access a CUDA GPU.")

        config = OmegaConf.load(run / "resolved-config.yaml")
        checkpoint_path = run / f"{config.model_name}.pt"
        with checkpoint_path.open("rb") as file:
            fingerprint = hashlib.file_digest(file, "sha256").hexdigest()
        self.fingerprint = fingerprint
        self.checkpoint_id = f"{run.name}@{fingerprint[:12]}"
        weights = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        properties = weights["dataset_properties"]
        report = json.loads((run / "metrics-gated.json").read_text(encoding="utf-8"))
        gated = report["distance_gated"]
        self.names = tuple(report["labels"])
        self.mapping = np.asarray(gated["cluster_labels"], dtype=np.intp)
        self.threshold = float(gated["threshold_m"])
        self.grid_size = float(config.data.first_subsampling)
        self.radius = float(config.data.radius)
        self.cluster_count = int(config.deepclustering.nb_cluster_cd)
        self.batch_size = int(config.training.batch_size)
        if (properties != {"feature_dimension": 12, "num_classes": self.cluster_count}
                or self.mapping.shape != (self.cluster_count,)
                or self.names not in (("unchanged", "scour", "debris"),
                                      ("unchanged", "scour", "debris", "removed object"))
                or np.any((self.mapping < 0) | (self.mapping >= len(self.names)))
                or not np.isfinite(self.threshold) or self.threshold < 0):
            raise ValueError("The checkpoint and saved sonar cluster names are incompatible.")

        dataset = SimpleNamespace(**properties, weight_classes=[])
        self.model = instantiate_model(config, dataset)
        self.model.load_state_dict(weights["models"][config.training.weight_name], strict=True)
        self.model.to(self.device).eval()
        self.cylinders = 0
        self.total_cylinders = 0

    def predict_clusters(self, points, features, later_indices=None, progress=print, vote_path=None):
        if later_indices is not None and not len(later_indices):
            return np.empty(0, dtype=np.int16)
        grid_sample = GridSampling3D(size=self.grid_size)
        scans = [grid_sample(Data(pos=torch.from_numpy(cloud), x=torch.from_numpy(values)))
                 for cloud, values in zip(points, features)]
        for scan in scans:
            scan.idx = torch.arange(len(scan.pos))
            scan[CylinderSampling.KDTREE_KEY] = KDTree(scan.pos[:, :2].numpy(), leaf_size=10)

        later = scans[1].pos.numpy()
        centers = GridSampling3D(size=self.radius / 2)(Data(pos=scans[1].pos)).pos
        requested = np.arange(len(later))
        if later_indices is not None:
            nearest = cKDTree(later).query(points[1][later_indices])[1]
            requested = np.unique(nearest)
            distance = cKDTree(later[requested, :2]).query(centers[:, :2].numpy())[0]
            centers = centers[distance <= self.radius]

        self.total_cylinders = len(centers)
        self.cylinders = 0
        progress(f"Running DC3DCD on {self.total_cylinders:,} cylinders")
        vote_rows = np.full(len(later), -1, dtype=np.intp)
        vote_rows[requested] = np.arange(len(requested))
        shape = (len(requested), self.cluster_count)
        if vote_path is not None and np.prod(shape) * 4 > 256 * 1024**2:
            votes = torch.from_numpy(np.memmap(vote_path, dtype=np.float32, mode="w+", shape=shape))
        else:
            votes = torch.zeros(shape)
        covered = np.zeros(len(requested), dtype=bool)
        batch = []
        batch_points = 0
        next_update = 20
        for center in centers:
            sampler = CylinderSampling(self.radius, center, align_origin=False)
            b = sampler(scans[1])
            if not np.any(vote_rows[b.idx.numpy()] >= 0):
                continue
            a = sampler(scans[0])
            if not len(a.pos):
                continue
            pair = Pair(pos=a.pos, x=a.x, pos_target=b.pos, x_target=b.x,
                        idx_target=b.idx, y=torch.zeros(len(b.pos), dtype=torch.long))
            pair.normalise()
            point_count = len(a.pos) + len(b.pos)
            if batch and (len(batch) == self.batch_size or batch_points + point_count > 80_000):
                self._vote(batch, vote_rows, votes, covered)
                if self.cylinders >= next_update:
                    progress(f"Running DC3DCD · {self.cylinders:,}/{self.total_cylinders:,} cylinders")
                    next_update = self.cylinders + 20
                batch = []
                batch_points = 0
            batch.append(pair)
            batch_points += point_count
        if batch:
            self._vote(batch, vote_rows, votes, covered)

        clusters = np.full(len(later), -1, dtype=np.int16)
        for start in range(0, len(requested), 50_000):
            block = slice(start, start + 50_000)
            active_rows = covered[block]
            clusters[requested[block][active_rows]] = votes[block].argmax(dim=1).numpy()[active_rows]
        self.scored_voxels = later, clusters
        if vote_path is not None and later_indices is None:
            return clusters[cKDTree(later).query(points[1], workers=4)[1]]
        if later_indices is not None:
            return clusters[nearest]
        active = clusters >= 0
        if not active.any():
            return np.full(len(points[1]), -1, dtype=np.int16)
        nearest = cKDTree(later[active]).query(points[1])[1]
        return clusters[active][nearest]

    def _vote(self, pairs, vote_rows, votes, covered):
        indices = torch.cat([pair.idx_target for pair in pairs]).numpy()
        rows = vote_rows[indices]
        keep = rows >= 0
        try:
            with torch.no_grad():
                self.model.set_input(PairBatch.from_data_list(pairs), self.device)
                self.model.forward(compute_loss=False)
                scores = self.model.get_output()[torch.from_numpy(keep).to(self.device)].float().cpu()
        except torch.cuda.OutOfMemoryError:
            if len(pairs) == 1:
                raise RuntimeError("A DC3DCD cylinder exceeded GPU memory. Try a coarser scan overview.") from None
        else:
            if not torch.isfinite(scores).all():
                raise RuntimeError("DC3DCD returned non-finite cluster scores.")
            votes.index_add_(0, torch.from_numpy(rows[keep]), scores)
            covered[rows[keep]] = True
            self.cylinders += len(pairs)
            return

        torch.cuda.empty_cache()
        middle = len(pairs) // 2
        self._vote(pairs[:middle], vote_rows, votes, covered)
        self._vote(pairs[middle:], vote_rows, votes, covered)


def main():
    parser = argparse.ArgumentParser(description="Suggest DC3DCD labels for a single aligned pair.")
    parser.add_argument("job", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--whole", action="store_true")
    arguments = parser.parse_args()
    torch.set_num_threads(4)
    report = process(arguments.job, SonarLabeler(arguments.run), arguments.whole)
    report["peak_ram_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    report["peak_cuda_bytes"] = torch.cuda.max_memory_reserved()
    (arguments.job / "suggestions.json").write_text(json.dumps(report), encoding="utf-8")


if __name__ == "__main__":
    main()

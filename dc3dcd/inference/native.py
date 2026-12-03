import json

import numpy as np
from scipy.spatial import cKDTree
from sklearn.neighbors import KDTree
from threadpoolctl import threadpool_limits


def grid_mean(points, size, features=None):
    keys = np.rint(points / size).astype(np.int64)
    _, cells, counts = np.unique(keys[:, ::-1], axis=0, return_inverse=True, return_counts=True)
    cells = cells.reshape(-1)
    divisor = counts.astype(np.float32)[:, None]

    def average(values):
        pooled = np.zeros((len(counts), values.shape[1]), dtype=np.float32)
        np.add.at(pooled, cells, values)
        return pooled / divisor

    return average(points) if features is None else (average(points), average(features))


def nearest(points, queries):
    return cKDTree(points).query(queries, workers=4 if len(queries) >= 4096 else 1)[1]


def log_softmax(values):
    values = values - values.max(axis=1, keepdims=True)
    return values - np.log(np.exp(values).sum(axis=1, keepdims=True))


class NativeLabeler:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as archive:
            config = json.loads(archive["config"].tobytes())
            self.weights = {name: archive[name] for name in archive.files if name != "config"}
        if config["format"] != 1:
            raise ValueError("This DC3DCD model needs a different version of the desktop app.")
        self.checkpoint_id = config["checkpoint"]
        self.fingerprint = config["fingerprint"]
        self.names = config["names"]
        self.mapping = config["mapping"]
        self.threshold = config["threshold"]
        self.grid_size = config["grid_size"]
        self.radius = config["radius"]
        self.cluster_count = len(self.mapping)
        self.network = config["network"]
        self.cylinders = self.total_cylinders = 0

    def layers(self, values, operations):
        for operation, argument in operations:
            if operation == "linear":
                values = values @ self.weights[argument + ".weight"] + self.weights[argument + ".bias"]
            elif operation == "affine":
                values = values * self.weights[argument + ".scale"] + self.weights[argument + ".bias"]
            elif operation == "leaky_relu":
                values = np.maximum(values, argument * values)
            elif operation == "log_softmax":
                values = log_softmax(values)
            else:
                raise ValueError(f"Unknown operation in the DC3DCD model: {operation}")
        return values

    def block(self, points, values, block):
        stride = block["stride"]
        queries = grid_mean(points, stride) if stride else points
        tree = cKDTree(points)
        kernel = self.weights[block["key"] + ".points"]
        weight = self.weights[block["key"] + ".weight"]
        values_in = self.layers(values, block["before"])
        shadow_points = np.concatenate((points, np.full((1, 3), 1e6, dtype=np.float32)))
        shadow_values = np.concatenate((values_in, np.zeros_like(values_in[:1])))
        output = None
        residual = block["residual"]
        if residual is not None and stride:
            shadow_skip = np.concatenate((values, np.zeros_like(values[:1])))
        for start in range(0, len(queries), 512):
            part = slice(start, start + 512)
            local_queries = queries[part]
            neighbors = tree.query_ball_point(local_queries, block["radius"], return_sorted=True)
            limit = block["neighbors"]
            indices = np.full((len(local_queries), limit), len(points), dtype=np.intp)
            for row, neighbors_in_radius in enumerate(neighbors):
                matches = neighbors_in_radius[:limit]
                indices[row, :len(matches)] = matches
            local = shadow_points[indices] - local_queries[:, None, :]
            offset = local[:, :, None, :] - kernel
            distance = np.sqrt(np.einsum("...i,...i->...", offset, offset))
            influence = np.maximum(1 - distance / block["extent"], 0).swapaxes(1, 2)
            weighted = (influence @ shadow_values[indices]).transpose(1, 0, 2)
            result = (weighted @ weight).sum(axis=0)
            result = self.layers(result, block["after"])
            if residual is not None:
                shortcut = shadow_skip[indices].max(axis=1) if stride else values[part]
                result += self.layers(shortcut, residual)
            if output is None:
                output = np.empty((len(queries), result.shape[1]), dtype=np.float32)
            output[part] = result
        return queries, output

    def scores(self, a, fa, b, fb):
        origin = np.minimum(a.min(axis=0), b.min(axis=0))
        a, b = a - origin, b - origin
        fa = np.column_stack((np.ones(len(a), dtype=np.float32), fa))
        fb = np.column_stack((np.ones(len(b), dtype=np.float32), fb))
        skips = []
        for stage_a, stage_b in zip(self.network["a"], self.network["b"]):
            for block in stage_a:
                a, fa = self.block(a, fa, block)
            for block in stage_b:
                b, fb = self.block(b, fb, block)
            fb = np.concatenate((fb, fb - fa[nearest(a, b)]), axis=1)
            skips.append((b, fb))
        b, fb = skips.pop()
        for layers, (points, skip) in zip(self.network["up"], reversed(skips)):
            fb = self.layers(np.concatenate((fb[nearest(b, points)], skip), axis=1), layers)
            b = points
        return self.layers(fb, self.network["output"])

    def predict_clusters(self, points, features, later_indices=None, progress=print, vote_path=None):
        if later_indices is not None and not len(later_indices):
            return np.empty(0, dtype=np.int16)
        (a, fa), (b, fb) = [grid_mean(xyz, self.grid_size, values) for xyz, values in zip(points, features)]
        centers = grid_mean(b, self.radius / 2)
        if later_indices is None:
            nearest_b = nearest(b, points[1])
            requested = np.arange(len(b))
        else:
            nearest_b = nearest(b, points[1][later_indices])
            requested = np.unique(nearest_b)
            distances = cKDTree(b[requested, :2]).query(centers[:, :2])[0]
            centers = centers[distances <= self.radius]
        rows = np.full(len(b), -1, dtype=np.intp)
        rows[requested] = np.arange(len(requested))
        covered = np.zeros(len(requested), dtype=bool)
        shape = (len(requested), self.cluster_count)
        votes = (np.memmap(vote_path, mode="w+", dtype=np.float32, shape=shape)
                 if vote_path is not None and np.prod(shape) * 4 > 256 * 1024**2
                 else np.zeros(shape, dtype=np.float32))
        a_tree, b_tree = [KDTree(scan[:, :2], leaf_size=10) for scan in (a, b)]
        self.total_cylinders = len(centers)
        self.cylinders = 0
        progress(f"Running DC3DCD on {self.total_cylinders:,} cylinders")
        with threadpool_limits(limits=2, user_api="blas"):
            for center in centers:
                query = center[None, :2]
                b_ids = b_tree.query_radius(query, r=self.radius)[0]
                selected = rows[b_ids]
                valid = selected >= 0
                if not valid.any():
                    continue
                a_ids = a_tree.query_radius(query, r=self.radius)[0]
                if not len(a_ids):
                    continue
                scores = self.scores(a[a_ids], fa[a_ids], b[b_ids], fb[b_ids])[valid]
                if not np.isfinite(scores).all():
                    raise ValueError("DC3DCD returned non-finite cluster scores.")
                rows_seen = selected[valid]
                votes[rows_seen] += scores
                covered[rows_seen] = True
                self.cylinders += 1
                if self.cylinders % 10 == 0:
                    progress(f"Running DC3DCD · {self.cylinders:,}/{self.total_cylinders:,} cylinders")
        clusters = np.full(len(b), -1, dtype=np.int16)
        for start in range(0, len(requested), 50_000):
            part = slice(start, start + 50_000)
            active = covered[part]
            clusters[requested[part][active]] = votes[part].argmax(axis=1)[active]
        self.scored_voxels = b, clusters
        return clusters[nearest_b]

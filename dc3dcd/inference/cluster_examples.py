import hashlib

import numpy as np
from scipy.spatial import cKDTree


def write_examples(job, points, later, assignments, eligible, scored, parts):
    output = job / "review"
    output.mkdir()
    trees = [cKDTree(cloud) for cloud in points]
    cells, cluster_ids = scored
    counts = np.bincount(cluster_ids[cluster_ids >= 0], minlength=128)
    examples = []

    def crop(center, filename, preferred=None, bounds=None, anchors=None):
        scans = []
        for side, tree in enumerate(trees):
            if bounds is None:
                ids = np.asarray(tree.query_ball_point(center, 6.0, p=np.inf, return_sorted=True), dtype=np.intp)
            else:
                low, high = bounds
                ids = np.flatnonzero(np.all((points[side] >= low) & (points[side] <= high), axis=1))
            if side == 1 and anchors is not None:
                ids = np.concatenate((anchors, sample(np.setdiff1d(ids, anchors), 5000 - len(anchors))))
            elif side == 1 and preferred is not None:
                focus = ids[later[ids] == preferred]
                background = ids[later[ids] != preferred]
                focus = sample(focus, 2500)
                ids = np.concatenate((focus, sample(background, 5000 - len(focus))))
            else:
                ids = sample(ids, 5000)
            scans.append(points[side][ids])
        np.savez_compressed(output / filename, a=scans[0], b=scans[1], clusters=later[ids])

    significant = np.zeros(len(cells), dtype=bool)
    if np.any(eligible):
        nearest = cKDTree(cells).query(points[1][assignments[eligible]], workers=4)[1]
        significant[nearest] = True
    selected = np.flatnonzero(cluster_ids >= 0)
    order = np.argsort(cluster_ids[selected], kind="stable")
    selected = selected[order]
    starts = np.cumsum(np.r_[0, counts])
    for cluster in np.flatnonzero(counts):
        ids = selected[starts[cluster]:starts[cluster + 1]]
        ids = ids[np.argsort(~significant[ids], kind="stable")]
        _, representatives = np.unique(np.floor(cells[ids] / 12).astype(np.int64), axis=0, return_index=True)
        for number, center in enumerate(cells[ids[np.sort(representatives)[:4]]], 1):
            filename = f"cluster-{cluster}-{number}.npz"
            crop(center, filename, cluster)
            examples.append([int(cluster), number, filename])

    for number, ids in enumerate(parts):
        if len(ids) and np.any(later[ids] >= 0):
            members = ids[later[ids] >= 0]
            _, anchors = np.unique(later[members], return_index=True)
            local = points[1][ids]
            bounds = local.min(axis=0) - 0.75, local.max(axis=0) + 0.75
            crop(None, f"area-{number}.npz", bounds=bounds, anchors=members[anchors])
    digest = hashlib.sha256()
    for side in ("a", "b"):
        with (job / f"scan_{side}.npy").open("rb") as stream:
            digest.update(bytes.fromhex(hashlib.file_digest(stream, "sha256").hexdigest()))
    layout = hashlib.sha256()
    for ids in parts:
        layout.update(len(ids).to_bytes(8, "little"))
        layout.update(ids.astype("<i8", copy=False).tobytes())
    return {"pair": digest.hexdigest(), "layout": layout.hexdigest(), "counts": counts.tolist(), "examples": examples}


def sample(ids, limit):
    if not limit:
        return ids[:0]
    return ids[np.linspace(0, len(ids) - 1, limit, dtype=np.intp)] if len(ids) > limit else ids

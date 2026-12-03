import numpy as np


MIN_PREDICTED_VOXELS = 8
MIN_AGREEMENT = 0.70


def voxel_evidence(points, clusters, eligible, grid_size):
    _, cells = np.unique(np.rint(points / grid_size).astype(np.int64), axis=0, return_inverse=True)
    cells = cells.reshape(-1)
    predicted = len(np.unique(cells[clusters >= 0]))
    entries, counts = np.unique(np.column_stack((cells, np.where(eligible, clusters, -1))),
                                axis=0, return_counts=True)
    return np.column_stack((entries, counts)), int(cells.max()) + 1 if len(cells) else 0, predicted


def summarize(evidence, voxels, predicted, names):
    if not voxels:
        return {"name": "", "agreement": 0.0, "voxels": 0, "predicted_voxels": 0, "clusters": [],
                "contributors": []}
    labels = [""]
    codes = {"": 0, "unchanged": 0}
    mapping = []
    for name in names:
        key = name.casefold()
        if key not in codes:
            codes[key] = len(labels)
            labels.append(name)
        mapping.append(codes[key])
    cells, clusters, counts = evidence.T
    valid = clusters >= 0
    semantic = np.zeros(len(clusters), dtype=np.intp)
    semantic[valid] = np.asarray(mapping)[clusters[valid]]
    pairs, inverse = np.unique(np.column_stack((cells, semantic)), axis=0, return_inverse=True)
    totals = np.zeros(len(pairs), dtype=np.int64)
    np.add.at(totals, inverse.reshape(-1), counts)
    best = np.zeros(voxels, dtype=np.int64)
    np.maximum.at(best, pairs[:, 0], totals)
    winners = pairs[totals == best[pairs[:, 0]]]
    tied = np.bincount(winners[:, 0], minlength=voxels) > 1
    votes = np.bincount(winners[~tied[winners[:, 0]], 1], minlength=len(labels))
    label = int(votes[1:].argmax()) + 1 if len(labels) > 1 else 0
    agreement = float(votes[label] / voxels) if label else 0.0
    name = labels[label] if predicted >= MIN_PREDICTED_VOXELS and agreement >= MIN_AGREEMENT else ""
    support = np.bincount(clusters[valid], minlength=len(names))
    contributors = [[int(cluster), int(support[cluster])] for cluster in np.argsort(-support, kind="stable")
                    if support[cluster]]
    return {"name": name, "agreement": agreement, "voxels": voxels, "predicted_voxels": predicted,
            "clusters": [cluster for cluster, _ in contributors[:3]], "contributors": contributors}

import numpy as np
from scipy.spatial import cKDTree

from change_detection import auto_threshold, default_viewpoint, estimate_spacing, signed_surface_distance
from m3c2 import CYLINDER_SCALE, MIN_POINTS, wide_normals


CORE_GRID = 0.35
CYLINDER_DEPTH = 1.0


def geometric_features(points, other):
    z = points[:, 2]
    cells = np.floor(points[:, :2]).astype(np.int64)
    _, cell = np.unique(cells, axis=0, return_inverse=True)
    cell = cell.reshape(-1)
    floor = np.full(cell.max() + 1, np.inf)
    np.minimum.at(floor, cell, z)
    own_tree, other_tree = cKDTree(points), cKDTree(other)
    other_xy = cKDTree(other[:, :2])
    features = np.empty((len(points), 10))
    workers = 8 if len(points) >= 500_000 else 1
    for start in range(0, len(points), 50_000):
        block = slice(start, start + 50_000)
        query = points[block]
        indices = own_tree.query(query, k=min(11, len(points)), workers=workers)[1]
        neighbors = points[indices[:, 1:]] if len(points) > 1 else query[:, None, :]
        centered = neighbors - neighbors.mean(axis=1, keepdims=True)
        covariance = centered.transpose(0, 2, 1) @ centered / max(1, neighbors.shape[1] - 1)
        eigenvalues, vectors = np.linalg.eigh(covariance)
        small, middle, large = np.maximum(eigenvalues, 0).T
        scale = np.maximum(large, 1e-12)
        normals = vectors[:, :, 0]
        major = np.abs(normals).argmax(axis=1)
        normals *= np.where(normals[np.arange(len(query)), major] < 0, -1, 1)[:, None]

        h = query[:, 2]
        neighbor_z = neighbors[:, :, 2]
        rank = 1 + (neighbor_z < h[:, None]).sum(axis=1)
        relief = np.maximum(h, neighbor_z.max(axis=1)) - np.minimum(h, neighbor_z.min(axis=1))
        nearby_3d = other_tree.query_ball_point(query, 1.0, return_length=True, workers=workers)
        nearby_xy = other_xy.query_ball_point(query[:, :2], 1.0, return_length=True, workers=workers)
        stability = nearby_3d / np.maximum(nearby_xy, 1)
        features[block] = np.column_stack((normals, (large - middle) / scale, (middle - small) / scale,
                                          np.cbrt(small * middle * large), rank / (neighbors.shape[1] + 1),
                                          relief, h - floor[cell[block]], stability))
    return features


def oriented_normals(points, normals, viewpoint):
    toward_view = np.einsum("ij,ij->i", viewpoint - points, normals)
    flip = np.where(np.abs(normals[:, 2]) >= 0.5, normals[:, 2] < 0, toward_view < 0)
    return normals * np.where(flip[:, None], -1, 1)


def directional_displacement(a, b, normals_a, normals_b):
    tree_a, tree_b = cKDTree(a), cKDTree(b)
    spacing = max(estimate_spacing(a, tree=tree_a), estimate_spacing(b, tree=tree_b))
    viewpoint = default_viewpoint(a)
    distance_a = signed_surface_distance(a, b, oriented_normals(b, normals_b, viewpoint), tree_b, spacing)
    distance_b = signed_surface_distance(b, a, oriented_normals(a, normals_a, viewpoint), tree_a, spacing)
    scale = auto_threshold(distance_b)
    return np.arcsinh(distance_a / scale), np.arcsinh(distance_b / scale)


def cylinder_means(tree, cores, normals, radius):
    means = np.full(len(cores), np.nan)
    reach = np.hypot(radius, CYLINDER_DEPTH)
    for start in range(0, len(cores), 512):
        centers = cores[start:start + 512]
        directions = normals[start:start + 512]
        neighbors = tree.query_ball_point(centers, reach, return_sorted=False)
        if not any(map(len, neighbors)):
            continue
        indices = np.concatenate(neighbors).astype(np.intp, copy=False)
        groups = np.repeat(np.arange(len(centers)), [len(ids) for ids in neighbors])
        offsets = tree.data[indices] - centers[groups]
        axial = np.einsum("ij,ij->i", offsets, directions[groups])
        squared_radius = np.einsum("ij,ij->i", offsets, offsets) - axial**2
        inside = (np.abs(axial) <= CYLINDER_DEPTH) & (squared_radius <= radius**2)
        groups = groups[inside]
        counts = np.bincount(groups, minlength=len(centers))
        sums = np.bincount(groups, weights=axial[inside], minlength=len(centers))
        np.divide(sums, counts, out=means[start:start + len(centers)], where=counts >= MIN_POINTS)
    return means


def paired_displacement(a, b, normals_a, normals_b, include_cylinder=True):
    tree_a, tree_b = cKDTree(a), cKDTree(b)
    spacing = max(estimate_spacing(a, tree=tree_a), estimate_spacing(b, tree=tree_b))
    radius = CYLINDER_SCALE * spacing
    viewpoint = default_viewpoint(a)

    def features(points, target, target_normals, own_tree, target_tree):
        nearest = np.abs(signed_surface_distance(points, target, target_normals, target_tree, spacing))
        if not include_cylinder:
            return nearest[:, None]
        voxels = np.floor(points / CORE_GRID).astype(np.int64)
        _, representatives, voxel_ids = np.unique(voxels, axis=0, return_index=True, return_inverse=True)
        cores = points[representatives]
        directions = wide_normals(points, spacing, viewpoint)[representatives]
        own = cylinder_means(own_tree, cores, directions, radius)
        other = cylinder_means(target_tree, cores, directions, radius)
        cylinder = np.abs(other - own)[voxel_ids]
        return np.column_stack((nearest, np.where(np.isfinite(cylinder), cylinder, nearest)))

    return (features(a, b, normals_b, tree_a, tree_b),
            features(b, a, normals_a, tree_b, tree_a))

"""Data side of the viewer.

Everything here is plain Python/Open3D with no GUI code, so it can be
used from scripts and tests as well as from the window.
"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import open3d as o3d
from scipy.spatial import cKDTree

from datasets import generate
from datasets.sonar import ScanSettings


def simulated_inspections(base, settings, on_progress=None):
    """Scan A of base, with a scan B made from it: a second survey with planted changes
    (simulate_changes.py). settings: SimSettings or its JSON."""
    from simulate_changes import SimSettings, simulate

    if base.large is not None:
        raise ValueError("Scan B can't be made from a scan opened as an overview with full detail on disk. "
                         "Import it with every point, or thinned.")
    if not isinstance(settings, SimSettings):
        settings = SimSettings.from_json(settings)
    name_a = list(base.clouds)[0]
    points = np.asarray(base.clouds[name_a].points)
    if len(points) < 200:
        raise ValueError("Scan A has too few points to make a scan B from.")
    sim = simulate(points, settings, on_progress=on_progress)
    cloud_b = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(sim.points_b))
    title_a = base.title.split(" + ")[0]
    notes = [f"Scan B is simulated from scan A: {sim.title()}"]
    notes += [f"Not planted: {text}" for text in sim.skipped]
    kinds = {}
    if name_a in base.kinds:
        kinds["Scan A"] = base.kinds[name_a]
    kinds["Scan B"] = f"simulated from scan A (seed {settings.seed})"
    intensity = {"Scan A": base.intensity[name_a]} if name_a in base.intensity else {}
    return Inspections(
        title=f"{title_a} + simulated B", change=sim.title(),
        clouds={"Scan A": base.clouds[name_a], "Scan B": cloud_b},
        truth={"Scan A": sim.truth_a, "Scan B": sim.truth_b}, intensity=intensity, offset=base.offset.copy(),
        kinds=kinds, notes=notes, truth_changes=list(sim.changes), from_below=base.from_below,
        confidential=base.confidential, simulation=sim)


@dataclass
class AlignStep:
    transformation: np.ndarray  # 4x4, moves the source onto the target
    fitness: float
    inlier_rmse: float


@dataclass
class Inspections:
    title: str
    change: str  # what changed, empty if unknown
    clouds: dict  # name -> Open3D point cloud, first one is the reference
    truth: dict = field(default_factory=dict)  # name -> bool per point (only for examples)
    intensity: dict = field(default_factory=dict)  # name -> sonar return strength per point (if the files have it)
    offset: np.ndarray = field(default_factory=lambda: np.zeros(3))  # add to get real-world coordinates
    kinds: dict = field(default_factory=dict)  # name -> what kind of file it came from
    notes: list = field(default_factory=list)  # things the user should know about the import
    large: object = None  # large_scans.LargePair when the scans stay on disk (overview + full detail)
    truth_changes: list = field(default_factory=list)  # true changes as boxes (examples written to disk)
    from_below: bool = False  # a hull scanned from below: out is down and sideways, the camera starts under it
    confidential: bool = False  # came from the data folder: only saved inside it (see data_folder.py)
    simulation: object = None  # simulate_changes.Simulation when scan B was made from scan A


def misalign(cloud, rotation_deg, translation):
    """Return a copy of the cloud rotated (degrees, xyz) around the origin and moved."""
    moved = o3d.geometry.PointCloud(cloud)

    transformation = np.eye(4)
    transformation[:3, :3] = moved.get_rotation_matrix_from_xyz(np.deg2rad(rotation_deg))
    transformation[:3, 3] = translation

    moved.transform(transformation)
    return moved


def build_inspections(data_settings, on_progress=None, should_stop=None):
    """Create the example scene chosen in the settings, with the second scan misaligned.

    Scenes made at Subdron's size (on_disk) are written to files first and opened like real
    huge scans: an overview, with full detail on disk.
    """
    from datasets import SCENES

    scene = SCENES.get(data_settings.scene)
    if getattr(scene, "on_disk", False):
        from large_scans import example_pair

        pair, title = example_pair(data_settings, on_progress, should_stop)
        inspections = inspections_from_pair(pair, title)
        inspections.change = scene.change
        return inspections

    scan = ScanSettings(
        n_points=data_settings.n_points,
        noise=data_settings.noise,
        outliers=data_settings.outliers,
        stripes=data_settings.stripes,
        seed=data_settings.seed,
    )
    pair = generate(data_settings.scene, scan)
    moved_b = misalign(pair.b, data_settings.rotation_deg, data_settings.translation)

    return Inspections(
        title=pair.title,
        change=pair.change,
        clouds={"Scan A": pair.a, "Scan B": moved_b},
        truth={"Scan A": pair.changed_a, "Scan B": pair.changed_b},
        from_below=pair.from_below,
    )


def big_coordinate_offset(points, limit=10_000.0):
    """Real coordinates (UTM etc.) are millions of metres: far too big for smooth 3D drawing.

    Returns a round offset near the middle of the data that is taken off for display and
    added back wherever real coordinates are shown or exported. Zero for normal sized data.
    """
    points = np.asarray(points)
    middle = np.median(points[:: max(1, len(points) // 100_000)], axis=0)
    offset = np.zeros(3)
    for axis in (0, 1):
        if abs(middle[axis]) > limit:
            offset[axis] = np.round(middle[axis], -2)  # to 100 m, so the shown numbers stay readable
    return offset


def inspections_from_pair(pair, title, keep_detail=True):
    """Inspections showing the overview of two scans on disk (large_scans.LargePair)."""
    clouds, intensity, kinds = {}, {}, {}
    for name in ("Scan A", "Scan B"):
        points, strength = pair.overview(name)
        clouds[name] = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
        if strength is not None:
            intensity[name] = strength
        kinds[name] = f"{pair.stores[name].info.kind}, {pair.stores[name].n_points:,} points"
    cell = f"{pair.cell * 100:.0f} cm"
    notes = [f"{pair.describe()}: showing one averaged point per {cell} cube"
             + (", full detail is loaded where it is needed" if keep_detail else "")]
    if pair.section:
        notes.append(f"Only {pair.section[0]:.0f} to {pair.section[1]:.0f} m along the scan")
    return Inspections(title=title, change="", clouds=clouds, intensity=intensity, offset=pair.offset.copy(),
                       kinds=kinds, notes=notes, large=pair if keep_detail else None,
                       truth_changes=list(pair.truth))


def load_large_inspections(paths, options, on_progress=None, should_stop=None):
    """Two big scans: thinned ("thin") or overview with full detail on disk ("overview")."""
    from large_scans import open_pair, resolve_depth

    resolved, down = resolve_depth(paths, options)
    first = resolved["Scan A"]
    cell = first.thin if first.mode == "thin" else None
    pair = open_pair(paths, resolved, cell=cell, section=first.section, on_progress=on_progress,
                     should_stop=should_stop)
    title = f"{Path(paths['Scan A']).name} + {Path(paths['Scan B']).name}"
    inspections = inspections_from_pair(pair, title, keep_detail=first.mode == "overview")
    if down and (options.get("Scan A") is None or options["Scan A"].depth_down is None):
        inspections.notes.append("Depth values were positive, so they were turned into heights below the surface")
    return inspections


def cut_section(points, section, axis=None):
    """Keep only the part from section[0] to section[1] metres along the scan (bool per point)."""
    from scan_store import in_section, main_axis

    axis = axis or main_axis(points)
    return in_section(points, axis, section), axis


def load_inspections(path_a, path_b, options=None, on_progress=None, should_stop=None):
    """Read two scans from files (see scan_formats.py for all the types). No ground truth for these.

    options: ImportOptions for both files, or a dict {"Scan A": ..., "Scan B": ...}.
    depth_down=None in the options means: decide from the data of scan A.
    """
    from scan_formats import ImportOptions, guess_depth_down, read_scan

    if not isinstance(options, dict):
        options = {"Scan A": options, "Scan B": options}
    if any(o is not None and o.mode in ("thin", "overview") for o in options.values()):
        return load_large_inspections({"Scan A": path_a, "Scan B": path_b}, options, on_progress, should_stop)
    scans, notes = {}, []
    for name, path in (("Scan A", path_a), ("Scan B", path_b)):
        chosen = options.get(name) or ImportOptions(depth_down=None)
        raw = ImportOptions(**{**chosen.to_json(), "depth_down": bool(chosen.depth_down)})
        scans[name] = read_scan(path, raw)
        notes += [f"{Path(path).name}: {note}" for note in scans[name].notes]

    # Depth stored as positive numbers: flip both scans the same way, decided from scan A
    automatic = (options.get("Scan A") or ImportOptions(depth_down=None)).depth_down is None
    if automatic and guess_depth_down(scans["Scan A"].points):
        for scan in scans.values():
            scan.points[:, 2] *= -1
        notes.append("Depth values were positive, so they were turned into heights below the surface")

    section = (options.get("Scan A") or ImportOptions()).section
    if section:
        axis = None
        for scan in scans.values():
            keep, axis = cut_section(scan.points, section, axis)
            scan.points = scan.points[keep]
            if scan.intensity is not None:
                scan.intensity = scan.intensity[keep]
        notes.append(f"Only {section[0]:.0f} to {section[1]:.0f} m along the scan")

    offset = big_coordinate_offset(scans["Scan A"].points)
    clouds, intensity = {}, {}
    for name, scan in scans.items():
        cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(scan.points - offset))
        clouds[name] = cloud
        if scan.intensity is not None:
            intensity[name] = scan.intensity
    if offset.any():
        notes.append(f"Coordinates are shown relative to x {offset[0]:,.0f}, y {offset[1]:,.0f} for smooth drawing; "
                     "the status bar, notes and exports use the real coordinates")

    title = f"{Path(path_a).name} + {Path(path_b).name}"
    return Inspections(title=title, change="", clouds=clouds, intensity=intensity, offset=offset,
                       kinds={name: scan.kind for name, scan in scans.items()}, notes=notes)


@dataclass
class Series:
    """The same place scanned several times (oldest first). Any two of them can be compared."""

    title: str
    names: list  # file or scan names
    clouds: list  # Open3D point clouds, all shifted by the same offset
    intensity: dict = field(default_factory=dict)  # scan index -> intensity per point
    offset: np.ndarray = field(default_factory=lambda: np.zeros(3))
    kinds: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    paths: list = field(default_factory=list)  # files they came from ([] for the example)
    dates: list = field(default_factory=list)  # when each scan was made (datetime.date or None)
    confidential: bool = False  # as in Inspections

    def pair(self, older, newer):
        """Inspections comparing two scans: older is scan A, newer is scan B."""
        intensity = {name: self.intensity[index] for name, index in (("Scan A", older), ("Scan B", newer))
                     if index in self.intensity}
        kinds = {name: self.kinds[index] for name, index in (("Scan A", older), ("Scan B", newer))
                 if index < len(self.kinds)}
        return Inspections(title=f"{self.names[older]} → {self.names[newer]}", change="",
                           clouds={"Scan A": self.clouds[older], "Scan B": self.clouds[newer]},
                           intensity=intensity, offset=self.offset, kinds=kinds, confidential=self.confidential)


def load_series(paths, options=None):
    """Read several scans of the same place. options: one ImportOptions for all, or a list."""
    from scan_formats import ImportOptions, Scan, guess_depth_down, read_scan
    from series_analysis import date_from_name

    if not isinstance(options, (list, tuple)):
        options = [options] * len(paths)
    scans, notes = [], []
    for path, chosen in zip(paths, options):
        chosen = chosen or ImportOptions(depth_down=None)
        raw = ImportOptions(**{**chosen.to_json(), "depth_down": bool(chosen.depth_down)})
        if chosen.mode in ("thin", "overview"):  # a series keeps every scan in memory: thin them
            from scan_store import ScanStore

            store = ScanStore.open(path, ImportOptions(**{**raw.to_json(), "mode": "all"}))
            points, strength = store.overview(chosen.thin)
            scan = Scan(points + store.offset, strength, f"{store.info.kind}, thinned to {chosen.thin * 100:.0f} cm")
            scan.notes.append(f"{store.n_points:,} points thinned to {len(points):,} (one per "
                              f"{chosen.thin * 100:.0f} cm cube)")
        else:
            scan = read_scan(path, raw)
        scans.append(scan)
        notes += [f"{Path(path).name}: {note}" for note in scan.notes]
    automatic = (options[0] or ImportOptions(depth_down=None)).depth_down is None
    if automatic and guess_depth_down(scans[0].points):
        for scan in scans:
            scan.points[:, 2] *= -1
        notes.append("Depth values were positive, so they were turned into heights below the surface")
    offset = big_coordinate_offset(scans[0].points)
    clouds = [o3d.geometry.PointCloud(o3d.utility.Vector3dVector(scan.points - offset)) for scan in scans]
    intensity = {i: scan.intensity for i, scan in enumerate(scans) if scan.intensity is not None}
    title = f"{Path(paths[0]).stem} … {Path(paths[-1]).stem} ({len(paths)} scans)"
    return Series(title, [Path(p).name for p in paths], clouds, intensity, offset,
                  [scan.kind for scan in scans], notes, [str(p) for p in paths],
                  [date_from_name(Path(p).name) for p in paths])


def example_series(n_points=30_000, key="harbour_wall_scour"):
    from datasets import generate_series
    from datasets.sonar import ScanSettings

    from datasets import HIDDEN_SCENES, SCENES

    example = generate_series(key, settings=ScanSettings(n_points=n_points))
    count = len(example.clouds)
    scene = SCENES.get(key) or HIDDEN_SCENES[key]
    if getattr(scene, "scan_dates", None):
        dates = [date.fromisoformat(d) for d in scene.scan_dates[:count]]
    else:  # the scans of the other example series are a few months apart, over one year
        months = [round(12 * k / max(count - 1, 1)) for k in range(count)]
        dates = [date(2025 + (2 + m) // 12, (2 + m) % 12 + 1, 12) for m in months]
    return Series(example.title, example.names, example.clouds, kinds=["Example scan"] * count, dates=dates)


def thin_out(cloud, max_points, seed=0):
    """Random subset of at most max_points points (the cloud itself if it is small enough)."""
    n = len(cloud.points)
    if not max_points or n <= max_points:
        return cloud
    index = np.random.default_rng(seed).choice(n, max_points, replace=False)
    return cloud.select_by_index(np.sort(index))


POINT_TO_POINT = "point-to-point"
POINT_TO_PLANE = "point-to-plane"


def icp_steps(source, target, max_distance=0.5, max_iterations=30, tolerance=1e-6,
              max_points=None, on_step=None, method=POINT_TO_POINT, init=None):
    """Point-to-point ICP that keeps the result of every iteration.

    Same method as register_point_clouds in registration.py, but it runs
    one iteration at a time so the steps in between can be shown (for
    example as an animation). The first entry is the starting position,
    the last one is the final alignment.

    max_points: run ICP on a random subset of both clouds (much faster for
    big scans, the resulting transform is applied to the full cloud).
    on_step(iteration, max_iterations): called after every iteration.
    method: point-to-point (as in registration.py) works best for walls;
    point-to-plane measures to the surface instead of the nearest point
    and works much better for open seabed and tunnels.
    """
    source = thin_out(source, max_points, seed=1)
    target = thin_out(target, max_points, seed=2)

    registration = o3d.pipelines.registration
    if method == POINT_TO_PLANE:
        target = o3d.geometry.PointCloud(target)
        spacing = float(np.median(np.asarray(target.compute_nearest_neighbor_distance())))
        target.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=max(6 * spacing, 0.3), max_nn=30))
        estimation = registration.TransformationEstimationPointToPlane()
    else:
        estimation = registration.TransformationEstimationPointToPoint()
    one_iteration = registration.ICPConvergenceCriteria(max_iteration=1)

    current = np.eye(4) if init is None else np.array(init, dtype=float)
    start = registration.evaluate_registration(source, target, max_distance, current)
    steps = [AlignStep(current.copy(), start.fitness, start.inlier_rmse)]

    for iteration in range(1, max_iterations + 1):
        result = registration.registration_icp(
            source, target, max_distance, current, estimation, one_iteration
        )
        previous = steps[-1]
        current = np.asarray(result.transformation).copy()
        steps.append(AlignStep(current, result.fitness, result.inlier_rmse))
        if on_step:
            on_step(iteration, max_iterations)

        # Stop when fitness and RMSE stop changing (Open3D's rule)
        settled = (abs(result.fitness - previous.fitness) < tolerance
                   and abs(result.inlier_rmse - previous.inlier_rmse) < tolerance)
        # ... or when it has stopped getting better: on big thinned scans ICP can end up
        # jittering back and forth by a fraction of a millimetre forever
        step = current @ np.linalg.inv(previous.transformation)
        barely_moving = np.abs(step[:3, 3]).max() < 1e-3 and np.abs(step[:3, :3] - np.eye(3)).max() < 1e-4
        no_progress = len(steps) > 11 and steps[-11].inlier_rmse - result.inlier_rmse < 1e-5
        if settled or (barely_moving and no_progress):
            break

    return steps


NO_MATCH = 0.05  # fitness below this: next to nothing found a partner, the scans are not aligned
# Another starting position is only searched when the scans barely match where they are. A search
# judges by how much fits, so with scans that overlap only partly it could replace a correct
# result with a wrong one that overlaps more.
SEARCH_BELOW = 0.3  # fitness before aligning
# ... how good ICP's own result has to be so that no other starting position is searched
GOOD_MATCH = 0.995  # fitness on the coarse copies
CLOSE_FIT = 0.4  # and their RMSE, as a share of the coarse cube size
BETTER_BY = 0.03  # another starting position is only used if it is clearly better
ON_SURFACE = 0.15  # in coarse cube sizes: closer than this to the other surface is "on it"
AGAINST = 4.0  # how much a point near the other surface but off it counts against a position
SLIDES = (-0.45, -0.35, -0.25, -0.15, -0.07, 0.07, 0.15, 0.25, 0.35, 0.45)  # of the scan's length
MAX_TILT = 25.0  # degrees: surveys are level, a start that tips the scan over is a wrong match


def _coarse_copy(cloud, cell):
    small = cloud.voxel_down_sample(cell)
    small.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=3 * cell, max_nn=30))
    return small


def coarse_start(source, target, matrix, on_status=None):
    """A better starting position for ICP when the scans are too far apart for it, or None.

    ICP only pairs points that are within the match distance, so it cannot bring together
    scans that start farther apart. Here small copies of both scans are tried from other
    starting positions (the two middles on top of each other, slid along the length, and matching
    local shapes),
    each followed by ICP with a shrinking match distance. matrix is where ICP got to on its
    own: a new position is only returned if it fits clearly better than that.
    """
    registration = o3d.pipelines.registration
    extent = np.linalg.norm(np.ptp(np.asarray(target.points), axis=0))
    cell = float(np.clip(extent / 150, 0.05, 2.0))
    small_source, small_target = _coarse_copy(source, cell), _coarse_copy(target, cell)
    if min(len(small_source.points), len(small_target.points)) < 50:
        return None

    tree = cKDTree(np.asarray(small_target.points))
    surface, facing = np.asarray(small_target.points), np.asarray(small_target.normals)
    points = np.asarray(small_source.points)

    def quality(candidate):
        """(score, evaluation). Points that lie on the other surface count for a position, points
        that are near it but off it count against, much more strongly; points with nothing near
        count neither way, since the scans may overlap only partly."""
        found = registration.evaluate_registration(small_source, small_target, cell, candidate)
        moved = points @ candidate[:3, :3].T + candidate[:3, 3]
        distance, index = tree.query(moved, distance_upper_bound=2 * cell, workers=-1)
        near = np.isfinite(distance)
        off = np.abs(np.einsum("ij,ij->i", moved[near] - surface[index[near]], facing[index[near]]))
        on_it = int(np.sum(off < ON_SURFACE * cell))
        return (on_it - AGAINST * (len(off) - on_it)) / len(points), found

    own_score, own = quality(matrix)
    if own.fitness >= GOOD_MATCH and own.inlier_rmse < CLOSE_FIT * cell:
        return None
    if on_status:
        on_status()

    middles = np.eye(4)
    middles[:3, 3] = (np.asarray(small_target.points).mean(axis=0)
                      - np.asarray(small_source.points).mean(axis=0))
    starts = [np.array(matrix), middles]
    # Scans that overlap only partly do not have their middles in the same place: also try sliding
    # scan B along scan A's length
    flat = np.asarray(small_target.points)[:, :2]
    axis = np.linalg.svd(flat - flat.mean(axis=0), full_matrices=False)[2][0]
    length = np.ptp(flat @ axis)
    for share in SLIDES:
        slid = middles.copy()
        slid[:2, 3] += share * length * axis
        starts.append(slid)

    def shapes(cloud):
        search = o3d.geometry.KDTreeSearchParamHybrid(radius=5 * cell, max_nn=100)
        return registration.compute_fpfh_feature(cloud, search)

    source_shapes, target_shapes = shapes(small_source), shapes(small_target)
    for seed in range(3):
        o3d.utility.random.seed(seed)
        found = registration.registration_ransac_based_on_feature_matching(
            small_source, small_target, source_shapes, target_shapes, True, 1.5 * cell,
            registration.TransformationEstimationPointToPoint(False), 3,
            [registration.CorrespondenceCheckerBasedOnEdgeLength(0.9),
             registration.CorrespondenceCheckerBasedOnDistance(1.5 * cell)],
            registration.RANSACConvergenceCriteria(100_000, 0.999))
        starts.append(np.array(found.transformation))

    best, best_score = None, own_score + BETTER_BY
    for start in starts:
        current = start
        for reach, estimation in ((10, registration.TransformationEstimationPointToPoint()),
                                  (4, registration.TransformationEstimationPointToPlane()),
                                  (2, registration.TransformationEstimationPointToPlane()),
                                  (1, registration.TransformationEstimationPointToPlane())):
            current = np.array(registration.registration_icp(
                small_source, small_target, reach * cell, current, estimation,
                registration.ICPConvergenceCriteria(max_iteration=60)).transformation)
        if np.degrees(np.arccos(np.clip(current[2, 2], -1, 1))) > MAX_TILT:
            continue
        score = quality(current)[0]
        if score > best_score:
            best, best_score = current, score
    return best


def align_scans(source, target, max_distance=0.5, on_searching=None, **options):
    """icp_steps, plus a search for a starting position when the scans are too far apart.

    Returns (steps, searched): searched is True when such a start was found and used. The
    first step is then still the position the scans were in, so animations start there.
    """
    steps = icp_steps(source, target, max_distance=max_distance, **options)
    if steps[0].fitness >= SEARCH_BELOW:
        return steps, False
    start = coarse_start(source, target, steps[-1].transformation, on_searching)
    if start is None:
        return steps, False
    return [steps[0]] + icp_steps(source, target, max_distance=max_distance, init=start, **options), True

"""Scan B from one scan: a later survey of the same place, with planted changes we know about.

Subdron's scans come one at a time, without a later scan of the same place. To test change
detection on them anyway, this makes the later scan: the same surface surveyed again (new
points, new noise, a slightly different position), with realistic changes planted into it.
Because we know exactly what was planted, the app can say how many of the changes it found.

No GUI code in here:

    from simulate_changes import PRESETS, simulate

    settings = PRESETS["harbour"]()
    sim = simulate(points_a, settings)     # points_a: N x 3, z up
    sim.points_b                           # the later scan (misaligned like a real one)
    sim.truth_a, sim.truth_b               # bool per point: where the change really is
    sim.changes                            # one dict per planted change (name, kind, box, volume, ...)

How a change is planted depends on where it is (see analyse): scour and silt on the seabed,
dents and bulges on walls, objects are dropped on level seabed, existing free-standing
objects can go missing or be moved. Anything new is sampled at the scan's own point spacing
and noise, so it looks like the rest of the scan.

A scan B made from confidential data is confidential data too: it is only held in memory,
and saving it follows the data folder rules like any other scan (see data_folder.py).
"""

from dataclasses import dataclass, field, asdict, replace

import numpy as np
from scipy.spatial import Delaunay, cKDTree

# Kinds of change. size / amount: what the two ranges in the settings mean (None = not used)
KINDS = {
    "scour": dict(label="Scour", where="seabed", sign="removed", size="Length", amount="Depth",
                  tip="The seabed washed out, deepest at the foot of walls, piles and objects"),
    "silt": dict(label="Sediment / silt", where="seabed", sign="added", size="Width", amount="Thickness",
                 tip="A layer of sediment, thickest in the low spots"),
    "dropped": dict(label="Dropped object", where="seabed", sign="added", size="Length", amount=None,
                    extra="Buried up to", extra_unit="%",
                    tip="A container, crate, drum, pipe, tyre or rock lying on the seabed"),
    "missing": dict(label="Missing object", where="objects", sign="removed", size="Object size", amount=None,
                    tip="An object standing on the seabed in scan A is gone in B"),
    "moved": dict(label="Moved object", where="objects", sign="moved", size="Object size", amount="Moved by",
                  extra="Turned up to", extra_unit="°",
                  tip="An object standing on the seabed was shifted and turned"),
    "dent": dict(label="Wall dent / spall", where="wall", sign="removed", size="Width", amount="Depth",
                 tip="A piece broken out of a wall"),
    "bulge": dict(label="Wall bulge", where="wall", sign="added", size="Width", amount="Outward",
                  tip="Part of a wall pushed outward"),
    "growth": dict(label="Marine growth", where="structure", sign="added", size="Width", amount="Thickness",
                   tip="A rough layer of growth on walls, piles and objects"),
    "debris": dict(label="Debris field", where="seabed", sign="added", size="Field width", amount="Rock size",
                   extra="Rocks per field", extra_unit="",
                   tip="Several small rocks or pieces scattered over the seabed"),
}
SHAPES = ("container", "crate", "drum", "pipe", "tyre", "rock")


@dataclass
class KindSettings:
    enabled: bool = False
    count: int = 1
    size: tuple = (1.0, 3.0)  # metres
    amount: tuple = (0.1, 0.3)  # metres
    extra: float = 0.0  # see KINDS (buried share in %, turn in degrees, rocks per field)


@dataclass
class SurveySettings:
    """How the second survey differs from the first, without anything having changed."""

    resurvey: bool = True  # new points on the same surface with new noise (False: A's points)
    noise: float = None  # metres (1 sigma) for B, None = the same as measured in A
    keep: float = 0.9  # share of the points B has compared with A
    stripes: bool = False  # density stripes of the sonar pings
    strays: float = 0.001  # share of stray points in the water
    cut_end: float = 0.0  # share of the scan's length B doesn't cover at one end
    holes: int = 0  # gaps in B's coverage
    hole_size: float = 2.0  # metres
    rotation: float = 3.0  # degrees, B starts turned by about this much (so Align has work to do)
    shift: float = 0.3  # metres
    max_move: float = 1.0  # metres: no point of B starts further off than this (a big scan turned by 3° would
    #                        be off by metres at its ends, unlike two surveys of the same place)
    drift: float = 0.0  # metres: slow wobble of the position along the scan (navigation drift)


def _defaults():
    return {
        "scour": KindSettings(True, 2, (2.0, 6.0), (0.15, 0.6)),
        "silt": KindSettings(True, 1, (4.0, 10.0), (0.1, 0.3)),
        "dropped": KindSettings(True, 2, (0.8, 6.0), (0.0, 0.0), 30.0),
        "missing": KindSettings(False, 1, (0.5, 6.0)),
        "moved": KindSettings(True, 1, (0.5, 6.0), (0.8, 3.0), 30.0),
        "dent": KindSettings(True, 1, (0.4, 1.5), (0.06, 0.25)),
        "bulge": KindSettings(False, 1, (3.0, 8.0), (0.1, 0.3)),
        "growth": KindSettings(False, 1, (1.0, 4.0), (0.03, 0.1)),
        "debris": KindSettings(False, 1, (3.0, 8.0), (0.15, 0.6), 8),
    }


@dataclass
class SimSettings:
    kinds: dict = field(default_factory=_defaults)
    survey: SurveySettings = field(default_factory=SurveySettings)
    strength: float = 1.0  # all depths and heights times this
    seed: int = 1
    gap: float = 1.0  # metres at least between two changes
    preset: str = "harbour"

    def to_json(self):
        return {"kinds": {key: asdict(value) for key, value in self.kinds.items()}, "survey": asdict(self.survey),
                "strength": self.strength, "seed": self.seed, "gap": self.gap, "preset": self.preset}

    @classmethod
    def from_json(cls, data):
        kinds = _defaults()
        for key, values in (data.get("kinds") or {}).items():
            if key in kinds:
                values = {**values, "size": tuple(values.get("size", kinds[key].size)),
                          "amount": tuple(values.get("amount", kinds[key].amount))}
                kinds[key] = KindSettings(**{k: v for k, v in values.items() if k in KindSettings.__annotations__})
        survey = SurveySettings(**{k: v for k, v in (data.get("survey") or {}).items()
                                   if k in SurveySettings.__annotations__})
        return cls(kinds, survey, float(data.get("strength", 1.0)), int(data.get("seed", 1)),
                   float(data.get("gap", 1.0)), data.get("preset", "custom"))

    def planted_kinds(self):
        return [key for key, kind in self.kinds.items() if kind.enabled and kind.count > 0]


def _preset(preset, kinds=None, **survey):
    def make():
        chosen = _defaults()
        for key in chosen:
            chosen[key].enabled = False
        for key, values in (kinds or {}).items():
            chosen[key] = KindSettings(True, *values)
        return SimSettings(chosen, SurveySettings(**survey), preset=preset)
    return make


PRESETS = {
    "harbour": _preset("harbour", {
        "scour": (2, (2.0, 6.0), (0.15, 0.6)),
        "silt": (1, (4.0, 10.0), (0.1, 0.3)),
        "dropped": (2, (0.8, 6.0), (0.0, 0.0), 30.0),
        "moved": (1, (0.5, 6.0), (0.8, 3.0), 30.0),
        "dent": (1, (0.4, 1.5), (0.06, 0.25)),
    }, cut_end=0.05),
    "small": _preset("small", {
        "scour": (2, (0.8, 2.0), (0.04, 0.12)),
        "silt": (1, (2.0, 5.0), (0.03, 0.08)),
        "dropped": (2, (0.3, 1.2), (0.0, 0.0), 30.0),
        "moved": (1, (0.3, 3.0), (0.3, 0.8), 20.0),
        "dent": (3, (0.2, 0.6), (0.03, 0.08)),
        "growth": (1, (0.8, 2.0), (0.02, 0.05)),
    }),
    "big": _preset("big", {
        "scour": (1, (5.0, 10.0), (0.6, 1.2)),
        "dropped": (2, (3.0, 6.0), (0.0, 0.0), 10.0),
        "missing": (1, (0.5, 8.0)),
        "moved": (1, (0.5, 8.0), (2.0, 4.0), 45.0),
        "bulge": (1, (3.0, 8.0), (0.2, 0.5)),
        "debris": (1, (4.0, 8.0), (0.3, 0.8), 10),
    }),
    "survey": _preset("survey", {}, drift=0.01, cut_end=0.05, holes=2),
}
PRESET_NAMES = {
    "harbour": "Harbour inspection (mixed)",
    "small": "Small damage (hard to find)",
    "big": "Big events (easy, for a demo)",
    "survey": "Survey differences only (false alarm test)",
    "custom": "Custom",
}


# The site: what kind of surface is where


SEABED, WALL, OBJECT, OTHER = 0, 1, 2, 3


@dataclass
class Site:
    points: np.ndarray
    spacing: float
    noise: float  # metres, 1 sigma, measured on flat parts
    labels: np.ndarray  # SEABED / WALL / OBJECT / OTHER per point
    part: np.ndarray  # number of the part per point (index into parts, -1 = none)
    parts: list  # parts.Part
    wall_normals: dict  # part number -> outward normal of that wall (towards the water)
    tree: cKDTree
    tree_xy: cKDTree
    area_per_point: float  # m² of surface per point, typical

    @property
    def low(self):
        return self.points.min(axis=0)

    @property
    def high(self):
        return self.points.max(axis=0)

    def counts(self):
        return {name: int((self.labels == value).sum()) for name, value in
                (("seabed", SEABED), ("wall", WALL), ("object", OBJECT), ("other", OTHER))}

    def summary(self):
        counts = self.counts()
        total = max(len(self.points), 1)
        objects = sum(1 for p in self.parts if p.kind == "object")
        walls = sum(1 for p in self.parts if p.kind == "wall")
        return {
            "points": len(self.points), "spacing": self.spacing, "noise": self.noise,
            "seabed": counts["seabed"] / total, "wall": counts["wall"] / total,
            "object": counts["object"] / total, "walls": walls, "objects": objects,
            "hard_below": hard_below(self.noise),
        }


def hard_below(noise):
    """Changes smaller than this (metres) are hard to tell from the noise of two scans."""
    return float(3.5 * np.sqrt(2.0) * max(noise, 1e-4))


def describe_site(summary):
    """One line for the dialog: what the scan allows."""
    parts = []
    if summary["seabed"] > 0.02:
        parts.append(f"seabed {summary['seabed']:.0%}")
    if summary["walls"]:
        parts.append(f"{summary['walls']} wall{'s' if summary['walls'] != 1 else ''}")
    if summary["objects"]:
        parts.append(f"{summary['objects']} object{'s' if summary['objects'] != 1 else ''}")
    found = ", ".join(parts) or "no seabed, walls or objects recognised"
    return (f"{summary['points']:,} points, {summary['spacing'] * 100:.1f} cm apart, noise ≈ "
            f"{summary['noise'] * 100:.1f} cm · found: {found} · changes under ≈ "
            f"{summary['hard_below'] * 100:.0f} cm will be hard to find")


def _local_planes(points, tree, k=12, chunk=200_000, rng=None):
    """Centre, normal and flatness of the k nearest points around every point (PCA).

    flatness: smallest / sum of the eigenvalues (0 on a perfect plane)."""
    n = len(points)
    centers = np.empty((n, 3))
    normals = np.empty((n, 3))
    flatness = np.empty(n)
    k = min(k, n)
    for start in range(0, n, chunk):
        part = points[start:start + chunk]
        _, index = tree.query(part, k=k, workers=-1)
        near = points[index]
        mean = near.mean(axis=1)
        centred = near - mean[:, None, :]
        cov = np.einsum("nki,nkj->nij", centred, centred) / k
        values, vectors = np.linalg.eigh(cov)
        centers[start:start + chunk] = mean
        normals[start:start + chunk] = vectors[:, :, 0]
        flatness[start:start + chunk] = values[:, 0] / np.maximum(values.sum(axis=1), 1e-12)
    return centers, normals, flatness


def measure_noise(points, tree, sample=20_000, seed=0):
    """Noise of the scan (1 sigma): spread of points around their local plane, on flat parts."""
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(points), min(sample, len(points)), replace=False)
    k = 16
    _, index = tree.query(points[pick], k=min(k, len(points)), workers=-1)
    near = points[index]
    mean = near.mean(axis=1)
    centred = near - mean[:, None, :]
    cov = np.einsum("nki,nkj->nij", centred, centred) / near.shape[1]
    values, vectors = np.linalg.eigh(cov)
    flat = values[:, 0] / np.maximum(values.sum(axis=1), 1e-12)
    residual = np.abs(np.einsum("ni,ni->n", points[pick] - mean, vectors[:, :, 0]))
    keep = flat < np.quantile(flat, 0.5)  # the flatter half: edges and corners say nothing about noise
    if keep.sum() < 20:
        keep = np.ones(len(pick), dtype=bool)
    sigma = 1.4826 * np.median(residual[keep]) * np.sqrt(k / max(k - 3, 1))
    return float(max(sigma, 1e-4))


def analyse(points, parts=None):
    """Read the site: spacing, noise, and which points are seabed, wall or object."""
    from change_detection import estimate_spacing
    from parts import CELL, find_parts

    points = np.asarray(points, dtype=float)
    tree = cKDTree(points)
    spacing = estimate_spacing(points, tree=tree)
    noise = measure_noise(points, tree)
    if parts is None:
        parts = find_parts(points, cell=max(CELL, 2.0 * spacing))

    labels = np.full(len(points), OTHER, dtype=np.int8)
    part_index = np.full(len(points), -1, dtype=np.int32)
    if parts:
        thinned = np.vstack([p.points for p in parts])
        owner = np.concatenate([np.full(len(p.points), i) for i, p in enumerate(parts)])
        distance, nearest = cKDTree(thinned).query(points, workers=-1)
        reach = max(CELL, 2.0 * spacing) * 1.6
        close = distance <= reach
        part_index[close] = owner[nearest[close]]
        kinds = np.array([{"seabed": SEABED, "wall": WALL}.get(p.kind, OBJECT) for p in parts], dtype=np.int8)
        labels[close] = kinds[part_index[close]]

    # Which side of each wall is the water: the side with the seabed in front of it
    wall_normals = {}
    seabed_xy = points[labels == SEABED, :2]
    for number, part in enumerate(parts or []):
        if part.kind != "wall":
            continue
        members = points[part_index == number]
        if len(members) < 10:
            continue
        centred = members - members.mean(axis=0)
        normal = np.linalg.eigh(centred.T @ centred)[1][:, 0]
        normal[2] = 0.0
        if np.linalg.norm(normal) < 1e-6:
            continue
        normal /= np.linalg.norm(normal)
        if len(seabed_xy):
            side = (seabed_xy - members[:, :2].mean(axis=0)) @ normal[:2]
            if (side < 0).sum() > (side > 0).sum():
                normal = -normal
        elif normal[1] < 0:  # no seabed seen: the examples' convention, water towards +y
            normal = -normal
        wall_normals[number] = normal

    return Site(points, spacing, noise, labels, part_index, list(parts or []), wall_normals, tree,
                cKDTree(points[:, :2]), float(spacing ** 2))


# Shapes of a planted change


def _outline(rng, harmonics=3, wobble=0.18):
    """A ragged round outline: radius factor as a function of the angle."""
    phases = rng.uniform(0, 2 * np.pi, harmonics)
    weights = rng.uniform(0.3, 1.0, harmonics) * wobble / harmonics
    orders = np.arange(2, 2 + harmonics)

    def factor(angle):
        return 1.0 + sum(w * np.sin(o * angle + p) for w, o, p in zip(weights, orders, phases))
    return factor


def _taper(r):
    """1 in the middle, smoothly down to 0 at r = 1."""
    return np.where(r < 1.0, np.cos(np.pi / 2 * np.clip(r, 0, 1)) ** 2, 0.0)


def _flat_taper(r):
    """Like _taper with a flatter top (sediment layers)."""
    return np.where(r < 1.0, 1.0 - np.clip(r, 0, 1) ** 4, 0.0) ** 2


def _roughness(rng, scale):
    """Smooth random bumps between 0 and 1 (growth, rocks)."""
    directions = rng.normal(size=(4, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    lengths = scale * rng.uniform(0.15, 0.6, 4)
    phases = rng.uniform(0, 2 * np.pi, 4)

    def value(points):
        total = sum(np.sin(points @ d * 2 * np.pi / length + phase)
                    for d, length, phase in zip(directions, lengths, phases))
        return 0.5 + total / 8.0
    return value


def _frame(normal):
    """Two directions across a surface with this normal (the first one level, if it can be)."""
    normal = np.asarray(normal, dtype=float) / np.linalg.norm(normal)
    first = np.cross([0.0, 0.0, 1.0], normal)
    if np.linalg.norm(first) < 1e-6:
        first = np.array([1.0, 0.0, 0.0])
    first /= np.linalg.norm(first)
    second = np.cross(normal, first)
    return first, second


@dataclass
class Planted:
    """A change during planting (turned into a plain dict for the truth list)."""

    name: str
    kind: str
    sign: str  # "added", "removed", "moved"
    where: str
    peak: float  # metres (+ out of the surface, - into it); for objects their height
    volume_added: float = 0.0
    volume_removed: float = 0.0
    area: float = 0.0  # m² of surface changed
    low: np.ndarray = None
    high: np.ndarray = None
    center: np.ndarray = None
    radius: float = 0.0  # for keeping changes apart
    moved_from: np.ndarray = None
    moved_to: np.ndarray = None

    def as_dict(self):
        out = {"name": self.name, "kind": self.kind, "change": self.sign, "where": self.where,
               "peak": float(self.peak), "volume_added": float(self.volume_added),
               "volume_removed": float(self.volume_removed), "area": float(self.area),
               "low": [float(v) for v in self.low], "high": [float(v) for v in self.high]}
        if self.moved_from is not None:
            out["from"] = [float(v) for v in self.moved_from]
            out["to"] = [float(v) for v in self.moved_to]
        return out


# The result


@dataclass
class Simulation:
    points_b: np.ndarray
    truth_a: np.ndarray  # bool per point of A
    truth_b: np.ndarray  # bool per point of B
    changes: list  # dicts, see Planted.as_dict (boxes in A's coordinates)
    pose: np.ndarray  # 4x4 that was applied to B at the end (Align should find its inverse)
    skipped: list  # what could not be planted, and why
    site: dict  # Site.summary()
    settings: SimSettings
    noise_b: float = 0.0
    gaps: list = field(default_factory=list)  # where B's coverage ends (cut end, holes), in A's coordinates

    def title(self):
        n = len(self.changes)
        return f"{n} planted change{'s' if n != 1 else ''}, seed {self.settings.seed}"


class _Scan:
    """Scan B while it is being made: its points, which point of A each one came from, and
    which planted change each one belongs to."""

    def __init__(self, points, source):
        self.points = points
        self.source = source  # index into A, -1 for new points
        self.change = np.full(len(points), -1, dtype=np.int32)

    def keep(self, mask):
        self.points, self.source, self.change = self.points[mask], self.source[mask], self.change[mask]

    def add(self, points, change):
        self.points = np.vstack([self.points, points])
        self.source = np.concatenate([self.source, np.full(len(points), -1, dtype=np.int64)])
        self.change = np.concatenate([self.change, np.full(len(points), change, dtype=np.int32)])


def simulate(points_a, settings=None, site=None, on_progress=None):
    """Make scan B from scan A (N x 3 array, z up). See the module text."""
    settings = settings or PRESETS["harbour"]()
    points_a = np.asarray(points_a, dtype=float)

    def progress(fraction, text):
        if on_progress:
            on_progress(fraction, text)

    progress(0.02, "Reading the scan: seabed, walls, objects")
    site = site or analyse(points_a)
    survey = settings.survey
    noise_b = survey.noise if survey.noise is not None else site.noise

    gaps = _plan_gaps(site, survey, np.random.default_rng([settings.seed, 4]))
    progress(0.35, "Surveying the same surface again")
    scan = _resurvey(site, survey, noise_b, np.random.default_rng([settings.seed, 1]))

    planted, skipped = [], []
    truth_a = np.zeros(len(points_a), dtype=bool)
    planters = {"scour": _plant_scour, "silt": _plant_silt, "dropped": _plant_dropped, "missing": _plant_missing,
                "moved": _plant_moved, "dent": _plant_dent, "bulge": _plant_bulge, "growth": _plant_growth,
                "debris": _plant_debris}
    order = [key for key in ("missing", "moved", "scour", "silt", "dent", "bulge", "growth", "dropped", "debris")
             if key in settings.planted_kinds()]
    for step, key in enumerate(order):
        progress(0.45 + 0.35 * step / max(len(order), 1), f"Planting: {KINDS[key]['label'].lower()}")
        kind = settings.kinds[key]
        rng = np.random.default_rng([settings.seed, 10 + list(KINDS).index(key)])
        done = 0
        for number in range(int(kind.count)):
            context = _Context(site, scan, planted, settings, kind, noise_b, rng, truth_a, gaps)
            result = planters[key](context)
            if isinstance(result, str):
                skipped.append(f"{KINDS[key]['label']}: {result}")
                break
            done += 1
            result.name = f"{KINDS[key]['label']} {done}"
        if done < int(kind.count) and not any(s.startswith(KINDS[key]["label"]) for s in skipped):
            skipped.append(f"{KINDS[key]['label']}: only room for {done} of {int(kind.count)}")

    progress(0.85, "Survey differences: density, strays, coverage, position")
    _survey_differences(site, scan, survey, noise_b, np.random.default_rng([settings.seed, 2]), gaps)
    truth_b = scan.change >= 0
    pose = _misalignment(scan.points, survey, np.random.default_rng([settings.seed, 3]))
    moved = scan.points @ pose[:3, :3].T + pose[:3, 3]
    progress(1.0, "Scan B is ready")
    return Simulation(moved, truth_a, truth_b, [p.as_dict() for p in planted], pose, skipped, site.summary(),
                      settings, float(noise_b), gaps)


@dataclass
class _Context:
    site: Site
    scan: _Scan
    planted: list
    settings: SimSettings
    kind: KindSettings
    noise: float
    rng: np.random.Generator
    truth_a: np.ndarray
    gaps: list = field(default_factory=list)

    def size(self):
        """A size from the range, kept between what the point spacing can show and what fits
        the scan. 0 when the whole range is too small for this scan's point spacing."""
        low, high = sorted(self.kind.size)
        if high < self.min_size():
            return 0.0
        low = max(low, self.min_size())
        extent = np.ptp(self.site.points[:, :2], axis=0)
        limit = 0.4 * max(float(extent.min()), 4 * self.site.spacing)
        high = min(high, max(limit, low))
        return float(self.rng.uniform(low, high))

    def amount(self):
        low, high = sorted(self.kind.amount)
        return float(self.rng.uniform(low, high)) * self.settings.strength

    def free(self, center, radius):
        """Far enough from every change planted before, and where scan B will have coverage."""
        class Box:
            low = np.asarray(center) - radius
            high = np.asarray(center) + radius
        if edge_of_coverage(Box, self.gaps, margin=0.5):
            return False
        for other in self.planted:
            if np.linalg.norm((center - other.center)[:2]) < radius + other.radius + self.settings.gap:
                return False
        return True

    def covered(self, center, first, second, radius, share=0.75):
        """Scan A has surface all around this spot (not at the scan's edge or in a hole)."""
        angles = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        probes = [center + r * (np.cos(a) * first + np.sin(a) * second) for r in (0.5 * radius, radius) for a in angles]
        reach = max(3 * self.site.spacing, 0.15 * radius)
        distance, _ = self.site.tree.query(np.asarray(probes), workers=-1)
        return float(np.mean(distance <= reach)) >= share

    def covered_xy(self, center, radius, share=0.7):
        angles = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        probes = [center[:2] + r * np.array([np.cos(a), np.sin(a)]) for r in (0.5 * radius, radius) for a in angles]
        reach = max(3 * self.site.spacing, 0.15 * radius)
        distance, _ = self.site.tree_xy.query(np.asarray(probes), workers=-1)
        return float(np.mean(distance <= reach)) >= share

    def candidates(self, label, count=80):
        index = np.flatnonzero(self.site.labels == label)
        if not len(index):
            return index
        return self.rng.choice(index, min(count, len(index)), replace=False)

    def add(self, planted):
        planted.radius = planted.radius or float(np.linalg.norm((planted.high - planted.low)[:2]) / 2)
        planted.center = planted.center if planted.center is not None else (planted.low + planted.high) / 2
        self.planted.append(planted)
        return len(self.planted) - 1

    def min_size(self):
        return 6 * self.site.spacing

    def clear_ground(self, center, radius, ignore_part=None):
        """Only seabed under this spot in scan A: no wall or object an object would be put into."""
        near = np.asarray(self.site.tree_xy.query_ball_point(np.asarray(center)[:2], radius + 0.3), dtype=int)
        if ignore_part is not None and len(near):
            near = near[self.site.part[near] != ignore_part]
        if not len(near):
            return False
        solid = (self.site.labels[near] == WALL) | (self.site.labels[near] == OBJECT)
        return float(solid.mean()) < 0.02


# B as a second survey of the same surface


def _resurvey(site, survey, noise, rng):
    points = site.points
    if not survey.resurvey:
        return _Scan(points.copy(), np.arange(len(points)))
    centers, normals, flatness = _local_planes(points, site.tree)
    # Points on flat surface are put back onto it (A's noise taken out). Corners, edges and spots where
    # two surfaces are close together (a pipe just above the seabed) stay: there the local plane is not
    # the surface, and a point further from it than the noise is not noise.
    along = np.einsum("ni,ni->n", points - centers, normals)
    flat = (flatness < 0.01) & (np.abs(along) <= 2.5 * site.noise)
    clean = points - np.where(flat[:, None], along[:, None] * normals, 0.0)
    # New sample positions: moved a little across the surface
    first = np.cross(normals, rng.normal(size=normals.shape))
    first /= np.maximum(np.linalg.norm(first, axis=1, keepdims=True), 1e-12)
    step = rng.uniform(0, 0.5 * site.spacing, len(points))
    moved = clean + np.where(flat[:, None], first * step[:, None], 0.0)
    noisy = moved + normals * rng.normal(0.0, noise, (len(points), 1))
    return _Scan(noisy, np.arange(len(points)))


def _plan_gaps(site, survey, rng):
    """Where scan B's coverage will end (a cut end, gaps), decided before planting so nothing is
    planted where B won't see it."""
    gaps = []
    low, high = site.low, site.high
    axis = int(np.argmax((high - low)[:2]))
    if survey.cut_end > 0:
        length = high[axis] - low[axis]
        if rng.random() < 0.5:
            gaps.append({"cut": axis, "at": float(low[axis] + survey.cut_end * length), "keep": "above"})
        else:
            gaps.append({"cut": axis, "at": float(high[axis] - survey.cut_end * length), "keep": "below"})
    for _ in range(int(survey.holes)):
        center = site.points[rng.integers(len(site.points))]
        gaps.append({"hole": [float(center[0]), float(center[1])], "radius": survey.hole_size / 2})
    return gaps


def _survey_differences(site, scan, survey, noise, rng, gaps):
    """Thin, stripe, cut and wobble scan B."""
    n = len(scan.points)
    keep = np.ones(n, dtype=bool)
    if survey.keep < 1.0:
        keep &= rng.random(n) < max(survey.keep, 0.05)
    if survey.stripes:
        axis = int(np.argmax(np.ptp(scan.points[:, :2], axis=0)))
        phase = scan.points[:, axis] / 0.35
        keep &= rng.random(n) < 0.45 + 0.55 * np.cos(np.pi * phase) ** 2
    low, high = site.low, site.high
    axis = int(np.argmax((high - low)[:2]))
    for gap in gaps:
        if "cut" in gap:
            along = scan.points[:, gap["cut"]]
            keep &= along > gap["at"] if gap["keep"] == "above" else along < gap["at"]
        else:
            keep &= np.linalg.norm(scan.points[:, :2] - np.asarray(gap["hole"]), axis=1) > gap["radius"]
    scan.keep(keep)
    if survey.drift > 0:
        along = scan.points[:, axis]
        wave = 2 * np.pi / max(0.6 * (high[axis] - low[axis]), 1.0)
        phases = rng.uniform(0, 2 * np.pi, 3)
        scan.points = scan.points + np.column_stack([
            survey.drift * 0.5 * np.sin(wave * along + phases[0]),
            survey.drift * 0.5 * np.sin(wave * 1.3 * along + phases[1]),
            survey.drift * np.sin(wave * 0.8 * along + phases[2])])
    count = int(round(survey.strays * len(scan.points)))
    if count:
        strays = rng.uniform(low, high, (count, 3))
        inside = np.ones(count, dtype=bool)  # no echoes where B's survey didn't go
        for gap in gaps:
            if "cut" in gap:
                inside &= strays[:, gap["cut"]] > gap["at"] if gap["keep"] == "above" else strays[:, gap["cut"]] < gap["at"]
            else:
                inside &= np.linalg.norm(strays[:, :2] - np.asarray(gap["hole"]), axis=1) > gap["radius"]
        strays = strays[inside]
        count = len(strays)
        scan.points = np.vstack([scan.points, strays])
        scan.source = np.concatenate([scan.source, np.full(count, -1)])
        scan.change = np.concatenate([scan.change, np.full(count, -1, dtype=np.int32)])


def edge_of_coverage(area, gaps, margin=1.0):
    """Whether an area lies where scan B's coverage ends (a cut end or a gap)."""
    low, high = np.asarray(area.low), np.asarray(area.high)
    for gap in gaps or []:
        if "cut" in gap:
            axis, at = gap["cut"], gap["at"]
            if gap.get("keep") == "above" and low[axis] <= at + margin:
                return True
            if gap.get("keep") == "below" and high[axis] >= at - margin:
                return True
            if "keep" not in gap and low[axis] - margin <= at <= high[axis] + margin:
                return True
        else:
            nearest = np.clip(gap["hole"], low[:2], high[:2])
            if np.linalg.norm(nearest - np.asarray(gap["hole"])) <= gap["radius"] + margin:
                return True
    return False


def _misalignment(points, survey, rng):
    from scipy.spatial.transform import Rotation

    if survey.rotation <= 0 and survey.shift <= 0:
        return np.eye(4)
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    reach = float(np.max(np.linalg.norm(points - center, axis=1))) if len(points) else 1.0
    limit = max(survey.max_move, 0.0)
    turn = min(survey.rotation, np.degrees(0.6 * limit / max(reach, 1e-6)))  # the turn uses up to 60 % of it
    angles = np.array([0.2, 0.2, 1.0]) * turn * rng.uniform(0.5, 1.0, 3) * rng.choice([-1, 1], 3)
    rotation = Rotation.from_euler("xyz", angles, degrees=True).as_matrix()
    direction = rng.normal(size=3) * [1.0, 1.0, 0.3]
    direction /= max(np.linalg.norm(direction), 1e-9)
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = center - rotation @ center + direction * min(survey.shift, 0.4 * limit) * rng.uniform(0.5, 1.0)
    return matrix


# Changes that bend the surface (scour, silt, dents, bulges, growth)


def _surface_change(ctx, kind_key, center, normal, first, second, size, amount, pick, profile, outline,
                    where, direction=None, extra=None):
    """Move the points of B (and mark those of A) in a patch around center.

    pick(points, labels, parts) -> bool: which points can be moved (e.g. only seabed)
    profile(r) -> 0..1, outline(angle) -> radius factor, amount: metres (signed).
    direction: per point direction (N x 3) function, default the patch's normal.
    extra(points) -> factor per point (e.g. thicker in low spots)
    """
    site, scan = ctx.site, ctx.scan
    radius_a, radius_b = size / 2, size / 2 * ctx.rng.uniform(0.5, 0.85)

    def field(points):
        offset = points - center
        u, v = offset @ first, offset @ second
        angle = np.arctan2(v / radius_b, u / radius_a)
        r = np.hypot(u / radius_a, v / radius_b) / outline(angle)
        value = profile(r) * amount
        if extra is not None:
            value = value * extra(points)
        return value

    reach = max(radius_a, radius_b) * 1.3 + abs(amount) + 1.0
    index_a = np.asarray(site.tree.query_ball_point(center, reach), dtype=int)
    if not len(index_a):
        return "nothing there"
    index_a = index_a[pick(site.points[index_a], site.labels[index_a], site.part[index_a])]
    if len(index_a) < 20:
        return "too few points there"
    shift_a = field(site.points[index_a])
    moving_a = np.abs(shift_a) > 0.05 * abs(amount)
    if moving_a.sum() < 20:
        return "too few points there"

    # B: the same points (those that came from A) plus anything already planted nearby is left alone
    in_b = np.flatnonzero((scan.source >= 0) & (scan.change < 0))
    from_a = np.zeros(len(site.points), dtype=bool)
    from_a[index_a] = True
    in_b = in_b[from_a[scan.source[in_b]]]
    shift_b = field(scan.points[in_b])
    directions = direction(scan.points[in_b]) if direction is not None else np.broadcast_to(normal, (len(in_b), 3))
    planted = Planted("", kind_key, "added" if amount > 0 else "removed", where, amount)
    number = len(ctx.planted)
    moving_b = np.abs(shift_b) > 0.05 * abs(amount)
    scan.points[in_b] = scan.points[in_b] + directions * shift_b[:, None]
    scan.change[in_b[moving_b & (np.abs(shift_b) > 0.2 * abs(amount))]] = number

    changed_a = index_a[np.abs(shift_a) > 0.2 * abs(amount)]
    ctx.truth_a[changed_a] = True
    area_each = _area_per_point(site, index_a[moving_a])
    volume = float(np.sum(shift_a[moving_a] * area_each))
    planted.volume_added, planted.volume_removed = max(volume, 0.0), max(-volume, 0.0)
    planted.area = float(np.sum(area_each))
    corners = np.vstack([site.points[index_a[moving_a]], scan.points[in_b[moving_b]]])
    planted.low, planted.high = corners.min(axis=0), corners.max(axis=0)
    planted.center = np.asarray(center, dtype=float)
    planted.radius = max(radius_a, radius_b)
    ctx.add(planted)
    return planted


def _area_per_point(site, index):
    """m² of surface each point stands for (from the distance to its 6th neighbour)."""
    if not len(index):
        return np.zeros(0)
    distance, _ = site.tree.query(site.points[index], k=min(7, len(site.points)), workers=-1)
    return np.pi * distance[:, -1] ** 2 / 6.0


def _seabed_pick(points, labels, parts, site=None):
    """Seabed and the small things lying on it, not walls or big objects."""
    return labels != WALL


def _not_on_structure(site):
    big = {i for i, p in enumerate(site.parts) if p.kind == "object" and (p.size[2] > 1.0 or max(p.size[:2]) > 3.0)}

    def pick(points, labels, parts):
        return (labels != WALL) & ~np.isin(parts, list(big))
    return pick


def _plant_scour(ctx):
    site = ctx.site
    structure = np.flatnonzero((site.labels == WALL) | (site.labels == OBJECT))
    structure_tree = cKDTree(site.points[structure][:, :2]) if len(structure) else None
    for index in ctx.candidates(SEABED, 120):
        size = ctx.size()
        if size < ctx.min_size():
            return "too small for this scan's point spacing"
        center = site.points[index].copy()
        first = np.array([1.0, 0.0, 0.0])
        if structure_tree is not None:
            distance, nearest = structure_tree.query(center[:2])
            if distance > 0.6 * size and ctx.rng.random() < 0.8:
                continue  # scour is mostly at the foot of something: try another spot
            if distance < 0.6 * size:
                toward = site.points[structure[nearest], :2] - center[:2]
                if np.linalg.norm(toward) > 1e-6:
                    toward /= np.linalg.norm(toward)
                    first = np.array([-toward[1], toward[0], 0.0])  # along the structure
        second = np.cross([0.0, 0.0, 1.0], first)
        if not ctx.free(center, size / 2) or not ctx.covered_xy(center, size / 2, 0.55):
            continue
        result = _surface_change(ctx, "scour", center, np.array([0.0, 0.0, 1.0]), first, second, size,
                                 -ctx.amount(), _not_on_structure(site), _taper, _outline(ctx.rng), "seabed")
        if not isinstance(result, str):
            return result
    return "no free seabed found"


def _plant_silt(ctx):
    site = ctx.site
    for index in ctx.candidates(SEABED, 120):
        size = ctx.size()
        if size < ctx.min_size():
            return "too small for this scan's point spacing"
        center = site.points[index].copy()
        if not ctx.free(center, size / 2) or not ctx.covered_xy(center, size / 2, 0.6):
            continue
        near = np.asarray(site.tree_xy.query_ball_point(center[:2], size / 2), dtype=int)
        near = near[site.labels[near] == SEABED]
        if len(near) < 20:
            continue
        heights = site.points[near, 2]
        low, high = np.quantile(heights, 0.05), np.quantile(heights, 0.95)
        if center[2] > low + 0.7 * (high - low) and ctx.rng.random() < 0.7:
            continue  # sediment settles in the low spots: prefer those

        def thicker_low(points, low=low, high=high):
            lowness = 1.0 - np.clip((points[:, 2] - low) / max(high - low, 1e-6), 0, 1)
            return 0.5 + 0.5 * lowness

        first = np.array([np.cos(a := ctx.rng.uniform(0, np.pi)), np.sin(a), 0.0])
        second = np.cross([0.0, 0.0, 1.0], first)
        result = _surface_change(ctx, "silt", center, np.array([0.0, 0.0, 1.0]), first, second, size, ctx.amount(),
                                 _not_on_structure(site), _flat_taper, _outline(ctx.rng, wobble=0.25), "seabed",
                                 extra=thicker_low)
        if not isinstance(result, str):
            return result
    return "no free seabed found"


def _wall_spot(ctx, size):
    """A point on a wall with room around it: (center, outward normal, along, up, wall name)."""
    site = ctx.site
    for index in ctx.candidates(WALL, 150):
        number = site.part[index]
        if number not in site.wall_normals:
            continue
        center = site.points[index]
        near = np.asarray(site.tree.query_ball_point(center, max(size / 2, 3 * site.spacing)), dtype=int)
        near = near[site.labels[near] == WALL]
        if len(near) < 15:
            continue
        centred = site.points[near] - site.points[near].mean(axis=0)
        normal = np.linalg.eigh(centred.T @ centred)[1][:, 0]
        if normal @ site.wall_normals[number] < 0:
            normal = -normal
        first, second = _frame(normal)
        if not ctx.free(center, size / 2) or not ctx.covered(center, first, second, size / 2, 0.85):
            continue
        return center, normal, first, second, site.parts[number].name
    return None


def _plant_wall(ctx, key, sign, profile, wobble):
    site = ctx.site
    for _ in range(4):
        size = ctx.size()
        if size < ctx.min_size():
            return "too small for this scan's point spacing"
        spot = _wall_spot(ctx, size)
        if spot is None:
            continue
        center, normal, first, second, name = spot
        amount = sign * ctx.amount()

        def pick(points, labels, parts, center=center, normal=normal):
            return (labels == WALL) & (np.abs((points - center) @ normal) < 0.5 + abs(amount))

        result = _surface_change(ctx, key, center, normal, first, second, size, amount, pick, profile,
                                 _outline(ctx.rng, 4, wobble), name.lower())
        if not isinstance(result, str):
            return result
    return "no wall with room found" if (site.labels == WALL).any() else "no walls in this scan"


def _plant_dent(ctx):
    def crater(r):
        return np.where(r < 1.0, (1.0 - np.clip(r, 0, 1) ** 2) ** 0.7, 0.0)
    return _plant_wall(ctx, "dent", -1.0, crater, 0.3)


def _plant_bulge(ctx):
    return _plant_wall(ctx, "bulge", 1.0, _taper, 0.12)


def _plant_growth(ctx):
    site = ctx.site
    structure = np.flatnonzero((site.labels == WALL) | (site.labels == OBJECT))
    if not len(structure):
        return "no walls, piles or objects in this scan"
    for index in ctx.rng.choice(structure, min(150, len(structure)), replace=False):
        size = ctx.size()
        if size < ctx.min_size():
            return "too small for this scan's point spacing"
        number = site.part[index]
        if number < 0:
            continue
        center = site.points[index]
        part_center = site.parts[number].center
        if site.labels[index] == WALL and number in site.wall_normals:
            normal = site.wall_normals[number]
        else:
            normal = center - part_center
            normal[2] *= 0.3
            if np.linalg.norm(normal) < 1e-6:
                continue
            normal = normal / np.linalg.norm(normal)
        first, second = _frame(normal)
        if not ctx.free(center, size / 2) or not ctx.covered(center, first, second, size / 2, 0.6):
            continue
        rough = _roughness(ctx.rng, size)
        is_wall = site.labels[index] == WALL

        def pick(points, labels, parts, number=number):
            return parts == number

        def direction(points, normal=normal, part_center=part_center, is_wall=is_wall):
            if is_wall:
                return np.broadcast_to(normal, points.shape)
            out = points - part_center
            out[:, 2] *= 0.3
            return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)

        def sphere(r):
            return np.where(r < 1.0, np.clip(1.0 - r ** 6, 0, 1), 0.0)

        def thickness(points):
            return 0.4 + 0.6 * np.clip(rough(points), 0, 1)

        result = _surface_change(ctx, "growth", center, normal, first, second, size, ctx.amount(), pick, sphere,
                                 _outline(ctx.rng, 4, 0.3), site.parts[number].name.lower(),
                                 direction=direction, extra=thickness)
        if not isinstance(result, str):
            return result
    return "no structure with room found"


# Objects: new ones dropped, existing ones gone or moved


def _surface_samples(kind, dims, spacing, rng):
    """Points on the outside of a shape, base centre at the origin, z up: (points, normals, volume)."""
    length, width, height = dims
    area_each = spacing ** 2

    def count(area):
        return max(int(area / area_each), 12)

    if kind in ("container", "crate"):
        faces = []
        sizes = np.array([length, width, height])
        for axis in range(3):
            for side in (-1, 1):
                other = [a for a in range(3) if a != axis]
                n = count(sizes[other[0]] * sizes[other[1]])
                face = np.zeros((n, 3))
                face[:, other[0]] = rng.uniform(-0.5, 0.5, n) * sizes[other[0]]
                face[:, other[1]] = rng.uniform(-0.5, 0.5, n) * sizes[other[1]]
                face[:, axis] = side * sizes[axis] / 2
                normal = np.zeros((n, 3))
                normal[:, axis] = side
                faces.append((face, normal))
        points = np.vstack([f for f, _ in faces])
        normals = np.vstack([n for _, n in faces])
        points[:, 2] += height / 2
        if kind == "container":  # corrugated sides
            ridges = 0.02 * np.sin(points[:, 0] * 2 * np.pi / 0.3)
            side = np.abs(normals[:, 1]) > 0.5
            points[side, 1] += ridges[side] * normals[side, 1]
        return points, normals, length * width * height
    if kind in ("drum", "pipe"):
        radius = width / 2
        n = count(2 * np.pi * radius * length)
        angle = rng.uniform(0, 2 * np.pi, n)
        along = rng.uniform(-0.5, 0.5, n) * length
        side = np.column_stack([along, radius * np.cos(angle), radius * np.sin(angle)])
        side_normals = np.column_stack([np.zeros(n), np.cos(angle), np.sin(angle)])
        m = count(np.pi * radius ** 2)
        r = radius * np.sqrt(rng.random(2 * m))
        a = rng.uniform(0, 2 * np.pi, 2 * m)
        ends = np.column_stack([np.repeat([-length / 2, length / 2], m), r * np.cos(a), r * np.sin(a)])
        end_normals = np.column_stack([np.repeat([-1.0, 1.0], m), np.zeros(2 * m), np.zeros(2 * m)])
        points = np.vstack([side, ends])
        normals = np.vstack([side_normals, end_normals])
        if kind == "drum":  # standing up
            points = points[:, [1, 2, 0]]
            normals = normals[:, [1, 2, 0]]
            points[:, 2] += length / 2
        else:
            points[:, 2] += radius
        return points, normals, np.pi * radius ** 2 * length
    if kind == "tyre":
        big, small = length / 2 - width / 4, width / 4
        n = count(4 * np.pi ** 2 * big * small)
        u = rng.uniform(0, 2 * np.pi, 3 * n)
        v = rng.uniform(0, 2 * np.pi, 3 * n)
        accept = rng.random(3 * n) < (big + small * np.cos(v)) / (big + small)
        u, v = u[accept][:n], v[accept][:n]
        points = np.column_stack([(big + small * np.cos(v)) * np.cos(u), (big + small * np.cos(v)) * np.sin(u),
                                  small * np.sin(v) + small])
        normals = np.column_stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)])
        return points, normals, 2 * np.pi ** 2 * big * small ** 2
    # rock: a lumpy ellipsoid
    axes = np.array([length, width, height]) / 2
    n = count(4 * np.pi * (axes[0] * axes[1] + axes[1] * axes[2] + axes[0] * axes[2]) / 3)
    directions = rng.normal(size=(n, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    lumps = _roughness(rng, max(length, 0.2))
    radius = 1.0 + 0.25 * (lumps(directions * length) - 0.5)
    points = directions * axes * radius[:, None]
    normals = directions / axes
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    points[:, 2] += axes[2] * 0.8
    return points, normals, 4 / 3 * np.pi * np.prod(axes)


def _shape_dims(kind, size, rng):
    if kind == "container":
        length = size
        return length, min(2.44, length * 0.42), min(2.59, length * 0.43)
    if kind == "crate":
        return size, size * rng.uniform(0.5, 0.9), size * rng.uniform(0.4, 0.8)
    if kind == "drum":
        return size * rng.uniform(1.2, 1.5), size, size  # length = height standing up
    if kind == "pipe":
        return size, size * rng.uniform(0.05, 0.15), size * 0.1
    if kind == "tyre":
        return size, size * 0.35, size * 0.18
    return size, size * rng.uniform(0.6, 0.9), size * rng.uniform(0.4, 0.7)


def _pick_shape(size, rng):
    if size >= 4.0:
        choices = ["container", "pipe", "rock"]
    elif size >= 2.0:
        choices = ["crate", "pipe", "rock", "container"]
    elif size >= 1.2:
        choices = ["crate", "pipe", "rock", "tyre"]
    else:
        choices = ["crate", "drum", "tyre", "rock"]
    return str(rng.choice(choices))


def _ground_plane(points, center, radius):
    """z = a x + b y + c fitted to the points around center (least squares), or None."""
    if len(points) < 8:
        return None
    design = np.column_stack([points[:, 0] - center[0], points[:, 1] - center[1], np.ones(len(points))])
    coefficients, *_ = np.linalg.lstsq(design, points[:, 2], rcond=None)
    a, b, c = coefficients
    if np.hypot(a, b) > np.tan(np.radians(25)):
        return None  # too steep to rest on

    def height(xy):
        xy = np.atleast_2d(xy)
        return a * (xy[:, 0] - center[0]) + b * (xy[:, 1] - center[1]) + c
    return height, np.array([-a, -b, 1.0]) / np.linalg.norm([-a, -b, 1.0])


def _seabed_around(ctx, center, radius, inner=0.0):
    """B's seabed points (not planted ones) between inner and radius around center, horizontally."""
    scan = ctx.scan
    distance = np.linalg.norm(scan.points[:, :2] - center[:2], axis=1)
    near = (distance <= radius) & (distance >= inner) & (scan.change < 0) & (scan.source >= 0)
    near &= ctx.site.labels[np.maximum(scan.source, 0)] == SEABED
    return scan.points[near]


def _place(ctx, points, normals, center, yaw, buried, ground):
    """Turn and put a shape on the ground: (world points, visible mask)."""
    height, ground_normal = ground
    cos, sin = np.cos(yaw), np.sin(yaw)
    turn = np.array([[cos, -sin, 0], [sin, cos, 0], [0, 0, 1.0]])
    tilt = _rotation_between(np.array([0.0, 0.0, 1.0]), ground_normal)
    rotation = tilt @ turn
    top = points[:, 2].max()
    world = points @ rotation.T
    world_normals = normals @ rotation.T
    base = np.array([center[0], center[1], float(height(center[:2])[0])])
    world = world + base - [0, 0, buried * top]
    ground_z = height(world[:, :2])
    visible = (world[:, 2] > ground_z + 0.3 * ctx.site.spacing) & (world_normals[:, 2] > -0.6)
    return world, visible


def _rotation_between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(a @ b)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _hide_under(ctx, object_points):
    """Remove B's points under a new object (the sonar can't see through it), but not those in
    its gaps (the hole of a tyre): returns A's points under it, for the truth."""
    if len(object_points) < 3:
        return np.zeros(0, dtype=int)
    scan, site = ctx.scan, ctx.site
    reach = max(1.5 * site.spacing, 0.03)
    tree = cKDTree(object_points[:, :2])
    low, high = object_points.min(axis=0) - reach, object_points.max(axis=0) + reach

    def under(points):
        near = np.flatnonzero(np.all((points[:, :2] >= low[:2]) & (points[:, :2] <= high[:2]), axis=1)
                              & (points[:, 2] < high[2]))
        if not len(near):
            return near
        distance, _ = tree.query(points[near, :2], workers=-1)
        return near[distance <= reach]

    hidden = under(scan.points)
    hidden = hidden[scan.change[hidden] < 0]
    keep = np.ones(len(scan.points), dtype=bool)
    keep[hidden] = False
    scan.keep(keep)
    return under(site.points)


def _object_points(ctx, kind, dims, center, yaw, buried, ground, number):
    """A new object at the scan's own density (before B is thinned) and noise."""
    rng = ctx.rng
    points, normals, volume = _surface_samples(kind, dims, ctx.site.spacing, rng)
    world, visible = _place(ctx, points, normals, center, yaw, buried, ground)
    world = world + rng.normal(0.0, ctx.noise, world.shape) / np.sqrt(3)
    return world[visible], world, volume * (1 - buried)


def _envelope_volume(points, height, cell):
    """m³ between the ground and the top of an object as seen from above (what a sonar can measure:
    under a lying pipe the space below its sides counts too)."""
    if len(points) < 3:
        return 0.0
    above = points[:, 2] - height(points[:, :2])
    keys = np.floor(points[:, :2] / cell).astype(np.int64)
    _, inverse = np.unique(keys, axis=0, return_inverse=True)
    tops = np.zeros(inverse.max() + 1)
    np.maximum.at(tops, inverse.ravel(), np.maximum(above, 0.0))
    return float(tops.sum() * cell ** 2)


def _plant_dropped(ctx):
    site, rng = ctx.site, ctx.rng
    for index in ctx.candidates(SEABED, 150):
        size = ctx.size()
        if size < ctx.min_size():
            return "too small for this scan's point spacing"
        shape = _pick_shape(size, rng)
        dims = _shape_dims(shape, size, rng)
        center = site.points[index]
        reach = np.hypot(dims[0], dims[1]) / 2
        if not ctx.free(center, reach) or not ctx.covered_xy(center, reach * 1.2, 0.8) \
                or not ctx.clear_ground(center, reach):
            continue
        around = _seabed_around(ctx, center, reach * 1.6)
        ground = _ground_plane(around, center, reach)
        if ground is None or len(around) < 15:
            continue
        buried = rng.uniform(0, max(ctx.kind.extra, 0.0) / 100.0)
        yaw = rng.uniform(0, 2 * np.pi)
        number = len(ctx.planted)
        shown, whole, _ = _object_points(ctx, shape, dims, center, yaw, buried, ground, number)
        if len(shown) < 12:
            continue
        under_a = _hide_under(ctx, whole)
        volume = _envelope_volume(whole, ground[0], max(2 * site.spacing, 0.03))
        ctx.scan.add(shown, number)
        ctx.truth_a[under_a] = True
        height = float(shown[:, 2].max() - ground[0](center[:2])[0])
        planted = Planted("", "dropped", "added", f"seabed · {shape}", height, volume_added=volume,
                          area=float(dims[0] * dims[1]), low=whole.min(axis=0), high=whole.max(axis=0),
                          center=center.copy(), radius=reach)
        ctx.add(planted)
        return planted
    return "no level seabed with room found"


def _free_standing(ctx):
    """Objects that stand on the seabed and fit the size range, smallest first."""
    site = ctx.site
    low, high = sorted(ctx.kind.size)
    found = []
    seabed_xy = site.points[site.labels == SEABED][:, :2]
    if not len(seabed_xy):
        return found
    seabed_tree = cKDTree(seabed_xy)
    taken = {tuple(np.round(p.center, 3)) for p in ctx.planted}
    for number, part in enumerate(site.parts):
        if part.kind != "object":
            continue
        horizontal = float(max(part.size[:2]))
        if not low <= horizontal <= high or part.size[2] > min(1.5 * max(horizontal, 1.0), 4.0):
            continue  # piles, columns and the like stay where they are
        members = np.flatnonzero(site.part == number)
        if len(members) < 20:
            continue
        ring = part.center[:2] + (horizontal / 2 + 0.5) * np.column_stack(
            [np.cos(np.linspace(0, 2 * np.pi, 12, endpoint=False)), np.sin(np.linspace(0, 2 * np.pi, 12, endpoint=False))])
        distance, _ = seabed_tree.query(ring)
        if np.mean(distance < max(0.5, 4 * site.spacing)) < 0.6:
            continue  # not standing free on the seabed (against a wall, on top of something)
        if tuple(np.round(part.center, 3)) in taken or not ctx.free(part.center, horizontal / 2):
            continue
        found.append((number, members))
    ctx.rng.shuffle(found)
    return found


def _fill_footprint(ctx, members_points, number):
    """Take an object out of B and fill the ground where it stood: returns the fill points."""
    site, scan, rng = ctx.site, ctx.scan, ctx.rng
    center = members_points.mean(axis=0)
    reach = float(np.max(np.linalg.norm(members_points[:, :2] - center[:2], axis=1)))
    around = _seabed_around(ctx, center, reach + 1.5, inner=reach + 0.2)
    ground = _ground_plane(around, center, reach) if len(around) >= 8 else None
    if ground is None:
        return None
    try:
        hull = Delaunay(members_points[:, :2])
    except Exception:
        return None
    low, high = members_points[:, :2].min(axis=0) - site.spacing, members_points[:, :2].max(axis=0) + site.spacing
    n = int(np.prod(high - low) / site.spacing ** 2 * ctx.settings.survey.keep) + 10
    xy = rng.uniform(low, high, (n, 2))
    xy = xy[hull.find_simplex(xy) >= 0]
    fill = np.column_stack([xy, ground[0](xy)]) + rng.normal(0.0, ctx.noise, (len(xy), 3)) / np.sqrt(3)
    return fill, ground[0]


def _plant_missing(ctx):
    site, scan = ctx.site, ctx.scan
    objects = _free_standing(ctx)
    if not objects:
        return "no free-standing objects of that size found on the seabed"
    number_part, members = objects[0]
    part = site.parts[number_part]
    filled = _fill_footprint(ctx, site.points[members], len(ctx.planted))
    if filled is None:
        return "the seabed around the object is too uneven"
    fill, ground = filled
    gone = (scan.source >= 0) & (site.part[np.maximum(scan.source, 0)] == number_part) & (scan.change < 0)
    scan.keep(~gone)
    number = len(ctx.planted)
    scan.add(fill, number)
    ctx.truth_a[members] = True
    volume = _envelope_volume(site.points[members], ground, max(2 * site.spacing, 0.03))
    planted = Planted("", "missing", "removed", part.name.lower(), -float(part.size[2]), volume_removed=volume,
                      area=float(part.size[0] * part.size[1]), low=part.low.copy(), high=part.high.copy(),
                      center=part.center.copy(), radius=float(max(part.size[:2]) / 2))
    ctx.add(planted)
    return planted


def _plant_moved(ctx):
    site, scan, rng = ctx.site, ctx.scan, ctx.rng
    objects = _free_standing(ctx)
    if not objects:
        return "no free-standing objects of that size found on the seabed"
    for number_part, members in objects:
        part = site.parts[number_part]
        in_b = np.flatnonzero((scan.source >= 0) & (site.part[np.maximum(scan.source, 0)] == number_part)
                              & (scan.change < 0))
        if len(in_b) < 20:
            continue
        old = scan.points[in_b]
        center = old.mean(axis=0)
        reach = float(np.max(np.linalg.norm(old[:, :2] - center[:2], axis=1)))
        for _ in range(25):
            distance = ctx.amount() / max(ctx.settings.strength, 1e-9) * ctx.settings.strength
            angle = rng.uniform(0, 2 * np.pi)
            target = center[:2] + distance * np.array([np.cos(angle), np.sin(angle)])
            target3 = np.array([*target, center[2]])
            if not ctx.covered_xy(target3, reach * 1.2, 0.8):
                continue
            free_of_others = all(np.linalg.norm(target - p.center[:2]) > reach + p.radius + ctx.settings.gap
                                 for p in ctx.planted)
            if not free_of_others or not ctx.free(target3, reach) \
                    or not ctx.clear_ground(target3, reach, ignore_part=number_part):
                continue
            around = _seabed_around(ctx, target3, reach * 1.6)
            ground = _ground_plane(around, target3, reach)
            if ground is None or len(around) < 15:
                continue
            filled = _fill_footprint(ctx, site.points[members], len(ctx.planted))
            if filled is None:
                break
            fill, old_ground = filled
            turn = np.radians(rng.uniform(-1, 1) * max(ctx.kind.extra, 0.0))
            cos, sin = np.cos(turn), np.sin(turn)
            rotation = np.array([[cos, -sin, 0], [sin, cos, 0], [0, 0, 1.0]])
            base_old = old[:, 2].min()
            moved = (old - [center[0], center[1], base_old]) @ rotation.T
            ground_here = float(ground[0](target)[0])
            moved = moved + [target[0], target[1], ground_here]
            # The new spot: hide the seabed under it, then put the object there and fill the old spot
            number = len(ctx.planted)
            under_a = _hide_under(ctx, moved)
            in_b = np.flatnonzero((scan.source >= 0) & (site.part[np.maximum(scan.source, 0)] == number_part)
                                  & (scan.change < 0))
            scan.keep(~np.isin(np.arange(len(scan.points)), in_b))
            scan.add(moved, number)
            scan.add(fill, number)
            ctx.truth_a[members] = True
            ctx.truth_a[under_a] = True
            corners = np.vstack([site.points[members], moved])
            low, high = corners.min(axis=0), corners.max(axis=0)
            planted = Planted("", "moved", "moved", part.name.lower(), float(distance),
                              area=float(part.size[0] * part.size[1]), low=low, high=high,
                              center=(low + high) / 2, radius=float(np.linalg.norm((high - low)[:2]) / 2),
                              moved_from=center.copy(), moved_to=moved.mean(axis=0))
            planted.volume_added = planted.volume_removed = _envelope_volume(site.points[members], old_ground,
                                                                             max(2 * site.spacing, 0.03))
            ctx.add(planted)
            return planted
    return "no room to move an object to"


def _plant_debris(ctx):
    site, rng = ctx.site, ctx.rng
    for index in ctx.candidates(SEABED, 120):
        size = ctx.size()
        center = site.points[index]
        if not ctx.free(center, size / 2) or not ctx.covered_xy(center, size / 2, 0.75) \
                or not ctx.clear_ground(center, size / 2):
            continue
        around = _seabed_around(ctx, center, size / 2 + 1.0)
        ground = _ground_plane(around, center, size / 2)
        if ground is None or len(around) < 20:
            continue
        number = len(ctx.planted)
        rocks = max(int(ctx.kind.extra or 8), 1)
        added, corners, under = [], [], []
        for _ in range(rocks):
            rock = max(ctx.amount(), 2 * site.spacing)
            spot = center[:2] + rng.normal(0, size / 4, 2)
            if np.linalg.norm(spot - center[:2]) > size / 2:
                continue
            dims = _shape_dims("rock", rock, rng)
            shown, whole, _ = _object_points(ctx, "rock", dims, np.array([*spot, center[2]]), rng.uniform(0, 6.3),
                                             rng.uniform(0, 0.3), ground, number)
            if len(shown) < 4:
                continue
            under.append(_hide_under(ctx, whole))
            added.append(shown)
            corners.append(whole)
        if len(added) < 2:
            continue
        points = np.vstack(added)
        ctx.scan.add(points, number)
        for index_a in under:
            ctx.truth_a[index_a] = True
        whole = np.vstack(corners)
        volume = _envelope_volume(whole, ground[0], max(2 * site.spacing, 0.03))
        planted = Planted("", "debris", "added", "seabed", float(points[:, 2].max() - ground[0](center[:2])[0]),
                          volume_added=volume, area=float(np.pi * (size / 2) ** 2), low=whole.min(axis=0),
                          high=whole.max(axis=0), center=center.copy(), radius=size / 2)
        ctx.add(planted)
        return planted
    return "no free seabed found"


# How much of the planted change was found


SIZE_CLASSES = (("large", 0.3), ("medium", 0.1), ("small", 0.0))


def size_class(change):
    peak = abs(change.get("peak", 0.0))
    if change.get("change") == "moved":
        peak = max(peak, 1.0)
    for name, limit in SIZE_CLASSES:
        if peak >= limit:
            return name
    return "small"


def _overlaps(low_a, high_a, low_b, high_b, gap=0.0):
    return bool(np.all(np.asarray(low_a) <= np.asarray(high_b) + gap)
                and np.all(np.asarray(low_b) <= np.asarray(high_a) + gap))


@dataclass
class SimScore:
    found: int
    total: int
    by_kind: dict  # kind -> [found, total]
    by_size: dict  # size class -> [found, total]
    missed: list  # names
    extra: int  # areas that match no planted change (false alarms)
    extra_at_edge: int = 0  # of those, how many lie where scan B's coverage ends
    depth_error: float = None  # metres, median over the found surface changes
    volume_error: float = None  # share, median over the found changes with a measured volume
    moves: list = None  # [recognised as a move, moved objects planted]

    def line(self):
        text = f"found {self.found} of {self.total}"
        kinds = [f"{KINDS[k]['label'].lower()} {f}/{t}" for k, (f, t) in self.by_kind.items()]
        if kinds:
            text += f" ({', '.join(kinds)})"
        text += f" · {self.extra} other area{'s' if self.extra != 1 else ''}"
        if self.extra and self.extra_at_edge:
            text += f" ({self.extra_at_edge} where scan B's coverage ends)"
        if self.moves and self.moves[1]:
            text += f" · {self.moves[0]} of {self.moves[1]} moved object{'s' if self.moves[1] != 1 else ''} " \
                    "recognised as a move"
        if self.depth_error is not None:
            text += f" · depth off by {self.depth_error * 100:.1f} cm"
        return text


def score_simulation(areas, changes, tolerance=None, spacing=0.05, gaps=None, moves=None):
    """Compare detected areas (in A's coordinates) with the planted changes.

    moves: what displaced.find_moves found (None: not looked for)."""
    recognised = [0, 0]
    by_kind, by_size, missed = {}, {}, []
    matched_areas = set()
    depth_errors, volume_errors = [], []
    found = 0
    for change in changes:
        low, high = np.asarray(change["low"]), np.asarray(change["high"])
        gap = tolerance if tolerance is not None else min(0.5, 0.15 * float(np.max(high - low)) + 2 * spacing)
        hits = [i for i, area in enumerate(areas) if _overlaps(area.low, area.high, low, high, gap)
                and getattr(area, "tag", "") != "False alarm"]
        kind = change["kind"]
        by_kind.setdefault(kind, [0, 0])[1] += 1
        by_size.setdefault(size_class(change), [0, 0])[1] += 1
        if change["change"] == "moved":
            recognised[1] += 1
            if moves and any(_move_matches(move, change, spacing) for move in moves):
                recognised[0] += 1
        if not hits:
            missed.append(change["name"])
            continue
        found += 1
        by_kind[kind][0] += 1
        by_size[size_class(change)][0] += 1
        matched_areas.update(hits)
        if change["change"] in ("added", "removed") and kind not in ("dropped", "debris", "missing"):
            peaks = [area.peak for area in (areas[i] for i in hits) if np.sign(area.peak) == np.sign(change["peak"])]
            if peaks:
                best = max(peaks, key=abs)
                depth_errors.append(abs(abs(best) - abs(change["peak"])))
        true_volume = change["volume_added"] + change["volume_removed"]
        measured = [areas[i] for i in hits if getattr(areas[i], "volume_added", None) is not None]
        if measured and true_volume > 1e-6 and change["change"] != "moved":
            value = sum((a.volume_added if change["change"] == "added" else a.volume_removed) for a in measured)
            volume_errors.append(abs(value - true_volume) / true_volume)
    extra_areas = [area for i, area in enumerate(areas)
                   if i not in matched_areas and getattr(area, "tag", "") != "False alarm"]
    at_edge = sum(1 for area in extra_areas if edge_of_coverage(area, gaps))
    return SimScore(found, len(changes), by_kind, by_size, missed, len(extra_areas), at_edge,
                    float(np.median(depth_errors)) if depth_errors else None,
                    float(np.median(volume_errors)) if volume_errors else None,
                    recognised if moves is not None else None)


def _move_matches(move, change, spacing):
    """A found move that took the planted object from about where it was to about where it went."""
    reach = max(0.5, 0.3 * float(np.linalg.norm(np.subtract(change["to"], change["from"])[:2])) + 4 * spacing)
    start = np.linalg.norm(np.asarray(move.old_center)[:2] - np.asarray(change["from"])[:2])
    end = np.linalg.norm(np.asarray(move.new_center)[:2] - np.asarray(change["to"])[:2])
    return start <= reach and end <= reach


# Many random versions in a row: how well does detection do on this scan?


@dataclass
class Benchmark:
    runs: int
    found: int
    total: int
    by_kind: dict
    by_size: dict
    extra_per_run: float
    edge_per_run: float  # of those, where B's coverage ends
    clean_runs: int  # runs without any area that matches nothing
    align_error: list  # metres per run (how far Align ended from the true position)
    seconds: float
    moves: list = field(default_factory=lambda: [0, 0])  # recognised as a move, moved objects planted

    def table(self):
        """Plain text: only counts and shares, no coordinates (safe to pass on)."""
        lines = [f"{self.runs} random versions · planted {self.total} changes · found {self.found} "
                 f"({self.found / max(self.total, 1):.0%})"]
        for key, (f, t) in sorted(self.by_kind.items(), key=lambda item: list(KINDS).index(item[0])):
            lines.append(f"  {KINDS[key]['label']:<20} {f:>3} of {t:<3} ({f / max(t, 1):.0%})")
        for name, _ in SIZE_CLASSES:
            if name in self.by_size:
                f, t = self.by_size[name]
                lines.append(f"  {name + ' changes':<20} {f:>3} of {t:<3} ({f / max(t, 1):.0%})")
        lines.append(f"Other areas (false alarms): {self.extra_per_run:.1f} per run, of which "
                     f"{self.edge_per_run:.1f} where scan B's coverage ends · {self.clean_runs} of {self.runs} "
                     "runs had none elsewhere")
        if self.moves[1]:
            lines.append(f"Moved objects recognised as a move: {self.moves[0]} of {self.moves[1]}")
        if self.align_error:
            lines.append(f"Alignment off by {np.median(self.align_error) * 100:.1f} cm (median), "
                         f"{np.max(self.align_error) * 100:.1f} cm at most")
        return "\n".join(lines)


def align_error(found_matrix, pose, points, sample=2000):
    """How far (metres, mean) the aligned scan B is from where it really belongs."""
    pick = points[np.linspace(0, len(points) - 1, min(sample, len(points))).astype(int)]
    misaligned = pick @ pose[:3, :3].T + pose[:3, 3]
    back = misaligned @ found_matrix[:3, :3].T + found_matrix[:3, 3]
    return float(np.mean(np.linalg.norm(back - pick, axis=1)))


def run_once(points_a, settings, site=None, detect=None, align=True, moves=True):
    """Simulate, align and detect once, like the app does: (Simulation, ChangeResult, SimScore,
    alignment error in metres or None). detect: options of detect_changes, plus "align" (options
    of align_scans)."""
    import open3d as o3d

    from change_detection import detect_changes

    sim = simulate(points_a, settings, site=site)
    cloud_a = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points_a))
    cloud_b = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(sim.points_b))
    matrix = np.linalg.inv(sim.pose)
    error = None
    if align:
        from viewer.pipeline import align_scans

        steps, _ = align_scans(cloud_b, cloud_a, **(detect or {}).get("align", {}))
        matrix = steps[-1].transformation
        unmoved = (sim.points_b - sim.pose[:3, 3]) @ np.linalg.inv(sim.pose[:3, :3]).T
        error = align_error(matrix, sim.pose, unmoved)
    cloud_b.transform(matrix)
    options = {k: v for k, v in (detect or {}).items() if k != "align"}
    result = detect_changes(cloud_a, cloud_b, **options)
    from volumes import measure_areas

    aligned = np.asarray(cloud_b.points)
    measure_areas(result, points_a, aligned)
    if moves:
        from displaced import find_moves

        result.moves = find_moves(result, points_a, aligned)
    score = score_simulation(result.areas, sim.changes, spacing=result.spacing, gaps=sim.gaps,
                             moves=getattr(result, "moves", None))
    return sim, result, score, error


def benchmark(points_a, settings, runs=10, detect=None, align=True, on_progress=None, should_stop=None):
    """Run several random versions (seeds settings.seed, +1, ...) and add up the scores."""
    import time

    start = time.time()
    site = analyse(points_a)
    totals = Benchmark(0, 0, 0, {}, {}, 0.0, 0.0, 0, [], 0.0)
    extras, edges = [], []
    for run in range(runs):
        if should_stop and should_stop():
            break
        if on_progress:
            on_progress(run / runs, f"Version {run + 1} of {runs}")
        sim, _, score, error = run_once(points_a, replace(settings, seed=settings.seed + run), site, detect, align)
        totals.runs += 1
        totals.found += score.found
        totals.total += score.total
        for key, (f, t) in score.by_kind.items():
            slot = totals.by_kind.setdefault(key, [0, 0])
            slot[0] += f
            slot[1] += t
        for key, (f, t) in score.by_size.items():
            slot = totals.by_size.setdefault(key, [0, 0])
            slot[0] += f
            slot[1] += t
        if score.moves:
            totals.moves[0] += score.moves[0]
            totals.moves[1] += score.moves[1]
        extras.append(score.extra)
        edges.append(score.extra_at_edge)
        totals.clean_runs += score.extra == score.extra_at_edge
        if error is not None:
            totals.align_error.append(error)
    totals.extra_per_run = float(np.mean(extras)) if extras else 0.0
    totals.edge_per_run = float(np.mean(edges)) if edges else 0.0
    totals.seconds = time.time() - start
    if on_progress:
        on_progress(1.0, "Done")
    return totals

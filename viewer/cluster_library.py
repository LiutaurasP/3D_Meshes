import json
import sqlite3
import sys
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from string import hexdigits

import numpy as np
from PySide6.QtCore import QStandardPaths

from dc3dcd.inference.cluster_votes import summarize


LIBRARY = (Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
           if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1] / "dc3dcd" / "work") / "cluster-review"


class ClusterLibrary:
    def __init__(self, path=LIBRARY):
        self.path = path

    @contextmanager
    def connect(self):
        self.path.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path / "index.sqlite")
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute("""CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, model TEXT, checkpoint TEXT, pair TEXT, title TEXT,
                    whole INTEGER, defaults TEXT, counts TEXT, examples TEXT)""")
                db.execute("CREATE INDEX IF NOT EXISTS runs_model ON runs(model, pair, whole)")
                db.execute("""CREATE TABLE IF NOT EXISTS names (
                    model TEXT, cluster INTEGER, name TEXT, PRIMARY KEY (model, cluster))""")
                yield db
        finally:
            db.close()

    def add_run(self, report, source, title):
        data = report["library"]
        identity = (report["fingerprint"], data["pair"], data.get("layout"), report["whole"], title)
        run = sha256(json.dumps(identity).encode()).hexdigest()
        destination = self.path / run
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM runs WHERE id=?", (run,)).fetchone() and destination.is_dir():
                return run
            db.execute("DELETE FROM runs WHERE id=?", (run,))
            if destination.is_dir():
                destination.replace(source.with_name("previous-review"))
            source.replace(destination)
            db.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (run, report["fingerprint"], report["checkpoint"], data["pair"], title, report["whole"],
                        json.dumps(report["defaults"]), json.dumps(data["counts"]), json.dumps(data["examples"])))
        return run

    def models(self):
        if not (self.path / "index.sqlite").is_file():
            return []
        with self.connect() as db:
            rows = db.execute("SELECT model, checkpoint FROM runs GROUP BY model ORDER BY max(rowid) DESC")
            return [(row["model"], row["checkpoint"]) for row in rows]

    def catalog(self, model):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM runs WHERE model=? ORDER BY whole DESC, rowid DESC", (model,))
            counts, examples, defaults = {}, {}, []
            seen = set()
            for row in rows:
                defaults = json.loads(row["defaults"])
                for cluster, count in enumerate(json.loads(row["counts"])):
                    key = (row["pair"], cluster)
                    if count and key not in seen:
                        seen.add(key)
                        counts[cluster] = counts.get(cluster, 0) + count
                for cluster, number, filename in json.loads(row["examples"]):
                    examples.setdefault(cluster, []).append((row["id"], row["title"], number, filename))
            names = dict(db.execute("SELECT cluster, name FROM names WHERE model=?", (model,)))
        return counts, examples, defaults, names

    def set_name(self, model, cluster, name):
        with self.connect() as db:
            if name is None:
                db.execute("DELETE FROM names WHERE model=? AND cluster=?", (model, cluster))
            else:
                db.execute("INSERT OR REPLACE INTO names VALUES (?, ?, ?)", (model, cluster, name))

    def names_for_checkpoint(self, checkpoint):
        if not checkpoint or not (self.path / "index.sqlite").is_file():
            return {}
        with self.connect() as db:
            row = db.execute("SELECT model, defaults FROM runs WHERE checkpoint=? ORDER BY rowid DESC LIMIT 1",
                             (checkpoint,)).fetchone()
            if row is None:
                return {}
            overrides = dict(db.execute("SELECT cluster, name FROM names WHERE model=?", (row["model"],)))
            defaults = json.loads(row["defaults"])
        return {cluster: (overrides[cluster] or "Mixed") if cluster in overrides else (name or "Unchanged")
                for cluster, name in enumerate(defaults)}

    def area_example(self, run, index):
        if (isinstance(run, str) and len(run) in (32, 64) and all(ch in hexdigits for ch in run)
                and isinstance(index, int) and index >= 0):
            path = self.path / run / f"area-{index}.npz"
            if path.is_file():
                return path

    def refresh(self, result):
        if result is None or not (self.path / "index.sqlite").is_file():
            return
        runs = {}
        for area in result.areas:
            previous = area.dc3dcd_suggestion or {}
            ref = previous.get("review")
            if ref:
                runs.setdefault(ref[0], []).append((area, previous, ref[1]))
        if not runs:
            return
        with self.connect() as db:
            for run, areas in runs.items():
                row = db.execute("SELECT model, defaults FROM runs WHERE id=?", (run,)).fetchone()
                path = self.path / run / "votes.npz"
                if row is None or not path.is_file():
                    continue
                names = dict(db.execute("SELECT cluster, name FROM names WHERE model=?", (row["model"],)))
                defaults = json.loads(row["defaults"])
                mapping = [names.get(cluster, name) for cluster, name in enumerate(defaults)]
                with np.load(path, allow_pickle=False) as data:
                    for area, previous, index in areas:
                        suggestion = summarize(data[str(index)], previous["voxels"], previous["predicted_voxels"], mapping)
                        suggestion["review"] = previous["review"]
                        area.dc3dcd_suggestion = suggestion

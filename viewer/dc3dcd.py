import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4

import numpy as np
from PySide6.QtCore import QThread, QTimer, Signal

from viewer.cluster_library import LIBRARY, ClusterLibrary


ROOT = Path(__file__).resolve().parents[1]
RUN = "sonar-whole-direction-15"
IMAGE = "dc3dcd:sonar-paper"
PROCESS_OPTIONS = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def portable_model():
    for folder in (ROOT / "dc3dcd" / "work" / "models", ROOT / "dc3dcd" / "models",
                   Path(sys.executable).resolve().parent / "models"):
        path = folder / f"{RUN}.npz"
        if path.is_file():
            return path


class LabelWorker(QThread):
    progress = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, a, b, matrix, indices, whole=False):
        super().__init__()
        self.a = np.array(a.points, copy=True)
        self.b = np.array(b.points, copy=True)
        self.matrix = matrix.copy()
        self.indices = [area.copy() for area in indices]
        self.whole = whole
        self.temporary = None
        self.cancelled = Event()

    def run(self):
        try:
            force_docker = os.environ.get("SUBDRON_DC3DCD_BACKEND") == "docker"
            portable = None if force_docker else portable_model()
            model = ROOT / "dc3dcd" / "work" / "runs" / RUN
            if portable is None:
                docker = shutil.which("docker")
                complete = all((model / name).is_file() for name in
                               ("SiamEncFusionSkipKPConv_DC.pt", "resolved-config.yaml", "metrics-gated.json"))
                if force_docker and not (docker and complete):
                    raise RuntimeError("The GPU runtime needs Docker and the saved DC3DCD training checkpoint.")
                if not (docker and complete):
                    raise RuntimeError(f"Place {RUN}.npz in dc3dcd/work/models or the app's models folder.")

            scratch = LIBRARY.parent / "jobs" if getattr(sys, "frozen", False) else ROOT / ".scratch"
            scratch.mkdir(exist_ok=True, parents=True)
            self.progress.emit("Preparing the aligned scans")
            self.temporary = TemporaryDirectory(prefix="dc3dcd-", dir=scratch)
            job = Path(self.temporary.name)
            np.save(job / "scan_a.npy", self.a)
            matrix = self.matrix
            np.save(job / "scan_b.npy", self.b @ matrix[:3, :3].T + matrix[:3, 3])
            self.a = self.b = None
            offsets = np.cumsum([0, *(len(part) for part in self.indices)], dtype=np.int64)
            indices = np.concatenate(self.indices) if self.indices else np.empty(0, dtype=np.int64)
            np.savez(job / "areas.npz", indices=indices, offsets=offsets)
            if self.cancelled.is_set():
                return
            if portable is not None:
                self._run_local(portable, job)
            else:
                self._run_container(docker, model, job)
            if not self.cancelled.is_set():
                report = json.loads((job / "suggestions.json").read_text(encoding="utf-8"))
                report["runtime"] = "locally" if portable is not None else "in Docker"
                self.done.emit(report)
        except Exception as error:
            if not self.cancelled.is_set():
                self.failed.emit(str(error))

    def _run_local(self, model, job):
        frozen = getattr(sys, "frozen", False)
        executable = [sys.executable, "--dc3dcd-worker"] if frozen else [
            sys.executable, "-B", "-m", "dc3dcd.inference.job",
        ]
        command = [*executable, str(job), str(model), *(["--whole"] if self.whole else [])]
        working_directory = Path(sys.executable).parent if frozen else ROOT
        self.progress.emit("Starting local DC3DCD")
        status = job / "progress.txt"
        with (job / "local.log").open("wb") as log:
            process = subprocess.Popen(command, cwd=working_directory, stdout=log, stderr=subprocess.STDOUT,
                                       **PROCESS_OPTIONS)
            try:
                seen = 0
                while process.poll() is None and not self.cancelled.wait(0.2):
                    if status.is_file():
                        lines = status.read_text(encoding="utf-8", errors="replace").splitlines()
                        for line in lines[seen:]:
                            self.progress.emit(line)
                        seen = len(lines)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        if process.returncode and not self.cancelled.is_set():
            error = job / "error.txt"
            lines = (error if error.is_file() else job / "local.log").read_text(
                encoding="utf-8", errors="replace").strip().splitlines()
            raise RuntimeError(lines[-1] if lines else "The standalone DC3DCD worker exited with an error.")

    def _run_container(self, docker, model, job):
        name = f"subdron-dc3dcd-{uuid4().hex}"
        command = [
            docker, "create", "--pull=never", "--network", "none", "--gpus", "all", "--name", name,
            "-v", f"{ROOT}:/project:ro", "-v", f"{model}:/models/{RUN}:ro", "-v", f"{job}:/job",
            "-e", "PYTHONPATH=/dc3dcd:/project", "-e", "OPENBLAS_NUM_THREADS=4",
            "--entrypoint", "python", IMAGE, "-B", "/project/dc3dcd/inference/docker_model.py", "/job",
            f"/models/{RUN}",
        ]
        if self.whole:
            command.append("--whole")
        process = None
        log_path = job / "docker.log"
        try:
            self.progress.emit("Starting DC3DCD in Docker")
            created = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=30,
                                     **PROCESS_OPTIONS)
            if created.returncode:
                raise RuntimeError(created.stderr.strip() or "Docker could not start the DC3DCD container.")
            if self.cancelled.is_set():
                return

            with log_path.open("wb") as log:
                process = subprocess.Popen([docker, "start", "-a", name], stdout=log, stderr=subprocess.STDOUT,
                                           **PROCESS_OPTIONS)
                seen = 0
                while process.poll() is None and not self.cancelled.wait(0.2):
                    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    for line in lines[seen:]:
                        if line.startswith(("Preparing ", "Running DC3DCD")):
                            self.progress.emit(line)
                    seen = len(lines)

            if process.returncode not in (0, None) and not self.cancelled.is_set():
                lines = log_path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
                raise RuntimeError(lines[-1] if lines else "The DC3DCD container exited with an error.")
        finally:
            try:
                subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=15, **PROCESS_OPTIONS)
            finally:
                if process is not None and process.poll() is None:
                    process.kill()
                    process.wait()


class DC3DCDMixin:
    def _dc3dcd_setup(self):
        self._dc3dcd_worker = None
        self._dc3dcd_job = None
        self._dc3dcd_closing = False
        self.cluster_library = ClusterLibrary()

    def _comparison_key(self):
        a = self.clouds.get(self.target_name)
        b = self.clouds.get(self.source_name)
        matrix = self.scene.matrices.get(self.source_name)
        if a is None or b is None or matrix is None:
            return None
        return (self.series_pair, id(a), id(b), len(a.points), len(b.points),
                matrix.tobytes())

    def _dc3dcd_key(self):
        result = self.change_result
        members = tuple((id(area), id(area.index_b)) for area in result.areas) if result is not None else ()
        return self._comparison_key(), id(result), members

    def _update_dc3dcd(self):
        if self._dc3dcd_worker is not None:
            if self._dc3dcd_key() != self._dc3dcd_job:
                self.cancel_dc3dcd()
            return
        result = self.change_result
        ready = bool(result and result.areas and self.sidebar.detect_button.isEnabled())
        self.sidebar.set_dc3dcd_state(ready)
        self.sidebar.clusters_panel.scan.setEnabled(bool(self._comparison_key()) and self.is_aligned()
                                                    and self.sidebar.detect_button.isEnabled())
        self.sidebar.clusters_panel.cancel.hide()

    def label_changes_dc3dcd(self):
        result = self.change_result
        if not result or not result.areas or self._dc3dcd_worker is not None:
            return
        if not self.sidebar.detect_button.isEnabled() or self._large_busy():
            self.notify("Wait for the current measurement to finish", kind="info")
            return

        self._start_dc3dcd([area.index_b for area in result.areas], whole=False)

    def scan_clusters(self):
        if self._dc3dcd_worker is not None or not self.is_aligned():
            return
        if not self.sidebar.detect_button.isEnabled() or self._large_busy():
            self.notify("Wait for the current measurement to finish", kind="info")
            return
        self._start_dc3dcd([], whole=True)

    def _start_dc3dcd(self, indices, whole):
        self._dc3dcd_job = self._dc3dcd_key()
        worker = LabelWorker(self.clouds[self.target_name], self.clouds[self.source_name],
                             self.scene.matrices[self.source_name], indices, whole)
        self._dc3dcd_worker = worker
        worker.progress.connect(self._dc3dcd_progress)
        worker.done.connect(self._dc3dcd_done)
        worker.failed.connect(self._dc3dcd_failed)
        worker.finished.connect(self._dc3dcd_finished)
        self.sidebar.set_dc3dcd_state(False, running=True)
        panel = self.sidebar.clusters_panel
        panel.scan.setEnabled(False)
        panel.cancel.setEnabled(True)
        panel.cancel.show()
        worker.start()

    def cancel_dc3dcd(self):
        worker = self._dc3dcd_worker
        if worker is not None and not worker.cancelled.is_set():
            worker.cancelled.set()
            self.sidebar.set_dc3dcd_state(False, running=True, cancelling=True)
            self.sidebar.set_dc3dcd_progress("Cancelling DC3DCD…")
            self.sidebar.clusters_panel.cancel.setEnabled(False)
            self.sidebar.clusters_panel.progress.setText("Cancelling DC3DCD…")

    def _dc3dcd_progress(self, message):
        if self._dc3dcd_worker is not None and not self._dc3dcd_worker.cancelled.is_set():
            self.sidebar.set_dc3dcd_progress(message)
            self.sidebar.clusters_panel.progress.setText(message)

    def _dc3dcd_done(self, report):
        if self._dc3dcd_worker.cancelled.is_set() or self._dc3dcd_key() != self._dc3dcd_job:
            return

        if report["library"]:
            scope = "detail section" if self.in_large_detail() else "overview" if self.overview_shown() else "pair"
            title = f"{self.inspections.title} · {scope}"
            source = Path(self._dc3dcd_worker.temporary.name) / "review"
            try:
                run = self.cluster_library.add_run(report, source, title)
            except (OSError, sqlite3.Error) as error:
                self._dc3dcd_failed(str(error))
                return
            for index, suggestion in enumerate(report["areas"]):
                suggestion["review"] = [run, index]
            self.sidebar.clusters_panel.reload(report["checkpoint"])
        if report["whole"]:
            count = sum(value > 0 for value in report["library"]["counts"])
            self.notify(f"Found {count} clusters", title, "success")
            return

        result = self.change_result
        suggestions = report["areas"]
        if len(suggestions) != len(result.areas):
            self._dc3dcd_failed("The DC3DCD output does not match the detected areas.")
            return
        old_suggestions = [area.dc3dcd_suggestion for area in result.areas]
        old_checkpoint = result.dc3dcd_checkpoint
        detail_key = self._large_dc3dcd_key(result)
        detail_suggestions = self._large_dc3dcd

        def put(checkpoint, values):
            result.dc3dcd_checkpoint = checkpoint
            for area, suggestion in zip(result.areas, values):
                area.dc3dcd_suggestion = suggestion
            if detail_key is not None:
                if checkpoint is None:
                    detail_suggestions.pop(detail_key, None)
                else:
                    detail_suggestions[detail_key] = {"checkpoint": checkpoint, "areas": values}
            if self.change_result is result:
                self.refresh_cluster_names()

        put(report["checkpoint"], suggestions)
        self.history.push("Label changes with DC3DCD", lambda: put(report["checkpoint"], suggestions),
                          lambda: put(old_checkpoint, old_suggestions))
        count = sum(bool(area.dc3dcd_suggestion["name"]) for area in result.areas)
        linked = sum(bool(area.dc3dcd_suggestion["clusters"]) for area in result.areas)
        self.notify(f"DC3DCD suggested names for {count} of {len(suggestions)} areas",
                     f"{linked} linked to clusters · {report['elapsed_seconds']:.1f} s {report.get('runtime', '')}".strip(),
                    "success" if count else "info")

    def _dc3dcd_failed(self, message):
        self.notify("DC3DCD could not label this pair", message, "warning", seconds=8)

    def _dc3dcd_finished(self):
        if self._dc3dcd_worker.temporary is not None:
            self._dc3dcd_worker.temporary.cleanup()
        self._dc3dcd_worker.deleteLater()
        self._dc3dcd_worker = None
        self._dc3dcd_job = None
        self.sidebar.set_dc3dcd_progress("")
        self.sidebar.clusters_panel.progress.clear()
        self._update_dc3dcd()
        if self._dc3dcd_closing:
            self._dc3dcd_closing = False
            QTimer.singleShot(0, self.close)

    def refresh_cluster_names(self):
        result = self.change_result
        self.cluster_library.refresh(result)
        if result is not None:
            self._refresh_area_info(self.sidebar.areas_panel.current)
        self.sidebar.clusters_panel.set_result(result)

    def show_area_clusters(self, index):
        from viewer.sidebar import CLUSTERS_PAGE

        result = self.change_result
        if result is None or not 0 <= index < len(result.areas):
            return
        suggestion = result.areas[index].dc3dcd_suggestion
        if not suggestion or not suggestion["clusters"]:
            if self._dc3dcd_worker is not None:
                self.notify("DC3DCD is running", "Open the cluster after labelling finishes.")
            elif suggestion is None:
                self.notify("Label the detected areas first", "Settings → Change detection → Label changes with DC3DCD")
            else:
                self.notify("This area has no contributing clusters",
                            "DC3DCD needs later-scan points with model votes and enough displacement.")
            return
        self.sidebar.show_page(CLUSTERS_PAGE)
        self.sidebar.clusters_panel.open_area(index)

    def cluster_area_overlay(self, area):
        a = np.asarray(self.clouds[self.target_name].points)
        b = np.asarray(self.clouds[self.source_name].points)
        matrix = self.scene.matrices[self.source_name]
        points = []
        for cloud, indices in ((a, area.index_a), (b, area.index_b)):
            if len(indices) > 20_000:
                indices = indices[np.linspace(0, len(indices) - 1, 20_000, dtype=np.intp)]
            points.append(cloud[indices])
        points[1] = points[1] @ matrix[:3, :3].T + matrix[:3, 3]
        label = "M3C2" if self.change_result.method == "m3c2" else "Nearest surface"
        return (points, area.low.copy(), area.high.copy(), label, area.kind,
                (len(area.index_a), len(area.index_b)), self.settings.view.color_changes[:3])

    def area_cluster_names(self):
        result = self.change_result
        return self.cluster_library.names_for_checkpoint(result.dc3dcd_checkpoint) if result else {}

"""Generate Scan B in the window: a second survey of scan A with planted changes (simulate_changes.py).

The settings of scan B (simulation_json) are part of the scene, like the scene settings or the
files: undo, redo and projects rebuild scan B from scan A with the same settings and seed, which
always gives the same scan B. After Detect Changes the summary says how many of the planted
changes were found.

Scan B is made from scan A, so it is as confidential as scan A: the window's data folder rules
(the confidential mark, saving only inside the data folder) apply to it unchanged.
"""

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog

import data_folder
from viewer.animation import BenchmarkWorker

PART_COLORS = {0: (0.85, 0.72, 0.45), 1: (0.35, 0.55, 0.95), 2: (1.0, 0.55, 0.15), 3: (0.55, 0.55, 0.55)}


class SimulateMixin:
    def _simulate_setup(self):
        self.simulation_json = None  # settings of the scan B shown, made from scan A (None: B is a real scan)
        self.show_simulate_dialog = True  # tests switch the dialog off
        self._sim_last = None  # settings used last, the dialog starts from them
        self._sim_site = None  # (key of scan A, simulate_changes.Site): reading scan A takes a moment
        self._sim_preview = None
        self._bench_worker = None
        self._sim_dialog = None

    def simulation(self):
        return getattr(self.inspections, "simulation", None)

    def _sim_start_settings(self):
        from simulate_changes import PRESETS, SimSettings

        saved = self.simulation_json or self._sim_last
        return SimSettings.from_json(saved) if saved else PRESETS["harbour"]()

    def _can_generate_b(self):
        if self.series is not None:
            self.notify("Not for a scan series", "Open one scan or two scans first", "warning")
            return False
        if self.inspections.large is not None:
            self.notify("Not for scans opened as an overview",
                        "Import the scan with every point, or thinned, to make a scan B from it", "warning", seconds=8)
            return False
        return True

    def _site_of_a(self):
        from simulate_changes import analyse

        cloud = self.clouds[self.target_name]
        key = (id(cloud), len(cloud.points))
        if self._sim_site is None or self._sim_site[0] != key:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self._sim_site = (key, analyse(np.asarray(cloud.points)))
            finally:
                QApplication.restoreOverrideCursor()
        return self._sim_site[1]

    # Menu and panel actions

    def generate_scan_b(self, settings=None):
        """Scan B from the scan A shown. settings (SimSettings) skips the dialog. False when cancelled."""
        if not self._can_generate_b():
            return False
        if settings is None:
            if not self.show_simulate_dialog:
                settings = self._sim_start_settings()
            else:
                from viewer.simulate_dialog import SimulateDialog

                site = self._site_of_a()
                dialog = SimulateDialog(self._sim_start_settings(), site.summary(), on_preview=self._preview_parts,
                                        on_benchmark=self._start_benchmark, parent=self)
                self._sim_dialog = dialog
                accepted = dialog.exec()
                self._stop_benchmark()
                self._sim_dialog = None
                if not accepted:
                    return False
                settings = dialog.settings()
        before = {**self._applied_scene, "pose": self.pose_state()}
        if self.loaded_files:
            first = self.loaded_files[0]
            self.loaded_files = (first, first)  # B is made from A: the file of B is not needed any more
            if self.import_options:
                self.import_options = {name: self.import_options.get("Scan A") for name in ("Scan A", "Scan B")}
        self.simulation_json = settings.to_json()
        self._sim_last = self.simulation_json
        after = self._scene_state(pose=None)
        self._applied_scene = after
        self.history.push("Generate Scan B", lambda: self._restore_scene(after), lambda: self._restore_scene(before))
        self._start_scene_worker("Generating scan B...")
        return True

    def open_one_scan_and_generate_b(self, path=None, settings=None):
        """Open one scan file as scan A and make scan B from it. False when cancelled."""
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "The scan to make a scan B from (scan A)",
                                                  str(data_folder.folder() or ""), self._scan_file_filter())
            if not path:
                return False
        options = self._ask_one_import_options(path)
        if options is None:
            return False
        if options["Scan A"] is not None and options["Scan A"].mode == "overview":
            self.notify("Not as an overview", "Scan B needs every point or a thinned scan: choose one of those "
                        "in the Size card", "warning", seconds=8)
            return False
        if settings is None:
            if self.show_simulate_dialog:
                from viewer.simulate_dialog import SimulateDialog

                dialog = SimulateDialog(self._sim_start_settings(), None, parent=self)
                if not dialog.exec():
                    return False
                settings = dialog.settings()
            else:
                settings = self._sim_start_settings()
        self._sim_last = settings.to_json()
        self.open_scan_files(path, path, options, simulate=settings.to_json(), text="Generate Scan B")
        return True

    def _ask_one_import_options(self, path):
        from viewer.import_dialog import ImportDialog, default_options

        if not self.show_import_dialog:
            options = default_options({"Scan A": path})
        else:
            dialog = ImportDialog({"Scan A": path}, self)
            if not dialog.exec():
                return None
            options = dialog.options()
        if not isinstance(options, dict):
            options = {"Scan A": options}
        options["Scan B"] = options.get("Scan A")
        return options

    @staticmethod
    def _scan_file_filter():
        from viewer.window import SCAN_FILES

        return SCAN_FILES

    # What was found in scan A: seabed, walls, objects (a check before planting)

    def _preview_parts(self, show):
        plotter = self.scene.plotter
        if self._sim_preview is not None:
            plotter.remove_actor(self._sim_preview, render=False)
            self._sim_preview = None
        if show:
            site = self._site_of_a()
            colors = np.array([PART_COLORS[int(label)] for label in range(4)])[site.labels]
            self._sim_preview = plotter.add_points(site.points, scalars=(colors * 255).astype(np.uint8), rgb=True,
                                                   point_size=self.scene._screen_point_size(), reset_camera=False,
                                                   pickable=False, name="simulate_parts")
        for name in self.clouds:
            if name in self.scene.actors:
                self.scene.actors[name].SetVisibility(self.scene.is_visible(name) and not show)
        plotter.render()

    # Many random versions

    def _start_benchmark(self, settings, runs):
        self._stop_benchmark()
        self.sidebar.read_data_settings(self.settings.data)
        data = self.settings.data
        detect = {
            "threshold": None if data.auto_threshold else data.change_threshold,
            "min_area_points": data.min_area_points,
            "skip_uncovered": data.skip_uncovered,
            "align": {"max_distance": data.max_correspondence_distance, "max_iterations": data.max_iterations,
                      "max_points": data.max_icp_points, "method": data.icp_method},
        }
        points = np.asarray(self.clouds[self.target_name].points).copy()
        worker = BenchmarkWorker(points, settings, runs, detect)
        dialog = self._sim_dialog

        def done(result):
            if dialog is not None:
                dialog.show_benchmark_result(f"{result.table()}\n({result.seconds:.0f} s)")

        def failed(message):
            if dialog is not None:
                dialog.show_benchmark_result(f"Stopped: {message}")

        if dialog is not None:
            worker.progress.connect(dialog.show_benchmark_progress)
        worker.done.connect(done)
        worker.failed.connect(failed)
        self._bench_worker = worker
        worker.start()

    def _stop_benchmark(self):
        worker = self._bench_worker
        if worker is not None and worker.isRunning():
            worker.requestInterruption()
            worker.wait()
        self._bench_worker = None

    def _restore_simulation(self, inspections, scans):
        """A project with a simulated scan B: make it again from scan A (the same settings and seed
        give the same scan B), so the planted changes are known again."""
        from viewer.pipeline import simulated_inspections

        try:
            simulated = simulated_inspections(inspections, self.simulation_json)
        except Exception as error:  # an older or damaged project: keep the scans as they were saved
            inspections.notes.append(f"Scan B was simulated, but could not be made again: {error}")
            self.simulation_json = None
            return inspections
        saved_b = (scans or {}).get("Scan B")
        if saved_b is not None and len(saved_b) != len(simulated.clouds["Scan B"].points):
            inspections.notes.append("Scan B was simulated and changed afterwards: the planted changes can't be "
                                     "shown for it")
            self.simulation_json = None
            return inspections
        if scans:
            simulated.title = inspections.title
        return simulated

    # Results

    def _simulation_ready(self, inspections):
        """Scene card text once a scan B was made."""
        sim = getattr(inspections, "simulation", None)
        if sim is None:
            return
        if self.loaded_files:
            from viewer.sidebar import FROM_FILES

            picker = self.sidebar.scene_picker
            picker.blockSignals(True)
            picker.setCurrentIndex(picker.findData(FROM_FILES))  # scan A came from a file, not an example
            picker.blockSignals(False)
            self.sidebar._previous_scene = picker.currentIndex()
        listed = ", ".join(change["name"].lower() for change in sim.changes) or "nothing"
        text = (f"<b>{inspections.title}</b><br>Scan B is simulated from scan A ({sim.title()}): {listed}.")
        if sim.skipped:
            text += "<br>Not planted: " + "; ".join(sim.skipped)
        text += "<br>Align, then Detect Changes: the summary says how many of them were found."
        self.sidebar.scene_info.setText(text)

    def _simulation_summary(self, result):
        """Lines for the change summary: how many of the planted changes were found ("" without)."""
        from simulate_changes import KINDS, score_simulation

        sim = self.simulation()
        if sim is None:
            return ""
        if not sim.changes:
            text = "<br><b>No changes were planted</b>"
            extra = [a for a in result.areas if a.tag != "False alarm"]
            if extra:
                text += f": all {len(extra)} area{'s' if len(extra) != 1 else ''} are false alarms"
            return text
        moves = getattr(result, "moves", None) if self.settings.data.find_moves else None
        score = score_simulation(result.areas, sim.changes, spacing=result.spacing, gaps=sim.gaps, moves=moves)
        text = f"<br><b>Planted changes: found {score.found} of {score.total}</b>"
        kinds = [f"{KINDS[k]['label'].lower()} {f}/{t}" for k, (f, t) in score.by_kind.items()]
        text += f" ({', '.join(kinds)})"
        if score.missed:
            peaks = {c["name"]: c["peak"] for c in sim.changes}
            text += "<br>Not found: " + ", ".join(f"{name.lower()} ({abs(peaks[name]) * 100:.0f} cm)"
                                                    for name in score.missed)
        text += f"<br>Other areas: {score.extra}"
        if score.extra_at_edge:
            text += f" ({score.extra_at_edge} where scan B's coverage ends)"
        if score.moves and score.moves[1]:
            text += f" · moved objects recognised: {score.moves[0]} of {score.moves[1]}"
        if score.depth_error is not None:
            text += f"<br>Depth or height off by {score.depth_error * 100:.1f} cm (median)"
        if score.volume_error is not None:
            text += f", volume off by {score.volume_error:.0%}"
        return text

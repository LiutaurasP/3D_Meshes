"""The Generate Scan B dialog: which changes to plant into a copy of scan A, and how the second
survey differs from the first (simulate_changes.py).

Everything is a setting with a sensible preset. The same settings and seed always give the same
scan B, so a result can be looked at again later.
"""

from dataclasses import replace

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel,
                               QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget)

from simulate_changes import KINDS, PRESET_NAMES, PRESETS, KindSettings, SimSettings, SurveySettings, describe_site
from viewer import style
from viewer.dialogs import styled
from viewer.widgets import Card, Form, button, guard_wheel, hint, spin, thin_progress


class SimulateDialog(QDialog):
    """settings: SimSettings to start from. site: simulate_changes.Site.summary() of scan A (or None).
    on_preview(show): show or hide what was found in scan A (seabed, walls, objects) in the 3D view.
    on_benchmark(settings, runs): start a benchmark; the window calls show_benchmark_* back."""

    def __init__(self, settings=None, site=None, on_preview=None, on_benchmark=None, parent=None):
        super().__init__(parent)
        styled(self)
        self.setWindowTitle("Generate Scan B")
        self.setMinimumWidth(720)
        self.on_preview = on_preview
        self.on_benchmark = on_benchmark
        self._loading = False
        settings = settings or PRESETS["harbour"]()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(12)
        intro = hint("Makes a later scan from scan A: the same place surveyed again, with changes planted into "
                     "it that are known exactly. After Align and Detect Changes the app says how many of them "
                     "it found. Scan B is made from scan A, so if scan A is confidential, scan B is too.")
        outer.addWidget(intro)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        layout.addWidget(self._general_card(site))
        layout.addWidget(self._changes_card())
        layout.addWidget(self._survey_card())
        if on_benchmark is not None:
            layout.addWidget(self._benchmark_card())
        layout.addStretch()
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Generate Scan B")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.resize(780, 860)
        self.load(settings)

    # Cards

    def _general_card(self, site):
        card = Card("Scan B")
        if site is not None:
            card.add(hint(f"<b>Scan A:</b> {describe_site(site)}"))
            if self.on_preview is not None:
                self.preview = QCheckBox("Show what was found in scan A (seabed, walls, objects)")
                self.preview.setToolTip("Colours scan A in the 3D view: seabed sand, walls blue, objects orange, "
                                        "the rest grey. Changes are planted where they belong, so check this "
                                        "looks right")
                self.preview.toggled.connect(lambda show: self.on_preview(show))
                card.add(self.preview)
        form = Form()
        self.preset = guard_wheel(QComboBox())
        for key, name in PRESET_NAMES.items():
            self.preset.addItem(name, key)
        self.preset.currentIndexChanged.connect(self._preset_picked)
        form.row("Preset", self.preset, "A starting point; change anything below and it becomes Custom")
        seed_row = QHBoxLayout()
        self.seed = spin(0, 99_999, 1, 1)
        self.seed.setToolTip("Each number gives a different random scan B with the same settings")
        seed_row.addWidget(self.seed, 1)
        dice = button("Random", tooltip="Pick another random version")
        dice.clicked.connect(lambda: self.seed.setValue(int(np.random.default_rng().integers(0, 99_999))))
        seed_row.addWidget(dice)
        form.row("Variation", seed_row, "The same number always gives the same scan B")
        self.strength = form.row("Strength", spin(0.1, 5.0, 1.0, 0.1, decimals=2, suffix=" ×"),
                                 "All depths and heights below times this")
        self.gap = form.row("Space between", spin(0.0, 20.0, 1.0, 0.5, decimals=1, suffix=" m"),
                            "At least this much room between two planted changes")
        card.add(form)
        return card

    def _changes_card(self):
        card = Card("Changes to plant")
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        for column, text in enumerate(("", "Count", "Size from", "to", "Amount from", "to", "")):
            label = QLabel(text)
            label.setObjectName("formLabel")
            grid.addWidget(label, 0, column)
        self.rows = {}
        for row, (key, info) in enumerate(KINDS.items(), start=1):
            enabled = QCheckBox(info["label"])
            enabled.setToolTip(info["tip"])
            count = spin(0, 50, 1, 1)
            size_low = spin(0.05, 200.0, 1.0, 0.1, decimals=2, suffix=" m")
            size_high = spin(0.05, 200.0, 3.0, 0.1, decimals=2, suffix=" m")
            for box in (size_low, size_high):
                box.setToolTip(info["size"])
            amount_low = spin(0.0, 20.0, 0.1, 0.01, decimals=2, suffix=" m")
            amount_high = spin(0.0, 20.0, 0.3, 0.01, decimals=2, suffix=" m")
            for box in (amount_low, amount_high):
                box.setToolTip(info["amount"] or "")
                box.setEnabled(info["amount"] is not None)
            extra = None
            if info.get("extra"):
                unit = info.get("extra_unit", "")
                extra = spin(0.0, 360.0 if unit == "°" else 100.0, 0.0, 1.0, decimals=0,
                             suffix=f" {unit}" if unit else "")
                extra.setToolTip(info["extra"])
            widgets = [enabled, count, size_low, size_high, amount_low, amount_high]
            for column, widget in enumerate(widgets):
                grid.addWidget(widget, row, column)
            if extra is not None:
                holder = QHBoxLayout()
                small = QLabel(info["extra"])
                small.setObjectName("formLabel")
                holder.addWidget(small)
                holder.addWidget(extra)
                grid.addLayout(holder, row, 6)
            self.rows[key] = (enabled, count, size_low, size_high, amount_low, amount_high, extra)
            enabled.toggled.connect(lambda on, k=key: self._row_enabled(k, on))
            for widget in widgets[1:] + ([extra] if extra else []):
                widget.valueChanged.connect(self._edited)
            enabled.toggled.connect(self._edited)
        grid.setColumnStretch(0, 1)
        card.add(grid)
        card.add(hint("Size: length or width of the change (for objects that are already there: which sizes "
                      "may go missing or be moved). Amount: depth, height or thickness; for moved objects how "
                      "far. Changes that have nowhere to go in this scan (dents without a wall) are left out "
                      "and listed after generating."))
        return card

    def _survey_card(self):
        card = Card("Survey differences (not changes)", expanded=False)
        card.add(hint("A second survey is never the same as the first, even where nothing changed. None of "
                      "this should be found as a change: what is found here counts as a false alarm."))
        form = Form()
        self.resurvey = QCheckBox("New points with new noise on the same surface")
        self.resurvey.setToolTip("Off: scan B keeps scan A's points exactly (much easier than a real survey)")
        form.row("Survey again", self.resurvey)
        noise_row = QHBoxLayout()
        self.noise_auto = QCheckBox("Like scan A")
        self.noise = spin(0.0, 50.0, 1.0, 0.1, decimals=1, suffix=" cm")
        self.noise_auto.toggled.connect(lambda on: self.noise.setEnabled(not on))
        noise_row.addWidget(self.noise_auto)
        noise_row.addWidget(self.noise, 1)
        form.row("Noise of B", noise_row, "Measurement noise of scan B (1 sigma)")
        self.keep = form.row("Points", spin(5, 100, 90, 5, suffix=" % of A"), "How many points B has compared with A")
        self.stripes = QCheckBox("Ping stripes")
        form.row("Pattern", self.stripes, "The stripy density pattern of the sonar pings")
        self.strays = form.row("Stray points", spin(0.0, 5.0, 0.1, 0.05, decimals=2, suffix=" %"),
                               "Echoes in the water (fish, bubbles)")
        self.cut_end = form.row("Not covered", spin(0, 40, 0, 1, suffix=" % at one end"),
                                "B's survey stops earlier at one end of the scan")
        holes_row = QHBoxLayout()
        self.holes = spin(0, 20, 0, 1, suffix=" gaps")
        self.hole_size = spin(0.1, 50.0, 2.0, 0.5, decimals=1, suffix=" m wide")
        holes_row.addWidget(self.holes)
        holes_row.addWidget(self.hole_size)
        form.row("Gaps", holes_row, "Places B's survey missed")
        self.rotation = form.row("Turned by", spin(0.0, 30.0, 3.0, 0.5, decimals=1, suffix=" °"),
                                 "B starts turned by about this much, so Align has work to do")
        self.shift = form.row("Moved by", spin(0.0, 50.0, 0.3, 0.1, decimals=2, suffix=" m"),
                              "B starts moved by about this much")
        self.max_move = form.row("At most", spin(0.0, 100.0, 1.0, 0.1, decimals=1, suffix=" m off"),
                                 "No point of scan B starts further off than this: on a big scan a small turn "
                                 "moves the far ends by metres, unlike two surveys of the same place")
        self.drift = form.row("Position drift", spin(0.0, 50.0, 0.0, 0.5, decimals=1, suffix=" cm"),
                              "A slow wobble of B's position along the scan, like navigation drift. "
                              "Alignment can't remove it")
        card.add(form)
        for widget in (self.noise, self.keep, self.strays, self.cut_end, self.holes, self.hole_size,
                       self.rotation, self.shift, self.max_move, self.drift):
            widget.valueChanged.connect(self._edited)
        for box in (self.resurvey, self.noise_auto, self.stripes):
            box.toggled.connect(self._edited)
        for box in (self.seed, self.strength, self.gap):
            box.valueChanged.connect(self._edited)
        return card

    def _benchmark_card(self):
        card = Card("Test on many versions", expanded=False)
        card.add(hint("Makes several random scans B with these settings, then aligns and compares each one like "
                      "the app does, with the current alignment and detection settings. The result is only "
                      "counts and shares, no positions."))
        row = QHBoxLayout()
        self.runs = spin(1, 200, 10, 1, suffix=" versions")
        row.addWidget(self.runs)
        self.run_button = button("Run", tooltip="Takes a few seconds per version for small scans")
        self.run_button.clicked.connect(self._run_benchmark)
        row.addWidget(self.run_button)
        self.copy_button = button("Copy", tooltip="Copy the result as text")
        self.copy_button.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.result.toPlainText()))
        self.copy_button.setEnabled(False)
        row.addWidget(self.copy_button)
        row.addStretch()
        card.add(row)
        self.progress = card.add(thin_progress())
        self.progress.setRange(0, 1000)
        self.progress.hide()
        self.result = QPlainTextEdit()
        self.result.setReadOnly(True)
        self.result.setMinimumHeight(150)
        self.result.setPlaceholderText("Results appear here")
        self.result.setStyleSheet(f"font-family: Menlo, Consolas, monospace; color: {style.TEXT};")
        card.add(self.result)
        return card

    # Settings in and out

    def load(self, settings):
        self._loading = True
        try:
            index = self.preset.findData(settings.preset)
            self.preset.setCurrentIndex(index if index >= 0 else self.preset.findData("custom"))
            self.seed.setValue(settings.seed)
            self.strength.setValue(settings.strength)
            self.gap.setValue(settings.gap)
            for key, (enabled, count, size_low, size_high, amount_low, amount_high, extra) in self.rows.items():
                kind = settings.kinds.get(key, KindSettings())
                enabled.setChecked(kind.enabled)
                count.setValue(int(kind.count))
                size_low.setValue(kind.size[0])
                size_high.setValue(kind.size[1])
                amount_low.setValue(kind.amount[0])
                amount_high.setValue(kind.amount[1])
                if extra is not None:
                    extra.setValue(kind.extra)
                self._row_enabled(key, kind.enabled)
            survey = settings.survey
            self.resurvey.setChecked(survey.resurvey)
            self.noise_auto.setChecked(survey.noise is None)
            self.noise.setValue((survey.noise or 0.01) * 100)
            self.noise.setEnabled(survey.noise is not None)
            self.keep.setValue(int(round(survey.keep * 100)))
            self.stripes.setChecked(survey.stripes)
            self.strays.setValue(survey.strays * 100)
            self.cut_end.setValue(int(round(survey.cut_end * 100)))
            self.holes.setValue(int(survey.holes))
            self.hole_size.setValue(survey.hole_size)
            self.rotation.setValue(survey.rotation)
            self.shift.setValue(survey.shift)
            self.max_move.setValue(survey.max_move)
            self.drift.setValue(survey.drift * 100)
        finally:
            self._loading = False

    def settings(self):
        kinds = {}
        for key, (enabled, count, size_low, size_high, amount_low, amount_high, extra) in self.rows.items():
            kinds[key] = KindSettings(enabled.isChecked(), count.value(),
                                      tuple(sorted((size_low.value(), size_high.value()))),
                                      tuple(sorted((amount_low.value(), amount_high.value()))),
                                      extra.value() if extra is not None else 0.0)
        survey = SurveySettings(
            resurvey=self.resurvey.isChecked(), noise=None if self.noise_auto.isChecked() else self.noise.value() / 100,
            keep=self.keep.value() / 100, stripes=self.stripes.isChecked(), strays=self.strays.value() / 100,
            cut_end=self.cut_end.value() / 100, holes=self.holes.value(), hole_size=self.hole_size.value(),
            rotation=self.rotation.value(), shift=self.shift.value(), max_move=self.max_move.value(),
            drift=self.drift.value() / 100)
        return SimSettings(kinds, survey, self.strength.value(), self.seed.value(), self.gap.value(),
                           self.preset.currentData())

    def _row_enabled(self, key, on):
        enabled, *rest = self.rows[key]
        for widget in rest:
            if widget is not None:
                widget.setEnabled(on)
        if on and KINDS[key]["amount"] is None:
            rest[3].setEnabled(False)
            rest[4].setEnabled(False)

    def _preset_picked(self, index):
        key = self.preset.itemData(index)
        if self._loading or key == "custom":
            return
        settings = PRESETS[key]()
        current = self.settings()
        self.load(replace(settings, seed=current.seed, strength=current.strength, gap=current.gap))

    def _edited(self, *_):
        if self._loading:
            return
        self._loading = True
        self.preset.setCurrentIndex(self.preset.findData("custom"))
        self._loading = False

    # Benchmark

    def _run_benchmark(self):
        if self.on_benchmark is None:
            return
        self.run_button.setEnabled(False)
        self.progress.setValue(0)
        self.progress.show()
        self.result.setPlainText("")
        self.on_benchmark(self.settings(), self.runs.value())

    def show_benchmark_progress(self, fraction, text):
        self.progress.setValue(int(fraction * 1000))
        self.result.setPlainText(text)

    def show_benchmark_result(self, text):
        self.progress.hide()
        self.run_button.setEnabled(True)
        self.copy_button.setEnabled(bool(text))
        self.result.setPlainText(text)

    def done(self, result):
        if getattr(self, "preview", None) is not None and self.preview.isChecked():
            self.preview.setChecked(False)
        super().done(result)

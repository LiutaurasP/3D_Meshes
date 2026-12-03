import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)

from viewer.widgets import Card, ColorSwatch, Form, button, hint


PINK = (1.0, 99 / 255, 171 / 255, 1.0)


def fill_examples(widget, examples, row=0):
    widget.blockSignals(True)
    widget.clear()
    for title, path in examples:
        item = QListWidgetItem(title)
        item.setData(Qt.UserRole, str(path))
        item.setToolTip(title)
        widget.addItem(item)
    widget.setCurrentRow(row if examples else -1)
    widget.blockSignals(False)


class ClusterPreview(QDialog):
    def __init__(self, examples, row, cluster, title, parent, area_overlay=None):
        super().__init__(parent)
        from pyvistaqt import QtInteractor

        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(title)
        self.resize(1060, 660)
        self.cluster = cluster
        self.area_overlay = area_overlay
        self.examples = QListWidget()
        self.examples.setWordWrap(True)
        self.examples.setMinimumWidth(210)
        self.examples.setMaximumWidth(300)
        fill_examples(self.examples, examples, row)

        layout = QHBoxLayout(self)
        browser = QVBoxLayout()
        browser.addWidget(QLabel(f"Saved examples ({len(examples)})"))
        browser.addWidget(self.examples, 1)
        layout.addLayout(browser)

        right = QVBoxLayout()
        toolbar = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItems(["Both scans", "Before", "After"])
        toolbar.addWidget(self.mode)
        self.show_cluster = QCheckBox("Cluster points")
        self.show_cluster.setChecked(True)
        toolbar.addWidget(self.show_cluster)
        toolbar.addWidget(QLabel("Cluster color"))
        self.cluster_color = ColorSwatch(PINK, self._apply_cluster_color, "Cluster point color")
        self.cluster_color.setAccessibleName("Cluster point color")
        toolbar.addWidget(self.cluster_color)
        self.detect = button("Detect changes")
        toolbar.addWidget(self.detect)
        self.show_changes = QCheckBox("Changed points")
        self.show_changes.setChecked(True)
        toolbar.addWidget(self.show_changes)
        toolbar.addStretch()
        right.addLayout(toolbar)
        self.status = hint()
        self.status.setTextFormat(Qt.PlainText)
        right.addWidget(self.status)
        self.view = QtInteractor(self)
        self.view.set_background("#111b2d")
        right.addWidget(self.view.interactor, 1)
        layout.addLayout(right, 1)

        self.examples.currentRowChanged.connect(self._load)
        self.mode.currentIndexChanged.connect(self._visibility)
        self.show_cluster.toggled.connect(self._visibility)
        self.detect.clicked.connect(self._detect_changes)
        self.show_changes.toggled.connect(self._visibility)
        self.finished.connect(self.view.close)
        self._load()

    def _load(self, *_):
        self.view.clear()
        self.actors = []
        self.change_actors = []
        self.change_box = None
        self.points = None
        self.detect.setEnabled(False)
        self.detect.show()
        self.show_changes.setEnabled(False)
        item = self.examples.currentItem()
        if item is None:
            return
        try:
            with np.load(item.data(Qt.UserRole), allow_pickle=False) as data:
                a, b = data["a"], data["b"]
                members = data["clusters"] == self.cluster
        except (OSError, ValueError, KeyError) as error:
            self.status.setText(f"Could not open this example. {error}")
            self.view.render()
            return

        self.points = (a, b)
        self.actors = [self._points(a, "#57a9ed", 3), self._points(b, "#b5becd", 3),
                       self._points(b[members], self.cluster_color.rgba[:3], 6)]
        if self.area_overlay is not None and self.examples.currentRow() == 0:
            self._show_area_overlay()
        else:
            ready = min(len(a), len(b)) >= 11
            self.detect.setEnabled(ready)
            self.status.setText("" if ready else "Change detection needs more points in both saved scans.")
        self.view.add_axes()
        self.view.view_isometric()
        self.view.reset_camera()
        self._visibility()

    def _show_area_overlay(self):
        from pyvista import Box

        points, low, high, method, kind, counts, color = self.area_overlay
        self.change_actors = [self._points(side, color, 5) for side in points]
        pad = 0.05 * max(float(np.max(high - low)), 0.2)
        bounds = np.column_stack((low - pad, high + pad)).ravel()
        self.change_box = self.view.add_mesh(Box(bounds=bounds).outline(), color=color,
                                             line_width=2, reset_camera=False)
        self.detect.hide()
        self.show_changes.setEnabled(True)
        self.status.setText(f"{method} · {kind.capitalize()} · {counts[0]:,} before and "
                            f"{counts[1]:,} after change points · Cluster points are from the after scan")

    def _apply_cluster_color(self, rgba):
        if self.actors and self.actors[2] is not None:
            self.actors[2].GetProperty().SetColor(*rgba[:3])
            self.view.render()

    def _points(self, points, color, size):
        return self.view.add_points(points, color=color, point_size=size) if len(points) else None

    def _detect_changes(self):
        from change_detection import detect_changes
        from viewer.large_view import to_cloud

        try:
            result = detect_changes(*(to_cloud(points) for points in self.points))
        except (ValueError, RuntimeError) as error:
            self.status.setText(f"Could not detect changes in this example. {error}")
            return
        for actor in self.change_actors:
            if actor is not None:
                self.view.remove_actor(actor, reset_camera=False, render=False)
        self.change_actors = [self._points(points[mask], "#ffca48", 6)
                              for points, mask in zip(self.points, (result.changed_a, result.changed_b))]
        self.show_changes.setEnabled(True)
        self.show_changes.setChecked(True)
        self.status.setText(f"{result.n_changed:,} changed points in this saved crop. Yellow shows changes.")
        self._visibility()

    def _visibility(self, *_):
        before = self.mode.currentIndex() != 2
        after = self.mode.currentIndex() != 1
        changes = self.show_changes.isChecked()
        for actor, visible in zip(self.actors + self.change_actors,
                                  (before, after, after and self.show_cluster.isChecked(),
                                   before and changes, after and changes)):
            if actor is not None:
                actor.SetVisibility(visible)
        if self.change_box is not None:
            self.change_box.SetVisibility(changes)
        self.view.render()


class ClustersPanel(QWidget):
    def __init__(self, library, scan, cancel, renamed, area_overlay):
        super().__init__()
        self.library = library
        self.renamed = renamed
        self.area_overlay = area_overlay
        self.preview = None
        self.linked_example = None
        self.selected_area = None
        self.result = None
        layout = QVBoxLayout(self)
        self.scan = button("Scan aligned pair", primary=True)
        self.scan.setEnabled(False)
        self.scan.clicked.connect(scan)
        layout.addWidget(self.scan)
        self.cancel = button("Cancel DC3DCD")
        self.cancel.clicked.connect(cancel)
        self.cancel.hide()
        layout.addWidget(self.cancel)
        self.progress = hint()
        layout.addWidget(self.progress)

        self.area_card = Card("Clusters in detected areas")
        form = Form()
        self.areas = form.row("Area", QComboBox())
        self.contributors = form.row("Cluster", QComboBox())
        self.area_card.add(form)
        self.inspect = button("Open cluster")
        self.inspect.clicked.connect(self._open_contributor)
        self.area_card.add(self.inspect)
        self.legacy_hint = self.area_card.add(hint("Run Label changes with DC3DCD to save an example for this area."))
        layout.addWidget(self.area_card)
        self.area_card.hide()
        self.areas.currentIndexChanged.connect(self._fill_contributors)

        catalog = Card("Cluster library")
        self.models = QComboBox()
        catalog.add(self.models)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Cluster", "Name", "Voxels", "Examples"])
        self.tree.setRootIsDecorated(False)
        self.tree.setMinimumHeight(240)
        catalog.add(self.tree)
        layout.addWidget(catalog)
        self.models.currentIndexChanged.connect(self._catalog)
        self.tree.currentItemChanged.connect(self._select_cluster)

        self.detail = Card("Review cluster")
        form = Form()
        self.name = form.row("Human name", QLineEdit())
        self.name.setPlaceholderText("For example, Anchor gouge")
        self.detail.add(form)
        for title, action in (("Save name", lambda: self._save(self.name.text().strip() or None)),
                              ("Mark mixed", lambda: self._save("")),
                              ("Use model name", lambda: self._save(None))):
            control = QPushButton(title)
            control.clicked.connect(action)
            self.detail.add(control)
        self.example = QListWidget()
        self.example.setWordWrap(True)
        self.example.setMinimumHeight(155)
        self.detail.add(self.example)
        self.show_pair = button("Show paired scans")
        self.show_pair.clicked.connect(self._preview)
        self.detail.add(self.show_pair)
        self.example.currentRowChanged.connect(lambda row: self.show_pair.setEnabled(row >= 0))
        self.example.itemActivated.connect(lambda _: self._preview())
        layout.addWidget(self.detail)
        self.detail.hide()
        layout.addStretch()
        self.reload()

    def reload(self, checkpoint=None):
        selection = self.models.currentData()
        self.models.blockSignals(True)
        self.models.clear()
        for model, display in self.library.models():
            self.models.addItem(display, model)
        index = self.models.findText(checkpoint) if checkpoint else self.models.findData(selection)
        self.models.setCurrentIndex(max(0, index))
        self.models.blockSignals(False)
        self._catalog()

    def _catalog(self):
        model = self.models.currentData()
        self.linked_example = None
        self.tree.clear()
        self.detail.hide()
        self.counts, self.examples, self.defaults, self.names = self.library.catalog(model) if model else ({}, {}, [], {})
        for cluster in sorted(self.counts.keys() | self.names.keys()):
            self._add_cluster(cluster)
        self._fill_contributors()

    def _effective_name(self, cluster):
        if cluster in self.names:
            return self.names[cluster] or "Mixed"
        if cluster < len(self.defaults):
            return self.defaults[cluster] or "Unchanged"
        return "—"

    def _add_cluster(self, cluster):
        item = QTreeWidgetItem([f"#{cluster}", self._effective_name(cluster), f"{self.counts.get(cluster, 0):,}",
                                str(len(self.examples.get(cluster, ())))])
        item.setData(0, Qt.UserRole, cluster)
        self.tree.addTopLevelItem(item)
        return item

    def set_result(self, result):
        comparison_changed = self.result is not result
        self.result = result
        if comparison_changed and self.selected_area is not None:
            self._select_cluster()
        current = self.areas.currentData()
        self.areas.blockSignals(True)
        self.areas.clear()
        for index, area in enumerate(result.areas if result else ()):
            suggestion = area.dc3dcd_suggestion
            if suggestion and suggestion["clusters"]:
                label = area.display_tag or f"Cluster #{suggestion['clusters'][0]}"
                self.areas.addItem(f"Area {index + 1} · {label}", index)
        self.areas.setCurrentIndex(max(0, self.areas.findData(current)))
        self.areas.blockSignals(False)
        self.area_card.setVisible(bool(self.areas.count()))
        self._fill_contributors()

    def _fill_contributors(self):
        index = self.areas.currentData()
        self.contributors.clear()
        if index is not None:
            data = self.result.areas[index].dc3dcd_suggestion
            for cluster, count in data.get("contributors", [(cluster, None) for cluster in data["clusters"]]):
                current = self.models.currentText() == self.result.dc3dcd_checkpoint
                label = f" · {self._effective_name(cluster)}" if current else ""
                votes = f" · {count:,} voxels" if count is not None else ""
                self.contributors.addItem(f"#{cluster}{label}{votes}", cluster)
        self.legacy_hint.setVisible(index is not None and not data.get("review") and bool(self.contributors.count()))
        self.inspect.setEnabled(bool(self.contributors.count()))

    def open_area(self, index, cluster=None):
        self.areas.setCurrentIndex(self.areas.findData(index))
        if self.result is None or index is None:
            return
        model_index = self.models.findText(self.result.dc3dcd_checkpoint)
        if model_index >= 0:
            self.models.setCurrentIndex(model_index)
        data = self.result.areas[index].dc3dcd_suggestion or {}
        if cluster is None and data.get("clusters"):
            cluster = data["clusters"][0]
        if cluster is None:
            return
        matches = self.tree.findItems(f"#{cluster}", Qt.MatchExactly)
        item = matches[0] if matches else self._add_cluster(cluster)
        ref = data.get("review")
        self.linked_example = (*ref, index) if ref else None
        self.tree.blockSignals(True)
        self.tree.setCurrentItem(item)
        self.tree.blockSignals(False)
        self.tree.scrollToItem(item)
        self.tree.setFocus()
        self._select_cluster()

    def _open_contributor(self):
        self.open_area(self.areas.currentData(), self.contributors.currentData())

    def _select_cluster(self, *_):
        self.selected_area = None
        item = self.tree.currentItem()
        self.detail.setVisible(item is not None)
        if item is None:
            return
        cluster = item.data(0, Qt.UserRole)
        self.detail.header.setText(f"Cluster #{cluster} · {self._effective_name(cluster)}")
        self.name.setText(self.names.get(cluster, ""))
        examples = []
        if self.linked_example:
            run, area, index = self.linked_example
            path = self.library.area_example(run, area)
            if path:
                examples.append((f"Selected area {index + 1}", path))
                self.selected_area = self.result.areas[index]
        self.linked_example = None
        for number, (run, title, _, filename) in enumerate(self.examples.get(cluster, ()), start=1):
            examples.append((f"Example {number} · {title.removesuffix(' · pair')}", self.library.path / run / filename))
        fill_examples(self.example, examples)
        self.show_pair.setEnabled(bool(examples))

    def _save(self, name):
        item = self.tree.currentItem()
        model = self.models.currentData()
        if not item or not model:
            return
        cluster = item.data(0, Qt.UserRole)
        self.library.set_name(model, cluster, name)
        if name is None:
            self.names.pop(cluster, None)
        else:
            self.names[cluster] = name
        item.setText(1, self._effective_name(cluster))
        self.detail.header.setText(f"Cluster #{cluster} · {self._effective_name(cluster)}")
        self.renamed()

    def _preview(self):
        item = self.tree.currentItem()
        row = self.example.currentRow()
        if not item or row < 0:
            return
        if self.preview is not None:
            self.preview.close()
        cluster = item.data(0, Qt.UserRole)
        try:
            examples = [(self.example.item(i).text(), self.example.item(i).data(Qt.UserRole))
                        for i in range(self.example.count())]
            area_overlay = self.area_overlay(self.selected_area) if self.selected_area is not None else None
            self.preview = ClusterPreview(examples, row, cluster, self.detail.header.text(), self, area_overlay)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Could not open paired scans", str(error))
            return
        self.preview.finished.connect(lambda: setattr(self, "preview", None))
        self.preview.show()

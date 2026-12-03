from types import SimpleNamespace

import numpy as np

from dc3dcd.inference.cluster_votes import summarize, voxel_evidence
from dc3dcd.inference.native import NativeLabeler
from viewer.cluster_library import ClusterLibrary


def test_native_kernel_uses_original_point_order_when_neighborhood_is_full():
    model = NativeLabeler.__new__(NativeLabeler)
    model.weights = {"kernel.points": np.zeros((1, 3), dtype=np.float32),
                     "kernel.weight": np.ones((1, 1, 1), dtype=np.float32)}
    points = np.column_stack((np.array([0, 0.1, 0.2], dtype=np.float32), np.zeros((3, 2), dtype=np.float32)))
    values = np.array([[1], [4], [9]], dtype=np.float32)
    block = {"key": "kernel", "stride": None, "neighbors": 1, "radius": 1, "extent": 10,
             "before": [], "after": [], "residual": None}
    _, result = model.block(points, values, block)
    np.testing.assert_allclose(result[:, 0], [1, 0.99, 0.98])


def test_unclassified_area_keeps_contributors_and_human_names_reuse_votes():
    points = np.column_stack((np.arange(100), np.zeros((100, 2))))
    ids = np.repeat([75, 9, 71], [59, 23, 18])
    evidence, size, predicted = voxel_evidence(points, ids, np.ones(100, dtype=bool), 0.25)
    names = [""] * 128
    names[75] = "Debris"
    names[9] = "Scour"
    summary = summarize(evidence, size, predicted, names)
    assert summary["name"] == "" and summary["agreement"] == 0.59
    assert summary["contributors"] == [[75, 59], [9, 23], [71, 18]]

    names[75] = names[9] = "Anchor gouge"
    summary = summarize(evidence, size, predicted, names)
    assert summary["name"] == "Anchor gouge" and summary["agreement"] == 0.82


def test_rename_reuses_a_saved_comparisons_evidence(tmp_path):
    library = ClusterLibrary(tmp_path / "library")
    staged = tmp_path / "staged"
    staged.mkdir()
    evidence = np.column_stack((np.arange(10), np.zeros(10, dtype=int), np.ones(10, dtype=int)))
    np.savez_compressed(staged / "votes.npz", **{"0": evidence})
    report = {"fingerprint": "model-a", "checkpoint": "run@a", "defaults": ["Debris"], "whole": False,
              "library": {"pair": "aligned-pair", "counts": [10], "examples": []}}
    run = library.add_run(report, staged, "Quay")
    area = SimpleNamespace(dc3dcd_suggestion={"review": [run, 0], "voxels": 10, "predicted_voxels": 10})
    result = SimpleNamespace(areas=[area])
    library.set_name("model-b", 0, "Other model")
    library.refresh(result)
    assert area.dc3dcd_suggestion["name"] == "Debris"
    library.set_name("model-a", 0, "Loose block")
    ClusterLibrary(library.path).refresh(result)
    assert area.dc3dcd_suggestion["name"] == "Loose block"
    library.set_name("model-a", 0, "")
    library.refresh(result)
    assert area.dc3dcd_suggestion["name"] == "" and area.dc3dcd_suggestion["clusters"] == [0]


def test_catalog_deduplicates_an_aligned_pair_and_keeps_all_observed_clusters(tmp_path):
    library = ClusterLibrary(tmp_path / "library")
    report = {"fingerprint": "model-a", "checkpoint": "run@a", "defaults": ["Debris", ""], "whole": False,
              "library": {"pair": "aligned-pair", "layout": "first", "counts": [10, 5], "examples": []}}
    staged = tmp_path / "staged"
    staged.mkdir()
    run = library.add_run(report, staged, "Quay")
    staged.mkdir()
    assert library.add_run(report, staged, "Quay") == run
    assert staged.is_dir()
    assert library.catalog("model-a")[0] == {0: 10, 1: 5}

    report["whole"] = True
    report["library"].update(layout="whole", counts=[30, 0])
    assert library.add_run(report, staged, "Quay") != run
    assert library.catalog("model-a")[0] == {0: 30, 1: 5}

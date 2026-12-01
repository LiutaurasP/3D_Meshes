"""The data folder: everything made from confidential scans stays inside it."""

from pathlib import PurePosixPath, PureWindowsPath

import numpy as np
import pytest

import data_folder
import scan_store
import sonar_cli
from viewer import crashlog


@pytest.fixture
def data(tmp_path, monkeypatch):
    folder = tmp_path / "Subdron data"
    folder.mkdir()
    monkeypatch.delenv("SUBDRON_DATA")
    monkeypatch.delenv("SUBDRON_CACHE", raising=False)
    monkeypatch.setenv("SUBDRON_DATA_CONFIG", str(tmp_path / "config"))
    data_folder.set_folder(folder)
    return folder.resolve()


def test_set_and_forget(data):
    assert data_folder.folder() == data
    data_folder.set_folder(None)
    assert data_folder.folder() is None and data_folder.workspace("cache") is None


def test_the_apps_own_copies_go_into_it(data):
    assert scan_store.cache_root().is_relative_to(data)
    assert crashlog.log_folder().is_relative_to(data)


def test_a_missing_folder_is_not_created_again(data):
    data.rmdir()
    assert data_folder.configured() == data and data_folder.folder() is None
    assert data_folder.workspace("cache") is None and not data.exists()


def test_what_may_be_saved_where(data, tmp_path):
    confidential, public = data / "a.xyz", tmp_path / "public.xyz"
    assert data_folder.may_save(data / "exports" / "report.pdf", [confidential])
    assert not data_folder.may_save(tmp_path / "report.pdf", [public, confidential])
    assert not data_folder.may_save(data / ".." / "report.pdf", [confidential])  # no way out through ".."
    assert data_folder.may_save(tmp_path / "report.pdf", [public])
    assert not data_folder.inside(tmp_path / "Subdron data 2" / "a.xyz")


def test_bad_places_are_pointed_out(tmp_path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    assert data_folder.risks(tmp_path / "repo" / "data")
    assert data_folder.risks(tmp_path / "OneDrive" / "data")
    assert data_folder.risks("/Users/Shared/data")
    assert data_folder.risks(tmp_path / "Subdron data") == []


@pytest.mark.parametrize("path, shared", [
    (PureWindowsPath("C:/Users/Public/data"), True),
    (PureWindowsPath("D:/Users/Shared/data"), True),
    (PureWindowsPath("C:/Users/subdron/Documents/Subdron data"), False),
    (PurePosixPath("/Users/Shared/data"), True),
    (PurePosixPath("/Volumes/stick/data"), True),
    (PurePosixPath("/Users/subdron/Documents/Subdron data"), False),
])
def test_shared_places_with_and_without_a_drive_letter(path, shared):
    assert data_folder.shared_with_others(path) is shared


def made_up_scans(folder):
    random = np.random.default_rng(0)
    for name, seed_shift in (("a.xyz", 0), ("b.xyz", 1)):
        xy = np.random.default_rng(seed_shift).uniform(0, 10, (4000, 2))
        np.savetxt(folder / name, np.column_stack([xy, random.normal(0, 0.01, len(xy))]), fmt="%.3f")
    return [str(folder / "a.xyz"), str(folder / "b.xyz")]


def test_command_line_writes_into_the_data_folder(data, tmp_path, monkeypatch):
    files = made_up_scans(data)
    monkeypatch.chdir(tmp_path)
    assert sonar_cli.main(["compare", *files, "--out", str(tmp_path / "elsewhere")]) == 2
    assert sonar_cli.main(["compare", *files, "--report"]) == 0
    assert any((data / "_sonar_studio" / "exports").iterdir())
    assert not (tmp_path / "results").exists() and not (tmp_path / "elsewhere").exists()

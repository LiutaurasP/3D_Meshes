"""The guard that keeps scans and files made from them out of Git."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scan_formats import ALL_TYPES, RAW_SONAR_TYPES
from tools.data_guard import problem
from viewer.branding import PROJECT_EXTENSION

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("ending", sorted({*ALL_TYPES, *RAW_SONAR_TYPES, PROJECT_EXTENSION, ".geojson", ".pdf",
                                           ".html", ".png", ".zip"}))
def test_every_scan_and_export_type_is_stopped(ending):
    assert problem(f"somewhere/file{ending}")
    assert problem(f"FILE{ending.upper()}")


@pytest.mark.parametrize("path", ["app.py", "README.md", "requirements.txt", "viewer/assets/app_icon.png",
                                  "viewer/assets/fonts/Geist-OFL.txt", ".github/workflows/viewer-check.yml"])
def test_the_app_itself_is_allowed(path):
    assert problem(path, 100_000) is None


def test_data_folders_and_large_files_are_stopped():
    assert problem("Subdron data/readme.md")
    assert problem("anything/_sonar_studio/cache/tile")
    assert problem("notes.md", 5_000_000)


def test_nothing_in_the_repository_is_stopped_or_ignored():
    assert subprocess.run([sys.executable, "tools/data_guard.py", "--all"], cwd=ROOT).returncode == 0
    ignored = subprocess.run(["git", "ls-files", "-ci", "--exclude-standard"], cwd=ROOT, capture_output=True,
                             text=True).stdout
    assert ignored.strip() == ""


@pytest.mark.skipif(os.name == "nt", reason="the hooks are shell scripts, run by Git's own shell on Windows")
def test_hooks_stop_a_commit_and_a_push(tmp_path):
    repo, remote = tmp_path / "repo", tmp_path / "remote.git"
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def run(*args, cwd=repo):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)

    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True, env=env)
    subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
    shutil.copytree(ROOT / "tools", repo / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / ".githooks", repo / ".githooks")
    run("config", "core.hooksPath", ".githooks")
    run("remote", "add", "origin", str(remote))
    run("add", "tools", ".githooks")
    assert run("commit", "-qm", "start").returncode == 0

    (repo / "made_up.xyz").write_text("1 2 3\n")
    run("add", "made_up.xyz")
    stopped = run("commit", "-qm", "scan")
    assert stopped.returncode != 0 and "made_up.xyz" in stopped.stderr

    # Committed anyway and deleted again: it is still in the history, so the push is stopped
    assert run("commit", "-qm", "scan", "--no-verify").returncode == 0
    run("rm", "-q", "made_up.xyz")
    assert run("commit", "-qm", "delete it").returncode == 0
    pushed = run("push", "-q", "origin", "HEAD:refs/heads/main")
    assert pushed.returncode != 0 and "made_up.xyz" in pushed.stderr

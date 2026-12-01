"""Keeps Subdron's data, and files made from it, out of Git.

The repository is public. This looks at file names and sizes (never at what is inside) and
stops a commit or a push that holds scans, projects, exports, pictures, documents or archives.

    python tools/data_guard.py --staged     before a commit   (.githooks/pre-commit)
    python tools/data_guard.py --push R     before a push     (.githooks/pre-push)
    python tools/data_guard.py --history    every file of every commit of the current branch
    python tools/data_guard.py --all        every file in the repository now (GitHub checks)

Switch the hooks on once per copy of the repository:  git config core.hooksPath .githooks
It is a safety net, not a wall: it cannot see text pasted into code, issues or chats.
"""

import fnmatch
import subprocess
import sys
from pathlib import PurePosixPath

SCANS = """las laz e57 ply pcd pts xyz xyzn xyzrgb asc grd dat tsv csv tif tiff obj stl off gltf glb
           xtf gsf s7k all kmall jsf db hsx raw fau""".split()
MADE_FROM_SCANS = "subdron sonarproj npz npy bin geojson pdf html htm".split()
DOCUMENTS = "doc docx xls xlsx ppt pptx odt ods zip 7z rar tar gz tgz bz2 xz".split()
PICTURES = "png jpg jpeg gif webp bmp heic mp4 mov".split()
BLOCKED_FOLDERS = ("subdron data", "_sonar_studio", "data")

# Files of the app itself that would otherwise be stopped
APP_PICTURES = ("viewer/assets/", "viewer/icons/", "packaging/")
ALLOWED_TEXT = ("requirements*.txt", "packaging/vtk_modules.txt", "viewer/assets/fonts/*.txt")
MAX_BYTES = 1_000_000


def problem(path, size=0):
    """Why this file must not go into Git, or None."""
    parts = PurePosixPath(path).parts
    ending = PurePosixPath(path).suffix.lower().lstrip(".")
    if any(part.lower() in BLOCKED_FOLDERS for part in parts[:-1]):
        return "inside a data folder"
    if ending in SCANS:
        return "a scan or data table"
    if ending in MADE_FROM_SCANS:
        return "a project or export that can hold scan points"
    if ending in DOCUMENTS:
        return "a document or archive"
    if ending in PICTURES and not path.startswith(APP_PICTURES):
        return "a picture or video (it could show the data)"
    if ending == "txt" and not any(fnmatch.fnmatch(path, pattern) for pattern in ALLOWED_TEXT):
        return "a text file (scans are often .txt)"
    if size > MAX_BYTES and not path.startswith("viewer/assets/"):
        return f"large ({size / 1e6:.1f} MB)"
    return None


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout.decode("utf-8", "replace")


def blob_size(name):
    try:
        return int(git("cat-file", "-s", name))
    except subprocess.CalledProcessError:
        return 0


def staged_files():
    names = git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z").split("\0")
    return [(name, blob_size(f":{name}")) for name in names if name]


def current_files():
    names = git("ls-files", "-z").split("\0")
    return [(name, blob_size(f":{name}")) for name in names if name]


def committed_files(*revisions):
    """(path, size) of every file added or changed in any of these commits, also if deleted again later."""
    found = {}
    for commit in git("rev-list", *revisions).split():
        listing = git("diff-tree", "-r", "-m", "--root", "--no-commit-id", "--name-only", "--diff-filter=ACMRT",
                      "-z", commit)
        for name in filter(None, listing.split("\0")):
            found[(name, blob_size(f"{commit}:{name}"))] = None
    return list(found)


def pushed_files(remote, lines):
    files = []
    for line in lines:
        fields = line.split()
        if len(fields) == 4 and set(fields[1]) != {"0"}:  # all zeros: a branch is being deleted
            files += committed_files(fields[1], "--not", f"--remotes={remote}")
    return files


def main(argv):
    mode = argv[0] if argv else "--staged"
    if mode == "--staged":
        files = staged_files()
    elif mode == "--all":
        files = current_files()
    elif mode == "--history":
        files = committed_files("HEAD")
    elif mode == "--push":
        files = pushed_files(argv[1] if len(argv) > 1 else "origin", sys.stdin.read().splitlines())
    else:
        print(__doc__)
        return 2
    found = {name: why for name, size in files if (why := problem(name, size))}
    if not found:
        return 0
    print("\nStopped by the data guard. These files must not go into Git:\n", file=sys.stderr)
    for name, why in sorted(found.items()):
        print(f"  {name}\n      {why}", file=sys.stderr)
    print("\nTake them out (git rm --cached <file>). If a commit already holds one, remove it from that commit "
          "before pushing;\ndeleting it in a new commit is not enough. Already pushed? Tell the team right away.\n"
          "A file of the app itself that is stopped by mistake: add it to the allowed list in tools/data_guard.py "
          "in a reviewed change.\nPlease do not skip the check.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

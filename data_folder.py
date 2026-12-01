"""The data folder: where a partner's confidential scans live, and everything made from them.

When one is set (File > Set Data Folder, or the SUBDRON_DATA environment variable), the app
keeps its own copies inside it, in "_sonar_studio": the huge-scan cache, the autosave and the
error log. Save windows start there, and while scans from the folder are open the app does not
save anywhere else. No GUI code in here.

This does not hide the folder from other programs. That is what a separate user account is
for, see docs/WORKING_WITH_DATA.md.
"""

import os
from pathlib import Path

WORKSPACE = "_sonar_studio"
CLOUD_FOLDERS = ("mobile documents", "cloudstorage", "icloud", "onedrive", "dropbox", "google drive", "googledrive")


def config_file():
    return Path(os.environ.get("SUBDRON_DATA_CONFIG") or Path.home() / ".subdron_data_folder")


def configured():
    """The folder that was set (it may be missing right now), or None."""
    if "SUBDRON_DATA" in os.environ:
        text = os.environ["SUBDRON_DATA"]
    else:
        try:
            text = config_file().read_text(encoding="utf-8")
        except OSError:
            return None
    text = text.strip()
    return Path(text).expanduser().resolve() if text else None


def folder():
    """The data folder if one is set and it exists, else None."""
    path = configured()
    return path if path is not None and path.is_dir() else None


def set_folder(path):
    """Remember the data folder, or forget it (None)."""
    if path is None:
        config_file().unlink(missing_ok=True)
        return
    config_file().write_text(str(Path(path).expanduser().resolve()) + "\n", encoding="utf-8")


def workspace(kind):
    """The folder inside the data folder for "cache", "autosave", "logs", "projects" or "exports"."""
    root = folder()
    if root is None:
        return None
    path = root / WORKSPACE / kind
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def inside(path):
    """Whether a file is in the data folder."""
    root = folder()
    if root is None or not path:
        return False
    return Path(path).expanduser().resolve().is_relative_to(root)


def may_save(path, sources):
    """False when something made from files in the data folder would be saved outside it."""
    return not any(inside(source) for source in sources) or inside(path)


def risks(path):
    """Why a folder is a bad place for confidential data (empty list: nothing noticed)."""
    path = Path(path).expanduser().resolve()
    found = []
    if any((parent / ".git").exists() for parent in (path, *path.parents)):
        found.append("It is inside a Git repository: the data could be committed")
    text = path.as_posix().lower()
    if any(name in text for name in CLOUD_FOLDERS):
        found.append("It looks like a cloud folder: the data would be uploaded")
    if shared_with_others(path):
        found.append("Other user accounts may be able to read it")
    return found


def shared_with_others(path):
    """The folders every account can use, and drives plugged in on a Mac."""
    # Without the drive letter: on Windows a full path starts with "C:" or similar
    text = path.as_posix()[len(path.drive):].lower()
    return text.startswith(("/users/shared", "/users/public", "/volumes/"))

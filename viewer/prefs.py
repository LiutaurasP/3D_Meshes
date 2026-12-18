"""App preferences (Settings… dialog), stored by the operating system via QSettings."""

from PySide6.QtCore import QSettings

DEFAULTS = {
    "show_start_screen": True,
    "theme": "subdron",
    "panel_side": "right",  # where the side panel (Space) sits: "right" or "left" of the 3D view  # see viewer/style.py: subdron, midnight, graphite (used from the next start)
    "autosave_minutes": 2,  # 0 = off
    "depth_shading": False,
    "sphere_limit_millions": 1.5,  # above this many points, draw plain points (faster)
    "display_limit_millions": 8.0,  # above this many points, draw an evenly spread part of them
    "restore_last_layout": True,
    "inspector_name": "",
    "show_minimap": False,
    "tutorial_done": False,  # the start screen recommends the tutorial until it has been finished once
    "tutorial_sounds": True,  # sound effects in the tutorials (viewer/sounds.py)
    "tutorial_language": "en",  # the first tutorial's language, chosen on its first card (viewer/tutorial_text.py)
    # Display Mode
    "display_speed": "Normal",
    "display_direction": "Counter-clockwise",
    "display_changes": True,  # show change highlights and area boxes
    "display_notes": True,
    "display_tour": True,  # fly between the saved views, if there are any
    "display_fullscreen": True,
    "display_caption": "",
    "display_morph": False,  # play the change animation over and over
}


def get(key):
    value = QSettings().value(f"prefs/{key}", DEFAULTS[key])
    default = DEFAULTS[key]
    # QSettings gives strings back on some platforms
    if isinstance(default, bool):
        return value in (True, "true", "1", 1)
    if isinstance(default, int):
        return int(float(value))
    if isinstance(default, float):
        return float(value)
    return value


def set(key, value):  # noqa: A001 (same name as the builtin, used as prefs.set)
    QSettings().setValue(f"prefs/{key}", value)

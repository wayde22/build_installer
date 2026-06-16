"""Static configuration for the installer builder.

All tunable constants live here so the GUI and the build pipeline share a
single source of truth and can be adjusted without touching logic.
"""

import os
import re
import json
import logging
import subprocess

# --- Window / form defaults ------------------------------------------------
WINDOW_TITLE = "Python App Installer Builder"
WINDOW_GEOMETRY = "760x940"
DEFAULT_VERSION = "1.0.0"
DEFAULT_COMPANY = "Quadstate Insurance"

# Packages whose bundled data files PyInstaller must collect.
COLLECT_DATA_PACKAGES = ["customtkinter"]

# Standard install locations for the Inno Setup command-line compiler.
INNO_SETUP_PATHS = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
    # Per-user install (no admin required) — common on restricted machines.
    os.path.join(os.path.expanduser("~"), r"AppData\Local\Programs\Inno Setup 6\ISCC.exe"),
]

# Characters that are illegal in Windows file names / break PyInstaller.
INVALID_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# On Windows, prevent a console window from flashing for each subprocess.
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# --- Persistent state ------------------------------------------------------
# A user-writable location so it works both as a script and as a frozen .exe.
LOG_DIR = os.path.join(os.path.expanduser("~"), ".build_installer")
LOG_FILE = os.path.join(LOG_DIR, "build_installer.log")
SETTINGS_FILE = os.path.join(LOG_DIR, "settings.json")

LOGGER_NAME = "build_installer"


def load_settings() -> dict:
    """Load persisted GUI settings, returning ``{}`` if missing or unreadable."""
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(settings: dict) -> None:
    """Persist GUI settings to disk, ignoring any write failures."""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2)
    except OSError:
        pass


def setup_logging() -> logging.Logger:
    """Configure and return the shared file logger.

    Logs are appended to :data:`LOG_FILE` so every build leaves a permanent,
    timestamped record that survives closing the app. Safe to call repeatedly.
    """
    logger = logging.getLogger(LOGGER_NAME)

    if not logger.handlers:
        os.makedirs(LOG_DIR, exist_ok=True)
        logger.setLevel(logging.INFO)

        handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(message)s", "%Y-%m-%d %H:%M:%S")
        )
        logger.addHandler(handler)
        logger.propagate = False

    return logger

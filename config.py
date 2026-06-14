"""Static configuration for the installer builder.

All tunable constants live here so the GUI and the build pipeline share a
single source of truth and can be adjusted without touching logic.
"""

import re
import subprocess

# --- Window / form defaults ------------------------------------------------
WINDOW_TITLE = "Python App Installer Builder"
WINDOW_GEOMETRY = "700x650"
DEFAULT_VERSION = "1.0.0"
DEFAULT_COMPANY = "Quadstate Insurance"

# Packages whose bundled data files PyInstaller must collect.
COLLECT_DATA_PACKAGES = ["customtkinter"]

# Standard install locations for the Inno Setup command-line compiler.
INNO_SETUP_PATHS = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]

# Characters that are illegal in Windows file names / break PyInstaller.
INVALID_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# On Windows, prevent a console window from flashing for each subprocess.
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)

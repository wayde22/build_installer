# Python App Installer Builder

A small Windows desktop tool that turns any Python script into a polished,
double-clickable installer. It packages your script with **PyInstaller**, then
wraps the result in a per-user **Inno Setup** installer (`Setup.exe`) — no admin
rights required for the people who install your app.

Point it at a `.py` file, fill in a name/version/publisher, click **Build**, and
you get a single `Setup.exe` you can hand to anyone.

---

## Features

- Simple `customtkinter` GUI — no command line needed.
- One-click pipeline: PyInstaller → generated `.iss` → Inno Setup compiler.
- **Choosable output folder** — write the installer anywhere (e.g. a USB/thumb
  drive) or leave it blank to use `installer-output` next to your script.
- **Build options**: windowed vs console, single-file vs one-folder, and whether
  to bundle `customtkinter` data files.
- **Cancellable builds** — a Cancel button stops the running build (it terminates
  the active PyInstaller/Inno subprocess).
- **Overwrite warning** before clobbering an existing installer of the same
  name/version.
- **Remembered preferences** — your last script, app name, company, version,
  output folder, and build options are saved between sessions and restored on the
  next launch.
- **Persistent file logging** — every build is appended to a timestamped log file
  that survives closing the app.
- Live build log streamed in real time.
- Per-user install (`PrivilegesRequired=lowest`) to
  `%LOCALAPPDATA%\Programs\<AppName>`.
- Optional `.ico` icon, Start Menu + optional desktop shortcuts.
- Robust handling: app-name sanitization, UTF-8 log decoding, automatic
  `ISCC.exe` discovery (standard paths **and** system `PATH`).
- "Open Output Folder" button to jump straight to the finished installer.

---

## Requirements

- **Windows** (uses Inno Setup and Windows-only paths).
- **Python 3.13+**
- **[Inno Setup 6](https://jrsoftware.org/isdl.php)** installed. The tool looks in
  the standard install locations and on your system `PATH` for `ISCC.exe`.
- Python packages from `requirements.txt`:
  - `customtkinter`
  - `pyinstaller`

---

## Setup

```powershell
# From the project folder
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

```powershell
python build_installer.py
```

1. **Browse** to your main `.py` file (the app name is auto-filled from the
   filename).
2. Enter the **application name**, **version**, and **company/publisher**.
3. (Optional) Pick an **`.ico`** file for the app icon.
4. (Optional) Choose an **Output Folder** (e.g. a thumb drive). Leave it blank to
   use `installer-output` next to your script.
5. (Optional) Adjust **Build Options** (see below).
6. Click **🚀 Build Installer** and watch the log. Use **🛑 Cancel** to stop.
7. On success, click **📂 Open Output Folder** — your installer is at:

```
<output-folder>/<AppName>_Setup_v<version>.exe
```

where `<output-folder>` is the one you chose, or `<your-project>/installer-output`
by default.

> The build runs relative to the folder containing your selected script. Old
> `build/`, `dist/<AppName>/`, and `.spec` artifacts are cleaned automatically
> on each run. If an installer with the same name/version already exists, you're
> asked to confirm before it's overwritten.

### Build options

| Option | Default | Effect |
| --- | --- | --- |
| **Windowed (no console)** | on | `--windowed` for GUI apps; turn off (`--console`) for command-line tools so a terminal stays open. |
| **Single-file .exe** | off | `--onefile` produces one self-extracting `.exe`; off (`--onedir`) produces a folder (faster startup). |
| **Bundle customtkinter data** | on | Adds `--collect-data customtkinter`. Turn off if your app doesn't use customtkinter. |

### Logs

Every build is appended to a timestamped log file at:

```
%USERPROFILE%\.build_installer\build_installer.log
```

The exact path is shown at the bottom of the window.

### Remembered settings

When you close the app, your cross-project preferences are saved to:

```
%USERPROFILE%\.build_installer\settings.json
```

Remembered: **main Python file**, **application name**, **version**,
**company/publisher**, **output folder**, and the three **build options**. Delete
`settings.json` to reset to defaults.

---

## Project structure

```
build_installer/
├── build_installer.py # Entry point — launches the GUI
├── app.py             # customtkinter window + threading glue
├── builder.py         # GUI-agnostic build pipeline (PyInstaller + Inno Setup)
├── config.py          # Constants and defaults
├── requirements.txt
├── README.md
└── .gitignore
```

The build logic in `builder.py` is fully decoupled from the GUI: it reports
progress through a `log` callback and returns a `BuildResult`, so it can be
scripted or unit-tested independently, e.g.:

```python
from builder import BuildOptions, build_installer

opts = BuildOptions(
    script_path=r"C:\path\to\your_app.py",
    app_name="MyApp",
    version="1.0.0",
    company="Acme",
    output_dir="",        # "" -> installer-output next to the script
    windowed=True,        # False for a console app
    onefile=False,        # True for a single-file .exe
    collect_data=True,    # bundle customtkinter data files
)
result = build_installer(opts, log=print)
print(result.success, result.installer_path)
```

Pass a `BuildCanceller` as the third argument to make the build cancellable from
another thread:

```python
from builder import BuildCanceller, build_installer

canceller = BuildCanceller()
# ... call canceller.cancel() from elsewhere to stop the build ...
result = build_installer(opts, log=print, canceller=canceller)
```

---

## Building this tool into its own installer

This tool can build itself. Run `python build_installer.py`, select this project's
`build_installer.py`, name it (e.g. `InstallerBuilder`), and build — PyInstaller
picks up `app.py`, `builder.py`, and `config.py` automatically via dependency
analysis.

---

## Configuration

Edit `config.py` to change defaults (window size, default company/version, the
list of packages whose data files PyInstaller should collect, or the Inno Setup
search paths).

---

## Troubleshooting

- **"PyInstaller is not available for the active Python interpreter"** — the
  builder runs PyInstaller with the *same* Python that launched the app, so it
  must be installed in that environment. The log prints the exact interpreter and
  an install command; run it (typically
  `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`), then relaunch
  the app and build again. The app also strips `PYTHONHOME` from the build
  environment so a leaked value can't hide a venv's own packages.
- **"Inno Setup compiler (ISCC.exe) was not found"** — install Inno Setup 6, or
  ensure `ISCC.exe` is on your `PATH`.
- **PyInstaller produced no `.exe`** — check the log; usually a missing import or
  a script that errors on startup.
- **App name changed automatically** — characters illegal in Windows file names
  are replaced with `_`.
- **Cancelled build left partial files** — cancelling terminates the current
  step; leftover `build/`/`dist/` artifacts are cleaned automatically on the next
  build.
- **Need to inspect a past build** — check the log file at
  `%USERPROFILE%\.build_installer\build_installer.log`.

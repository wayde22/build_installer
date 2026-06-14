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
- One-click pipeline: PyInstaller (`--onedir --windowed`) → generated `.iss` →
  Inno Setup compiler.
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
python main.py
```

1. **Browse** to your main `.py` file (the app name is auto-filled from the
   filename).
2. Enter the **application name**, **version**, and **company/publisher**.
3. (Optional) Pick an **`.ico`** file for the app icon.
4. Click **🚀 Build Installer** and watch the log.
5. On success, click **📂 Open Output Folder** — your installer is at:

```
<your-project>/installer-output/<AppName>_Setup_v<version>.exe
```

> The build runs relative to the folder containing your selected script. Old
> `build/`, `dist/<AppName>/`, and `.spec` artifacts are cleaned automatically
> on each run.

---

## Project structure

```
build_installer/
├── main.py            # Entry point — launches the GUI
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
)
result = build_installer(opts, log=print)
print(result.success, result.installer_path)
```

---

## Building this tool into its own installer

This tool can build itself. Run `python main.py`, select this project's
`main.py`, name it (e.g. `InstallerBuilder`), and build — PyInstaller picks up
`app.py`, `builder.py`, and `config.py` automatically via dependency analysis.

---

## Configuration

Edit `config.py` to change defaults (window size, default company/version, the
list of packages whose data files PyInstaller should collect, or the Inno Setup
search paths).

---

## Troubleshooting

- **"Inno Setup compiler (ISCC.exe) was not found"** — install Inno Setup 6, or
  ensure `ISCC.exe` is on your `PATH`.
- **PyInstaller produced no `.exe`** — check the log; usually a missing import or
  a script that errors on startup.
- **App name changed automatically** — characters illegal in Windows file names
  are replaced with `_`.

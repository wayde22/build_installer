"""GUI-agnostic build pipeline.

This module knows how to turn a Python script into a Windows installer using
PyInstaller and Inno Setup. It has no dependency on the GUI: progress is
reported through a ``log`` callback and the outcome is returned as a
:class:`BuildResult`, which makes the pipeline reusable and unit-testable.
"""

import os
import sys
import glob
import uuid
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass

from config import (
    COLLECT_DATA_PACKAGES,
    INNO_SETUP_PATHS,
    INVALID_NAME_CHARS,
    NO_WINDOW_FLAG,
)

# A logging sink: any callable that accepts a single line of text.
LogFn = Callable[[str], None]


@dataclass(slots=True)
class BuildOptions:
    """User-supplied inputs for a single build."""

    script_path: str
    app_name: str
    version: str
    company: str
    icon_path: str = ""


@dataclass(slots=True)
class BuildResult:
    """Outcome of a build attempt."""

    success: bool
    message: str
    installer_path: str | None = None
    output_dir: str | None = None


def sanitize_app_name(name: str) -> str:
    """Return an app name safe for file paths and PyInstaller's ``--name``.

    Illegal characters are replaced with underscores and surrounding
    whitespace/dots (which Windows strips from file names) are removed.
    """
    cleaned = INVALID_NAME_CHARS.sub("_", name).strip().strip(".")
    return cleaned or "App"


def escape_inno_value(value: str) -> str:
    """Escape a value for safe inclusion in an Inno Setup ``#define`` string.

    Inno string literals are double-quoted, so embedded double quotes are
    replaced with single quotes to avoid producing a malformed script.
    """
    return value.replace('"', "'")


def validate_options(opts: BuildOptions) -> tuple[bool, str]:
    """Validate user inputs. Returns ``(is_valid, error_message)``."""
    py_file = opts.script_path.strip()

    if not py_file:
        return False, "Please select the main Python file."

    if not os.path.exists(py_file):
        return False, "The selected Python file does not exist."

    if not py_file.lower().endswith(".py"):
        return False, "The selected file must be a .py file."

    if not opts.app_name.strip():
        return False, "Please enter an application name."

    if not opts.version.strip():
        return False, "Please enter an application version."

    if not opts.company.strip():
        return False, "Please enter a company or publisher name."

    return True, ""


def find_iscc() -> str | None:
    """Locate the Inno Setup compiler, falling back to the system PATH."""
    for path in INNO_SETUP_PATHS:
        if os.path.exists(path):
            return path

    return shutil.which("ISCC")


def run_command(cmd: list[str], cwd: str, log: LogFn) -> int:
    """Run a command, streaming combined output to ``log`` in real time.

    Returns the process exit code. Output is decoded as UTF-8 with
    replacement so unusual console bytes never crash the build.
    """
    process = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=NO_WINDOW_FLAG,
    )

    assert process.stdout is not None
    for line in process.stdout:
        log(line.rstrip("\n"))

    process.wait()
    return process.returncode


def _format_command(cmd: list[str]) -> str:
    """Render a command list as a copy-pasteable string for the log."""
    return " ".join(f'"{part}"' if " " in part else part for part in cmd)


def _render_iss(
    *,
    app_name: str,
    version: str,
    company: str,
    exe_name: str,
    icon_path: str,
    app_dist_folder: str,
    installer_output_dir: str,
) -> str:
    """Build the contents of the generated Inno Setup script."""
    app_guid = "{{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, app_name)).upper() + "}"

    setup_icon_line = ""
    if icon_path and os.path.exists(icon_path) and icon_path.lower().endswith(".ico"):
        setup_icon_line = f"SetupIconFile={icon_path}"

    return f"""
#define MyAppName "{escape_inno_value(app_name)}"
#define MyAppVersion "{escape_inno_value(version)}"
#define MyAppPublisher "{escape_inno_value(company)}"
#define MyAppExeName "{escape_inno_value(exe_name)}"

[Setup]
AppId={app_guid}
AppName={{#MyAppName}}
AppVersion={{#MyAppVersion}}
AppPublisher={{#MyAppPublisher}}
DefaultDirName={{localappdata}}\\Programs\\{{#MyAppName}}
DefaultGroupName={{#MyAppName}}
PrivilegesRequired=lowest
OutputDir={installer_output_dir}
OutputBaseFilename={app_name}_Setup_v{version}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
{setup_icon_line}

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{app_dist_folder}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{{autoprograms}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"; WorkingDir: "{{app}}"
Name: "{{autodesktop}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"; WorkingDir: "{{app}}"; Tasks: desktopicon

[Run]
Filename: "{{app}}\\{{#MyAppExeName}}"; Description: "Launch {{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{{app}}\\app.log"
Type: files; Name: "{{localappdata}}\\{{#MyAppName}}\\app.log"
Type: dirifempty; Name: "{{localappdata}}\\{{#MyAppName}}"
"""


def build_installer(opts: BuildOptions, log: LogFn) -> BuildResult:
    """Run the full PyInstaller + Inno Setup pipeline.

    Progress is streamed via ``log``; the result describes success/failure and,
    on success, where the installer was written.
    """
    try:
        is_valid, error_message = validate_options(opts)
        if not is_valid:
            log(f"❌ {error_message}")
            return BuildResult(False, error_message)

        py_file = opts.script_path.strip()
        version = opts.version.strip()
        company = opts.company.strip()
        icon_path = opts.icon_path.strip()

        raw_app_name = opts.app_name.strip()
        app_name = sanitize_app_name(raw_app_name)
        if app_name != raw_app_name:
            log(
                f"⚠️ App name contained invalid characters. "
                f"Using '{app_name}' instead of '{raw_app_name}'."
            )

        project_dir = os.path.dirname(py_file)
        dist_dir = os.path.join(project_dir, "dist")
        build_dir = os.path.join(project_dir, "build")
        spec_file = os.path.join(project_dir, f"{app_name}.spec")
        app_dist_folder = os.path.join(dist_dir, app_name)
        installer_output_dir = os.path.join(project_dir, "installer-output")
        iss_path = os.path.join(project_dir, "generated_setup.iss")

        log("Starting build process...")
        log(f"Project folder: {project_dir}")
        log(f"App name: {app_name}")
        log("")

        # Clean old build output
        log("🧹 Cleaning old build files...")

        if os.path.exists(app_dist_folder):
            shutil.rmtree(app_dist_folder)
        if os.path.exists(build_dir):
            shutil.rmtree(build_dir)
        if os.path.exists(spec_file):
            os.remove(spec_file)

        os.makedirs(installer_output_dir, exist_ok=True)

        log("✅ Old build files cleaned.")
        log("")

        # Step 1: PyInstaller
        log("⏳ Step 1: Running PyInstaller...")

        pyi_cmd = [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onedir",
            "--windowed",
            f"--name={app_name}",
        ]

        for package in COLLECT_DATA_PACKAGES:
            pyi_cmd.extend(["--collect-data", package])

        if icon_path:
            if os.path.exists(icon_path) and icon_path.lower().endswith(".ico"):
                pyi_cmd.extend(["--icon", icon_path])
            else:
                log("⚠️ Icon path was provided, but it is not a valid .ico file. Skipping icon.")

        pyi_cmd.append(py_file)

        log("Running command:")
        log(_format_command(pyi_cmd))
        log("")

        if run_command(pyi_cmd, project_dir, log) != 0:
            log("❌ PyInstaller failed.")
            return BuildResult(False, "PyInstaller failed.")

        built_exes = glob.glob(os.path.join(app_dist_folder, "*.exe"))
        if not built_exes:
            log("❌ PyInstaller completed, but no .exe was found.")
            log(f"Looked in: {app_dist_folder}")
            return BuildResult(False, "No .exe produced by PyInstaller.")

        exe_name = os.path.basename(built_exes[0])
        log(f"✅ PyInstaller completed successfully (found {exe_name}).")
        log("")

        # Step 2: Generate Inno Setup script
        log("⏳ Step 2: Generating Inno Setup script...")

        iss_content = _render_iss(
            app_name=app_name,
            version=version,
            company=company,
            exe_name=exe_name,
            icon_path=icon_path,
            app_dist_folder=app_dist_folder,
            installer_output_dir=installer_output_dir,
        )

        with open(iss_path, "w", encoding="utf-8") as file:
            file.write(iss_content.strip())

        log(f"✅ Inno script generated: {iss_path}")
        log("")

        # Step 3: Run Inno Setup compiler
        log("⏳ Step 3: Running Inno Setup compiler...")

        iscc_path = find_iscc()
        if not iscc_path:
            log("❌ Inno Setup compiler (ISCC.exe) was not found.")
            log("Checked these locations and the system PATH:")
            for path in INNO_SETUP_PATHS:
                log(path)
            return BuildResult(False, "Inno Setup compiler not found.")

        inno_cmd = [iscc_path, iss_path]

        log("Running command:")
        log(_format_command(inno_cmd))
        log("")

        if run_command(inno_cmd, project_dir, log) != 0:
            log("❌ Inno Setup compilation failed.")
            return BuildResult(False, "Inno Setup compilation failed.")

        final_installer = os.path.join(
            installer_output_dir,
            f"{app_name}_Setup_v{version}.exe",
        )

        log("")
        log("🎉 SUCCESS!")
        log("Installer created here:")
        log(final_installer)

        return BuildResult(
            True,
            "Installer created successfully.",
            installer_path=final_installer,
            output_dir=installer_output_dir,
        )

    except Exception as ex:  # noqa: BLE001 - surface any failure to the UI log
        log("❌ Unexpected error:")
        log(str(ex))
        return BuildResult(False, f"Unexpected error: {ex}")

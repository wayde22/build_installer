"""customtkinter GUI for the installer builder.

This layer is intentionally thin: it collects user input, runs the build on a
background thread, and streams progress into a textbox. All build logic lives
in :mod:`builder`.
"""

import os
import threading

import customtkinter as ctk
from tkinter import filedialog, messagebox

from config import (
    DEFAULT_COMPANY,
    DEFAULT_VERSION,
    WINDOW_GEOMETRY,
    WINDOW_TITLE,
)
from builder import BuildOptions, build_installer


class BuildCompilerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(WINDOW_TITLE)
        self.geometry(WINDOW_GEOMETRY)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        # Form variables
        self.script_path = ctk.StringVar()
        self.app_name = ctk.StringVar()
        self.app_version = ctk.StringVar(value=DEFAULT_VERSION)
        self.company_name = ctk.StringVar(value=DEFAULT_COMPANY)
        self.icon_path = ctk.StringVar()

        # Populated after a successful build so the user can open the result.
        self.last_output_dir = None

        self.create_widgets()

    def create_widgets(self):
        ctk.CTkLabel(
            self,
            text="📦 Python App Installer Builder",
            font=("Arial", 22, "bold")
        ).pack(pady=(20, 10))

        ctk.CTkLabel(
            self,
            text="Builds a PyInstaller folder, then wraps it with an Inno Setup installer.",
            font=("Arial", 13)
        ).pack(pady=(0, 15))

        # Main script
        script_frame = ctk.CTkFrame(self)
        script_frame.pack(fill="x", padx=30, pady=8)

        ctk.CTkLabel(script_frame, text="Main Python File:").pack(anchor="w", padx=10, pady=(8, 2))

        script_row = ctk.CTkFrame(script_frame, fg_color="transparent")
        script_row.pack(fill="x", padx=10, pady=(0, 10))

        ctk.CTkEntry(script_row, textvariable=self.script_path).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(script_row, text="Browse", width=90, command=self.browse_script).pack(side="right")

        # App info
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(fill="x", padx=30, pady=8)

        ctk.CTkLabel(info_frame, text="Application Name:").pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkEntry(
            info_frame,
            textvariable=self.app_name,
            placeholder_text="Example: QuadstateRenewals"
        ).pack(fill="x", padx=10, pady=(0, 10))

        row = ctk.CTkFrame(info_frame, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 10))

        version_frame = ctk.CTkFrame(row, fg_color="transparent")
        version_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkLabel(version_frame, text="Version:").pack(anchor="w")
        ctk.CTkEntry(version_frame, textvariable=self.app_version).pack(fill="x")

        company_frame = ctk.CTkFrame(row, fg_color="transparent")
        company_frame.pack(side="right", fill="x", expand=True)

        ctk.CTkLabel(company_frame, text="Company/Publisher:").pack(anchor="w")
        ctk.CTkEntry(company_frame, textvariable=self.company_name).pack(fill="x")

        # Icon
        icon_frame = ctk.CTkFrame(self)
        icon_frame.pack(fill="x", padx=30, pady=8)

        ctk.CTkLabel(icon_frame, text="Optional .ico File:").pack(anchor="w", padx=10, pady=(8, 2))

        icon_row = ctk.CTkFrame(icon_frame, fg_color="transparent")
        icon_row.pack(fill="x", padx=10, pady=(0, 10))

        ctk.CTkEntry(icon_row, textvariable=self.icon_path).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(icon_row, text="Browse", width=90, command=self.browse_icon).pack(side="right")

        # Status box
        ctk.CTkLabel(self, text="Build Status Logs:").pack(anchor="w", padx=30, pady=(12, 0))

        self.status_box = ctk.CTkTextbox(self, height=190, width=640)
        self.status_box.pack(padx=30, pady=8)

        # Action buttons
        button_row = ctk.CTkFrame(self, fg_color="transparent")
        button_row.pack(pady=15)

        self.btn_process = ctk.CTkButton(
            button_row,
            text="🚀 Build Installer",
            font=("Arial", 15, "bold"),
            height=42,
            command=self.start_build_thread
        )
        self.btn_process.pack(side="left", padx=(0, 10))

        self.btn_open_output = ctk.CTkButton(
            button_row,
            text="📂 Open Output Folder",
            font=("Arial", 15, "bold"),
            height=42,
            state="disabled",
            command=self.open_output_folder
        )
        self.btn_open_output.pack(side="left")

    def browse_script(self):
        file_path = filedialog.askopenfilename(
            title="Select main Python file",
            filetypes=[("Python Files", "*.py")]
        )

        if file_path:
            self.script_path.set(file_path)

            if not self.app_name.get():
                filename = os.path.splitext(os.path.basename(file_path))[0]
                self.app_name.set(filename)

    def browse_icon(self):
        file_path = filedialog.askopenfilename(
            title="Select icon file",
            filetypes=[("Icon Files", "*.ico")]
        )

        if file_path:
            self.icon_path.set(file_path)

    def log(self, message):
        """
        Thread-safe logging into the textbox.
        Background threads should call this instead of touching the textbox directly.
        """
        self.after(0, lambda: self._append_log(message))

    def _append_log(self, message):
        self.status_box.insert("end", message + "\n")
        self.status_box.see("end")

    def set_button_state(self, state):
        """
        Thread-safe button state change.
        """
        self.after(0, lambda: self.btn_process.configure(state=state))

    def enable_open_output(self, output_dir):
        """Thread-safe: remember the output folder and enable its button."""
        self.last_output_dir = output_dir
        self.after(0, lambda: self.btn_open_output.configure(state="normal"))

    def open_output_folder(self):
        if self.last_output_dir and os.path.isdir(self.last_output_dir):
            os.startfile(self.last_output_dir)
        else:
            messagebox.showwarning(
                "Folder Not Found",
                "The output folder is not available yet. Build an installer first."
            )

    def start_build_thread(self):
        self.status_box.delete("0.0", "end")
        self.btn_process.configure(state="disabled")

        thread = threading.Thread(target=self.run_pipeline, daemon=True)
        thread.start()

    def run_pipeline(self):
        """Background worker: delegate to the builder and react to the result."""
        opts = BuildOptions(
            script_path=self.script_path.get().strip(),
            app_name=self.app_name.get().strip(),
            version=self.app_version.get().strip(),
            company=self.company_name.get().strip(),
            icon_path=self.icon_path.get().strip(),
        )

        try:
            result = build_installer(opts, self.log)

            if result.success:
                self.enable_open_output(result.output_dir)
                installer_path = result.installer_path
                self.after(0, lambda: messagebox.showinfo(
                    "Build Complete",
                    f"Installer created successfully:\n\n{installer_path}"
                ))
        finally:
            self.set_button_state("normal")

"""Entry point for the Python App Installer Builder.

Run this file (or double-click the built executable) to launch the GUI.
"""

from app import BuildCompilerApp


def main() -> None:
    app = BuildCompilerApp()
    app.mainloop()


if __name__ == "__main__":
    main()

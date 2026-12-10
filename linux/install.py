#!/usr/bin/python3
"""Install the release for the current Linux user."""
import os
import shutil
import sys
from pathlib import Path


def desktop_arg(path):
    # The desktop-entry specification unescapes string values before parsing Exec.
    value = str(path).replace("%", "%%")
    for char in ('\\', '"', '`', '$'):
        value = value.replace(char, '\\' + char)
    return '"' + value.replace('\\', '\\\\') + '"'


def install():
    source = Path(__file__).resolve().parent
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    app = data / "imagemagic/app"
    binary = Path.home() / ".local/bin/imagemagic"
    executable = app / "linux/desktop.py"
    if binary.exists() or binary.is_symlink():
        if not binary.is_symlink() or binary.readlink() != executable:
            sys.exit(f"Another program owns {binary}. Move it aside before installing.")
    for name in ("linux", "custom_nodes"):
        shutil.copytree(source / name, app / name, dirs_exist_ok=True)
    for name in ("models.json", "launch_studio.py", "fetch_gated.py"):
        shutil.copy2(source / name, app / name)
    binary.parent.mkdir(parents=True, exist_ok=True)
    if not binary.is_symlink():
        binary.symlink_to(executable)
    icon = data / "icons/hicolor/scalable/apps/imagemagic.svg"
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(app / "custom_nodes/imagemagic_studio/desktop_ui/favicon.svg", icon)
    menu = data / "applications/io.github.sukritganesh.ImageMagic.desktop"
    menu.parent.mkdir(parents=True, exist_ok=True)
    entry = (source / "imagemagic.desktop").read_text().replace("Exec=imagemagic", "Exec=" + desktop_arg(executable))
    menu.write_text(entry)
    print(f"Installed {executable}. Open ImageMagic from your applications menu.")


if __name__ == "__main__":
    install()

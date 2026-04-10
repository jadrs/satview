"""OS-level wallpaper setter.

Supports macOS (osascript), GNOME/Linux (gsettings), KDE (plasma-apply-wallpaperimage),
and Windows (ctypes).  Each platform is detected at call time.
"""

import os
import platform
import subprocess
import sys


def set_wallpaper(image_path: str) -> bool:
    """Set the desktop wallpaper to *image_path*.

    Parameters
    ----------
    image_path:
        Absolute path to the image file (PNG or JPEG).

    Returns
    -------
    bool
        ``True`` on success, ``False`` if the platform is unsupported or
        the command fails.
    """
    image_path = os.path.abspath(image_path)
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Wallpaper image not found: {image_path}")

    system = platform.system()

    if system == "Darwin":
        return _set_macos(image_path)
    elif system == "Linux":
        return _set_linux(image_path)
    elif system == "Windows":
        return _set_windows(image_path)
    else:
        print(f"[wallpaper] Unsupported platform: {system}", file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# Platform implementations
# ---------------------------------------------------------------------------

def _set_macos(path: str) -> bool:
    script = (
        f'tell application "Finder" to set desktop picture to POSIX file "{path}"'
    )
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            print(f"[wallpaper] osascript error: {result.stderr.strip()}", file=sys.stderr)
            return False
        return True
    except FileNotFoundError:
        print("[wallpaper] osascript not found (non-macOS?)", file=sys.stderr)
        return False
    except subprocess.TimeoutExpired:
        print("[wallpaper] osascript timed out", file=sys.stderr)
        return False


def _set_linux(path: str) -> bool:
    # Try GNOME first
    try:
        uri = f"file://{path}"
        cmds = [
            ["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri],
            ["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri],
        ]
        for cmd in cmds:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                break
        else:
            return True
    except FileNotFoundError:
        pass

    # Try KDE Plasma
    try:
        result = subprocess.run(
            ["plasma-apply-wallpaperimage", path],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            return True
    except FileNotFoundError:
        pass

    # Try feh (minimal WMs)
    try:
        result = subprocess.run(
            ["feh", "--bg-fill", path],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            return True
    except FileNotFoundError:
        pass

    print(
        "[wallpaper] Could not find gsettings, plasma-apply-wallpaperimage, or feh.",
        file=sys.stderr,
    )
    return False


def _set_windows(path: str) -> bool:
    try:
        import ctypes
        SPI_SETDESKWALLPAPER = 20
        SPIF_UPDATEINIFILE = 0x01
        SPIF_SENDCHANGE = 0x02
        result = ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER, 0, path, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
        )
        return bool(result)
    except Exception as exc:
        print(f"[wallpaper] Windows ctypes error: {exc}", file=sys.stderr)
        return False

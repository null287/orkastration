"""Cross-platform resolver for the local Orca user-data directory."""
import os
import sys
from pathlib import Path


def resolve_orca_data_dir() -> Path:
    """Return the Orca user-data directory from env or platform defaults."""
    override = os.environ.get("ORCA_USER_DATA_PATH")
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "orca"

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "orca"

    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "orca"

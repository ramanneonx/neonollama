"""
N.E.O.N Path Utilities
Handles all path resolution for both dev (source) and bundled (PyInstaller) environments,
and manages migration from local project folders to AppData persistent storage.
"""
import os
import sys
import shutil
import logging

logger = logging.getLogger("neon.path_utils")

# ─── Determine Root Directories ──────────────────────────────────────────────

def get_project_root() -> str:
    """Get the project root — works in dev AND bundled exe."""
    if getattr(sys, 'frozen', False):
        # PyInstaller: _MEIPASS is the temp unpack dir; one level up is app root
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_persistent_root() -> str:
    """
    Get the persistent data root in AppData.
    All user data (memory, logs) lives here so it survives reinstalls.
    """
    app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
    persistent = os.path.join(app_data, "NEON_AI")
    os.makedirs(persistent, exist_ok=True)
    return persistent


def get_persistent_path(*subdirs: str) -> str:
    """Build a path under the persistent AppData root and ensure it exists."""
    path = os.path.join(get_persistent_root(), *subdirs)
    os.makedirs(path, exist_ok=True)
    return path


def get_bundle_path(*subdirs: str) -> str:
    """
    Build a path to bundled assets (frontend, config, etc.).
    In dev mode → project root. In frozen exe → _MEIPASS.
    """
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        base = get_project_root()
    return os.path.join(base, *subdirs)


# ─── One-Time Migration ───────────────────────────────────────────────────────

_MIGRATED_FLAG = os.path.join(get_persistent_root(), ".migrated_v3")

def migrate_local_to_persistent():
    """
    On first run, move local data/ folder to AppData so memory persists
    across reinstalls while keeping the project folder clean.
    """
    if os.path.exists(_MIGRATED_FLAG):
        return  # Already migrated

    root = get_project_root()
    local_data = os.path.join(root, "data")
    persistent_data = get_persistent_path("data")

    if os.path.isdir(local_data):
        for item in os.listdir(local_data):
            src = os.path.join(local_data, item)
            dst = os.path.join(persistent_data, item)
            if not os.path.exists(dst):
                try:
                    if os.path.isdir(src):
                        shutil.copytree(src, dst)
                    else:
                        shutil.copy2(src, dst)
                    logger.info(f"Migrated: {item} → {persistent_data}")
                except Exception as e:
                    logger.warning(f"Migration failed for {item}: {e}")

    # Write migration flag
    with open(_MIGRATED_FLAG, "w") as f:
        f.write("v3")
    logger.info("✅ Data migration to AppData complete.")

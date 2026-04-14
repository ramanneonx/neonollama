"""
Neon File Operations
Copy, cut, move, delete, create, zip, unzip, search files and folders.
"""
import os
import shutil
import subprocess
import logging
import re

logger = logging.getLogger("neon.system_tasks.file_ops")


_desktop_cache = None


def _get_desktop() -> str:
    """Get the real Desktop path (handles custom mapped drives). Cached after first call."""
    global _desktop_cache
    if _desktop_cache is not None:
        return _desktop_cache
    try:
        desktop = subprocess.check_output(
            ["powershell", "-c", "[Environment]::GetFolderPath('Desktop')"],
            text=True, timeout=5
        ).strip()
        _desktop_cache = desktop
        return desktop
    except Exception:
        _desktop_cache = os.path.join(os.path.expanduser("~"), "Desktop")
        return _desktop_cache


def _resolve_path(path: str) -> str:
    """Resolve relative paths to Desktop, absolute paths stay as-is."""
    if not os.path.isabs(path):
        return os.path.join(_get_desktop(), path)
    return path


def execute_file_operation(action: str, target: str, extra: str = "") -> str:
    """
    Execute a file system operation.
    
    Args:
        action: mkdir, write, read, delete, copy_file, move_file, list, append, zip, unzip, search
        target: Primary file/folder path
        extra: Secondary arg (content for write, destination for copy/move)
    """
    try:
        from core.confirmation import secure_execute
        return secure_execute("manage_file_system", f"{action} {target}",
                              _do_file_op, action, target, extra)
    except Exception as e:
        return str(e)


def _do_file_op(action: str, target: str, extra: str = "") -> str:
    a = action.lower().strip()
    path = _resolve_path(target)

    if a == "mkdir":
        os.makedirs(path, exist_ok=True)
        return f"Folder created: {path}"

    elif a == "write":
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(extra)
        return f"File written: {path}"

    elif a == "append":
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n" + extra)
        return f"Content appended to: {path}"

    elif a == "read":
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return content[:2000]

    elif a == "delete":
        if os.path.isfile(path):
            os.remove(path)
        elif os.path.isdir(path):
            shutil.rmtree(path)
        else:
            return f"Not found: {path}"
        return f"Deleted: {path}"

    elif a in ("copy", "copy_file"):
        dest = _resolve_path(extra) if extra else path + "_copy"
        if os.path.isfile(path):
            shutil.copy2(path, dest)
        else:
            shutil.copytree(path, dest)
        return f"Copied: {path} → {dest}"

    elif a in ("move", "move_file"):
        dest = _resolve_path(extra) if extra else path
        shutil.move(path, dest)
        return f"Moved: {path} → {dest}"

    elif a == "rename":
        if extra:
            new_path = os.path.join(os.path.dirname(path), extra)
            os.rename(path, new_path)
            return f"Renamed: {path} → {new_path}"
        return "Rename requires a new name."

    elif a == "list":
        if os.path.isdir(path):
            items = os.listdir(path)
            return f"Contents of {path}:\n" + "\n".join(items) if items else "Empty."
        return f"Not a directory: {path}"

    elif a == "zip":
        shutil.make_archive(path, 'zip', path)
        return f"Zipped: {path}.zip"

    elif a == "unzip":
        dest = extra if extra else os.path.dirname(path)
        shutil.unpack_archive(path, dest)
        return f"Unzipped: {path} → {dest}"

    elif a == "search":
        return _search_files(target)
        
    elif a == "scan":
        return scan_files(path)

    else:
        return f"Unknown file action: {a}"


def scan_files(path: str) -> str:
    """Run a Windows Defender scan on the specified path."""
    if not os.path.exists(path):
        return f"Error: Path {path} does not exist for scanning."
        
    defender_path = r"C:\ProgramFiles\Windows Defender\MpCmdRun.exe"
    # Fallback paths
    paths = [
        r"C:\Program Files\Windows Defender\MpCmdRun.exe",
        r"C:\ProgramData\Microsoft\Windows Defender\Platform\4.18.23050.5-0\MpCmdRun.exe"
    ]
    
    cmd_path = None
    for p in paths:
        if os.path.exists(p):
            cmd_path = p
            break
            
    if not cmd_path:
        return "Could not locate Windows Defender MpCmdRun.exe to perform the scan."
        
    try:
        # MpCmdRun.exe -Scan -ScanType 3 -File <path>
        result = subprocess.run(
            [cmd_path, "-Scan", "-ScanType", "3", "-File", path],
            capture_output=True, text=True, timeout=60
        )
        # Note: Return code 0 usually means no malware, 2 means malware found.
        # But we'll just parse the stdout
        output = result.stdout.strip()
        if "found no threats" in output.lower():
            return f"Scan complete. No threats found in {os.path.basename(path)}."
        elif "found" in output.lower() and "threat" in output.lower():
            return f"WARNING: Threats may have been found in {os.path.basename(path)}. Please check Windows Security."
        else:
            return f"Scan finished: {output[:300]}..."
    except Exception as e:
        return f"Scan failed to execute: {e}"


def _search_files(query: str, base_dir: str = None) -> str:
    """Search for files matching a query."""
    if base_dir is None:
        base_dir = _get_desktop()

    matches = []
    query_lower = query.lower()
    try:
        for root, dirs, files in os.walk(base_dir):
            for f in files:
                if query_lower in f.lower():
                    matches.append(os.path.join(root, f))
                if len(matches) >= 20:
                    break
            if len(matches) >= 20:
                break
    except Exception:
        pass

    if matches:
        return f"Found {len(matches)} files:\n" + "\n".join(matches[:20])
    return f"No files found matching '{query}'"

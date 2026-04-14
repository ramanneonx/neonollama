"""
Neon App Control
Open/close applications with fuzzy matching and window focus.
"""
import os
import sys
import subprocess
import logging

logger = logging.getLogger("neon.system_tasks.app_control")

# App command map (common apps)
APP_MAPPINGS = {
    "notepad": "notepad",
    "calculator": "calc",
    "calc": "calc",
    "chrome": "chrome",
    "google chrome": "chrome",
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "command prompt": "cmd",
    "cmd": "cmd",
    "terminal": "cmd",
    "control panel": "control",
    "settings": "start ms-settings:",
    "paint": "mspaint",
    "wordpad": "write",
    "task manager": "taskmgr",
    "file explorer": "explorer",
    "explorer": "explorer",
    "vs code": os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    "vscode": os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    "postman": os.path.expandvars(r"%LOCALAPPDATA%\Postman\Postman.exe"),
}


def open_application(app_name: str) -> str:
    """Open an application by name."""
    try:
        app_lower = app_name.lower().strip()
        app_command = APP_MAPPINGS.get(app_lower, app_lower)

        # Check if it's a URL
        if app_lower.startswith("http://") or app_lower.startswith("https://"):
            os.system(f'start "" "{app_lower}"')
            return f"Opening URL: {app_lower}"

        # Try to open as a registered app or path
        if os.path.exists(app_command):
            subprocess.Popen([app_command], shell=False)
        else:
            os.system(f'start "" "{app_command}"')

        return f"Opened: {app_name}"
    except Exception as e:
        logger.error(f"Failed to open {app_name}: {e}")
        return f"Failed to open {app_name}: {e}"


def close_application(window_title: str) -> str:
    """Close an application by window title."""
    try:
        import win32gui
        import win32con

        closed = False

        def enum_handler(hwnd, _):
            nonlocal closed
            if win32gui.IsWindowVisible(hwnd):
                if window_title.lower() in win32gui.GetWindowText(hwnd).lower():
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    closed = True

        win32gui.EnumWindows(enum_handler, None)
        if closed:
            return f"Closed: {window_title}"
        else:
            # Try taskkill as fallback
            result = subprocess.run(
                ["taskkill", "/IM", f"{window_title}.exe", "/F"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return f"Force-closed: {window_title}"
            return f"Could not find window: {window_title}"
    except ImportError:
        # No win32gui, use taskkill
        result = subprocess.run(
            ["taskkill", "/IM", f"{window_title}.exe", "/F"],
            capture_output=True, text=True
        )
        return result.stdout.strip() or result.stderr.strip() or f"Attempted to close: {window_title}"
    except Exception as e:
        return f"Failed to close {window_title}: {e}"


def focus_window(title_keyword: str) -> bool:
    """Focus a window by title keyword."""
    try:
        import pygetwindow as gw
        import time
        time.sleep(0.5)

        for window in gw.getAllWindows():
            if title_keyword.lower() in window.title.lower():
                if window.isMinimized:
                    window.restore()
                window.activate()
                return True
        return False
    except Exception:
        return False


def list_running_apps() -> str:
    """List currently running application windows."""
    try:
        import pygetwindow as gw
        windows = [w.title for w in gw.getAllWindows() if w.title.strip() and w.isVisible]
        if windows:
            return "Running windows:\n" + "\n".join(f"  • {w}" for w in windows[:20])
        return "No visible windows found."
    except Exception:
        # Fallback to tasklist
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True, text=True
        )
        lines = result.stdout.strip().split("\n")[:20]
        return "Running processes:\n" + "\n".join(lines)

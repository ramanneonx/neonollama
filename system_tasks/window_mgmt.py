"""
Neon Window Management
Minimize, maximize, switch, fullscreen, show desktop.
"""
import logging
import subprocess

logger = logging.getLogger("neon.system_tasks.window_mgmt")


def minimize_window(title: str = None) -> str:
    """Minimize a window by title, or the active window."""
    try:
        import pygetwindow as gw
        if title:
            for w in gw.getAllWindows():
                if title.lower() in w.title.lower():
                    w.minimize()
                    return f"Minimized: {w.title}"
            return f"Window not found: {title}"
        else:
            import pyautogui
            pyautogui.hotkey('win', 'down')
            return "Minimized active window."
    except Exception as e:
        return f"Failed to minimize: {e}"


def maximize_window(title: str = None) -> str:
    """Maximize a window by title, or the active window."""
    try:
        import pygetwindow as gw
        if title:
            for w in gw.getAllWindows():
                if title.lower() in w.title.lower():
                    w.maximize()
                    return f"Maximized: {w.title}"
            return f"Window not found: {title}"
        else:
            import pyautogui
            pyautogui.hotkey('win', 'up')
            return "Maximized active window."
    except Exception as e:
        return f"Failed to maximize: {e}"


def restore_window(title: str = None) -> str:
    """Restore a minimized window."""
    if not title:
        try:
            import pyautogui
            pyautogui.hotkey('win', 'up')
            return "Restored active window."
        except Exception as e:
            return f"Failed to restore: {e}"
    try:
        import pygetwindow as gw
        for w in gw.getAllWindows():
            if title.lower() in w.title.lower():
                w.restore()
                w.activate()
                return f"Restored: {w.title}"
        return f"Window not found: {title}"
    except Exception as e:
        return f"Failed to restore: {e}"


def switch_window() -> str:
    """Alt+Tab to switch windows."""
    try:
        import pyautogui
        pyautogui.hotkey('alt', 'tab')
        return "Switched window."
    except Exception as e:
        return f"Failed to switch: {e}"


def show_desktop() -> str:
    """Show desktop (minimize all windows)."""
    try:
        import pyautogui
        pyautogui.hotkey('win', 'd')
        return "Showing desktop."
    except Exception as e:
        return f"Failed to show desktop: {e}"


def close_active_window() -> str:
    """Close the currently active window."""
    try:
        import pyautogui
        pyautogui.hotkey('alt', 'F4')
        return "Closed active window."
    except Exception as e:
        return f"Failed to close window: {e}"


def snap_window(direction: str = "left") -> str:
    """Snap window to left/right half of screen."""
    try:
        import pyautogui
        if direction == "left":
            pyautogui.hotkey('win', 'left')
        elif direction == "right":
            pyautogui.hotkey('win', 'right')
        return f"Snapped window {direction}."
    except Exception as e:
        return f"Failed to snap: {e}"

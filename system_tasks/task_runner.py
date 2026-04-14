"""
N.E.O.N Task Runner
Central macro registry — zero-latency hotkey and OS command executor.
All 60+ macros are registered here. Called from the intent_router fast-path.
"""
import os
import subprocess
import logging

logger = logging.getLogger("neon.task_runner")


def execute_macro(macro_name: str) -> str:
    """Execute a named macro. Returns result string."""
    handler = MACRO_REGISTRY.get(macro_name)
    if handler:
        try:
            return handler()
        except Exception as e:
            logger.error(f"Macro '{macro_name}' failed: {e}")
            return f"Failed: {e}"
    logger.warning(f"Unknown macro: {macro_name}")
    return f"Unknown macro: '{macro_name}'"


# ─── Keyboard Shortcuts ───────────────────────────────────────────────────────
def _hk(*keys):
    """Helper: press a pyautogui hotkey."""
    import pyautogui
    pyautogui.hotkey(*keys)


def _press(key):
    import pyautogui
    pyautogui.press(key)


def _copy():          _hk('ctrl', 'c');   return "Copied to clipboard."
def _cut():           _hk('ctrl', 'x');   return "Cut to clipboard."
def _paste():         _hk('ctrl', 'v');   return "Pasted from clipboard."
def _select_all():    _hk('ctrl', 'a');   return "Selected all."
def _undo():          _hk('ctrl', 'z');   return "Undo done."
def _redo():          _hk('ctrl', 'y');   return "Redo done."
def _press_enter():   _press('enter');    return "Enter pressed."
def _press_escape():  _press('escape');   return "Escape pressed."
def _save():          _hk('ctrl', 's');   return "Saved."
def _fullscreen():    _press('f11');      return "Fullscreen toggled."

# ─── Media ────────────────────────────────────────────────────────────────────
def _vol_up():
    for _ in range(5): _press('volumeup')
    return "Volume up."

def _vol_down():
    for _ in range(5): _press('volumedown')
    return "Volume down."

def _vol_mute():   _press('volumemute'); return "Muted/Unmuted."
def _media_play(): _press('playpause');  return "Play/Pause toggled."
def _media_next(): _press('nexttrack');  return "Next track."
def _media_prev(): _press('prevtrack');  return "Previous track."

# ─── Window & Desktop ─────────────────────────────────────────────────────────
def _show_desktop():   _hk('win', 'd');     return "Showing desktop."
def _close_window():   _hk('alt', 'F4');    return "Window closed."
def _switch_window():  _hk('alt', 'tab');   return "Window switched."
def _task_view():      _hk('win', 'tab');   return "Task view opened."
def _new_virtual():    _hk('win', 'ctrl', 'd'); return "New virtual desktop created."

# ─── Settings Pages ───────────────────────────────────────────────────────────
def _ms(page):
    os.system(f"start ms-settings:{page}")

def _settings_wifi():      _ms("network-wifi");         return "WiFi Settings opened."
def _settings_bluetooth(): _ms("bluetooth");            return "Bluetooth Settings opened."
def _settings_display():   _ms("display");              return "Display Settings opened."
def _settings_sound():     _ms("sound");                return "Sound Settings opened."
def _settings_main():      os.system("start ms-settings:"); return "Windows Settings opened."

# ─── App Launchers ────────────────────────────────────────────────────────────
def _app_calc():     os.system("start calc");        return "Calculator launched."
def _app_notepad():  os.system("start notepad");     return "Notepad launched."
def _app_cmd():      os.system("start cmd");         return "Terminal launched."
def _app_taskmgr():  os.system("start taskmgr");     return "Task Manager launched."
def _app_explorer(): os.system("start explorer");    return "File Explorer launched."
def _app_chrome():   os.system("start chrome");      return "Chrome launched."
def _app_spotify():
    try:
        subprocess.Popen(["spotify.exe"], shell=True)
    except Exception:
        os.system("start spotify:")
    return "Spotify launched."

# ─── Power ────────────────────────────────────────────────────────────────────
def _sys_lock():     os.system("rundll32.exe user32.dll,LockWorkStation"); return "PC locked."
def _sys_sleep():    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0"); return "PC sleeping."
def _sys_empty_bin():
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
        capture_output=True
    )
    return "Recycle Bin emptied."

def _sys_screenshot():
    try:
        import pyautogui, datetime, os
        fname = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path  = os.path.join(os.path.expanduser("~"), "Desktop", fname)
        pyautogui.screenshot(path)
        return f"Screenshot saved: {path}"
    except Exception as e:
        return f"Screenshot failed: {e}"

def _sys_dark_mode():
    from system_tasks.system_settings import toggle_dark_mode
    return toggle_dark_mode()


# ─── Master Registry ──────────────────────────────────────────────────────────
MACRO_REGISTRY: dict = {
    # Keyboard
    "copy":         _copy,
    "cut":          _cut,
    "paste":        _paste,
    "select_all":   _select_all,
    "undo":         _undo,
    "redo":         _redo,
    "press_enter":  _press_enter,
    "press_escape": _press_escape,
    "save":         _save,
    "fullscreen":   _fullscreen,

    # Media
    "volume_up":    _vol_up,
    "volume_down":  _vol_down,
    "volume_mute":  _vol_mute,
    "media_play":   _media_play,
    "media_next":   _media_next,
    "media_prev":   _media_prev,

    # Window
    "show_desktop":  _show_desktop,
    "close_window":  _close_window,
    "switch_window": _switch_window,
    "task_view":     _task_view,
    "new_virtual":   _new_virtual,

    # Settings
    "settings_wifi":      _settings_wifi,
    "settings_bluetooth": _settings_bluetooth,
    "settings_display":   _settings_display,
    "settings_sound":     _settings_sound,
    "settings_main":      _settings_main,
    "sys_dark_mode":      _sys_dark_mode,

    # Apps
    "app_calculator": _app_calc,
    "app_notepad":    _app_notepad,
    "app_cmd":        _app_cmd,
    "app_taskmgr":    _app_taskmgr,
    "app_explorer":   _app_explorer,
    "app_chrome":     _app_chrome,
    "app_spotify":    _app_spotify,

    # Power
    "sys_lock":       _sys_lock,
    "sys_sleep":      _sys_sleep,
    "sys_empty_bin":  _sys_empty_bin,
    "sys_screenshot": _sys_screenshot,
}

"""
N.E.O.N System Mode
Handles all OS-level commands — file ops, app control, window management,
browser, media, power, clipboard, and system info.
"""
import re
import os
import sys
import logging

logger = logging.getLogger("neon.modes.system")


def execute_system_command(command: str, confirmed: bool = False) -> str:
    """
    Parse and execute a system command.
    Returns result string, or 'confirm_needed:<action>' for risky operations.
    """
    cmd = command.lower().strip()

    # ─── File Operations ──────────────────────────────────────────────────────
    if any(kw in cmd for kw in ["create folder", "make folder", "mkdir", "make directory", "new folder"]):
        name = _after(cmd, ["called", "named", "folder", "directory", "mkdir", "new"])
        if name:
            from system_tasks.file_ops import execute_file_operation
            return execute_file_operation("mkdir", name)

    if "delete" in cmd and any(kw in cmd for kw in ["file", "folder", "directory"]):
        target = _after(cmd, ["delete", "remove"])
        if not confirmed:
            return f"confirm_needed:Delete '{target}'?"
        from system_tasks.file_ops import execute_file_operation
        return execute_file_operation("delete", target)

    if "copy" in cmd and ("file" in cmd or "folder" in cmd):
        # handled by fast-path; fallback here
        from system_tasks.file_ops import execute_file_operation
        return execute_file_operation("copy_file", _after(cmd, ["copy"]))

    if any(cmd.startswith(p) for p in ["read file", "show file", "open file"]):
        target = _after(cmd, ["read", "show", "open"])
        from system_tasks.file_ops import execute_file_operation
        return execute_file_operation("read", target)

    # ─── App Control ──────────────────────────────────────────────────────────
    if cmd.startswith("open "):
        target = command[5:].strip()
        if target.startswith("http") or ("." in target and " " not in target):
            from system_tasks.browser_control import open_url
            return open_url(target)
        from system_tasks.app_control import open_application
        return open_application(target)

    if any(cmd.startswith(p + " ") for p in ["close", "quit", "exit", "kill"]):
        target = re.sub(r"^(close|quit|exit|kill)\s+", "", cmd).strip()
        from system_tasks.app_control import close_application
        return close_application(target)

    # ─── Volume & Media ───────────────────────────────────────────────────────
    if "volume up" in cmd or "louder" in cmd or "increase volume" in cmd:
        from system_tasks.system_settings import volume_up
        return volume_up()

    if "volume down" in cmd or "softer" in cmd or "quieter" in cmd or "lower volume" in cmd:
        from system_tasks.system_settings import volume_down
        return volume_down()

    if ("mute" in cmd or "unmute" in cmd) and any(kw in cmd for kw in ["volume", "audio", "sound", "mic"]):
        from system_tasks.system_settings import volume_mute
        return volume_mute()

    if any(kw in cmd for kw in ["pause", "play", "resume"]) and any(kw in cmd for kw in ["music", "song", "video", "media", "track"]):
        from system_tasks.system_settings import media_play_pause
        return media_play_pause()

    if any(kw in cmd for kw in ["next track", "skip track", "next song"]):
        from system_tasks.system_settings import media_next
        return media_next()

    if any(kw in cmd for kw in ["previous track", "prev track", "last song"]):
        from system_tasks.system_settings import media_prev
        return media_prev()

    # ─── Screenshots ──────────────────────────────────────────────────────────
    if "screenshot" in cmd or "screen shot" in cmd:
        try:
            import pyautogui, datetime
            fname = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            path  = os.path.join(os.path.expanduser("~"), "Desktop", fname)
            pyautogui.screenshot(path)
            return f"Screenshot saved: {path}"
        except Exception as e:
            return f"Screenshot failed: {e}"

    # ─── Window Management ────────────────────────────────────────────────────
    if "show desktop" in cmd or ("minimize" in cmd and "all" in cmd):
        from system_tasks.window_mgmt import show_desktop
        return show_desktop()

    if "minimize" in cmd:
        from system_tasks.window_mgmt import minimize_window
        return minimize_window()

    if "maximize" in cmd:
        from system_tasks.window_mgmt import maximize_window
        return maximize_window()

    if "switch window" in cmd or "alt tab" in cmd:
        from system_tasks.window_mgmt import switch_window
        return switch_window()

    # ─── Browser ──────────────────────────────────────────────────────────────
    if "search" in cmd and "google" in cmd:
        query = _after(cmd, ["for", "google", "search"])
        from system_tasks.browser_control import search_google
        return search_google(query)

    if "search" in cmd and "youtube" in cmd:
        query = _after(cmd, ["for", "youtube", "search"])
        from system_tasks.browser_control import search_youtube
        return search_youtube(query)

    if "new tab" in cmd:
        from system_tasks.browser_control import new_tab
        return new_tab()

    if "close tab" in cmd:
        from system_tasks.browser_control import close_tab
        return close_tab()

    if "incognito" in cmd or "private" in cmd:
        from system_tasks.browser_control import incognito_mode
        return incognito_mode()

    # ─── Brightness ───────────────────────────────────────────────────────────
    if "brightness up" in cmd or "increase brightness" in cmd:
        from system_tasks.system_settings import brightness_up
        return brightness_up()

    if "brightness down" in cmd or "decrease brightness" in cmd:
        from system_tasks.system_settings import brightness_down
        return brightness_down()

    # ─── Settings Shortcuts ────────────────────────────────────────────────────
    if "dark mode" in cmd:
        from system_tasks.system_settings import toggle_dark_mode
        return toggle_dark_mode()

    if "bluetooth" in cmd:
        from system_tasks.system_settings import bluetooth_settings
        return bluetooth_settings()

    if any(kw in cmd for kw in ["wifi settings", "network settings", "wi-fi settings"]):
        from system_tasks.system_settings import open_settings
        return open_settings("wifi")

    if "settings" in cmd:
        from system_tasks.system_settings import open_settings
        return open_settings()

    # ─── Power Controls ───────────────────────────────────────────────────────
    if "lock" in cmd and any(kw in cmd for kw in ["pc", "computer", "screen", "system", "my"]):
        from system_tasks.system_settings import lock_screen
        return lock_screen()

    if "sleep" in cmd and any(kw in cmd for kw in ["pc", "computer", "system"]):
        from system_tasks.system_settings import sleep_pc
        return sleep_pc()

    if "shutdown" in cmd or "shut down" in cmd:
        if not confirmed:
            return "confirm_needed:Shut down the PC?"
        from system_tasks.system_settings import shutdown_pc
        return shutdown_pc()

    if "restart" in cmd or "reboot" in cmd:
        if not confirmed:
            return "confirm_needed:Restart the PC?"
        from system_tasks.system_settings import restart_pc
        return restart_pc()

    if "empty" in cmd and any(kw in cmd for kw in ["recycle", "bin", "trash"]):
        if not confirmed:
            return "confirm_needed:Empty the Recycle Bin?"
        from system_tasks.system_settings import empty_recycle_bin
        return empty_recycle_bin()

    # ─── System Info ──────────────────────────────────────────────────────────
    if any(kw in cmd for kw in ["cpu", "ram", "disk", "battery", "system status", "performance"]):
        from system_tasks.system_settings import get_system_status
        return get_system_status()

    if "ip" in cmd and any(kw in cmd for kw in ["address", "config"]):
        from system_tasks.system_settings import get_ip_address
        return get_ip_address()

    if any(kw in cmd for kw in ["what time", "current time", "what date"]):
        from system_tasks.system_settings import get_time_info
        return get_time_info()

    # ─── Clipboard Macros ─────────────────────────────────────────────────────
    for macro in ["select_all", "undo", "redo", "copy", "paste", "cut"]:
        kw = macro.replace("_", " ")
        if kw in cmd or cmd.strip() == kw.split("_")[0]:
            from system_tasks.task_runner import execute_macro
            return execute_macro(macro)

    if "task manager" in cmd:
        from system_tasks.app_control import open_application
        return open_application("taskmgr")

    # ─── Memory Export ────────────────────────────────────────────────────────
    if "export" in cmd and "memory" in cmd:
        from memory.long_term import export_memory_files
        return export_memory_files()

    # ─── N.E.O.N. About ───────────────────────────────────────────────────────
    if ("about" in cmd or "who are you" in cmd) and any(kw in cmd for kw in ["neon", "you", "assistant"]):
        return (
            "N.E.O.N v3.0 — 'Not Everyone On Network'\n"
            "Your Sentient Co-Pilot. Built with 🧠 + ⚡\n"
            "Archetypes: NEXUS | ORACLE | VANGUARD | GHOST\n"
            "Support: UPI raman8@fam"
        )

    # ─── Fallback: try as app name ────────────────────────────────────────────
    noise = ["hello", "hi ", "hey", "who are", "what can", "how are", "good morning", "tell me"]
    if len(cmd.split()) <= 4 and not any(n in cmd for n in noise):
        from system_tasks.app_control import open_application
        return open_application(command.strip())

    return "I'm not sure how to handle that system command. Try rephrasing."


def _after(text: str, keywords: list[str]) -> str:
    """Extract meaningful text after the last keyword occurrence."""
    for kw in keywords:
        if kw in text:
            parts = text.split(kw, 1)
            result = parts[-1].strip()
            result = re.sub(r'^(a |the |my |called |named |file |folder |directory )', '', result).strip()
            if result:
                return result
    return text

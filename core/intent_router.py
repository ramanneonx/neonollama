"""
N.E.O.N Intent Router
Classifies user commands into execution modes:
  "system"  → OS tasks (fast-path regex, no LLM needed)
  "ollama"  → Offline LLM chat
  "api"     → Cloud API Chat
50+ regex-based zero-latency fast-path macro interceptor.
"""
import re
import logging

logger = logging.getLogger("neon.intent_router")

# ─────────────────────────────────────────────────────────────────────────────
#  Mode Classification Keywords
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_KEYWORDS = [
    "open", "close", "delete", "copy", "move", "rename",
    "volume", "brightness", "shutdown", "restart", "screenshot",
    "minimize", "maximize", "create folder", "empty trash", "empty recycle",
    "lock", "sleep", "mute", "unmute", "wifi", "bluetooth", "dark mode",
    "export memory", "task manager", "notepad", "calculator", "chrome", "explorer",
    "select all", "undo", "redo", "press enter", "press escape",
    "switch window", "show desktop", "next track", "previous track",
    "play", "pause", "fullscreen", "new tab", "close tab",
    "what time", "battery", "disk space", "cpu", "ram usage", "ip address",
    "scan", "virus", "wallpaper",
]

API_TRIGGERS = [
    "use gpt", "use gemini", "use grok", "switch to cloud",
    "use openai", "use api", "cloud mode", "online mode",
    "use groq",
]


def classify_intent(text: str) -> str:
    """Returns 'system', 'api', or 'ollama'."""
    t = text.lower().strip()
    if any(kw in t for kw in API_TRIGGERS):
        return "api"
    if any(kw in t for kw in SYSTEM_KEYWORDS):
        return "system"
    return "ollama"


# ─────────────────────────────────────────────────────────────────────────────
#  Fast-Path Macro Patterns (zero-latency intercepts)
# ─────────────────────────────────────────────────────────────────────────────

MACRO_PATTERNS: dict[str, list[str]] = {
    # Clipboard & Keyboard
    "copy":          [r"copy\s+(?:that|this|it)"],
    "cut":           [r"cut\s+(?:that|this|it)"],
    "paste":         [r"paste\s+(?:that|here|it)"],
    "select_all":    [r"select\s+all"],
    "undo":          [r"undo\s*(?:that|this|it)?", r"go\s+back"],
    "redo":          [r"redo\s*(?:that|this|it)?"],
    "press_enter":   [r"press\s+enter", r"hit\s+enter"],
    "press_escape":  [r"press\s+(?:escape|esc)", r"hit\s+escape", r"cancel\s+that"],

    # Media
    "volume_up":     [r"(?:turn\s+up|increase|raise)\s+(?:the\s+)?volume",
                      r"volume\s+up", r"make\s+it\s+louder"],
    "volume_down":   [r"(?:turn\s+down|decrease|lower)\s+(?:the\s+)?volume",
                      r"volume\s+down", r"make\s+it\s+(?:softer|quieter)"],
    "volume_mute":   [r"(?:mute|unmute)\s*(?:the\s+)?(?:volume|audio|sound)?",
                      r"shut\s+up", r"be\s+quiet", r"^mute$", r"^unmute$"],
    "media_play":    [r"(?:play|pause|resume)\s+(?:the\s+)?(?:media|music|video|song)"],
    "media_next":    [r"(?:next|skip)\s+(?:the\s+)?(?:track|song|music)"],
    "media_prev":    [r"(?:previous|last|prev)\s+(?:the\s+)?(?:track|song|music)"],

    # Window & Desktop
    "show_desktop":  [r"(?:show|go\s+to|open)\s+(?:the\s+)?desktop",
                      r"minimize\s+all"],
    "close_window":  [r"(?:close|exit|quit|kill)\s+(?:this\s+)?(?:window|app|application|tab|program)"],
    "switch_window": [r"switch\s+(?:window|app)", r"alt\s+tab"],
    "fullscreen":    [r"(?:toggle\s+)?fullscreen", r"full\s+screen"],

    # Settings shortcuts
    "settings_wifi":      [r"open\s+(?:the\s+)?(?:wifi|network|wi-fi)\s+settings?"],
    "settings_bluetooth": [r"open\s+(?:the\s+)?bluetooth\s+settings?"],
    "settings_display":   [r"open\s+(?:the\s+)?display\s+settings?"],
    "settings_sound":     [r"open\s+(?:the\s+)?(?:sound|audio)\s+settings?"],
    "settings_main":      [r"open\s+(?:the\s+)?(?:windows\s+)?settings?$"],
    "sys_dark_mode":      [r"(?:enable\s+|turn\s+on\s+|toggle\s+)?dark\s+mode"],

    # App Launchers
    "app_calculator": [r"(?:open|launch|start)\s+(?:the\s+)?calc(?:ulator)?"],
    "app_notepad":    [r"(?:open|launch|start)\s+(?:the\s+)?(?:notepad|note\s*pad)"],
    "app_cmd":        [r"(?:open|launch|start)\s+(?:the\s+)?(?:command\s+prompt|cmd|terminal)"],
    "app_taskmgr":    [r"(?:open|launch|start)\s+(?:the\s+)?task\s+manager"],
    "app_explorer":   [r"(?:open|launch|start)\s+(?:the\s+)?(?:file\s+)?explorer"],
    "app_chrome":     [r"(?:open|launch|start)\s+(?:the\s+)?(?:google\s+)?(?:chrome|browser)",
                       r"open\s+browser"],
    "app_spotify":    [r"(?:open|launch|start)\s+spotify"],

    # Power
    "sys_lock":      [r"lock\s+(?:the\s+)?(?:pc|computer|system|screen|my)"],
    "sys_sleep":     [r"sleep\s+(?:the\s+)?(?:pc|computer|system)", r"go\s+to\s+sleep"],
    "sys_empty_bin": [r"empty\s+(?:the\s+)?(?:recycle\s+)?bin", r"clear\s+trash"],

    # Screenshot
    "sys_screenshot": [r"take\s+a?\s*(?:screenshot|screen\s*shot|snap)"],
}

# File operation patterns
FILE_PATTERNS: dict[str, list[str]] = {
    "mkdir":     [r"(?:create|make)\s+(?:a\s+)?(?:folder|directory)\s+(?:called\s+|named\s+)?(.+)",
                  r"mkdir\s+(.+)"],
    "write":     [r"(?:create|write)\s+(?:a\s+)?file\s+(?:called|named)\s+(.+?)\s+with\s+(?:content|text)?\s*(.+)"],
    "read":      [r"(?:read|show|open)\s+(?:the\s+)?file\s+(.+)"],
    "delete":    [r"(?:delete|remove|rm)\s+(?:the\s+)?(?:file|folder|directory)\s+(.+)"],
    "copy_file": [r"copy\s+(.+?)\s+(?:to|into)\s+(.+)"],
    "move_file": [r"move\s+(.+?)\s+(?:to|into)\s+(.+)"],
    "list":      [r"list\s+(?:files\s+in\s+|contents?\s+of\s+)?(.+)"],
}


def check_fast_path(command: str) -> dict | None:
    """
    Zero-latency intercept. Returns result dict if matched, else None.
    Checked before any LLM call.
    """
    c = command.lower().strip()

    # 1. Macro patterns
    for macro_name, patterns in MACRO_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, c, re.IGNORECASE):
                logger.info(f"⚡ fast-path macro: {macro_name}")
                try:
                    from system_tasks.task_runner import execute_macro
                    result = execute_macro(macro_name)
                    return {"output": f"✅ {result}", "fast_path": True}
                except Exception as e:
                    return {"output": f"Error: {e}", "fast_path": True}

    # 2. File operation patterns
    for action, patterns in FILE_PATTERNS.items():
        for pat in patterns:
            m = re.search(pat, c, re.IGNORECASE)
            if m:
                logger.info(f"⚡ fast-path file op: {action}")
                try:
                    from system_tasks.file_ops import execute_file_operation
                    groups = m.groups()
                    target = groups[0].strip() if groups else ""
                    extra  = groups[1].strip() if len(groups) > 1 else ""
                    result = execute_file_operation(action, target, extra)
                    return {"output": f"✅ {result}", "fast_path": True}
                except Exception as e:
                    return {"output": f"Error: {e}", "fast_path": True}

    return None  # pass to LLM

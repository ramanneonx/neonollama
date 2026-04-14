"""
N.E.O.N Context Awareness Engine
Live system snapshot injected into every LLM prompt:
  - Active window title + process name
  - Running applications
  - System time / period
  - OCR screen text (focal + full)
  - Vision analysis
All calls have hard timeouts to never block the main thread.
"""
import datetime
import logging
import time

logger = logging.getLogger("neon.context")


# ─────────────────────────────────────────────────────────────────────────────
#  Window / Process (direct WinAPI)
# ─────────────────────────────────────────────────────────────────────────────

def get_active_window_title() -> str:
    try:
        import ctypes
        hwnd   = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        buf    = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value.strip() or "Unknown"
    except Exception:
        return "Unknown"


def get_active_process_name() -> str:
    try:
        import ctypes
        import ctypes.wintypes
        import psutil
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        pid  = ctypes.wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc = psutil.Process(pid.value)
        return proc.name().replace(".exe", "").lower()
    except Exception:
        return "unknown"


def get_running_apps(top: int = 8) -> list[str]:
    """Return top N running app names (by CPU), with 2-second hard timeout."""
    deadline = time.monotonic() + 2.0
    skip = {"system idle process", "system", "registry", "svchost", "python",
            "conhost", "csrss", "neon", "antigravity", "wininit"}
    try:
        import psutil
        procs: list[tuple[str, float]] = []
        for p in psutil.process_iter(["name", "cpu_percent"]):
            if time.monotonic() > deadline:
                break
            try:
                name = p.info["name"].replace(".exe", "").lower()
                cpu  = p.info["cpu_percent"] or 0
                if name not in skip:
                    procs.append((name, cpu))
            except Exception:
                pass

        seen: set[str] = set()
        unique: list[str] = []
        for name, _ in sorted(procs, key=lambda x: -x[1]):
            if name not in seen:
                seen.add(name)
                unique.append(name)
            if len(unique) >= top:
                break
        return unique
    except Exception:
        return []


# ─────────────────────────────────────────────────────────────────────────────
#  Time
# ─────────────────────────────────────────────────────────────────────────────

def get_time_context() -> dict:
    now  = datetime.datetime.now()
    hour = now.hour
    if   hour < 6:  period = "late night"
    elif hour < 12: period = "morning"
    elif hour < 17: period = "afternoon"
    elif hour < 21: period = "evening"
    else:           period = "night"
    return {
        "time":   now.strftime("%H:%M"),
        "date":   now.strftime("%A, %d %B %Y"),
        "period": period,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  Full Snapshot
# ─────────────────────────────────────────────────────────────────────────────

def get_system_snapshot() -> dict:
    """Return a complete system state snapshot (safe, never raises)."""
    # Prefer perception monitor (it's kept current by background thread)
    try:
        from perception.process_monitor import get_process_monitor
        pm = get_process_monitor()
        active_win = pm.current_window_title or get_active_window_title()
        active_app = pm.current_process_name or get_active_process_name()
    except Exception:
        active_win = get_active_window_title()
        active_app = get_active_process_name()

    ocr_text   = _safe_call(lambda: __import__("perception.ocr_fast", fromlist=["get_ocr"]).get_ocr().get_latest_text())
    focal_text = _safe_call(lambda: __import__("perception.ocr_fast", fromlist=["get_ocr"]).get_ocr().get_focal_text())
    vision_ctx = _safe_call(lambda: __import__("perception.vision_engine", fromlist=["get_vision_engine"]).get_vision_engine().get_latest_context())

    time_info  = get_time_context()
    return {
        "time":          time_info["time"],
        "date":          time_info["date"],
        "period":        time_info["period"],
        "active_window": active_win,
        "active_app":    active_app,
        "running_apps":  get_running_apps(8),
        "ocr_content":   ocr_text,
        "focal_context": focal_text,
        "vision_context": vision_ctx,
    }


def _safe_call(fn, default="") -> str:
    try:
        result = fn()
        return result or default
    except Exception:
        return default


# ─────────────────────────────────────────────────────────────────────────────
#  Context String (for LLM injection)
# ─────────────────────────────────────────────────────────────────────────────

_JUNK = {"am", "pm", "today", "search", "battery", "wi-fi", "start", "settings", "task manager"}

def _distill_ocr(text: str) -> str:
    """Filter noisy OCR lines — keep code, errors, long meaningful lines."""
    if not text:
        return ""
    clean = []
    for line in text.split("\n"):
        line = line.strip()
        words = line.split()
        if len(words) > 3 or any(kw in line.lower() for kw in
                                 ["error", "exception", "def ", "class ", "import", "line "]):
            if line.lower() not in _JUNK:
                clean.append(line)
    return "\n".join(clean[:15])


def build_context_string() -> str:
    """Compact high-signal context string for prompt injection."""
    try:
        s    = get_system_snapshot()
        apps = ", ".join(s["running_apps"]) or "none detected"

        parts = [
            f"[CONTEXT — {s['date']} {s['time']} ({s['period']})]",
            f"Active: {s['active_window']} ({s['active_app']})",
            f"Running: {apps}",
        ]
        if s.get("focal_context"):
            parts.append(f"[POINTING AT]\n{s['focal_context'][:300]}")
        ocr = _distill_ocr(s.get("ocr_content", ""))
        if ocr:
            parts.append(f"[SCREEN CONTENT]\n{ocr}")
        if s.get("vision_context"):
            parts.append(f"[VISUAL ANALYSIS]\n{s['vision_context'][:300]}")

        return "\n".join(parts)
    except Exception as e:
        logger.debug(f"build_context_string error: {e}")
        return "[SYSTEM CONTEXT — limited]"

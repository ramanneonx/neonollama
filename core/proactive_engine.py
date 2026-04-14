"""
N.E.O.N Proactive Engine
Watches live context snapshot for environmental triggers and fires suggestions
into the shared suggestion_queue without prompting from the user.
"""
import time
import logging
import threading

logger = logging.getLogger("neon.proactive")

# Trigger cooldown (seconds between suggestions per trigger type)
_TRIGGER_COOLDOWNS: dict[str, float] = {}
_DEFAULT_COOLDOWN = 300  # 5 minutes default cooldown per trigger type


class ProactiveEngine:
    def __init__(self, check_interval: float = 15.0):
        self.interval  = check_interval
        self._running  = False
        self._thread: threading.Thread | None = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(
            target=self._loop, daemon=True, name="neon-proactive"
        )
        self._thread.start()
        logger.info("✅ Proactive Engine started")

    def stop(self):
        self._running = False

    def _loop(self):
        time.sleep(20.0)  # Let system settle first
        while self._running:
            try:
                self._check_all()
            except Exception as e:
                logger.debug(f"Proactive loop error: {e}")
            time.sleep(self.interval)

    def _check_all(self):
        from core.context_engine import get_system_snapshot
        from core.background_agents import suggestion_queue

        snap      = get_system_snapshot()
        ocr_text  = snap.get("ocr_content", "").lower()
        vision    = snap.get("vision_context", "").lower()
        active    = snap.get("active_app", "").lower()

        now = time.time()

        # ── Python errors ──────────────────────────────────────────────────────
        if self._can_fire("py_error", now, 120):
            error_kw = ["syntaxerror:", "nameerror:", "typeerror:", "traceback (most recent",
                        "modulenotfounderror:", "indentationerror:"]
            if any(kw in ocr_text for kw in error_kw):
                suggestion_queue.put("[AUTO] 🐛 Python error detected! Need help debugging?")
                _TRIGGER_COOLDOWNS["py_error"] = now

        # ── GitHub PR review ───────────────────────────────────────────────────
        if self._can_fire("github_pr", now, 600):
            if "github.com" in ocr_text and ("pull request" in ocr_text or "pull/" in ocr_text):
                suggestion_queue.put("[AUTO] 🔀 Reviewing a PR? I can summarize the changes.")
                _TRIGGER_COOLDOWNS["github_pr"] = now

        # ── Long article / docs ────────────────────────────────────────────────
        if self._can_fire("long_read", now, 600):
            if "reading" in vision and any(kw in vision for kw in ["article", "documentation", "blog"]):
                suggestion_queue.put("[AUTO] 📖 Long read detected. Want a summary?")
                _TRIGGER_COOLDOWNS["long_read"] = now

        # ── YouTube / video ────────────────────────────────────────────────────
        if self._can_fire("video", now, 1200):
            if "youtube" in active or "youtube.com" in ocr_text:
                suggestion_queue.put("[AUTO] 🎥 Watching YouTube — need a transcript or summary?")
                _TRIGGER_COOLDOWNS["video"] = now

        # ── Low disk prompt (belt+suspenders beyond the disk agent) ───────────
        if self._can_fire("low_disk_ui", now, 3600):
            try:
                import shutil
                usage = shutil.disk_usage("C:\\")
                pct   = (usage.free / usage.total) * 100
                if pct < 8:
                    suggestion_queue.put(f"[WARN] 🔴 C: drive only {pct:.0f}% free!")
                    _TRIGGER_COOLDOWNS["low_disk_ui"] = now
            except Exception:
                pass

    def _can_fire(self, key: str, now: float, cooldown: float = _DEFAULT_COOLDOWN) -> bool:
        last = _TRIGGER_COOLDOWNS.get(key, 0)
        return (now - last) >= cooldown


# Singleton
_engine = ProactiveEngine()

def get_proactive_engine() -> ProactiveEngine:
    return _engine

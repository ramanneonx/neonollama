"""
N.E.O.N Background Agents
Silent daemon threads that monitor system health and proactively surface suggestions.
Agents:
  1. System Cleanup   - flags temp folder bloat
  2. Disk Space       - warns on low C: drive
  3. Idle Focus       - eye-rest + walk reminders
  4. Dreaming         - distills chat logs into permanent memories
  5. Clipboard        - offers to analyze copied code/errors
  6. Log Monitor      - watches N.E.O.N.'s own error log
  7. Workflow Learner - habit-pattern analysis
"""
import os
import time
import shutil
import tempfile
import logging
import threading
from queue import Queue, Empty

from core.path_utils import get_persistent_path

logger = logging.getLogger("neon.agents")

suggestion_queue: Queue = Queue(maxsize=100)
_agents_started   = False
_last_activity    = time.time()
_last_voice_ts    = 0.0
_voice_lock       = threading.Lock()


# ─────────────────────────────────────────────────────────────────────────────
#  Public helpers
# ─────────────────────────────────────────────────────────────────────────────

def get_pending_suggestions() -> list[str]:
    """Drain the suggestion queue and return all pending messages."""
    items = []
    while True:
        try:
            items.append(suggestion_queue.get_nowait())
        except Empty:
            break
    return items


def notify_user_activity():
    """Call whenever the user sends a message (resets idle timer)."""
    global _last_activity
    _last_activity = time.time()


def _proactive_speak(msg: str, throttle: int = 600) -> bool:
    """Speak a proactive message, throttled to once per `throttle` seconds."""
    global _last_voice_ts
    now = time.time()
    with _voice_lock:
        if now - _last_voice_ts < throttle:
            return False
        try:
            from core.tts import speak
            speak(msg)
            _last_voice_ts = now
            return True
        except Exception:
            return False


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 1: System Cleanup
# ─────────────────────────────────────────────────────────────────────────────

def _system_cleanup_agent():
    while True:
        try:
            total = 0
            tmp   = tempfile.gettempdir()
            if os.path.isdir(tmp):
                deadline = time.monotonic() + 5.0
                with os.scandir(tmp) as it:
                    for e in it:
                        if time.monotonic() > deadline:
                            break
                        try:
                            if e.is_file(follow_symlinks=False):
                                total += e.stat(follow_symlinks=False).st_size
                            elif e.is_dir(follow_symlinks=False):
                                with os.scandir(e.path) as sub:
                                    for s in sub:
                                        try:
                                            if s.is_file(follow_symlinks=False):
                                                total += s.stat(follow_symlinks=False).st_size
                                        except Exception:
                                            pass
                        except Exception:
                            pass
                        if total > 2 * 1024**3:
                            break

            size_gb = total / (1024**3)
            if size_gb > 1.0:
                msg = f"[NEON] 🗑️ {size_gb:.1f}GB of temp files detected. Want me to clear them?"
                suggestion_queue.put(msg)
                _proactive_speak(f"Buddy, you have over {size_gb:.1f} gig of temp files. Want me to clean them?")
        except Exception as e:
            logger.debug(f"Cleanup agent error: {e}")
        time.sleep(1800)


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 2: Disk Space
# ─────────────────────────────────────────────────────────────────────────────

def _disk_space_agent():
    while True:
        try:
            usage    = shutil.disk_usage("C:\\")
            free_pct = (usage.free / usage.total) * 100
            free_gb  = usage.free // (1024**3)
            if free_pct < 10:
                suggestion_queue.put(
                    f"[WARN] 🔴 C: drive is critically low: {free_pct:.0f}% free ({free_gb}GB)."
                )
                _proactive_speak(f"Warning: C drive only has {free_gb} gig free!")
        except Exception as e:
            logger.debug(f"Disk agent error: {e}")
        time.sleep(3600)


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 3: Idle Focus (20-20-20 + Walk reminders)
# ─────────────────────────────────────────────────────────────────────────────

def _idle_focus_agent():
    focus_start: dict[str, float] = {}
    last_suggested: dict[str, float] = {}
    HIGH_FOCUS = ["code", "pycharm", "studio", "chrome", "edge", "excel",
                  "photoshop", "figma", "word", "jupyter"]

    while True:
        try:
            from perception.process_monitor import get_process_monitor
            app = get_process_monitor().get_active_app_name().lower()
            now = time.time()

            if any(f in app for f in HIGH_FOCUS):
                focus_start.setdefault(app, now)
                dur_min  = (now - focus_start[app]) / 60
                last_sug = last_suggested.get(app, 0)

                if dur_min >= 20 and (now - last_sug) > 1200:
                    msg = f"20 minutes on {app.title()}. Look away 20 feet for 20 seconds (20-20-20 rule)."
                    suggestion_queue.put(f"[FOCUS] 👁️ {msg}")
                    _proactive_speak(msg, throttle=1200)
                    last_suggested[app] = now

                if dur_min >= 60 and (now - last_sug) > 3600:
                    msg = f"One hour on {app.title()}. Time to stand up and walk!"
                    suggestion_queue.put(f"[FOCUS] 🚶 {msg}")
                    _proactive_speak(msg, throttle=3600)
                    last_suggested[app] = now
            else:
                # Remove apps no longer active for > 5 min
                for k in list(focus_start.keys()):
                    if k != app and (now - focus_start[k]) > 300:
                        focus_start.pop(k, None)
        except Exception as e:
            logger.debug(f"Focus agent error: {e}")
        time.sleep(60)


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 4: Dreaming (distill facts from chat history)
# ─────────────────────────────────────────────────────────────────────────────

def _dreaming_agent():
    while True:
        time.sleep(3600)
        try:
            from memory.long_term import get_recent_conversations, save_learned_fact
            from langchain_ollama import ChatOllama
            from core.config_loader import get_config

            convos = get_recent_conversations(limit=10)
            if len(convos) < 3:
                continue

            chat_block = "\n".join(
                [f"User: {c['user']}\nNeon: {c['neon']}" for c in convos]
            )
            cfg        = get_config()
            model      = cfg.get("ollama", {}).get("model", "gemma3:4b")
            llm        = ChatOllama(model=model)
            prompt     = (
                "Extract 1-3 short permanent facts about the User from this chat history. "
                "Focus on preferences, projects, or habits. Bullet points. "
                "If nothing permanent, reply 'NONE'.\n\n" + chat_block
            )
            resp  = llm.invoke(prompt)
            facts = str(resp.content).strip()

            if facts and "NONE" not in facts.upper():
                for line in facts.split("\n"):
                    line = line.strip().lstrip("•-*").strip()
                    if len(line) > 10:
                        save_learned_fact(line)
                logger.info(f"[DREAM] Distilled new facts: {facts[:200]}")
        except Exception as e:
            logger.debug(f"Dreaming agent error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 5: Clipboard Monitor
# ─────────────────────────────────────────────────────────────────────────────

def _clipboard_agent():
    try:
        import pyperclip
    except ImportError:
        logger.debug("pyperclip not installed. Clipboard agent skipped.")
        return

    last_clip = ""
    CODE_MARKERS = ["Traceback", "Exception:", "Error:", "def ", "class ", "import ",
                    "function", "const ", "var ", "npm run", "git "]
    while True:
        try:
            text = pyperclip.paste().strip()
            if text and text != last_clip:
                if len(text) > 20 and any(m in text for m in CODE_MARKERS):
                    suggestion_queue.put(
                        "[INTEL] 📋 Code/error copied. Want me to analyze it?"
                    )
                    _proactive_speak("I noticed you copied some code. Want me to check it?", 300)
                last_clip = text
        except Exception:
            pass
        time.sleep(5)


# ─────────────────────────────────────────────────────────────────────────────
#  Agent 6: Log Monitor
# ─────────────────────────────────────────────────────────────────────────────

def _log_monitor_agent():
    log_path = os.path.join(get_persistent_path(), "error.log")
    last_size = 0
    while True:
        try:
            if os.path.exists(log_path):
                size = os.path.getsize(log_path)
                if size > last_size:
                    suggestion_queue.put("[SYS] ⚠️ New system error in log. Checking self-repair options...")
                    last_size = size
        except Exception:
            pass
        time.sleep(60)


# ─────────────────────────────────────────────────────────────────────────────
#  Startup
# ─────────────────────────────────────────────────────────────────────────────

def start_background_agents():
    global _agents_started
    if _agents_started:
        return
    _agents_started = True

    # 1. Core passive agents
    for fn in (_system_cleanup_agent, _disk_space_agent, _idle_focus_agent,
               _dreaming_agent, _clipboard_agent, _log_monitor_agent):
        threading.Thread(target=fn, daemon=True, name=f"neon-agent-{fn.__name__}").start()

    # 2. Workflow learner
    try:
        from core.workflow_learner import get_workflow_learner
        get_workflow_learner().start()
    except Exception as e:
        logger.debug(f"Workflow learner start failed: {e}")

    # 3. Mate server
    try:
        from core.mate_server import run_mate_server
        run_mate_server()
    except Exception as e:
        logger.debug(f"Mate server start failed: {e}")

    # 4. Perception layer
    try:
        from perception.process_monitor import get_process_monitor
        from perception.screen_watcher  import get_watcher
        from perception.ocr_fast        import get_ocr
        from perception.vision_engine   import get_vision_engine
        from core.proactive_engine      import get_proactive_engine

        pm      = get_process_monitor()
        watcher = get_watcher()
        ocr     = get_ocr()
        vision  = get_vision_engine()
        proact  = get_proactive_engine()

        pm.start()
        watcher.subscribe(ocr.process_frame_async)
        watcher.subscribe(vision.process_frame)
        vision.start()
        watcher.start()
        proact.start()

        logger.info("✅ Perception layer started (Screen, OCR, Vision, Process, Proactive)")
    except Exception as e:
        logger.error(f"Perception layer failed to start: {e}")

    logger.info("✅ All background agents started")

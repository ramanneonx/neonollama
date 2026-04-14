"""
N.E.O.N Brain v3 — Central Orchestrator
Pipeline for every user command:
  1. Fast-path intercept (regex macros, zero-latency)
  2. Security check
  3. Intent classification → system | api | ollama
  4. Memory recall injection
  5. LLM execution
  6. Memory logging
  7. TTS output
  8. Mate/UI state sync
"""
import time
import logging
from typing import Callable

logger = logging.getLogger("neon.brain")

_response_callbacks: list[Callable[[str, str], None]] = []


def register_response_callback(fn: Callable[[str, str], None]):
    """Register a callback to be called with (user_input, neon_response)."""
    if fn not in _response_callbacks:
        _response_callbacks.append(fn)


def _fire_callbacks(user_input: str, response: str):
    for fn in _response_callbacks:
        try:
            fn(user_input, response)
        except Exception as e:
            logger.debug(f"Response callback error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def process_command(command: str, speak_response: bool = True, mode_override: str | None = None) -> str:
    """
    Full pipeline for any user command.
    Returns the response string and optionally speaks it.
    """
    if not command or not command.strip():
        return ""
    command = command.strip()
    logger.info(f"[NEON] ← '{command}'")

    from core.background_agents import notify_user_activity
    notify_user_activity()

    try:
        response = _pipeline(command, mode_override)
    except Exception as e:
        logger.error(f"Brain pipeline crashed: {e}", exc_info=True)
        response = "Something went wrong internally. I'll be more careful."

    logger.info(f"[NEON] → '{response[:120]}'")
    _fire_callbacks(command, response)

    if speak_response and response:
        _speak_response(response)

    # Log to memory
    try:
        from memory.long_term import log_conversation, log_action
        from memory.short_term import add_to_short_term
        from core.intent_router import classify_intent
        mode = mode_override or classify_intent(command)
        log_conversation(command, response, mode)
        log_action(command, mode)
        add_to_short_term("human",    command)
        add_to_short_term("assistant", response)
    except Exception as e:
        logger.debug(f"Memory logging failed: {e}")

    # Persist to semantic memory
    try:
        from memory.long_term import save_memory
        save_memory(f"User asked: {command}\nNeon replied: {response[:200]}")
    except Exception:
        pass

    return response


# ─────────────────────────────────────────────────────────────────────────────
#  PIPELINE
# ─────────────────────────────────────────────────────────────────────────────

def _pipeline(command: str, mode_override: str | None) -> str:
    from core.intent_router import check_fast_path, classify_intent

    # ── 1. Security ───────────────────────────────────────────────────────────
    try:
        from core.confirmation import validate, needs_confirmation
        validate(command)
    except Exception as e:
        return f"⛔ {e}"

    # ── 2. Fast-path (regex macros) ───────────────────────────────────────────
    fast = check_fast_path(command)
    if fast:
        return fast.get("output", "Done.")

    # ── 3. Determine mode ─────────────────────────────────────────────────────
    mode = mode_override or classify_intent(command)

    # ── 4. System mode ────────────────────────────────────────────────────────
    if mode == "system":
        try:
            from modes.system_mode import execute_system_command
            from core.confirmation import needs_confirmation, ask_confirmation_voice

            result = execute_system_command(command)

            # If confirmation needed (e.g. delete/shutdown)
            if isinstance(result, str) and result.startswith("confirm_needed:"):
                action = result[len("confirm_needed:"):].strip()
                confirmed = ask_confirmation_voice(action)
                if confirmed:
                    return execute_system_command(command, confirmed=True)
                return "Okay, cancelled."
            return result
        except Exception as e:
            logger.error(f"System mode error: {e}")
            return f"System command failed: {e}"

    # ── 5. Memory recall ──────────────────────────────────────────────────────
    mem_ctx = ""
    try:
        from memory.long_term import recall_memory, get_memory_summary
        mem_ctx = recall_memory(command, top_k=4) or get_memory_summary()
    except Exception:
        pass

    # ── 6. API mode ────────────────────────────────────────────────────────────
    if mode == "api":
        try:
            from modes.api_mode import chat_with_api
            return chat_with_api(command, memory_context=mem_ctx)
        except Exception as e:
            logger.error(f"API mode error: {e}")
            logger.info("Falling back to Ollama...")

    # ── 7. Ollama mode (default + fallback) ────────────────────────────────────
    try:
        from modes.ollama_mode import chat_with_ollama
        return chat_with_ollama(command, memory_context=mem_ctx)
    except Exception as e:
        logger.error(f"Ollama mode error: {e}")
        return "All AI engines are offline right now. Try again in a moment."


# ─────────────────────────────────────────────────────────────────────────────
#  TTS Helper
# ─────────────────────────────────────────────────────────────────────────────

def _speak_response(text: str):
    """Speak the response in a background thread so it doesn't block."""
    import threading
    def _speak():
        try:
            from core.tts import speak
            speak(text[:800])
        except Exception as e:
            logger.debug(f"TTS failed: {e}")
    threading.Thread(target=_speak, daemon=True, name="neon-tts").start()


# ─────────────────────────────────────────────────────────────────────────────
#  Voice Pipeline
# ─────────────────────────────────────────────────────────────────────────────

def listen_and_respond() -> str:
    """Full listen → transcribe → respond cycle. Returns response string."""
    from core.stt import listen_and_transcribe
    try:
        from core.mate_server import send_state
        send_state("listening", "Listening...", "listening")
    except Exception:
        pass

    text = listen_and_transcribe()
    if not text:
        try:
            from core.tts import speak
            speak("I didn't catch that.")
        except Exception:
            pass
        return ""

    return process_command(text, speak_response=True)


# ─────────────────────────────────────────────────────────────────────────────
#  Streaming version (for web UI)
# ─────────────────────────────────────────────────────────────────────────────

def stream_command(command: str, mode_override: str | None = None):
    """Generator that yields response chunks for streaming endpoints."""
    response = process_command(command, speak_response=False, mode_override=mode_override)
    # Simple chunked yield (can be upgraded to true streaming later)
    chunk_size = 80
    for i in range(0, len(response), chunk_size):
        yield response[i:i + chunk_size]
        time.sleep(0.01)

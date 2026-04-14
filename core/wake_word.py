"""
N.E.O.N Wake Word Engine
Always-on background listener. Triggers on_wake_callback when wake word detected.
Strategy chain:
  1. Vosk (offline, model file available) — fastest, best for always-on
  2. SpeechRecognition (Google API, no model needed) — fallback
  3. Silent (no mic) — graceful degradation
"""
import os
import json
import time
import threading
import logging

from core.path_utils import get_persistent_path

logger = logging.getLogger("neon.wake_word")

_running = False
_listen_thread: threading.Thread | None = None


def start_wake_listener(on_wake_callback, trigger_words: list[str] | None = None):
    """Start the always-on wake word listener in a background daemon thread."""
    global _running, _listen_thread
    if _running:
        return

    if trigger_words is None:
        from core.config_loader import get_config
        cfg = get_config()
        trigger_words = cfg.get("neon", {}).get("wake_words", ["hey neon", "neon"])

    _running = True
    _listen_thread = threading.Thread(
        target=_listener_loop,
        args=(trigger_words, on_wake_callback),
        daemon=True,
        name="neon-wake-word",
    )
    _listen_thread.start()
    logger.info(f"Wake word listener started: {trigger_words}")


def stop_wake_listener():
    global _running
    _running = False


def _listener_loop(trigger_words: list[str], callback):
    """Main loop — tries Vosk, then SpeechRecognition."""
    if _try_vosk(trigger_words, callback):
        return
    _try_sr(trigger_words, callback)


# ─────────────────────────────────────────────────────────────────────────────
#  Vosk (Offline — preferred)
# ─────────────────────────────────────────────────────────────────────────────

def _try_vosk(trigger_words: list[str], callback) -> bool:
    """Returns True if Vosk ran (even if model was missing). False = no Vosk installed."""
    try:
        from vosk import Model, KaldiRecognizer
        import pyaudio
    except ImportError:
        logger.info("Vosk not installed. Using SpeechRecognition wake word.")
        return False

    model_dir = os.path.join(get_persistent_path("models"), "vosk-model-small-en-us-0.15")
    if not os.path.isdir(model_dir):
        logger.info("Vosk model not found. Falling back to SpeechRecognition.")
        return True  # Still return True to skip SR warning, but use SR

    try:
        model = Model(model_dir)
        rec   = KaldiRecognizer(model, 16000)
        p     = pyaudio.PyAudio()
        stream = p.open(format=pyaudio.paInt16, channels=1, rate=16000,
                        input=True, frames_per_buffer=4000)
        stream.start_stream()
        logger.info(f"✅ Vosk wake word active: {trigger_words}")

        while _running:
            try:
                data = stream.read(4000, exception_on_overflow=False)
                if not data:
                    continue
                if rec.AcceptWaveform(data):
                    text = json.loads(rec.Result()).get("text", "").lower().strip()
                    if text:
                        logger.debug(f"[wake] heard: '{text}'")
                        if any(w in text for w in trigger_words):
                            logger.info(f"⚡ Wake word detected!")
                            callback()
            except Exception as e:
                logger.debug(f"Vosk loop error: {e}")
                time.sleep(1)
        return True
    except Exception as e:
        logger.warning(f"Vosk init failed: {e}. Using SR fallback.")
        return True


# ─────────────────────────────────────────────────────────────────────────────
#  SpeechRecognition (Online fallback)
# ─────────────────────────────────────────────────────────────────────────────

def _try_sr(trigger_words: list[str], callback):
    """SpeechRecognition continuous wake-word loop."""
    try:
        import speech_recognition as sr
    except ImportError:
        logger.error("speech_recognition not installed. Wake word disabled.")
        return

    r = sr.Recognizer()
    r.energy_threshold = 300
    r.pause_threshold  = 0.5
    logger.info(f"✅ SR wake word active: {trigger_words}")

    while _running:
        try:
            with sr.Microphone() as src:
                r.adjust_for_ambient_noise(src, duration=0.2)
                audio = r.listen(src, timeout=5, phrase_time_limit=5)

            try:
                text = r.recognize_google(audio).lower().strip()
                logger.debug(f"[wake-sr] heard: '{text}'")
                if any(w in text for w in trigger_words):
                    logger.info("⚡ Wake word (SR) detected!")
                    callback()
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                logger.warning(f"SR API error: {e}")
                time.sleep(5)
        except Exception as e:
            logger.debug(f"SR wake loop error: {e}")
            time.sleep(2)

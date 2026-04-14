"""
N.E.O.N Text-to-Speech Engine
Dual-engine: Edge TTS (Aria Neural, high quality) → pyttsx3 (offline fallback).
Generates base64 MP3 for the web UI streaming endpoint.
"""
import os
import re
import base64
import logging
import tempfile
import subprocess
import threading

logger = logging.getLogger("neon.tts")

# Prevent concurrent pyttsx3 init crashes on COM
_pyttsx3_lock = threading.Lock()

_CLEAN_RE = re.compile(r'[^\w\s.,!?\'"()\-:]')


def _notify_mate(state: str, text: str = "", emotion: str = ""):
    """Send state to Desktop Mate — never crashes."""
    try:
        from core.mate_server import send_state
        send_state(state, text, emotion)
    except Exception:
        pass


def _clean(text: str) -> str:
    return _CLEAN_RE.sub("", text).strip()


# ─────────────────────────────────────────────────────────────────────────────
#  Public API
# ─────────────────────────────────────────────────────────────────────────────

def speak(text: str):
    """Speak text aloud using the best available TTS engine."""
    if not text or not text.strip():
        return
    clean_text = _clean(text)
    if not clean_text:
        return

    try:
        from core.emotion_classifier import classify_emotion
        emo = classify_emotion(clean_text, "talking")
    except Exception:
        emo = "talking"

    _notify_mate("talking", text=clean_text, emotion=emo)

    if _speak_edge(clean_text):
        _notify_mate("idle")
        return
    _speak_pyttsx3(clean_text)
    _notify_mate("idle")


def generate_tts_base64(text: str) -> str:
    """Generate TTS audio and return as base64-encoded MP3/WAV string."""
    clean_text = _clean(text)
    if not clean_text:
        return ""

    # Try Edge TTS first
    b64 = _edge_to_base64(clean_text)
    if b64:
        return b64

    # Fallback to pyttsx3
    return _pyttsx3_to_base64(clean_text)


# ─────────────────────────────────────────────────────────────────────────────
#  Engines
# ─────────────────────────────────────────────────────────────────────────────

def _speak_edge(text: str) -> bool:
    """Play via Edge TTS (high quality Microsoft Neural voices). Returns True on success."""
    tmp = None
    try:
        import asyncio
        import edge_tts
        from core.config_loader import get_config
        cfg = get_config()
        voice = cfg.get("voice", {}).get("edge_voice", "en-US-AriaNeural")
        rate  = cfg.get("voice", {}).get("edge_rate", "+15%")

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp = f.name

        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(
                edge_tts.Communicate(text, voice, rate=rate).save(tmp)
            )
        finally:
            loop.close()

        _play_audio(tmp)
        return True
    except Exception as e:
        logger.warning(f"Edge TTS failed: {e}")
        return False
    finally:
        _remove_tmp(tmp)


def _speak_pyttsx3(text: str):
    """Offline pyttsx3 fallback (robotic but always works)."""
    with _pyttsx3_lock:
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception:
            pass
        try:
            import pyttsx3
            from core.config_loader import get_config
            cfg = get_config()
            rate   = cfg.get("voice", {}).get("pyttsx3_rate", 185)
            volume = cfg.get("voice", {}).get("pyttsx3_volume", 1.0)
            engine = pyttsx3.init()
            for v in engine.getProperty("voices"):
                if "zira" in v.name.lower() or "david" in v.name.lower():
                    engine.setProperty("voice", v.id)
                    break
            engine.setProperty("rate", rate)
            engine.setProperty("volume", volume)
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception as e:
            logger.error(f"pyttsx3 fallback failed: {e}")


def _edge_to_base64(text: str) -> str:
    tmp = None
    try:
        import asyncio, edge_tts
        from core.config_loader import get_config
        cfg   = get_config()
        voice = cfg.get("voice", {}).get("edge_voice", "en-US-AriaNeural")
        rate  = cfg.get("voice", {}).get("edge_rate", "+15%")

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp = f.name

        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(
                edge_tts.Communicate(text, voice, rate=rate).save(tmp)
            )
        finally:
            loop.close()

        with open(tmp, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception as e:
        logger.warning(f"Edge TTS base64 failed: {e}")
        return ""
    finally:
        _remove_tmp(tmp)


def _pyttsx3_to_base64(text: str) -> str:
    with _pyttsx3_lock:
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception:
            pass
        tmp = None
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 185)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp = f.name
            engine.save_to_file(text, tmp)
            engine.runAndWait()
            engine.stop()
            with open(tmp, "rb") as f:
                return base64.b64encode(f.read()).decode()
        except Exception as e:
            logger.error(f"pyttsx3 base64 failed: {e}")
            return ""
        finally:
            _remove_tmp(tmp)


# ─────────────────────────────────────────────────────────────────────────────
#  Audio Playback (Windows)
# ─────────────────────────────────────────────────────────────────────────────

def _play_audio(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        subprocess.Popen(
            ["powershell", "-c",
             f"$p = New-Object Media.SoundPlayer '{path}'; $p.PlaySync()"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ).wait()
    else:
        # mp3 via WMP COM
        subprocess.Popen(
            ["powershell", "-c",
             f"Add-Type -AssemblyName PresentationCore; "
             f"$m = New-Object System.Windows.Media.MediaPlayer; "
             f"$m.Open([Uri]'{path}'); $m.Play(); "
             f"Start-Sleep -Milliseconds 600; "
             f"while($m.Position -lt $m.NaturalDuration.TimeSpan){{Start-Sleep 100}}; "
             f"$m.Close()"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ).wait()


def _remove_tmp(path: str | None):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except Exception:
            pass

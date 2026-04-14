"""
N.E.O.N Speech-to-Text Engine
Primary: OpenAI Whisper (offline, high quality)
Fallback: SpeechRecognition Google API (online)
"""
import logging

logger = logging.getLogger("neon.stt")

_whisper_model = None


def _notify_mate(state: str, text: str = "", emotion: str = ""):
    try:
        from core.mate_server import send_state
        send_state(state, text, emotion)
    except Exception:
        pass

def get_microphones() -> list[str]:
    """Returns a list of available microphone device names, using both SR and SoundDevice."""
    unique_mics = ["Default"]
    try:
        import speech_recognition as sr
        mics = sr.Microphone.list_microphone_names()
        for m in mics:
            if m and m not in unique_mics:
                unique_mics.append(m)
    except Exception:
        pass

    try:
        import sounddevice as sd
        devices = sd.query_devices()
        for d in devices:
            if d['max_input_channels'] > 0:
                name = d['name']
                if name and name not in unique_mics:
                    unique_mics.append(name)
    except Exception:
        pass

    return unique_mics
def _load_whisper(model_name: str = "base.en"):
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model
    try:
        import whisper
        logger.info(f"Loading Whisper '{model_name}'...")
        _whisper_model = whisper.load_model(model_name)
        logger.info(f"✅ Whisper '{model_name}' ready")
        return _whisper_model
    except ImportError:
        logger.warning("openai-whisper not installed. Using SpeechRecognition fallback.")
        return None
    except Exception as e:
        logger.error(f"Whisper load failed: {e}")
        return None


def listen_and_transcribe(duration: int = 7, model_name: str | None = None) -> str:
    """Listen to mic and return transcribed text."""
    from core.config_loader import get_config
    cfg = get_config()
    if model_name is None:
        model_name = cfg.get("voice", {}).get("stt_model", "base.en")
    duration = cfg.get("voice", {}).get("listen_timeout", duration)
    mic_device = cfg.get("voice", {}).get("mic_device", None)
    if mic_device == "Default":
        mic_device = None

    model = _load_whisper(model_name)
    if model:
        result = _whisper_transcribe(model, duration, mic_device)
        if result:
            return result

    return _sr_transcribe(duration, mic_device)


def _whisper_transcribe(model, duration: int, mic_device: str | None) -> str:
    try:
        import sounddevice as sd
        import numpy as np
        _notify_mate("listening", f"Listening... ({mic_device or 'Default Mic'})", "listening")
        logger.info(f"[STT] Listening {duration}s (Whisper) on device: {mic_device}...")
        
        # Match device using substring if needed
        dev_arg = None
        if mic_device:
            devices = sd.query_devices()
            for i, d in enumerate(devices):
                if mic_device in d['name'] and d['max_input_channels'] > 0:
                    dev_arg = i
                    break
        
        audio = sd.rec(int(duration * 16000), samplerate=16000, channels=1, dtype="float32", device=dev_arg)
        sd.wait()
        _notify_mate("thinking", "Processing...", "thinking")
        audio_np = audio.flatten()
        result = model.transcribe(audio_np, language="en", fp16=False)
        text = result["text"].strip()
        logger.info(f"[STT] Whisper: '{text}'")
        return text
    except ImportError:
        logger.warning("sounddevice not available. Using SpeechRecognition.")
        return ""
    except Exception as e:
        logger.error(f"Whisper transcribe failed: {e}")
        return ""


def _sr_transcribe(duration: int, mic_device: str | None) -> str:
    try:
        import speech_recognition as sr
        r  = sr.Recognizer()
        r.pause_threshold = 0.8
        
        dev_idx = None
        if mic_device:
            mics = sr.Microphone.list_microphone_names()
            for i, name in enumerate(mics):
                if mic_device in name:
                    dev_idx = i
                    break

        with sr.Microphone(device_index=dev_idx) as src:
            r.adjust_for_ambient_noise(src, duration=0.3)
            _notify_mate("listening", f"Listening... ({mic_device or 'Default Mic'})", "listening")
            logger.info(f"[STT] Listening {duration}s (SpeechRecognition) on device: {mic_device} (idx: {dev_idx})...")
            audio = r.listen(src, timeout=duration, phrase_time_limit=duration)
        _notify_mate("thinking", "Processing...", "thinking")
        text = r.recognize_google(audio)
        logger.info(f"[STT] SR: '{text}'")
        return text.strip()
    except Exception as e:
        logger.error(f"SR transcribe failed: {e}")
        return f"[ERROR] Microphone failed via SpeechRecognition: {e}"


def transcribe_file(path: str, model_name: str = "base.en") -> str:
    """Transcribe an audio file with Whisper."""
    model = _load_whisper(model_name)
    if model is None:
        return ""
    try:
        result = model.transcribe(path, language="en", fp16=False)
        return result["text"].strip()
    except Exception as e:
        logger.error(f"File transcription failed: {e}")
        return ""

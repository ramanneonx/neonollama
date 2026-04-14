"""
N.E.O.N Vision Engine
Uses LLaVA (via Ollama) to periodically analyze screen captures for deep visual context.
Runs on a configurable interval. Expires stale analysis automatically.
Falls back gracefully if LLaVA model is not available.
"""
import base64
import logging
import threading
import time

import cv2
import numpy as np
import requests

logger = logging.getLogger("neon.perception.vision")

_PROMPT = (
    "You are N.E.O.N.'s visual cortex. Briefly describe what the user is doing RIGHT NOW. "
    "State: the main app open, what they're working on, and any important on-screen text. "
    "Be concise and factual — 2-3 sentences max. No greetings, no fluff."
)


class VisionEngine:
    def __init__(self):
        from core.config_loader import get_config
        cfg             = get_config()
        perc_cfg        = cfg.get("perception", {})
        ollama_cfg      = cfg.get("ollama", {})

        self.interval   = float(perc_cfg.get("vision_interval", 30))
        self.enabled    = bool(perc_cfg.get("vision_enabled", True))
        self.ollama_url = ollama_cfg.get("url", "http://localhost:11434")
        self.model      = "llava"            # Requires 'ollama pull llava'
        self.stale_ttl  = self.interval * 2  # Expire after 2 intervals

        self._lock       = threading.Lock()
        self._running    = False
        self._thread: threading.Thread | None = None
        self._latest_frame: np.ndarray | None = None
        self._last_analysis    = ""
        self._last_analysis_ts = 0.0
        self._llava_missing    = False

    # ── Public ────────────────────────────────────────────────────────────────

    def process_frame(self, frame: np.ndarray, _timestamp: float):
        """Receive a frame from ScreenWatcher. Downscale and cache."""
        if not self.enabled or self._llava_missing:
            return
        if frame is not None and frame.size > 0:
            small = cv2.resize(frame, (960, 540))
            with self._lock:
                self._latest_frame = small

    def get_latest_context(self) -> str:
        with self._lock:
            if time.time() - self._last_analysis_ts > self.stale_ttl:
                return ""
            return self._last_analysis

    def start(self):
        if self._running or not self.enabled:
            return
        self._running = True
        self._thread  = threading.Thread(
            target=self._loop, daemon=True, name="neon-vision"
        )
        self._thread.start()
        logger.info(f"✅ Vision Engine started (every {self.interval}s)")

    def stop(self):
        self._running = False

    # ── Internal ──────────────────────────────────────────────────────────────

    def _loop(self):
        time.sleep(10)   # Let Ollama settle first
        while self._running:
            t0 = time.monotonic()
            with self._lock:
                frame = self._latest_frame.copy() if self._latest_frame is not None else None
            if frame is not None:
                self._analyze(frame)
            elapsed = time.monotonic() - t0
            time.sleep(max(1.0, self.interval - elapsed))

    def _analyze(self, frame: np.ndarray):
        try:
            if frame.shape[2] == 4:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            b64    = base64.b64encode(buf).decode()

            resp = requests.post(
                f"{self.ollama_url}/api/generate",
                json={"model": self.model, "prompt": _PROMPT, "images": [b64], "stream": False},
                timeout=20,
            )
            if resp.status_code == 200:
                text = resp.json().get("response", "").strip()
                if text:
                    with self._lock:
                        self._last_analysis    = text
                        self._last_analysis_ts = time.time()
            elif resp.status_code == 404:
                logger.info("LLaVA model not found. Vision disabled (run: ollama pull llava).")
                self._llava_missing = True
        except requests.ConnectionError:
            logger.debug("Ollama offline — vision skipped")
            time.sleep(10)
        except Exception as e:
            logger.debug(f"Vision analysis error: {e}")


_engine = VisionEngine()

def get_vision_engine() -> VisionEngine:
    return _engine

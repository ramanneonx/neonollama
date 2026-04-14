"""
N.E.O.N Fast OCR
Extracts text from screen frames using Tesseract (via pytesseract).
Runs asynchronously to avoid blocking the vision loop.
Also provides focal OCR around the mouse cursor for precision context.
"""
import cv2
import numpy as np
import pytesseract
import logging
import threading
import time
import os

logger = logging.getLogger("neon.perception.ocr")


class OCRProcessor:
    def __init__(self):
        self._lock              = threading.Lock()
        self._processing        = False
        self._focal_processing  = False
        self._tesseract_missing = False

        self.last_text          = ""
        self.last_focal_text    = ""
        self.last_update_time   = 0.0

        self._setup_tesseract()

    def _setup_tesseract(self):
        if os.name != "nt":
            return
        candidates = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Tesseract-OCR\tesseract.exe"),
        ]
        for p in candidates:
            if os.path.exists(p):
                pytesseract.pytesseract.tesseract_cmd = p
                logger.info(f"Tesseract found: {p}")
                return
        logger.debug("Tesseract not in common paths — relying on system PATH.")

    # ── Full-screen OCR ───────────────────────────────────────────────────────

    def process_frame_async(self, frame: np.ndarray, _timestamp: float):
        """Async full-screen OCR. Skips if already processing."""
        if self._tesseract_missing:
            return
        with self._lock:
            if self._processing:
                return
            self._processing = True
        threading.Thread(target=self._do_ocr, args=(frame, _timestamp), daemon=True).start()

    def _do_ocr(self, frame: np.ndarray, timestamp: float):
        try:
            gray = self._to_gray(frame)
            text = pytesseract.image_to_string(gray, config="--psm 3")
            clean = "\n".join(l.strip() for l in text.split("\n") if l.strip())
            with self._lock:
                self.last_text        = clean
                self.last_update_time = timestamp
        except Exception as e:
            err = str(e).lower()
            if "tesseract is not installed" in err or "not in your path" in err:
                logger.warning("Tesseract not installed. OCR disabled.")
                self._tesseract_missing = True
            else:
                logger.debug(f"OCR error: {e}")
        finally:
            with self._lock:
                self._processing = False

    # ── Focal OCR ─────────────────────────────────────────────────────────────

    def process_focal_async(self, frame: np.ndarray, x: int, y: int):
        """Async OCR in a 300×300 crop around (x, y). Skips if busy."""
        if self._tesseract_missing:
            return
        with self._lock:
            if self._focal_processing:
                return
            self._focal_processing = True
        threading.Thread(target=self._do_focal, args=(frame, x, y), daemon=True).start()

    def _do_focal(self, frame: np.ndarray, x: int, y: int):
        try:
            h, w = frame.shape[:2]
            r    = 150
            x1, y1 = max(0, x - r), max(0, y - r)
            x2, y2 = min(w, x + r), min(h, y + r)
            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                return
            gray = self._to_gray(crop)
            text = pytesseract.image_to_string(gray, config="--psm 6")
            clean = " ".join(l.strip() for l in text.split("\n") if l.strip())
            with self._lock:
                self.last_focal_text = clean
        except Exception as e:
            logger.debug(f"Focal OCR error: {e}")
        finally:
            with self._lock:
                self._focal_processing = False

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _to_gray(self, frame: np.ndarray) -> np.ndarray:
        if len(frame.shape) == 3 and frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    def get_latest_text(self) -> str:
        with self._lock:
            return self.last_text

    def get_focal_text(self) -> str:
        with self._lock:
            return self.last_focal_text


_ocr = OCRProcessor()

def get_ocr() -> OCRProcessor:
    return _ocr

"""
N.E.O.N Screen Watcher
Captures the screen at a configured low framerate.
Uses pixel-diff gating to skip idle/unchanged frames — saves CPU.
Dispatches significant frames to subscriber callbacks (OCR, Vision).
Also drives focal OCR around the mouse cursor per frame.
"""
import mss
import cv2
import numpy as np
import time
import threading
import logging
from typing import Callable

from perception.mouse_monitor import get_mouse_monitor
from perception.ocr_fast import get_ocr

logger = logging.getLogger("neon.perception.screen")


class ScreenWatcher:
    def __init__(self, fps: float = 0.5, diff_threshold: float = 2.5):
        """
        fps:             Frames per second to capture (default 0.5 = every 2s)
        diff_threshold:  % of pixels that must change to trigger callbacks
        """
        self.interval       = 1.0 / max(fps, 0.1)
        self.diff_threshold = diff_threshold
        self._running       = False
        self._thread: threading.Thread | None = None
        self._callbacks: list[Callable] = []
        self._lock          = threading.Lock()

        self.last_frame: np.ndarray | None = None
        self.last_frame_time: float = 0
        self.stats = {"grabbed": 0, "processed": 0, "skipped": 0}

    def subscribe(self, callback: Callable):
        with self._lock:
            if callback not in self._callbacks:
                self._callbacks.append(callback)

    def unsubscribe(self, callback: Callable):
        with self._lock:
            if callback in self._callbacks:
                self._callbacks.remove(callback)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(
            target=self._loop, daemon=True, name="neon-screen-watcher"
        )
        self._thread.start()
        logger.info(f"✅ Screen watcher started ({1/self.interval:.1f} FPS)")

    def stop(self):
        self._running = False

    def _diff(self, a: np.ndarray, b: np.ndarray) -> float:
        """Return % of significantly changed pixels between two BGRA frames."""
        if a is None or b is None or a.shape != b.shape:
            return 100.0
        g1 = cv2.cvtColor(a, cv2.COLOR_BGRA2GRAY)
        g2 = cv2.cvtColor(b, cv2.COLOR_BGRA2GRAY)
        diff = cv2.absdiff(g1, g2)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        return (np.count_nonzero(thresh) / thresh.size) * 100.0

    def _loop(self):
        with mss.mss() as sct:
            monitor = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            while self._running:
                t0 = time.monotonic()
                try:
                    raw   = sct.grab(monitor)
                    frame = np.array(raw)
                    self.stats["grabbed"] += 1

                    with self._lock:
                        prev = self.last_frame

                    if prev is not None and self._diff(prev, frame) < self.diff_threshold:
                        self.stats["skipped"] += 1
                    else:
                        now = time.time()
                        with self._lock:
                            self.last_frame      = frame.copy()
                            self.last_frame_time = now
                            cbs = list(self._callbacks)
                        self.stats["processed"] += 1

                        for cb in cbs:
                            try:
                                cb(frame.copy(), now)
                            except Exception as e:
                                logger.debug(f"Screen watcher callback error: {e}")

                        # Focal OCR around mouse cursor
                        try:
                            mx, my = get_mouse_monitor().get_position()
                            get_ocr().process_focal_async(frame.copy(), mx, my)
                        except Exception:
                            pass

                except Exception as e:
                    logger.debug(f"Screen capture error: {e}")

                elapsed = time.monotonic() - t0
                time.sleep(max(0, self.interval - elapsed))


_watcher = ScreenWatcher()

def get_watcher() -> ScreenWatcher:
    return _watcher

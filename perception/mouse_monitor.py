import pyautogui
import threading
import time
import logging

logger = logging.getLogger("neon.perception.mouse")

class MouseMonitor:
    def __init__(self):
        self.x, self.y = 0, 0
        self._running = False
        self._thread = None

    def start(self):
        if not self._running:
            self._running = True
            self._thread = threading.Thread(target=self._update_loop, daemon=True)
            self._thread.start()
            logger.info("Mouse Monitor started.")

    def _update_loop(self):
        while self._running:
            try:
                # Use pyautogui for global cross-platform coords
                self.x, self.y = pyautogui.position()
            except Exception:
                pass
            time.sleep(0.05) # 20Hz update is plenty for eye tracking

    def get_position(self):
        return self.x, self.y

# Singleton
monitor = MouseMonitor()

def get_mouse_monitor():
    if not monitor._running:
        monitor.start()
    return monitor

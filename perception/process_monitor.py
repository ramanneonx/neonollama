"""
N.E.O.N Process Monitor
Tracks the currently focused window/process. Fires callbacks on window switch.
Provides current_window_title and current_process_name for context injection.
"""
import time
import ctypes
import ctypes.wintypes
import threading
import logging
from typing import Callable

logger = logging.getLogger("neon.perception.process")


class ProcessMonitor:
    def __init__(self, poll_interval: float = 1.5):
        self.poll_interval        = poll_interval
        self._running             = False
        self._thread: threading.Thread | None = None
        self._callbacks: list[Callable] = []
        self._lock               = threading.Lock()

        self.current_window_title = ""
        self.current_process_name = ""
        self.last_switch_time     = 0.0

    def subscribe(self, callback: Callable):
        with self._lock:
            if callback not in self._callbacks:
                self._callbacks.append(callback)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(
            target=self._loop, daemon=True, name="neon-proc-monitor"
        )
        self._thread.start()
        logger.info("✅ Process monitor started")

    def stop(self):
        self._running = False

    def _get_active(self) -> tuple[str, str]:
        """Return (window_title, process_name) of the foreground window."""
        try:
            hwnd   = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf    = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            title  = buf.value.strip()

            pid = ctypes.wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

            import psutil
            pname = psutil.Process(pid.value).name().replace(".exe", "").lower()
            return title, pname
        except Exception:
            return "Unknown", "unknown"

    def _loop(self):
        while self._running:
            try:
                title, pname = self._get_active()
                if title != self.current_window_title or pname != self.current_process_name:
                    old_title, old_pname = self.current_window_title, self.current_process_name
                    self.current_window_title = title
                    self.current_process_name = pname
                    self.last_switch_time     = time.time()

                    event = {
                        "type":        "window_switch",
                        "old_window":  old_title,
                        "old_process": old_pname,
                        "new_window":  title,
                        "new_process": pname,
                        "timestamp":   self.last_switch_time,
                    }
                    with self._lock:
                        cbs = list(self._callbacks)
                    for cb in cbs:
                        try:
                            cb(event)
                        except Exception as e:
                            logger.debug(f"Process monitor callback error: {e}")
            except Exception as e:
                logger.debug(f"Process monitor loop error: {e}")
            time.sleep(self.poll_interval)

    def get_active_app_name(self) -> str:
        return self.current_process_name or "unknown"


_monitor = ProcessMonitor()

def get_process_monitor() -> ProcessMonitor:
    return _monitor

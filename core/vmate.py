"""
N.E.O.N V-Mate (Desktop Companion)
Transparent floating orb that lives on the desktop as N.E.O.N.'s physical presence.
Tracks mouse gaze, pulses with mood, blinks, and syncs persona color from active app.
Also receives WebSocket state updates from the Mate Server.
"""
import tkinter as tk
import math
import time
import random
import logging
import threading

logger = logging.getLogger("neon.vmate")


class NMate(tk.Toplevel):
    """Lightweight tkinter-based floating orb (no customtkinter dependency)."""

    ORB_SIZE = 140
    _MOOD_COLORS = {
        "idle":     ("#002233", "#00ccff", "#ffffff"),  # glow / core / pupil
        "thinking": ("#330033", "#cc00ff", "#ffccff"),
        "talking":  ("#003322", "#00ff88", "#eeffee"),
        "listening":("#001133", "#0099ff", "#ccecff"),
        "happy":    ("#003300", "#00ff44", "#ccffdd"),
        "alert":    ("#332200", "#ffcc00", "#fffacc"),
        "sad":      ("#111111", "#5588aa", "#aabbcc"),
        "excited":  ("#220033", "#ff44ff", "#ffccff"),
    }

    def __init__(self, root: tk.Tk):
        super().__init__(root)
        self.title("N.E.O.N Mate")
        s = self.ORB_SIZE
        self.geometry(f"{s}x{s}+80+100")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-transparentcolor", "black")
        self.configure(bg="black")
        self.wm_attributes("-alpha", 0.92)

        self.canvas = tk.Canvas(self, width=s, height=s, bg="black", highlightthickness=0)
        self.canvas.pack()

        cx, cy, r_glow, r_core, r_pupil = s // 2, s // 2, s // 2 - 5, s // 2 - 20, 12
        self._glow  = self.canvas.create_oval(cx - r_glow,  cy - r_glow,  cx + r_glow,  cy + r_glow,  fill="#002233", outline="")
        self._core  = self.canvas.create_oval(cx - r_core,  cy - r_core,  cx + r_core,  cy + r_core,  fill="#00ccff", outline="")
        self._pupil = self.canvas.create_oval(cx - r_pupil, cy - r_pupil, cx + r_pupil, cy + r_pupil, fill="#ffffff", outline="")
        self._cx = cx
        self._cy = cy
        self._r_glow = r_glow
        self._r_core = r_core
        self._r_pupil = r_pupil

        self._mood        = "idle"
        self._pulse_val   = 0.0
        self._last_move   = time.time()
        self._last_mx = self._last_my = 0
        self._drag_x = self._drag_y = 0

        self.canvas.bind("<ButtonPress-1>",   self._start_drag)
        self.canvas.bind("<B1-Motion>",        self._do_drag)
        self.canvas.bind("<Double-Button-1>",  lambda _: self.withdraw())

        # Start background loops
        for fn in (self._pulse_loop, self._gaze_loop, self._blink_loop,
                   self._persona_sync_loop, self._ws_listener):
            threading.Thread(target=fn, daemon=True).start()

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _start_drag(self, e):
        self._drag_x, self._drag_y = e.x, e.y

    def _do_drag(self, e):
        x = self.winfo_x() + (e.x - self._drag_x)
        y = self.winfo_y() + (e.y - self._drag_y)
        self.geometry(f"+{x}+{y}")

    # ── Mood ──────────────────────────────────────────────────────────────────
    def set_mood(self, mood: str):
        colors = self._MOOD_COLORS.get(mood, self._MOOD_COLORS["idle"])
        self._mood = mood
        self.canvas.itemconfig(self._glow,  fill=colors[0])
        self.canvas.itemconfig(self._core,  fill=colors[1])
        self.canvas.itemconfig(self._pupil, fill=colors[2])

    # ── Pulse ─────────────────────────────────────────────────────────────────
    def _pulse_loop(self):
        speed = {"thinking": 0.04, "talking": 0.06, "listening": 0.08, "excited": 0.09}
        while True:
            self._pulse_val += speed.get(self._mood, 0.02)
            scale  = 1.0 + math.sin(self._pulse_val) * 0.07
            offset = self._r_glow * (1 - scale)
            cx, cy = self._cx, self._cy
            r = int(self._r_glow * scale)
            self.canvas.coords(self._glow,
                               cx - r, cy - r, cx + r, cy + r)
            time.sleep(0.05)

    # ── Gaze ──────────────────────────────────────────────────────────────────
    def _gaze_loop(self):
        ox, oy = 0.0, 0.0
        while True:
            try:
                cx_abs = self.winfo_x() + self._cx
                cy_abs = self.winfo_y() + self._cy
                mx = self.winfo_pointerx() - cx_abs
                my = self.winfo_pointery() - cy_abs

                if mx != self._last_mx or my != self._last_my:
                    self._last_move = time.time()
                    self._last_mx, self._last_my = mx, my

                if time.time() - self._last_move > 3:
                    # Idle drift
                    t = time.time()
                    tx = math.sin(t * 0.5) * 6
                    ty = math.cos(t * 0.3) * 4
                    pw = self._r_pupil + abs(math.sin(t * 2)) * 3
                else:
                    dist = math.hypot(mx, my) + 0.1
                    tx = (mx / dist) * min(22, dist / 12)
                    ty = (my / dist) * min(22, dist / 12)
                    pw = self._r_pupil

                ox += (tx - ox) * 0.15
                oy += (ty - oy) * 0.15
                cx, cy = self._cx, self._cy
                self.canvas.coords(self._pupil,
                                   cx - pw + ox, cy - pw + oy,
                                   cx + pw + ox, cy + pw + oy)
            except Exception:
                pass
            time.sleep(0.016)  # ~60fps gaze

    # ── Blink ─────────────────────────────────────────────────────────────────
    def _blink_loop(self):
        while True:
            time.sleep(random.uniform(2.5, 7.0))
            self.canvas.itemconfig(self._pupil, state="hidden")
            time.sleep(random.uniform(0.08, 0.18))
            self.canvas.itemconfig(self._pupil, state="normal")

    # ── Persona Sync ──────────────────────────────────────────────────────────
    def _persona_sync_loop(self):
        while True:
            try:
                from core.context_engine import get_active_process_name
                from core.persona_engine import get_persona_engine
                app     = get_active_process_name()
                persona = get_persona_engine().select_persona(app)
                color   = persona.get("color", "#00ccff")
                current = self.canvas.itemcget(self._core, "fill")
                if current.lower() != color.lower() and self._mood == "idle":
                    self.canvas.itemconfig(self._core, fill=color)
            except Exception:
                pass
            time.sleep(2.0)

    # ── WebSocket Listener ────────────────────────────────────────────────────
    def _ws_listener(self):
        """Listen for state messages from the Mate WebSocket server."""
        time.sleep(3)  # Wait for WS server to start
        try:
            import asyncio, websockets
            asyncio.run(self._ws_loop())
        except Exception:
            pass

    async def _ws_loop(self):
        import asyncio, json
        try:
            import websockets
            while True:
                try:
                    async with websockets.connect("ws://localhost:8765") as ws:
                        async for raw in ws:
                            try:
                                msg  = json.loads(raw)
                                mood = msg.get("state", "idle")
                                self.after(0, self.set_mood, mood)
                            except Exception:
                                pass
                except Exception:
                    await asyncio.sleep(5)
        except Exception:
            pass


def launch_mate():
    """Entry point — runs V-Mate in its own Tkinter root (blocking)."""
    try:
        root = tk.Tk()
        root.withdraw()                  # Hide the root window
        root.attributes("-alpha", 0)     # Make root invisible
        mate = NMate(root)
        root.mainloop()
    except Exception as e:
        logger.warning(f"V-Mate failed to start: {e}. Continuing without visual orb.")


if __name__ == "__main__":
    launch_mate()

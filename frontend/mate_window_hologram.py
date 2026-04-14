import tkinter as tk
from PIL import Image, ImageTk
import math
import time
import threading
import asyncio
import json
import sys
import os
import random

try:
    import websockets
except ImportError:
    websockets = None

class HologramMate:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        
        # Windows transparent background
        try:
            self.root.attributes("-transparentcolor", "#010101")
        except:
            pass
            
        self.root.configure(bg="#010101")
        
        # Position bottom-right
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.w, self.h = 280, 360
        self.root.geometry(f"{self.w}x{self.h}+{sw - self.w - 50}+{sh - self.h - 80}")
        
        self.canvas = tk.Canvas(self.root, width=self.w, height=self.h,
                                bg="#010101", highlightthickness=0)
        self.canvas.pack()
        
        # States
        self.state = "idle"
        self.text = ""
        self.tick = 0
        
        # Animation Flags
        self._is_blinking = False
        self._blink_tick = 0
        self._mouth_open = False
        self._gaze_x = 0
        self._gaze_y = 0
        
        # Assets
        self.assets = {}
        self._load_assets()
        
        # Dragging
        self._dx, self._dy = 0, 0
        self.canvas.bind("<ButtonPress-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag_motion)
        
        self.draw()
        self.root.after(33, self.animate_loop)

    def _load_assets(self):
        asset_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "mate")
        keys = ["idle", "listening", "thinking", "speaking", "blink", "speaking_open"]
        for k in keys:
            path = os.path.join(asset_dir, f"{k}.png")
            if os.path.exists(path):
                img = Image.open(path).resize((220, 280), Image.Resampling.LANCZOS)
                self.assets[k] = ImageTk.PhotoImage(img)

    def drag_start(self, e):
        self._dx, self._dy = e.x, e.y
    
    def drag_motion(self, e):
        x = self.root.winfo_x() + e.x - self._dx
        y = self.root.winfo_y() + e.y - self._dy
        self.root.geometry(f"+{x}+{y}")

    def draw(self):
        c = self.canvas
        c.delete("all")
        t = self.tick
        
        # 1. Gaze Logic (Follow Mouse)
        mx = self.root.winfo_pointerx() - (self.root.winfo_x() + self.w//2)
        my = self.root.winfo_pointery() - (self.root.winfo_y() + self.h//2)
        dist = math.hypot(mx, my) or 1
        # Max 12px shift
        tx = (mx / dist) * min(12, dist / 20)
        ty = (my / dist) * min(8, dist / 20)
        self._gaze_x += (tx - self._gaze_x) * 0.1
        self._gaze_y += (ty - self._gaze_y) * 0.1

        # 2. Asset Logic
        asset_key = "idle"
        if self.state == "listening": asset_key = "listening"
        elif self.state == "thinking": asset_key = "thinking"
        elif self.state == "talking":
            # Lip Sync: random toggle mouth
            if t % 5 < 2: asset_key = "speaking_open"
            else: asset_key = "speaking"
        
        if self._is_blinking and self.state == "idle":
            asset_key = "blink"

        # 3. Hologram Base (Premium VFX)
        color = "#00b4ff" # Default
        if self.state == "thinking": color = "#ffaa00"
        elif self.state == "listening": color = "#50ff50"
        
        cx, cy = self.w // 2, self.h - 60
        # Rotating rings
        for i in range(2):
            ang = t * 0.05 * (1 if i==0 else -0.7)
            sw = 60 + i*15
            sh = 15 + i*5
            # Simplified "rotated" oval using segments or just pulsing
            pulse = abs(math.sin(t*0.1+i)) * 5
            c.create_oval(cx-sw-pulse, cy-sh, cx+sw+pulse, cy+sh, outline=color, width=1, stipple="gray25")
        
        # 4. Character Body
        float_y = math.sin(t * 0.08) * 10
        img = self.assets.get(asset_key) or self.assets.get("idle")
        if img:
            c.create_image(cx + self._gaze_x, cy - 130 + float_y + self._gaze_y, image=img)

        # 5. UI Elements
        label = self.state.upper() if self.state != "idle" else "N.E.O.N."
        c.create_text(cx, self.h - 25, text=label, fill=color, font=("Consolas", 10, "bold"))
        
        # Scan-line sweep
        scan_y = (t * 4) % self.h
        c.create_line(0, scan_y, self.w, scan_y, fill=color, stipple="gray25", width=1)

    def animate_loop(self):
        self.tick += 1
        
        # Blink every 3-7 seconds
        if not self._is_blinking and random.random() < 0.01:
            self._is_blinking = True
            self._blink_tick = 5 # 5 frames
        elif self._is_blinking:
            self._blink_tick -= 1
            if self._blink_tick <= 0:
                self._is_blinking = False
        
        self.draw()
        self.root.after(33, self.animate_loop)

    def run(self):
        if websockets:
            def ws_loop():
                async def listen():
                    while True:
                        try:
                            async with websockets.connect("ws://localhost:8765") as ws:
                                async for msg in ws:
                                    data = json.loads(msg)
                                    self.state = data.get("state", "idle")
                        except: await asyncio.sleep(2)
                asyncio.run(listen())
            threading.Thread(target=ws_loop, daemon=True).start()
        self.root.mainloop()

if __name__ == "__main__":
    HologramMate().run()

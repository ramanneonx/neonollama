"""
N.E.O.N — Native Desktop Window
Premium CustomTkinter UI with glassmorphic dark design.

Features:
- Frameless draggable window with custom title bar
- Animated orb status indicator (listening/thinking/speaking/idle)
- Live scrolling transcript with chat history
- Mode switch panel (System / Ollama / Cloud)
- Text input + voice mic button
- Quick task grid (12+ instant actions)
- System stats bar (CPU / RAM / Battery)
- Settings panel with toggleable options
- Keyboard shortcuts (Ctrl+Enter to send, Esc to minimize to tray)
"""
import customtkinter as ctk
import threading
import time
import math
import os
import sys
import logging
import datetime
from PIL import Image, ImageTk

logger = logging.getLogger("neon.window")

# ─── Theme ────────────────────────────────────────────────────────────────────
COLORS = {
    "bg": "#050a14",
    "bg_secondary": "#0a1628",
    "bg_card": "#0d1b2e",
    "accent": "#00b4ff",
    "accent_dim": "#0a3060",
    "accent_glow": "#00d4ff",
    "text": "#e0f0ff",
    "text_dim": "#5090c0",
    "text_muted": "#2a5070",
    "success": "#00ff80",
    "warning": "#ffaa00",
    "danger": "#ff4060",
    "border": "#1a3050",
    "border_active": "#00b4ff",
    "input_bg": "#080e1c",
}


class NeonApp(ctk.CTk):
    def __init__(self, execute_fn=None, on_close_fn=None):
        super().__init__()

        self._execute_fn = execute_fn  # callback: command -> response
        self._on_close_fn = on_close_fn
        self._current_mode = "ollama"
        self._is_listening = False
        self._is_thinking = False
        self._orb_angle = 0.0
        self._chat_history = []
        self._drag_x = 0
        self._drag_y = 0
        self._mate_assets = {}
        self._is_speaking = False

        # Window setup
        self.title("N.E.O.N")
        self.geometry("460x740")
        self.resizable(False, False)
        self.overrideredirect(True)  # frameless
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.96)
        self.configure(fg_color=COLORS["bg"])

        # Center on screen
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = sw - 480
        y = (sh - 740) // 2
        self.geometry(f"460x740+{x}+{y}")

        # Dragging
        self.bind("<ButtonPress-1>", self._start_drag)
        self.bind("<B1-Motion>", self._do_drag)

        # Keyboard shortcuts
        self.bind("<Escape>", lambda e: self.minimize_to_tray())
        self.bind("<Control-Return>", lambda e: self._send_message())

        self._build_ui()
        self._load_mate_assets()
        self._start_orb_animation()
        self._start_system_stats()
        self._launch_desktop_mate()

    # ─── UI Builder ───────────────────────────────────────────────────────
    def _build_ui(self):
        # === CUSTOM TITLE BAR ===
        title_bar = ctk.CTkFrame(self, height=36, fg_color=COLORS["bg_secondary"],
                                  corner_radius=0)
        title_bar.pack(fill="x", side="top")
        title_bar.pack_propagate(False)

        ctk.CTkLabel(title_bar, text="  ◆ N.E.O.N",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=COLORS["accent"]).pack(side="left", padx=8)

        ctk.CTkLabel(title_bar, text="Not Everyone On Network",
                     font=ctk.CTkFont(size=9),
                     text_color=COLORS["text_muted"]).pack(side="left", padx=4)

        # Window controls
        ctk.CTkButton(title_bar, text="✕", width=32, height=28,
                      fg_color="transparent", hover_color="#3a0a0a",
                      text_color=COLORS["danger"], font=ctk.CTkFont(size=14),
                      command=self._quit_app).pack(side="right", padx=2)

        ctk.CTkButton(title_bar, text="—", width=32, height=28,
                      fg_color="transparent", hover_color=COLORS["accent_dim"],
                      text_color=COLORS["text_dim"], font=ctk.CTkFont(size=14),
                      command=self.minimize_to_tray).pack(side="right", padx=2)

        ctk.CTkButton(title_bar, text="📌", width=32, height=28,
                      fg_color="transparent", hover_color=COLORS["accent_dim"],
                      text_color=COLORS["text_dim"], font=ctk.CTkFont(size=12),
                      command=self._toggle_topmost).pack(side="right", padx=2)

        # === ORB STATUS ===
        self._orb_canvas = ctk.CTkCanvas(self, width=100, height=100,
                                          bg=COLORS["bg"], highlightthickness=0)
        self._orb_canvas.pack(pady=(12, 0))

        self._status_label = ctk.CTkLabel(self, text="● STANDBY — Say 'Hey Neon'",
                                           font=ctk.CTkFont(size=11),
                                           text_color=COLORS["success"])
        self._status_label.pack(pady=(4, 0))

        # === MODE SWITCH ===
        mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        mode_frame.pack(pady=(10, 0))

        self._mode_buttons = {}
        modes = [("⚙ System", "system"), ("🧠 Ollama", "ollama"), ("☁ Cloud", "api")]
        for label, mode in modes:
            btn = ctk.CTkButton(
                mode_frame, text=label, width=95, height=30,
                fg_color=COLORS["accent_dim"] if mode == self._current_mode else COLORS["bg_secondary"],
                hover_color=COLORS["accent_dim"],
                border_color=COLORS["border_active"] if mode == self._current_mode else COLORS["border"],
                border_width=1,
                text_color=COLORS["accent"] if mode == self._current_mode else COLORS["text_dim"],
                font=ctk.CTkFont(size=11, weight="bold" if mode == self._current_mode else "normal"),
                command=lambda m=mode: self._set_mode(m)
            )
            btn.pack(side="left", padx=3)
            self._mode_buttons[mode] = btn

        # Mic Selector
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
            from core.stt import get_microphones
            mics = get_microphones()
        except ImportError:
            mics = ["Default"]
            
        self._mic_var = ctk.StringVar(value="Default")
        from core.config_loader import get_config
        cfg = get_config()
        saved_mic = cfg.get("voice", {}).get("mic_device", "Default")
        
        # New: Auto-select USB if no specific mic saved
        if saved_mic == "Default":
            for m in mics:
                if "USB" in m.upper():
                    saved_mic = m
                    break

        if saved_mic in mics:
            self._mic_var.set(saved_mic)
        else:
            self._mic_var.set(mics[0] if mics else "Default")

        self._mic_selector = ctk.CTkOptionMenu(
            mode_frame, values=mics, variable=self._mic_var, width=120, height=30,
            fg_color=COLORS["bg_secondary"], button_color=COLORS["accent_dim"],
            button_hover_color=COLORS["accent"], text_color=COLORS["text_dim"],
            font=ctk.CTkFont(size=9), command=self._on_mic_select
        )
        self._mic_selector.pack(side="right", padx=1)

        ctk.CTkButton(
            mode_frame, text="↻", width=30, height=30,
            fg_color=COLORS["bg_secondary"], hover_color=COLORS["accent_dim"],
            text_color=COLORS["text_dim"], font=ctk.CTkFont(size=14, weight="bold"),
            command=self._refresh_mics
        ).pack(side="right", padx=(5, 0))

        # === CHAT TRANSCRIPT ===
        chat_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"],
                                   corner_radius=10, border_width=1,
                                   border_color=COLORS["border"])
        chat_frame.pack(fill="both", expand=True, padx=14, pady=(10, 0))

        self._chat_box = ctk.CTkTextbox(
            chat_frame, fg_color=COLORS["bg_card"],
            text_color=COLORS["text"], font=ctk.CTkFont(family="Consolas", size=12),
            border_width=0, corner_radius=8, wrap="word",
            scrollbar_button_color=COLORS["accent_dim"],
            scrollbar_button_hover_color=COLORS["accent"]
        )
        self._chat_box.pack(fill="both", expand=True, padx=6, pady=6)
        self._chat_box.configure(state="disabled")
        self._append_chat("system", "N.E.O.N online. Say 'Hey Neon' or type a command below.")

        # === INPUT BAR ===
        input_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_secondary"],
                                    corner_radius=10, border_width=1,
                                    border_color=COLORS["border"])
        input_frame.pack(fill="x", padx=14, pady=(8, 0))

        self._input_entry = ctk.CTkEntry(
            input_frame, placeholder_text="Command Neon...",
            fg_color=COLORS["input_bg"], text_color=COLORS["text"],
            placeholder_text_color=COLORS["text_muted"],
            border_width=0, height=38,
            font=ctk.CTkFont(size=12)
        )
        self._input_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=6)
        self._input_entry.bind("<Return>", lambda e: self._send_message())

        # Mic button
        self._mic_btn = ctk.CTkButton(
            input_frame, text="🎤", width=38, height=38,
            fg_color=COLORS["accent_dim"], hover_color=COLORS["accent"],
            text_color=COLORS["text"], font=ctk.CTkFont(size=16),
            corner_radius=8,
            command=self._toggle_mic
        )
        self._mic_btn.pack(side="right", padx=(0, 4), pady=6)

        # Send button
        ctk.CTkButton(
            input_frame, text="➤", width=38, height=38,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_glow"],
            text_color=COLORS["bg"], font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=8,
            command=self._send_message
        ).pack(side="right", padx=(0, 4), pady=6)

        # === QUICK TASKS GRID ===
        tasks_label = ctk.CTkLabel(self, text="⚡ QUICK TASKS",
                                    font=ctk.CTkFont(size=9, weight="bold"),
                                    text_color=COLORS["text_muted"])
        tasks_label.pack(pady=(8, 2))

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(padx=14)

        tasks = [
            ("📸 Screenshot", "take a screenshot"),
            ("🔊 Vol Up", "volume up"),
            ("🔇 Mute", "mute"),
            ("🌐 Chrome", "open chrome"),
            ("🔒 Lock", "lock screen"),
            ("🗑️ Trash", "empty recycle bin"),
            ("🖥️ Desktop", "show desktop"),
            ("📝 Notepad", "open notepad"),
            ("⏭️ Next", "next track"),
            ("📂 Explorer", "open explorer"),
            ("⚙️ Settings", "open settings"),
            ("💡 Dark Mode", "dark mode"),
        ]
        for i, (label, cmd) in enumerate(tasks):
            btn = ctk.CTkButton(
                grid, text=label, width=100, height=28,
                fg_color=COLORS["bg_card"], hover_color=COLORS["accent_dim"],
                border_color=COLORS["border"], border_width=1,
                text_color=COLORS["text_dim"], font=ctk.CTkFont(size=9),
                command=lambda c=cmd: self._run_quick_task(c)
            )
            btn.grid(row=i // 4, column=i % 4, padx=3, pady=2)

        # === SYSTEM STATS BAR ===
        self._stats_frame = ctk.CTkFrame(self, height=28, fg_color=COLORS["bg_secondary"],
                                          corner_radius=0)
        self._stats_frame.pack(fill="x", side="bottom")
        self._stats_frame.pack_propagate(False)

        self._cpu_label = ctk.CTkLabel(self._stats_frame, text="CPU: ---%",
                                        font=ctk.CTkFont(size=9),
                                        text_color=COLORS["text_muted"])
        self._cpu_label.pack(side="left", padx=12)

        self._ram_label = ctk.CTkLabel(self._stats_frame, text="RAM: ---%",
                                        font=ctk.CTkFont(size=9),
                                        text_color=COLORS["text_muted"])
        self._ram_label.pack(side="left", padx=8)

        self._bat_label = ctk.CTkLabel(self._stats_frame, text="🔋 ---%",
                                        font=ctk.CTkFont(size=9),
                                        text_color=COLORS["text_muted"])
        self._bat_label.pack(side="left", padx=8)

        self._time_label = ctk.CTkLabel(self._stats_frame, text="",
                                         font=ctk.CTkFont(size=9),
                                         text_color=COLORS["text_muted"])
        self._time_label.pack(side="right", padx=12)

    # ─── Chat Methods ─────────────────────────────────────────────────────
    def _append_chat(self, role: str, text: str):
        """Add a message to the chat transcript."""
        self._chat_box.configure(state="normal")

        timestamp = datetime.datetime.now().strftime("%H:%M")

        if role == "user":
            prefix = f"\n[{timestamp}]  You ►  "
            self._chat_box.insert("end", prefix, "user_tag")
            self._chat_box.insert("end", text + "\n")
        elif role == "neon":
            prefix = f"\n[{timestamp}]  Neon ◆  "
            self._chat_box.insert("end", prefix, "neon_tag")
            self._chat_box.insert("end", text + "\n")
        elif role == "system":
            self._chat_box.insert("end", f"\n  ─── {text} ───\n", "system_tag")

        self._chat_box.see("end")
        self._chat_box.configure(state="disabled")

        self._chat_history.append({"role": role, "text": text, "time": timestamp})

    def _send_message(self):
        """Send the typed message."""
        text = self._input_entry.get().strip()
        if not text:
            return

        self._input_entry.delete(0, "end")
        self._append_chat("user", text)
        self._set_status("thinking", f"Processing: {text[:40]}...")

        # Run in background thread
        threading.Thread(target=self._process_command, args=(text,), daemon=True).start()

    def _process_command(self, command: str):
        """Process a command in background thread."""
        try:
            if self._execute_fn:
                result = self._execute_fn(command)
                response = result.get("output", str(result)) if isinstance(result, dict) else str(result)
            else:
                # Standalone mode — use intent router + modes directly
                response = self._execute_standalone(command)

            self.after(0, self._on_response, response)
        except Exception as e:
            self.after(0, self._on_response, f"Error: {str(e)}")

    def _execute_standalone(self, command: str) -> str:
        """Route all commands through the unified N.E.O.N. brain pipeline."""
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
            from core.neon_brain import process_command
            return process_command(command, speak_response=False)
        except Exception as e:
            logger.error(f"Brain pipeline error: {e}")
            try:
                from modes.ollama_mode import chat_with_ollama
                return chat_with_ollama(command)
            except Exception as e2:
                return f"All AI engines offline: {e2}"

    def _on_response(self, response: str):
        """Handle response on main thread."""
        self._append_chat("neon", response)
        self._set_status("idle")

        # TTS in background
        threading.Thread(target=self._speak_response, args=(response,), daemon=True).start()

    def _speak_response(self, text: str):
        """Speak response via TTS."""
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
            from core.tts import speak
            self.after(0, lambda: self._set_status("speaking", "Speaking..."))
            speak(text)
            self.after(0, lambda: self._set_status("idle"))
        except Exception:
            self.after(0, lambda: self._set_status("idle"))

    # ─── Quick Tasks ──────────────────────────────────────────────────────
    def _run_quick_task(self, task: str):
        self._append_chat("user", task)
        self._set_status("thinking", f"Executing: {task}")
        threading.Thread(target=self._process_command, args=(task,), daemon=True).start()

    # ─── Voice Input ──────────────────────────────────────────────────────
    def _toggle_mic(self):
        if self._is_listening:
            return
        self._is_listening = True
        self._set_status("listening", "Listening...")
        self._mic_btn.configure(fg_color=COLORS["danger"], text="⏹")
        threading.Thread(target=self._voice_input, daemon=True).start()

    def _voice_input(self):
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
            from core.stt import listen_and_transcribe
            text = listen_and_transcribe()
            self.after(0, self._on_voice_result, text)
        except Exception as e:
            self.after(0, self._on_voice_result, "")
            logger.error(f"Voice input error: {e}")

    def _on_voice_result(self, text: str):
        self._is_listening = False
        self._mic_btn.configure(fg_color=COLORS["accent_dim"], text="🎤")
        if text and text.startswith("[ERROR]"):
            self._set_status("idle")
            self._append_chat("system", text)
        elif text:
            self._input_entry.delete(0, "end")
            self._input_entry.insert(0, text)
            self._send_message()
        else:
            self._set_status("idle")
            self._append_chat("system", "Didn't catch that. Try again.")

    # ─── Mode Switch ──────────────────────────────────────────────────────
    def _set_mode(self, mode: str):
        self._current_mode = mode
        for m, btn in self._mode_buttons.items():
            if m == mode:
                btn.configure(
                    fg_color=COLORS["accent_dim"],
                    border_color=COLORS["border_active"],
                    text_color=COLORS["accent"],
                    font=ctk.CTkFont(size=11, weight="bold")
                )
            else:
                btn.configure(
                    fg_color=COLORS["bg_secondary"],
                    border_color=COLORS["border"],
                    text_color=COLORS["text_dim"],
                    font=ctk.CTkFont(size=11, weight="normal")
                )
        self._append_chat("system", f"Mode switched to {mode.upper()}")

    def _on_mic_select(self, choice: str):
        try:
            import yaml
            import os
            import sys
            import logging
            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
            from core.config_loader import get_config
            cfg = get_config()
            
            if "voice" not in cfg:
                cfg["voice"] = {}
            if choice == "Default":
                if "mic_device" in cfg.get("voice", {}):
                    del cfg["voice"]["mic_device"]
            else:
                cfg["voice"]["mic_device"] = choice
                
            config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(cfg, f, default_flow_style=False)
            logging.getLogger("neon.ui").info(f"Microphone device updated to {choice}")
        except Exception as e:
            logging.getLogger("neon.ui").error(f"Failed to save mic selection: {e}")

    def _refresh_mics(self):
        try:
            from core.stt import get_microphones
            mics = get_microphones()
            self._mic_selector.configure(values=mics)
            self._append_chat("system", f"Microphone list refreshed. {len(mics)} devices found.")
        except Exception as e:
            self._append_chat("system", f"Refresh failed: {e}")

    # ─── Status & Orb ─────────────────────────────────────────────────────
    def _set_status(self, state: str, detail: str = ""):
        states = {
            "idle": ("● STANDBY — Say 'Hey Neon'", COLORS["success"]),
            "listening": ("◉ LISTENING...", COLORS["accent"]),
            "thinking": ("◈ THINKING...", COLORS["warning"]),
            "speaking": ("◆ SPEAKING...", COLORS["accent_glow"]),
        }
        text, color = states.get(state, states["idle"])
        
        # Sync animation flags
        self._is_listening = (state == "listening")
        self._is_thinking = (state == "thinking")
        self._is_speaking = (state == "speaking")
        
        if detail:
            text = f"{text}  {detail[:30]}"
        self._status_label.configure(text=text, text_color=color)

    def _load_mate_assets(self):
        """Load character assets for the integrated UI."""
        asset_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "mate")
        states = ["idle", "listening", "thinking", "speaking"]
        for s in states:
            path = os.path.join(asset_dir, f"{s}.png")
            if os.path.exists(path):
                try:
                    # Scale down for the integrated window (crop/resize to face-area mostly)
                    img = Image.open(path).resize((90, 115), Image.Resampling.LANCZOS)
                    self._mate_assets[s] = ImageTk.PhotoImage(img)
                except Exception as e:
                    logger.debug(f"Failed to load mini {s}.png: {e}")

    def _start_orb_animation(self):
        """Animate the holographic character mini-mate."""
        def _animate():
            self._orb_angle += 4
            if self._orb_angle >= 360:
                self._orb_angle = 0

            self._orb_canvas.delete("all")
            cx, cy = 50, 50

            # State mapping
            asset_key = "idle"
            if self._is_listening: asset_key = "listening"
            elif self._is_thinking: asset_key = "thinking"
            elif self._is_speaking: asset_key = "speaking"

            # Color ring
            color = COLORS["accent"]
            if asset_key == "thinking": color = COLORS["warning"]
            elif asset_key == "listening": color = COLORS["accent"]
            elif asset_key == "speaking": color = COLORS["accent_glow"]

            # Draw glowing base/platform (mini)
            float_y = math.sin(math.radians(self._orb_angle)) * 3
            c = self._orb_canvas
            
            # Pulse glow
            r_glow = 32 + abs(math.sin(math.radians(self._orb_angle * 1.5))) * 5
            c.create_oval(cx - r_glow, cy - 5, cx + r_glow, cy + 15, outline=color, width=1, stipple="gray25")
            c.create_oval(cx - 28, cy + 5, cx + 28, cy + 12, fill=COLORS["bg_secondary"], outline=color, width=1)

            # Render Character Mini-Body
            img = self._mate_assets.get(asset_key) or self._mate_assets.get("idle")
            if img:
                c.create_image(cx, cy - 10 + float_y, image=img)
            else:
                # Fallback to old orb if assets missing
                r = 18 + abs(math.sin(math.radians(self._orb_angle))) * 3
                c.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline="")

            self.after(33, _animate)

        _animate()

    # ─── System Stats ─────────────────────────────────────────────────────
    def _start_system_stats(self):
        """Update system stats every 3 seconds."""
        def _update():
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                battery = psutil.sensors_battery()

                self._cpu_label.configure(text=f"CPU: {cpu:.0f}%",
                    text_color=COLORS["danger"] if cpu > 80 else COLORS["text_muted"])
                self._ram_label.configure(text=f"RAM: {ram:.0f}%",
                    text_color=COLORS["danger"] if ram > 85 else COLORS["text_muted"])

                if battery:
                    bat_icon = "⚡" if battery.power_plugged else "🔋"
                    self._bat_label.configure(text=f"{bat_icon} {battery.percent:.0f}%")
                else:
                    self._bat_label.configure(text="⚡ AC")

                now = datetime.datetime.now()
                self._time_label.configure(text=now.strftime("%I:%M %p"))
            except Exception:
                pass

            self.after(3000, _update)

        # Initial CPU measurement throwaway
        try:
            import psutil
            psutil.cpu_percent(interval=None)
        except Exception:
            pass
        self.after(1000, _update)

    # ─── Window Controls ──────────────────────────────────────────────────
    def _toggle_topmost(self):
        current = self.attributes("-topmost")
        self.attributes("-topmost", not current)

    def minimize_to_tray(self):
        self.withdraw()

    def show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_drag(self, event):
        x = self.winfo_x() + event.x - self._drag_x
        y = self.winfo_y() + event.y - self._drag_y
        self.geometry(f"+{x}+{y}")

    def _quit_app(self):
        if self._on_close_fn:
            self._on_close_fn()
        self.destroy()


    def _launch_desktop_mate(self):
        """Start the standalone holographic mate in a background process."""
        def _run():
            try:
                import subprocess
                mate_path = os.path.join(os.path.dirname(__file__), "mate_window_hologram.py")
                subprocess.Popen([sys.executable, mate_path], start_new_session=True)
                logger.info("Sentient Mate detached and active.")
            except Exception as e:
                logger.error(f"Mate launch failed: {e}")
        threading.Thread(target=_run, daemon=True).start()

# ─── Standalone Launch ────────────────────────────────────────────────────────
if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    app = NeonApp()
    app.mainloop()

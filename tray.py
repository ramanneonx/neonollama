"""
Neon System Tray
Runs Neon silently in the background with a system tray icon.
Click to open/close the native window. Right-click for menu.
"""
import os
import sys
import threading
import logging

logger = logging.getLogger("neon.tray")


def _create_tray_image():
    """Create a cyan Neon tray icon."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new('RGBA', (64, 64), color=(0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer glow circle
    d.ellipse([4, 4, 60, 60], fill=(0, 30, 60, 200))
    # Main circle
    d.ellipse([8, 8, 56, 56], fill=(0, 100, 180, 255))
    # Inner highlight
    d.ellipse([14, 14, 50, 50], fill=(0, 180, 255, 255))

    # Letter N
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    d.text((20, 12), "N", fill=(0, 0, 0, 255), font=font)

    return img


def start_tray(neon_app_ref=None, on_quit=None):
    """
    Start the system tray icon.

    Args:
        neon_app_ref: reference to NeonApp instance (for show/hide)
        on_quit: callback when user quits from tray
    """
    try:
        import pystray
        from pystray import MenuItem as item
    except ImportError:
        logger.warning("pystray not installed. Tray icon disabled.")
        return None

    def show_neon(icon, _item):
        if neon_app_ref:
            neon_app_ref.after(0, neon_app_ref.show_window)

    def hide_neon(icon, _item):
        if neon_app_ref:
            neon_app_ref.after(0, neon_app_ref.minimize_to_tray)

    def quit_neon(icon, _item):
        icon.stop()
        if on_quit:
            on_quit()
        if neon_app_ref:
            neon_app_ref.after(0, neon_app_ref._quit_app)

    def on_tray_click(icon, _item):
        """Toggle window on left click."""
        if neon_app_ref:
            try:
                if neon_app_ref.winfo_viewable():
                    neon_app_ref.after(0, neon_app_ref.minimize_to_tray)
                else:
                    neon_app_ref.after(0, neon_app_ref.show_window)
            except Exception:
                neon_app_ref.after(0, neon_app_ref.show_window)

    icon = pystray.Icon("NeonAI")
    icon.icon = _create_tray_image()
    icon.title = "N.E.O.N — AI Assistant"
    icon.menu = pystray.Menu(
        item('Open Neon', show_neon, default=True),
        item('Hide', hide_neon),
        pystray.Menu.SEPARATOR,
        item('System Mode', lambda i, _: None, enabled=False),
        item('Ollama Mode', lambda i, _: None, enabled=False),
        item('Cloud Mode', lambda i, _: None, enabled=False),
        pystray.Menu.SEPARATOR,
        item('Quit', quit_neon),
    )

    # Run tray in background thread
    tray_thread = threading.Thread(target=icon.run, daemon=True, name="neon-tray")
    tray_thread.start()
    logger.info("✅ System tray icon active")
    return icon


if __name__ == "__main__":
    # Test tray standalone
    import customtkinter as ctk
    ctk.set_appearance_mode("dark")

    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from frontend.neon_window import NeonApp

    app = NeonApp()
    tray = start_tray(app, on_quit=lambda: os._exit(0))
    app.mainloop()

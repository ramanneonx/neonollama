"""
Neon Windows Autostart
Registers Neon to start automatically when Windows boots.
"""
import winreg
import sys
import os


def register_autostart():
    """Register Neon to start on Windows boot via Registry."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        # Use pythonw to run silently (no console window)
        main_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
        pythonw = sys.executable.replace("python.exe", "pythonw.exe")
        if not os.path.exists(pythonw):
            pythonw = sys.executable

        exe_path = f'"{pythonw}" "{main_path}"'
        winreg.SetValueEx(key, "NeonAI", 0, winreg.REG_SZ, exe_path)
        winreg.CloseKey(key)
        print("[NEON] ✅ Registered for autostart on boot.")
        print(f"       Command: {exe_path}")
        return True
    except Exception as e:
        print(f"[NEON] ❌ Failed to register autostart: {e}")
        return False


def unregister_autostart():
    """Remove Neon from Windows autostart."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, "NeonAI")
        winreg.CloseKey(key)
        print("[NEON] ✅ Removed from autostart.")
        return True
    except FileNotFoundError:
        print("[NEON] Not currently registered for autostart.")
        return False
    except Exception as e:
        print(f"[NEON] ❌ Failed to remove autostart: {e}")
        return False


def check_autostart() -> bool:
    """Check if Neon is registered for autostart."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_READ
        )
        value, _ = winreg.QueryValueEx(key, "NeonAI")
        winreg.CloseKey(key)
        print(f"[NEON] ✅ Autostart is ON: {value}")
        return True
    except FileNotFoundError:
        print("[NEON] Autostart is OFF.")
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Neon Autostart Manager")
    parser.add_argument("action", choices=["register", "unregister", "check"],
                        help="Action to perform")
    args = parser.parse_args()

    if args.action == "register":
        register_autostart()
    elif args.action == "unregister":
        unregister_autostart()
    elif args.action == "check":
        check_autostart()

"""
Neon System Settings
Volume, brightness, wifi, bluetooth, dark mode, power controls.
"""
import os
import subprocess
import logging

logger = logging.getLogger("neon.system_tasks.system_settings")


# ─── Volume Controls ─────────────────────────────────────────────────────────
def volume_up(steps: int = 5) -> str:
    try:
        import pyautogui
        for _ in range(steps):
            pyautogui.press('volumeup')
        return f"Volume increased ({steps} steps)."
    except Exception as e:
        return f"Failed: {e}"


def volume_down(steps: int = 5) -> str:
    try:
        import pyautogui
        for _ in range(steps):
            pyautogui.press('volumedown')
        return f"Volume decreased ({steps} steps)."
    except Exception as e:
        return f"Failed: {e}"


def volume_mute() -> str:
    try:
        import pyautogui
        pyautogui.press('volumemute')
        return "Audio muted/unmuted."
    except Exception as e:
        return f"Failed: {e}"


# ─── Media Controls ──────────────────────────────────────────────────────────
def media_play_pause() -> str:
    try:
        import pyautogui
        pyautogui.press('playpause')
        return "Media play/pause toggled."
    except Exception as e:
        return f"Failed: {e}"


def media_next() -> str:
    try:
        import pyautogui
        pyautogui.press('nexttrack')
        return "Skipped to next track."
    except Exception as e:
        return f"Failed: {e}"


def media_prev() -> str:
    try:
        import pyautogui
        pyautogui.press('prevtrack')
        return "Previous track."
    except Exception as e:
        return f"Failed: {e}"


# ─── Brightness ──────────────────────────────────────────────────────────────
def brightness_up() -> str:
    try:
        subprocess.run(
            ["powershell", "-c",
             "$b = (Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness; "
             "$new = [Math]::Min(100, $b + 10); "
             "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $new)"],
            capture_output=True, text=True, timeout=5
        )
        return "Brightness increased."
    except Exception as e:
        return f"Brightness control failed: {e}"


def brightness_down() -> str:
    try:
        subprocess.run(
            ["powershell", "-c",
             "$b = (Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness; "
             "$new = [Math]::Max(0, $b - 10); "
             "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $new)"],
            capture_output=True, text=True, timeout=5
        )
        return "Brightness decreased."
    except Exception as e:
        return f"Brightness control failed: {e}"


# ─── Network Controls ────────────────────────────────────────────────────────
def wifi_toggle(enable: bool = True) -> str:
    state = "enable" if enable else "disable"
    try:
        subprocess.run(
            ["netsh", "interface", "set", "interface", "Wi-Fi", state],
            capture_output=True, text=True, timeout=5
        )
        return f"WiFi {'enabled' if enable else 'disabled'}."
    except Exception as e:
        return f"WiFi toggle failed: {e}"


def bluetooth_settings() -> str:
    os.system("start ms-settings:bluetooth")
    return "Opened Bluetooth settings."


def airplane_mode() -> str:
    os.system("start ms-settings:network-airplanemode")
    return "Opened Airplane Mode settings."


# ─── System Settings Pages ───────────────────────────────────────────────────
def open_settings(page: str = "") -> str:
    """Open Windows Settings to a specific page."""
    pages = {
        "wifi": "network-wifi",
        "bluetooth": "bluetooth",
        "display": "display",
        "sound": "sound",
        "notifications": "notifications",
        "power": "powersleep",
        "storage": "storagesense",
        "privacy": "privacy",
        "apps": "appsfeatures",
        "personalization": "personalization",
        "accounts": "yourinfo",
        "updates": "windowsupdate",
        "": "",
    }
    setting_page = pages.get(page.lower(), page)
    uri = f"ms-settings:{setting_page}" if setting_page else "ms-settings:"
    os.system(f"start {uri}")
    return f"Opened Settings: {page or 'main'}"


# ─── Dark Mode ───────────────────────────────────────────────────────────────
def toggle_dark_mode() -> str:
    try:
        subprocess.run(
            ["powershell", "-c",
             "$path = 'HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize'; "
             "$current = (Get-ItemProperty -Path $path).AppsUseLightTheme; "
             "$new = if($current -eq 0){1}else{0}; "
             "Set-ItemProperty -Path $path -Name AppsUseLightTheme -Value $new; "
             "Set-ItemProperty -Path $path -Name SystemUsesLightTheme -Value $new"],
            capture_output=True, text=True, timeout=5
        )
        return "Dark mode toggled."
    except Exception as e:
        return f"Dark mode toggle failed: {e}"


# ─── Power Controls ──────────────────────────────────────────────────────────
def lock_screen() -> str:
    os.system('rundll32.exe user32.dll,LockWorkStation')
    return "PC locked."


def sleep_pc() -> str:
    os.system('rundll32.exe powrprof.dll,SetSuspendState 0,1,0')
    return "PC put to sleep."


def shutdown_pc() -> str:
    """Requires confirmation before execution."""
    os.system('shutdown /s /t 5')
    return "Shutting down in 5 seconds..."


def restart_pc() -> str:
    """Requires confirmation before execution."""
    os.system('shutdown /r /t 5')
    return "Restarting in 5 seconds..."


def empty_recycle_bin() -> str:
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
            capture_output=True, text=True, timeout=10
        )
        return "Recycle Bin emptied."
    except Exception as e:
        return f"Failed to empty Recycle Bin: {e}"


# ─── System Info ─────────────────────────────────────────────────────────────
def get_system_status() -> str:
    """Get CPU, RAM, disk, battery status."""
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\")
        battery = psutil.sensors_battery()

        lines = [
            f"CPU: {cpu}%",
            f"RAM: {ram.percent}% ({ram.used // (1024**3)}GB / {ram.total // (1024**3)}GB)",
            f"Disk C: {disk.percent}% ({disk.free // (1024**3)}GB free)",
        ]
        if battery:
            lines.append(f"Battery: {battery.percent}% {'(Charging)' if battery.power_plugged else '(On battery)'}")
        return "\n".join(lines)
    except Exception as e:
        return f"System status unavailable: {e}"


def get_ip_address() -> str:
    try:
        result = subprocess.run(["ipconfig"], capture_output=True, text=True, timeout=5)
        return result.stdout[:1500]
    except Exception as e:
        return f"Failed: {e}"


def get_time_info() -> str:
    import datetime
    now = datetime.datetime.now()
    return f"Current time: {now.strftime('%I:%M %p')}, Date: {now.strftime('%A, %B %d, %Y')}"


# ─── Wallpaper Management ────────────────────────────────────────────────────
def change_wallpaper(image_path: str) -> str:
    """Change the Windows wallpaper to the given image path."""
    import ctypes
    import os
    abs_path = os.path.abspath(image_path)
    if not os.path.exists(abs_path):
        return f"Image not found at {abs_path}"

    # SPI_SETDESKWALLPAPER = 20
    # SPIF_UPDATEINIFILE = 0x01, SPIF_SENDWININICHANGE = 0x02 -> 3
    result = ctypes.windll.user32.SystemParametersInfoW(20, 0, abs_path, 3)
    if result:
        return f"Wallpaper successfully changed to {os.path.basename(abs_path)}."
    else:
        return "Failed to change wallpaper."


def download_and_set_wallpaper(query: str) -> str:
    """Search for an image, download it, and set it as wallpaper."""
    import requests
    import os
    from duckduckgo_search import DDGS
    import urllib.parse
    
    try:
        # Search for an image
        with DDGS() as ddgs:
            results = list(ddgs.images(query, max_results=1))
            
        if not results:
            return f"No images found for query: {query}"
            
        img_url = results[0]['image']
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(img_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Save image
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        downloads_dir = os.path.join(app_dir, "data", "downloads")
        os.makedirs(downloads_dir, exist_ok=True)
        
        # Create safe filename
        safe_query = "".join(c for c in query if c.isalnum() or c in " -_").strip()
        safe_query = safe_query.replace(" ", "_").lower()
        filepath = os.path.join(downloads_dir, f"wallpaper_{safe_query}.jpg")
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
            
        # Set it
        return change_wallpaper(filepath)
    except Exception as e:
        logger.error(f"Failed to download/set wallpaper: {e}")
        return f"Failed to download and set wallpaper: {e}"

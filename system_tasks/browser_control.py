"""
Neon Browser Control
Open URLs, search web, manage tabs.
"""
import os
import subprocess
import logging
import webbrowser

logger = logging.getLogger("neon.system_tasks.browser_control")


def open_url(url: str) -> str:
    """Open a URL in the default browser."""
    try:
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened: {url}"
    except Exception as e:
        return f"Failed to open URL: {e}"


def search_google(query: str) -> str:
    """Search Google for a query."""
    try:
        import urllib.parse
        url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
        webbrowser.open(url)
        return f"Searching Google for: {query}"
    except Exception as e:
        return f"Failed to search: {e}"


def search_youtube(query: str) -> str:
    """Search YouTube for a query."""
    try:
        import urllib.parse
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        webbrowser.open(url)
        return f"Searching YouTube for: {query}"
    except Exception as e:
        return f"Failed to search YouTube: {e}"


def open_chrome(url: str = None) -> str:
    """Open Chrome specifically (with optional URL)."""
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in chrome_paths:
        if os.path.exists(path):
            args = [path]
            if url:
                args.append(url)
            subprocess.Popen(args)
            return f"Chrome opened" + (f" with {url}" if url else "")

    # Fallback
    if url:
        return open_url(url)
    os.system("start chrome")
    return "Chrome opened."


def new_tab() -> str:
    """Open a new browser tab."""
    try:
        import pyautogui
        pyautogui.hotkey('ctrl', 't')
        return "New tab opened."
    except Exception as e:
        return f"Failed: {e}"


def close_tab() -> str:
    """Close current browser tab."""
    try:
        import pyautogui
        pyautogui.hotkey('ctrl', 'w')
        return "Tab closed."
    except Exception as e:
        return f"Failed: {e}"


def incognito_mode() -> str:
    """Open Chrome in incognito mode."""
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in chrome_paths:
        if os.path.exists(path):
            subprocess.Popen([path, "--incognito"])
            return "Chrome incognito opened."
    return "Chrome not found."


def refresh_page() -> str:
    """Refresh current browser page."""
    try:
        import pyautogui
        pyautogui.press('f5')
        return "Page refreshed."
    except Exception as e:
        return f"Failed: {e}"

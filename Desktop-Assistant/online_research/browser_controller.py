import subprocess
import sys
from urllib.parse import quote


def open_chrome_search(query: str) -> bool:
    """Open an ordinary Chrome search page; never bypass restrictions or account prompts."""
    url = f"https://www.google.com/search?q={quote(query)}"
    try:
        if sys.platform == "win32":
            subprocess.Popen(["cmd.exe", "/c", "start", "", "chrome", url], shell=False)
        else:
            subprocess.Popen(["xdg-open", url])
        return True
    except Exception:
        return False

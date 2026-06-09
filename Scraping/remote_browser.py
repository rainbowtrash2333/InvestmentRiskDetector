"""Start chromedriver with persistent profile for qcc.com.

Cleans lock files on startup so Chrome reuses the same profile directory.
Login once; subsequent runs reuse the saved session.
"""
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
CHROMEDRIVER = (
    SCRIPT_DIR
    / ".chrome-for-testing"
    / "chromedriver-win64"
    / "chromedriver.exe"
)
PROFILE_DIR = Path("C:/Users/rainb/AppData/Local/Temp/qcc-crawler")
LOCK_FILES = ["SingletonLock", "SingletonSocket", "SingletonCookie", "SingletonV2"]


def kill_processes():
    for proc in ("chrome.exe", "chromedriver.exe"):
        subprocess.run(["taskkill", "/f", "/im", proc], capture_output=True, timeout=5)


def clean_locks():
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    for name in LOCK_FILES:
        p = PROFILE_DIR / name
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass


def main():
    kill_processes()
    time.sleep(1)
    clean_locks()

    if not CHROMEDRIVER.is_file():
        print(f"Error: chromedriver not found at {CHROMEDRIVER}", file=sys.stderr)
        sys.exit(1)

    proc = subprocess.Popen([str(CHROMEDRIVER), "--port=9515", "--allowed-ips="])

    print(f"\n{'='*60}")
    print("Chromedriver running on port 9515")
    print(f"Profile: {PROFILE_DIR}")
    print("WSL: python -m Scraping.main --name ...")
    print("Ctrl+C to stop")
    print(f"{'='*60}\n")

    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    main()

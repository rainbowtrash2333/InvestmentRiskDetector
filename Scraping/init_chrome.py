"""
Chrome for Testing — Project Local Installation Script

Downloads Chrome for Testing and ChromeDriver from Google's official API
and stores them locally under Scraping/.chrome-for-testing/.

Usage:
    python3 init_chrome.py

This script is idempotent — running it multiple times is safe. It will
skip the download if the latest version is already installed.

No external dependencies required (stdlib only).

After running, add the following to your config.yaml:

    crawler:
      qichacha:
        chrome:
          chrome_for_testing_dir: ".chrome-for-testing"

The session_manager.py will auto-detect and use the local CfT binaries.
"""

import json
import os
import platform
import stat
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Chrome for Testing API endpoints
# ---------------------------------------------------------------------------
LATEST_RELEASE_URL = "https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_STABLE"
DOWNLOAD_BASE_URL = "https://storage.googleapis.com/chrome-for-testing-public"

# ---------------------------------------------------------------------------
# Project paths (all relative to this script's directory)
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
CFT_DIR = SCRIPT_DIR / ".chrome-for-testing"
CONFIG_PATH = SCRIPT_DIR / "config.yaml"
VERSION_FILE = CFT_DIR / "version.txt"


# ===========================================================================
# Platform Detection
# ===========================================================================

def get_platform_tag() -> str:
    """Detect current platform and return CfT platform identifier.

    Returns:
        str: One of "win64", "linux64", "mac-arm64", "mac-x64"

    Raises:
        SystemExit: If the platform is unsupported.
    """
    system = platform.system().lower()
    machine = platform.machine().lower()

    if system == "windows":
        print(f"  Detected: Windows ({machine})")
        return "win64"

    if system == "linux":
        print(f"  Detected: Linux ({machine})")
        return "linux64"

    if system == "darwin":
        if machine == "arm64":
            print(f"  Detected: macOS Apple Silicon ({machine})")
            return "mac-arm64"
        else:
            print(f"  Detected: macOS Intel ({machine})")
            return "mac-x64"

    print(f"[!] Unsupported platform: {system}/{machine}")
    print("    Supported: Windows (win64), Linux (linux64), macOS (mac-x64, mac-arm64)")
    sys.exit(1)


# ===========================================================================
# Binary Name Helpers
# ===========================================================================

def get_chrome_exe_name(plat: str) -> str:
    """Return the Chrome executable name for the given platform."""
    if plat.startswith("win"):
        return "chrome.exe"
    return "chrome"


def get_chromedriver_exe_name(plat: str) -> str:
    """Return the ChromeDriver executable name for the given platform."""
    if plat.startswith("win"):
        return "chromedriver.exe"
    return "chromedriver"


def get_chrome_exe_path(plat: str) -> Path:
    """Return the full path to the Chrome executable."""
    return CFT_DIR / f"chrome-{plat}" / get_chrome_exe_name(plat)


def get_chromedriver_path(plat: str) -> Path:
    """Return the full path to the ChromeDriver executable."""
    return CFT_DIR / f"chromedriver-{plat}" / get_chromedriver_exe_name(plat)


# ===========================================================================
# Version Fetching
# ===========================================================================

def fetch_latest_version() -> str:
    """Fetch the latest stable Chrome for Testing version from Google's API.

    Returns:
        str: Version string like "149.0.7827.55"

    Raises:
        SystemExit: On network error.
    """
    try:
        print("  Fetching latest stable version...")
        with urllib.request.urlopen(LATEST_RELEASE_URL, timeout=30) as resp:
            version = resp.read().decode("utf-8").strip()
        print(f"  Latest stable version: {version}")
        return version
    except urllib.error.URLError as e:
        print(f"[!] Network error fetching latest version: {e}")
        print("    Check your internet connection and try again.")
        sys.exit(1)
    except Exception as e:
        print(f"[!] Unexpected error fetching latest version: {e}")
        sys.exit(1)


# ===========================================================================
# Download & Extraction
# ===========================================================================

def download_and_extract(url: str, dest_dir: Path, label: str) -> None:
    """Download a zip file from URL and extract it to dest_dir.

    Args:
        url: The download URL.
        dest_dir: Directory to extract contents into.
        label: Human-readable label for progress messages.

    Raises:
        SystemExit: On download or extraction error.
    """
    print(f"  Downloading {label}...")
    print(f"    URL: {url}")

    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp_zip = dest_dir / "tmp.zip"

    try:
        # Download to temp file
        urllib.request.urlretrieve(url, str(tmp_zip))
        print(f"    Download complete.")

        # Extract
        print(f"    Extracting...")
        with zipfile.ZipFile(str(tmp_zip), "r") as zf:
            zf.extractall(str(dest_dir))
        print(f"  {label} extracted to {dest_dir}")

    except urllib.error.URLError as e:
        print(f"[!] Network error downloading {label}: {e}")
        print("    Check your internet connection and try again.")
        sys.exit(1)
    except zipfile.BadZipFile:
        print(f"[!] Downloaded file for {label} is not a valid zip archive.")
        print(f"    URL: {url}")
        sys.exit(1)
    except OSError as e:
        print(f"[!] Disk error during {label} extraction: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[!] Unexpected error downloading {label}: {e}")
        sys.exit(1)
    finally:
        # Clean up temp zip
        if tmp_zip.exists():
            try:
                tmp_zip.unlink()
            except OSError:
                pass


# ===========================================================================
# Permissions
# ===========================================================================

def set_executable(path: Path) -> None:
    """Set executable permissions on a file (non-Windows only).

    Args:
        path: Path to the file to make executable.
    """
    if platform.system().lower() == "windows":
        return

    try:
        current_mode = path.stat().st_mode
        path.chmod(current_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
        print(f"    Set executable: {path.name}")
    except OSError as e:
        print(f"[!] Warning: Could not set executable permissions on {path}: {e}")


# ===========================================================================
# Idempotency Check
# ===========================================================================

def is_already_installed(plat: str, version: str) -> bool:
    """Check if the given version is already installed.

    Args:
        plat: Platform identifier.
        version: Version string to check.

    Returns:
        bool: True if all binaries exist and version matches.
    """
    if not VERSION_FILE.exists():
        return False

    installed_version = VERSION_FILE.read_text().strip()
    if installed_version != version:
        return False

    chrome_path = get_chrome_exe_path(plat)
    chromedriver_path = get_chromedriver_path(plat)

    if not chrome_path.exists():
        return False
    if not chromedriver_path.exists():
        return False

    return True


# ===========================================================================
# Config Instructions
# ===========================================================================

def update_config_yaml() -> None:
    """Print instructions for updating config.yaml.

    Does NOT modify config.yaml automatically to avoid corrupting
    the user's existing configuration.
    """
    print("")
    print("=" * 60)
    print("Setup complete. Add these lines to your config.yaml:")
    print("")
    print("  crawler:")
    print("    qichacha:")
    print("      chrome:")
    print('        chrome_for_testing_dir: ".chrome-for-testing"')
    print("")
    print("(session_manager.py will auto-detect and use local CfT)")
    print("=" * 60)


# ===========================================================================
# Verification
# ===========================================================================

def verify_installation(plat: str) -> bool:
    """Verify that both Chrome and ChromeDriver are working.

    Args:
        plat: Platform identifier.

    Returns:
        bool: True if both binaries report their versions successfully.
    """
    chrome_path = get_chrome_exe_path(plat)
    chromedriver_path = get_chromedriver_path(plat)

    print("  Verifying installation...")

    # Verify Chrome
    try:
        result = subprocess.run(
            [str(chrome_path), "--version"],
            capture_output=True,
            encoding="utf-8", errors="replace",
            timeout=15,
        )
        if result.returncode == 0:
            chrome_version = result.stdout.strip() or result.stderr.strip()
            print(f"    Chrome:       {chrome_version}")
        else:
            print(f"[!] Chrome --version failed (exit code {result.returncode})")
            print(f"    stdout: {result.stdout.strip()}")
            print(f"    stderr: {result.stderr.strip()}")
            return False
    except FileNotFoundError:
        print(f"[!] Chrome binary not found at: {chrome_path}")
        return False
    except subprocess.TimeoutExpired:
        print("[!] Chrome --version timed out")
        return False
    except Exception as e:
        print(f"[!] Error running Chrome --version: {e}")
        return False

    # Verify ChromeDriver
    try:
        result = subprocess.run(
            [str(chromedriver_path), "--version"],
            capture_output=True,
            encoding="utf-8", errors="replace",
            timeout=15,
        )
        if result.returncode == 0:
            cd_version = result.stdout.strip() or result.stderr.strip()
            print(f"    ChromeDriver: {cd_version}")
        else:
            print(f"[!] ChromeDriver --version failed (exit code {result.returncode})")
            print(f"    stdout: {result.stdout.strip()}")
            print(f"    stderr: {result.stderr.strip()}")
            return False
    except FileNotFoundError:
        print(f"[!] ChromeDriver binary not found at: {chromedriver_path}")
        return False
    except subprocess.TimeoutExpired:
        print("[!] ChromeDriver --version timed out")
        return False
    except Exception as e:
        print(f"[!] Error running ChromeDriver --version: {e}")
        return False

    print("  Verification passed.")
    return True


# ===========================================================================
# Main
# ===========================================================================

def main() -> None:
    """Main entry point. Downloads and installs Chrome for Testing + ChromeDriver."""
    print("=" * 60)
    print("Chrome for Testing — Project Local Installation")
    print("=" * 60)

    # Step 1: Platform detection
    plat = get_platform_tag()
    print(f"  Platform: {plat}")

    # Step 2: Get latest version
    version = fetch_latest_version()

    # Step 3: Idempotency check
    if is_already_installed(plat, version):
        print(f"  Already up-to-date (v{version})")
        print("  No action needed.")
        return

    # Step 4: Download Chrome
    CFT_DIR.mkdir(parents=True, exist_ok=True)
    chrome_url = f"{DOWNLOAD_BASE_URL}/{version}/{plat}/chrome-{plat}.zip"
    download_and_extract(chrome_url, CFT_DIR, f"Chrome v{version}")

    # Step 5: Download ChromeDriver
    cd_url = f"{DOWNLOAD_BASE_URL}/{version}/{plat}/chromedriver-{plat}.zip"
    download_and_extract(cd_url, CFT_DIR, f"ChromeDriver v{version}")

    # Step 6: Set executables
    print("  Setting executable permissions...")
    set_executable(get_chrome_exe_path(plat))
    set_executable(get_chromedriver_path(plat))

    # Step 7: Save version
    VERSION_FILE.write_text(version)
    print(f"  Version saved: {VERSION_FILE}")

    # Step 8: Verify
    if not verify_installation(plat):
        print("[!] Verification failed. The downloaded binaries may be corrupted.")
        print("    Try deleting .chrome-for-testing/ and running this script again.")
        sys.exit(1)

    # Step 9: Config instructions
    update_config_yaml()

    print("")
    print("=" * 60)
    print("Installation complete!")
    print(f"  Chrome:        {get_chrome_exe_path(plat)}")
    print(f"  ChromeDriver:  {get_chromedriver_path(plat)}")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(1)

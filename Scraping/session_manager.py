"""Local Chrome session management for qcc.com crawler.

Uses CfT (Chrome for Testing) downloaded by init_chrome.py.
Runs locally — no remote chromedriver needed.
"""
import logging
from pathlib import Path
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import WebDriverException

logger = logging.getLogger(__name__)

_PKG = Path(__file__).resolve().parent

CFT_DIR = _PKG / ".chrome-for-testing"
CHROMEDRIVER_PATH = CFT_DIR / "chromedriver-win64" / "chromedriver.exe"
CHROME_BINARY = CFT_DIR / "chrome-win64" / "chrome.exe"
PROFILE_DIR = _PKG / ".chrome-profile"


class SessionManager:
    """Manages a local Chrome session using CfT browser.

    Uses a persistent profile (``PROFILE_DIR``) so login state survives
    across runs.  The user logs in once; subsequent sessions reuse
    the saved cookies.
    """

    def __init__(self):
        self.driver = None

    def create_session(self, headless: bool = False) -> webdriver.Chrome:
        """Start Chrome with persistent profile."""
        if not CHROMEDRIVER_PATH.is_file():
            raise FileNotFoundError(
                f"ChromeDriver not found at {CHROMEDRIVER_PATH}. "
                "Run init_chrome.py first."
            )
        if not CHROME_BINARY.is_file():
            raise FileNotFoundError(
                f"Chrome binary not found at {CHROME_BINARY}. "
                "Run init_chrome.py first."
            )

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)

        opts = webdriver.ChromeOptions()
        opts.binary_location = str(CHROME_BINARY)
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_argument(f"--user-data-dir={PROFILE_DIR}")
        opts.add_argument("--no-first-run")
        if headless:
            opts.add_argument("--headless=new")

        service = Service(executable_path=str(CHROMEDRIVER_PATH))

        self.driver = webdriver.Chrome(service=service, options=opts)
        self.driver.set_page_load_timeout(30)

        logger.info(
            "Chrome started | binary=%s | profile=%s",
            CHROME_BINARY.name,
            PROFILE_DIR,
        )
        return self.driver

    def close(self):
        """Close the tab but keep Chrome alive for next run."""
        if self.driver:
            try:
                self.driver.close()
            except Exception:
                pass
            self.driver = None
            logger.info("Tab closed (Chrome kept alive)")

    def kill_all(self):
        """Terminate Chrome entirely."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
            logger.info("Chrome shut down")

"""Crawler for qcc.com — Selenium renders, BeautifulSoup extracts."""
import logging
import re
import time
import random
import urllib.parse
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from Scraping.models import CompanyInfo, Shareholder, KeyPerson
from Scraping.constants import BASE_URL

logger = logging.getLogger(__name__)


class QCCCrawler:
    """Crawls qcc.com via a remote Selenium browser."""

    def __init__(self, driver: WebDriver):
        self.driver = driver

    def run(self, keyword: str) -> CompanyInfo:
        """Full pipeline: search -> firm page -> parse all fields."""
        info = CompanyInfo(search_keyword=keyword)
        info.fetched_at = datetime.now().isoformat(timespec="seconds")

        try:
            logger.info("Searching: %s", keyword)
            firm_hash = self._search(keyword)

            logger.info("Firm hash: %s", firm_hash)
            time.sleep(random.uniform(1, 3))

            logger.info("Fetching firm page...")
            self._navigate_firm(firm_hash)

            logger.info("Parsing basic info...")
            self._parse_basic_info(info)

            logger.info("Parsing shareholders...")
            self._parse_shareholders(info)

            logger.info("Parsing key personnel...")
            self._parse_key_personnel(info)

            logger.info("Parsing investment & risk data...")
            self._parse_investment_and_risk(info)

            info.fetch_status = "success"
            logger.info(
                "Crawl complete: %s | fields: %s", info.company_name, info.uscc
            )

        except Exception as e:
            info.fetch_status = "failed"
            info.error_message = str(e)
            logger.exception("Crawl failed for: %s", keyword)

        return info

    # -- Search ---------------------------------------------------------------

    def _search(self, keyword: str) -> str:
        """Search qcc.com, return 32-char hex firm hash."""
        url = f"{BASE_URL}/search?key={urllib.parse.quote(keyword)}"
        self.driver.get(url)
        time.sleep(4)

        # Wait for results to appear
        try:
            WebDriverWait(self.driver, 10).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, 'a[href*="/firm/"]'))
                > 0
            )
        except TimeoutException:
            logger.warning("Timed out waiting for search results")

        # Parse rendered page for firm links
        soup = BeautifulSoup(self.driver.page_source, "lxml")
        for a in soup.find_all("a", href=True):
            m = re.search(r"/firm/([a-f0-9]{32})\.html", a["href"])
            if m:
                logger.debug("Found hash: %s", m.group(1))
                return m.group(1)

        raise ValueError(f"No firm hash found for: {keyword}")

    # -- Firm page navigation -------------------------------------------------

    def _navigate_firm(self, firm_hash: str):
        """Navigate to the firm detail page and wait for rendering."""
        url = f"{BASE_URL}/firm/{firm_hash}.html"
        self.driver.get(url)
        time.sleep(4)

        # Wait for the page to render basic info fields
        try:
            WebDriverWait(self.driver, 15).until(
                lambda d: "统一社会信用代码" in d.page_source
            )
        except TimeoutException:
            logger.warning("Timed out waiting for firm data, proceeding anyway")

    # -- Basic Info Parser ----------------------------------------------------

    def _parse_basic_info(self, info: CompanyInfo):
        """Parse fields 1-9 from the firm page rendered text."""
        soup = BeautifulSoup(self.driver.page_source, "lxml")
        text = soup.get_text(" ", strip=True)

        # Company name from <title>
        try:
            title = soup.title.text if soup.title else ""
            if " - " in title:
                info.company_name = title.split(" - ")[0].strip()
            elif " | " in title:
                info.company_name = title.split(" | ")[0].strip()
        except Exception:
            pass

        # Regex patterns for each field — matched against rendered page text
        field_patterns = {
            "uscc": r"统一社会信用代码[：:]\s*([A-Za-z0-9]+)",
            "legal_representative": r"法定代表人\s*[：:]\s*(\S+)",
            "registered_capital": r"注册资本[：:]\s*(.+?)(?:\s+复制|\s+成立|\s+实缴|$)",
            "paid_in_capital": r"实缴资本\s*[：:]?\s*(.+?)(?:\s+复制|\s+组织|\s+成立|$)",
            "establishment_date": r"成立日期[：:]\s*(\d{4}[-/]\d{2}[-/]\d{2})",
            "operating_status": r"经营状态[：:]\s*(\S+)",
            "business_scope": r"经营范围\s*(.+?)(?:\s+所属行业|$)",
            "industry": r"所属行业\s*(.+?)(?:\s+企业类型|\s+企查查|\s+曾用名|$)",
        }

        for field, pattern in field_patterns.items():
            try:
                match = re.search(pattern, text)
                if match:
                    val = match.group(1).strip()
                    # Clean trailing noise
                    val = re.sub(r"\s+(复制|更多)$", "", val)
                    setattr(info, field, val)
                    logger.debug("Parsed %s = %s", field, val)
            except Exception as e:
                logger.debug("Failed to parse %s: %s", field, e)

        basic_fields = [
            "company_name", "uscc", "legal_representative",
            "registered_capital", "paid_in_capital",
            "establishment_date", "operating_status",
            "business_scope", "industry",
        ]
        found = sum(1 for f in basic_fields if getattr(info, f))
        logger.info("Basic info: %d/9 fields", found)

    # -- Shareholders ---------------------------------------------------------

    def _parse_shareholders(self, info: CompanyInfo):
        """Click shareholder tab, wait for content, parse table rows."""
        try:
            self._click_tab("股东信息")
            time.sleep(3)
        except Exception as e:
            logger.warning("Could not open shareholder tab: %s", e)
            return

        try:
            soup = BeautifulSoup(self.driver.page_source, "lxml")

            for table in soup.find_all("table"):
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all("td")
                    if len(cells) >= 2:
                        name = cells[0].get_text(strip=True)
                        ratio_text = cells[1].get_text(strip=True) if len(cells) > 1 else ""
                        ratio = None
                        m = re.search(r"(\d+\.?\d*)%", ratio_text)
                        if m:
                            ratio = float(m.group(1))
                        # Skip header rows
                        if name and name not in ("股东名称", "股东", "序号"):
                            info.shareholders.append(
                                Shareholder(name=name, ratio=ratio)
                            )

            logger.info("Shareholders: %d found", len(info.shareholders))
        except Exception as e:
            logger.warning("Failed to parse shareholders: %s", e)

    # -- Key Personnel --------------------------------------------------------

    def _parse_key_personnel(self, info: CompanyInfo):
        """Click key personnel tab, wait for content, parse table rows."""
        try:
            self._click_tab("主要人员")
            time.sleep(3)
        except Exception as e:
            logger.warning("Could not open key personnel tab: %s", e)
            return

        try:
            soup = BeautifulSoup(self.driver.page_source, "lxml")

            for table in soup.find_all("table"):
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all("td")
                    if len(cells) >= 2:
                        name = cells[0].get_text(strip=True)
                        position = cells[1].get_text(strip=True)
                        if name and position and name not in ("姓名", "序号"):
                            info.key_personnel.append(
                                KeyPerson(name=name, position=position)
                            )

            logger.info("Key personnel: %d found", len(info.key_personnel))
        except Exception as e:
            logger.warning("Failed to parse key personnel: %s", e)

    # -- Investment & Risk ----------------------------------------------------

    def _parse_investment_and_risk(self, info: CompanyInfo):
        """Parse investment count and risk indicators from page text."""
        try:
            soup = BeautifulSoup(self.driver.page_source, "lxml")
            text = soup.get_text(" ", strip=True)

            # Tab-bar counts: "对外投资 15", "分支机构 5", "行政处罚 0"
            count_patterns = {
                "investment_count": r"对外投资\s*(\d+)",
                "branch_count": r"分支机构\s*(\d+)",
                "penalty_count": r"行政处罚\s*(\d+)",
            }

            for field, pattern in count_patterns.items():
                m = re.search(pattern, text)
                if m:
                    setattr(info, field, int(m.group(1)))

            # Court notices and enforcement — look for number after keyword
            risk_keywords = {
                "court_notice_count": "开庭公告",
                "enforcement_count": "被执行人",
            }

            for field, keyword in risk_keywords.items():
                idx = text.find(keyword)
                if idx >= 0:
                    after = text[idx + len(keyword): idx + len(keyword) + 15]
                    m = re.search(r"(\d+)", after)
                    if m:
                        setattr(info, field, int(m.group(1)))

            logger.info(
                "Risk: invest=%s branch=%s penalty=%s court=%s enforce=%s",
                info.investment_count,
                info.branch_count,
                info.penalty_count,
                info.court_notice_count,
                info.enforcement_count,
            )
        except Exception as e:
            logger.warning("Failed to parse investment/risk data: %s", e)

    # -- Helpers --------------------------------------------------------------

    def _click_tab(self, tab_text: str):
        """Click a tab by its visible text (e.g., '股东信息', '主要人员')."""
        # Method 1: find <a> tags containing the text
        for elem in self.driver.find_elements(By.TAG_NAME, "a"):
            try:
                if tab_text in elem.text:
                    self.driver.execute_script("arguments[0].click();", elem)
                    return
            except Exception:
                continue

        # Method 2: XPath fallback for any element containing the text
        try:
            elems = self.driver.find_elements(
                By.XPATH, f"//*[contains(text(), '{tab_text}')]"
            )
            if elems:
                self.driver.execute_script("arguments[0].click();", elems[0])
                return
        except Exception:
            pass

        logger.warning("Could not find tab: %s", tab_text)

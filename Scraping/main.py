"""CLI entry point for qcc.com remote-Selenium crawler."""
import argparse
import csv
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# Ensure project root is on sys.path for Scraping.* imports
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from Scraping.session_manager import SessionManager
from Scraping.crawler import QCCCrawler
from Scraping.models import CompanyInfo, CSV_HEADER

logger = logging.getLogger(__name__)


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    for h in root.handlers[:]:
        root.removeHandler(h)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    root.addHandler(ch)
    fh = logging.FileHandler(log_dir / f"crawler_{datetime.now():%Y-%m-%d}.log", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    root.addHandler(fh)
    return root


def main():
    parser = argparse.ArgumentParser(description="qcc.com company crawler (remote Selenium)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--name", "-n", help="Company name")
    mode.add_argument("--batch", "-b", metavar="FILE", help="Batch CSV")
    parser.add_argument("--output-dir", "-o", default=None)
    parser.add_argument("--dry-run", action="store_true", help="Open browser + wait for login")
    parser.add_argument("--kill", action="store_true", help="Fully shut down Chrome after crawling")
    args = parser.parse_args()

    if not args.name and not args.batch and not args.dry_run:
        parser.print_help()
        sys.exit(1)

    setup_logging()

    print("[1/3] Starting Chrome (CfT)...")
    sm = SessionManager()
    driver = sm.create_session()
    crawler = QCCCrawler(driver)

    # Open qcc.com and check login state
    driver.get("https://www.qcc.com/")
    time.sleep(3)
    print(f"      Connected. Title: {driver.title}")

    # Navigate to search — if redirected to login, wait for user to log in
    driver.get("https://www.qcc.com/search?key=%E6%B5%8B%E8%AF%95")
    time.sleep(3)
    login_timeout = 120  # seconds to wait for login
    if "weblogin" in driver.current_url:
        print("      NOT LOGGED IN. Please log in through the Chrome window.")
        print(f"      Waiting up to {login_timeout}s for login...")
        start = time.time()
        while time.time() - start < login_timeout:
            time.sleep(5)
            driver.get("https://www.qcc.com/search?key=%E6%B5%8B%E8%AF%95")
            time.sleep(2)
            if "weblogin" not in driver.current_url:
                print("      Login detected. Proceeding with crawl.")
                break
            remaining = int(login_timeout - (time.time() - start))
            print(f"      Still on login page ({remaining}s remaining)...")
        else:
            print("      Login timeout. Aborting.")
            sm.close()
            sys.exit(1)

    if args.dry_run:
        print("      Login confirmed. Ctrl+C to exit.")
        try:
            while True:
                time.sleep(10)
        except KeyboardInterrupt:
            pass
        sm.close()
        return

    crawler = QCCCrawler(driver)

    if args.name:
        keyword = args.name
        print(f"\n[2/3] Crawling: {keyword}")
        info = crawler.run(keyword)

        print(f"\n{'='*50}")
        print(f"Status:        {info.fetch_status}")
        print(f"Company:       {info.company_name or 'N/A'}")
        print(f"USCC:          {info.uscc or 'N/A'}")
        print(f"Legal Rep:     {info.legal_representative or 'N/A'}")
        print(f"Reg. Capital:  {info.registered_capital or 'N/A'}")
        print(f"Est. Date:     {info.establishment_date or 'N/A'}")
        print(f"Status:        {info.operating_status or 'N/A'}")
        if info.error_message:
            print(f"Error:         {info.error_message}")
        print(f"{'='*50}")

        output_dir = Path(args.output_dir) if args.output_dir else Path("data/output")
        output_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        outpath = output_dir / f"single_{keyword[:20]}_{ts}.csv"
        with open(outpath, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEADER)
            w.writerow(info.to_csv_row())
        print(f"Saved: {outpath}")

    elif args.batch:
        from batch_runner import BatchRunner
        runner = BatchRunner(crawler=crawler)
        runner.run(args.batch)

    if args.kill:
        print("\n[3/3] Shutting down Chrome...")
        sm.kill_all()
    else:
        print("\n[3/3] Closing tab (Chrome stays alive for next run)...")
        sm.close()


if __name__ == "__main__":
    main()

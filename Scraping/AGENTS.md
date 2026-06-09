# Scraping — QCC Crawler Module

## Architecture

```
main.py                  # CLI entry (single / batch mode)
  └─ session_manager.py  # CfT Chrome lifecycle + persistent profile
  └─ crawler.py          # Orchestrator: search → navigate → parse
  └─ models.py           # CompanyInfo, Shareholder, KeyPerson
  └─ constants.py        # URL templates + regex patterns
```

## Data Flow

```
keyword → main.py → crawler.run(keyword)
  → search qcc.com → get firm hash
  → navigate firm page → BS4 parse basic info (1-9)
  → click shareholders tab → BS4 parse (10)
  → click key personnel tab → BS4 parse (11)
  → extract counts from tab bar (12-16)
  → CompanyInfo → CSV
```

## Key Design Decisions

| Decision | Reason |
|----------|--------|
| **Selenium (not requests)** | qcc.com uses JS Challenge + SPA + HMAC API — requests-only is infeasible |
| **CfT Chrome** | Self-contained Chrome for Testing, no system install needed |
| **Persistent profile** | `--user-data-dir` saves cookies to disk; login survives restarts |
| **BS4 from rendered HTML** | Chrome executes JS, then BeautifulSoup parses the rendered page |
| **Regex over CSS selectors** | qcc.com uses random class names; regex on visible text is more stable |

## File Roles

| File | What it does |
|------|-------------|
| `main.py` | CLI — `--name`, `--batch`, `--dry-run`, `--kill` |
| `session_manager.py` | Starts Chrome with CfT binary, persistent profile, anti-detection flags |
| `crawler.py` | Search → detail page → all 16 field extraction |
| `models.py` | `CompanyInfo`, `Shareholder`, `KeyPerson` dataclasses + CSV serialization |
| `constants.py` | URL templates, search selectors, basic-info regex patterns |

## Dependencies

```txt
selenium==4.25.0
beautifulsoup4==4.12.3
lxml==5.3.0
PyYAML==6.0.2
```

## Usage

```powershell
cd D:\InvestmentRiskDetector
pip install -r Scraping\requirements.txt
python Scraping\main.py --name "腾讯科技(深圳)有限公司"
```

First run opens Chrome — log in to qcc.com. Subsequent runs reuse the session.

## Debugging

- Console: INFO level — see each step
- File (`logs/crawler_YYYY-MM-DD.log`): DEBUG level — full detail
- Grep errors: `findstr ERROR logs\crawler_*.log` (Windows)

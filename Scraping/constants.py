BASE_URL = "https://www.qcc.com"

# URL templates
SEARCH_URL = f"{BASE_URL}/web/search?key={{keyword}}"
FIRM_URL = f"{BASE_URL}/firm/{{hash}}.html"

# API endpoints (for sub-data: shareholders, personnel, etc.)
# These are the endpoints that return structured JSON
API_BASE = f"{BASE_URL}/api"
COMPANY_BASIC_API = f"{API_BASE}/company/getCompanyDetail?unique={{key_no}}"  # alternative
SHAREHOLDER_API = f"{API_BASE}/datalist/shareholder"
KEYPERSON_API = f"{API_BASE}/datalist/keyperson"
INVESTMENT_API = f"{API_BASE}/datalist/invest"
BRANCH_API = f"{API_BASE}/datalist/branch"
RISK_API = f"{API_BASE}/datalist/risk"

# Request headers (browser-like)
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.qcc.com/",
}

# CSS selectors for search results (used with BeautifulSoup)
SEARCH_RESULT_SELECTORS = [
    'a[href*="/firm/"]',
    '.msearch a[href]',
    'a.title',
]

# Patterns for extracting data from firm page HTML
# These are regex/text patterns since the data is in SSR-rendered HTML
BASIC_INFO_PATTERNS = {
    "company_name": ('meta[property="og:title"]', "content"),  # meta tag
    "uscc": (None, r'统一社会信用代码[：:]\s*([A-Za-z0-9]+)'),
    "legal_representative": (None, r'法定代表人[：:]\s*(\S+)'),
    "registered_capital": (None, r'注册资本[：:]\s*(.+?)(?:\n|$)'),
    "paid_in_capital": (None, r'实缴资本[：:]\s*(.+?)(?:\n|$)'),
    "establishment_date": (None, r'成立日期[：:]\s*(.+?)(?:\n|$)'),
    "operating_status": (None, r'经营状态[：:]\s*(\S+)'),
    "business_scope": (None, r'经营范围[：:]\s*(.+?)(?:\n|$)'),
    "industry": (None, r'所属行业[：:]\s*(.+?)(?:\n|$)'),
}

TIMEOUT = 30
__all__ = ["BASE_URL", "SEARCH_URL", "FIRM_URL", "API_BASE", 
           "COMPANY_BASIC_API", "SHAREHOLDER_API", "KEYPERSON_API",
           "INVESTMENT_API", "BRANCH_API", "RISK_API",
           "REQUEST_HEADERS", "SEARCH_RESULT_SELECTORS",
           "BASIC_INFO_PATTERNS", "TIMEOUT"]

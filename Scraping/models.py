"""Data models for the qcc.com company information crawler."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Shareholder:
    name: str = ""
    ratio: Optional[float] = None
    contribution: Optional[float] = None


@dataclass
class KeyPerson:
    name: str = ""
    position: str = ""


@dataclass
class CompanyInfo:
    search_keyword: str = ""
    company_name: Optional[str] = None
    uscc: Optional[str] = None
    legal_representative: Optional[str] = None
    registered_capital: Optional[str] = None
    paid_in_capital: Optional[str] = None
    establishment_date: Optional[str] = None
    operating_status: Optional[str] = None
    business_scope: Optional[str] = None
    industry: Optional[str] = None
    shareholders: list = field(default_factory=list)
    key_personnel: list = field(default_factory=list)
    investment_count: Optional[int] = None
    invested_companies: list = field(default_factory=list)
    branch_count: Optional[int] = None
    penalty_count: Optional[int] = None
    court_notice_count: Optional[int] = None
    enforcement_count: Optional[int] = None
    fetch_status: str = "pending"
    error_message: Optional[str] = None
    fetched_at: str = ""

    def _flatten_shareholders(self) -> str:
        parts = []
        for sh in self.shareholders:
            if sh.ratio is not None:
                parts.append(f"{sh.name}({sh.ratio}%)")
            else:
                parts.append(sh.name)
        return "; ".join(parts)

    def _flatten_key_personnel(self) -> str:
        parts = [f"{kp.name}:{kp.position}" for kp in self.key_personnel]
        return "; ".join(parts)

    def _flatten_invested_companies(self) -> str:
        return "; ".join(self.invested_companies)

    def to_dict(self) -> dict:
        return {
            "搜索关键词": self.search_keyword,
            "企业名称": self.company_name or "",
            "统一社会信用代码": self.uscc or "",
            "法定代表人": self.legal_representative or "",
            "注册资本": self.registered_capital or "",
            "实缴资本": self.paid_in_capital or "",
            "成立日期": self.establishment_date or "",
            "经营状态": self.operating_status or "",
            "经营范围": self.business_scope or "",
            "所属行业": self.industry or "",
            "股东信息": self._flatten_shareholders(),
            "主要人员": self._flatten_key_personnel(),
            "对外投资数量": self.investment_count if self.investment_count is not None else "",
            "被投资企业": self._flatten_invested_companies(),
            "分支机构数量": self.branch_count if self.branch_count is not None else "",
            "行政处罚": self.penalty_count if self.penalty_count is not None else "",
            "开庭公告": self.court_notice_count if self.court_notice_count is not None else "",
            "被执行人": self.enforcement_count if self.enforcement_count is not None else "",
            "爬取状态": self.fetch_status,
            "错误信息": self.error_message or "",
            "爬取时间": self.fetched_at,
        }

    def to_csv_row(self) -> list:
        return [
            self.search_keyword,
            self.company_name or "",
            self.uscc or "",
            self.legal_representative or "",
            self.registered_capital or "",
            self.paid_in_capital or "",
            self.establishment_date or "",
            self.operating_status or "",
            self.business_scope or "",
            self.industry or "",
            self._flatten_shareholders(),
            self._flatten_key_personnel(),
            self.investment_count if self.investment_count is not None else "",
            self._flatten_invested_companies(),
            self.branch_count if self.branch_count is not None else "",
            self.penalty_count if self.penalty_count is not None else "",
            self.court_notice_count if self.court_notice_count is not None else "",
            self.enforcement_count if self.enforcement_count is not None else "",
            self.fetch_status,
            self.error_message or "",
            self.fetched_at,
        ]


CSV_HEADER: list[str] = [
    "搜索关键词", "企业名称", "统一社会信用代码", "法定代表人",
    "注册资本", "实缴资本", "成立日期", "经营状态", "经营范围", "所属行业",
    "股东信息", "主要人员", "对外投资数量", "被投资企业",
    "分支机构数量", "行政处罚", "开庭公告", "被执行人",
    "爬取状态", "错误信息", "爬取时间",
]

__all__ = ["Shareholder", "KeyPerson", "CompanyInfo", "CSV_HEADER"]

"""Parse Alipay / WeChat Pay bill CSV exports.

Both platforms export CSV files with a free-form preamble before the actual
table. We locate the header row by its column names, so minor format changes
across app versions won't break parsing. Encoding (GBK for Alipay, UTF-8 for
WeChat) is auto-detected.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

PLATFORM_ALIPAY = "alipay"
PLATFORM_WECHAT = "wechat"


class BillError(RuntimeError):
    """Raised when a file cannot be recognized as a supported bill export."""


@dataclass
class Transaction:
    when: datetime
    platform: str            # alipay / wechat
    raw_category: str        # platform-provided category or type
    counterparty: str        # merchant / person
    description: str         # product description
    direction: str           # 支出 / 收入 / 其他
    amount: float            # always positive, in yuan
    payment_method: str
    status: str


def _read_text(path: str) -> str:
    with open(path, "rb") as fh:
        data = fh.read()
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _clean_amount(raw: str) -> Optional[float]:
    s = raw.strip().replace("¥", "").replace("￥", "").replace("元", "").replace(",", "")
    if not s:
        return None
    try:
        return abs(float(s))
    except ValueError:
        return None


def _parse_time(raw: str) -> Optional[datetime]:
    s = raw.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _norm_direction(raw: str) -> str:
    s = raw.strip()
    if s in ("支出",):
        return "支出"
    if s in ("收入",):
        return "收入"
    return "其他"  # 不计收支 / "/" / empty


def detect_platform(text: str) -> str:
    head = text[:2000]
    if "微信支付账单" in head or "微信昵称" in head:
        return PLATFORM_WECHAT
    if "支付宝" in head or "alipay" in head.lower():
        return PLATFORM_ALIPAY
    # fall back to column style: WeChat uses 金额(元)
    return PLATFORM_WECHAT if "金额(元)" in text[:6000] else PLATFORM_ALIPAY


def parse_bill(path: str) -> List[Transaction]:
    """Parse one bill export file into a list of transactions."""
    text = _read_text(path)
    platform = detect_platform(text)

    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "交易时间" in line and "收/支" in line:
            header_idx = i
            break
    if header_idx is None:
        raise BillError(f"unrecognized bill format: {path}")

    reader = csv.reader(io.StringIO("\n".join(lines[header_idx:])))
    header = [h.strip() for h in next(reader)]

    def col(*names: str) -> Optional[int]:
        for n in names:
            for j, h in enumerate(header):
                if n in h:
                    return j
        return None

    i_time = col("交易时间")
    i_cat = col("交易分类", "交易类型")
    i_who = col("交易对方")
    i_desc = col("商品说明", "商品")
    i_dir = col("收/支")
    i_amt = col("金额")
    i_pay = col("收/付款方式", "支付方式")
    i_status = col("交易状态", "当前状态")

    if i_time is None or i_dir is None or i_amt is None:
        raise BillError(f"missing required columns in: {path}")

    def get(row: List[str], idx: Optional[int]) -> str:
        return row[idx].strip() if idx is not None and idx < len(row) else ""

    txs: List[Transaction] = []
    for row in reader:
        if not row or all(not c.strip() for c in row):
            continue
        when = _parse_time(get(row, i_time))
        amount = _clean_amount(get(row, i_amt))
        if when is None or amount is None:
            continue
        txs.append(
            Transaction(
                when=when,
                platform=platform,
                raw_category=get(row, i_cat),
                counterparty=get(row, i_who),
                description=get(row, i_desc),
                direction=_norm_direction(get(row, i_dir)),
                amount=amount,
                payment_method=get(row, i_pay),
                status=get(row, i_status),
            )
        )
    return txs


def parse_bills(paths: List[str]) -> List[Transaction]:
    """Parse and merge multiple bill files (e.g. Alipay + WeChat)."""
    all_txs: List[Transaction] = []
    for p in paths:
        all_txs.extend(parse_bill(p))
    all_txs.sort(key=lambda t: t.when)
    return all_txs

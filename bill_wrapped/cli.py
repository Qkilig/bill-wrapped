"""Command line interface for BillWrapped."""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from datetime import date

from bill_wrapped import __version__
from bill_wrapped.parser import BillError, parse_bills
from bill_wrapped.report import render
from bill_wrapped.stats import analyze
from bill_wrapped.terminal import print_summary


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bill-wrapped",
        description="把支付宝/微信账单 CSV 变成精美的年度消费报告（100%本地运行）",
    )
    p.add_argument("files", nargs="+", help="账单 CSV 文件（可同时传入支付宝和微信的账单）")
    p.add_argument("--year", type=int, default=None, help="报告年份（默认：账单里最多记录的年份）")
    p.add_argument("-o", "--output", default=None, help="输出 HTML 文件路径")
    p.add_argument("--open", dest="open_browser", action="store_true", help="生成后自动打开浏览器")
    p.add_argument("--version", action="version", version=f"bill-wrapped {__version__}")
    return p


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)

    for f in args.files:
        if not os.path.isfile(f):
            print(f"error: file not found: {f}", file=sys.stderr)
            return 2

    try:
        txs = parse_bills(args.files)
    except BillError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not txs:
        print("error: no transactions found in the given files", file=sys.stderr)
        return 1

    # default year: the year with the most transactions
    if args.year:
        year = args.year
    else:
        counts = {}
        for t in txs:
            counts[t.when.year] = counts.get(t.when.year, 0) + 1
        year = max(counts, key=counts.get)

    txs = [t for t in txs if t.when.year == year]
    if not txs:
        print(f"error: no transactions in year {year}", file=sys.stderr)
        return 1

    today = date.today()
    range_start = date(year, 1, 1)
    range_end = min(date(year, 12, 31), today) if year == today.year else date(year, 12, 31)

    stats = analyze(txs, str(year), range_start, range_end)
    output = args.output or os.path.join(os.getcwd(), f"bill-{year}.wrapped.html")
    with open(output, "w", encoding="utf-8") as fh:
        fh.write(render(stats))

    print_summary(stats, output)

    if args.open_browser:
        webbrowser.open(f"file:///{os.path.abspath(output)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

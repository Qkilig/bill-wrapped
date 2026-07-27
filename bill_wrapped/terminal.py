"""Pretty terminal summary printed after generating the report (stdlib only)."""

from __future__ import annotations

import os
import sys

from bill_wrapped.stats import BillStats

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
CYAN = "\x1b[36m"
MAGENTA = "\x1b[35m"


def _supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
                return True
        except Exception:
            return "WT_SESSION" in os.environ or "TERM" in os.environ
    return sys.stdout.isatty()


def print_summary(s: BillStats, output_path: str) -> None:
    color = _supports_color()

    def c(code: str, text: str) -> str:
        return f"{code}{text}{RESET}" if color else text

    lines = [""]
    lines.append(c(BOLD + CYAN, f"  \U0001F9E7 {s.year_label} 年度消费报告"))
    lines.append(c(DIM, "  " + "─" * 46))
    lines.append(f"  总支出        {c(BOLD + YELLOW, f'¥{s.total_spend:,.2f}')}")
    lines.append(f"  总收入        {c(GREEN, f'¥{s.total_income:,.2f}')}")
    lines.append(f"  消费笔数      {c(BOLD, str(s.spend_count))}")
    lines.append(f"  日均消费      {c(YELLOW, f'¥{s.avg_per_active_day:,.2f}')}")
    if s.categories:
        top = s.categories[0]
        lines.append(f"  最大类别      {c(BLUE, top[0])} (¥{top[3]:,.0f})")
    if s.max_tx:
        lines.append(f"  最大单笔      ¥{s.max_tx.amount:,.2f} ({s.max_tx.when.strftime('%m-%d')})")
    if s.personas:
        badges = "  ".join(f"{p.emoji} {p.title}" for p in s.personas)
        lines.append(f"  消费人格      {c(MAGENTA, badges)}")
    lines.append(c(DIM, "  " + "─" * 46))
    lines.append(f"  \u2705 报告已生成: {c(BOLD + GREEN, output_path)}")
    lines.append("")
    text = "\n".join(lines)
    try:
        print(text)
    except UnicodeEncodeError:
        # Legacy Windows consoles (GBK etc.) may not handle emoji; degrade gracefully.
        enc = sys.stdout.encoding or "utf-8"
        print(text.encode(enc, errors="replace").decode(enc))

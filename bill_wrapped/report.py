"""Render BillStats into a single self-contained HTML report.

Money-themed dark design: pure inline CSS + SVG, no CDN, no JS frameworks.
"""

from __future__ import annotations

import html
from datetime import timedelta
from typing import List

from bill_wrapped.stats import BillStats

HEAT_COLORS = ["#1c2128", "#3d2c10", "#7a5218", "#c98a1e", "#ffc94d"]
MONTHS = ["1月", "2月", "3月", "4月", "5月", "6月",
          "7月", "8月", "9月", "10月", "11月", "12月"]
WEEKDAYS = ["一", "二", "三", "四", "五", "六", "日"]


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def _yuan(v: float) -> str:
    if v >= 100000:
        return f"{v / 10000:.1f}万"
    return f"{v:,.0f}" if v >= 100 else f"{v:,.2f}"


def _heat_level(v: float, peak: float) -> int:
    if v <= 0:
        return 0
    ratio = v / peak if peak else 0
    if ratio > 0.75:
        return 4
    if ratio > 0.45:
        return 3
    if ratio > 0.2:
        return 2
    return 1


def _svg_heatmap(s: BillStats) -> str:
    cell, gap, top_pad, left_pad = 12, 3, 20, 30
    start = s.range_start
    start_monday = start - timedelta(days=start.weekday())
    end = s.range_end
    weeks = ((end - start_monday).days + 7) // 7
    width = left_pad + weeks * (cell + gap)
    height = top_pad + 7 * (cell + gap)
    peak = max(s.daily_totals.values()) if s.daily_totals else 0
    parts: List[str] = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'style="max-width:{width}px" xmlns="http://www.w3.org/2000/svg">'
    ]
    for row in (0, 2, 4, 6):
        y = top_pad + row * (cell + gap) + cell - 2
        parts.append(f'<text x="0" y="{y}" font-size="9" fill="#8b949e">{WEEKDAYS[row]}</text>')
    seen_month = None
    for w in range(weeks):
        for row in range(7):
            d = start_monday + timedelta(days=w * 7 + row)
            if d > end:
                break
            if d < start:
                continue
            x = left_pad + w * (cell + gap)
            y = top_pad + row * (cell + gap)
            v = s.daily_totals.get(d, 0.0)
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" '
                f'fill="{HEAT_COLORS[_heat_level(v, peak)]}">'
                f"<title>{d.isoformat()}: ¥{v:,.2f}</title></rect>"
            )
            if row == 0 and d.month != seen_month:
                seen_month = d.month
                parts.append(
                    f'<text x="{x}" y="12" font-size="9" fill="#8b949e">{MONTHS[d.month - 1]}</text>'
                )
    parts.append("</svg>")
    return "".join(parts)


def _svg_months(s: BillStats) -> str:
    w, h, pad_b = 640, 170, 24
    bar_w = w / 12
    peak = max(s.monthly_totals) or 1
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">',
        "<defs><linearGradient id='mg' x1='0' y1='1' x2='0' y2='0'>",
        "<stop offset='0%' stop-color='#9a6a12'/><stop offset='100%' stop-color='#ffc94d'/>",
        "</linearGradient></defs>",
    ]
    for i, v in enumerate(s.monthly_totals):
        bh = (v / peak) * (h - pad_b - 22)
        x = i * bar_w + 8
        y = h - pad_b - bh
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w - 16:.1f}" height="{max(bh, 1.5):.1f}" '
            f'rx="5" fill="url(#mg)" opacity="{0.4 + 0.6 * v / peak:.2f}">'
            f"<title>{MONTHS[i]}: ¥{v:,.0f}</title></rect>"
        )
        if v > 0:
            parts.append(
                f'<text x="{i * bar_w + bar_w / 2:.1f}" y="{y - 6:.1f}" font-size="9.5" '
                f'fill="#e3b341" text-anchor="middle">{_yuan(v)}</text>'
            )
        parts.append(
            f'<text x="{i * bar_w + bar_w / 2:.1f}" y="{h - 7}" font-size="10.5" '
            f'fill="#8b949e" text-anchor="middle">{MONTHS[i]}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _svg_hours(s: BillStats) -> str:
    w, h, pad_b = 640, 150, 22
    bar_w = w / 24
    peak = max(s.hour_histogram) or 1
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">',
        "<defs><linearGradient id='hg' x1='0' y1='1' x2='0' y2='0'>",
        "<stop offset='0%' stop-color='#1f6feb'/><stop offset='100%' stop-color='#58a6ff'/>",
        "</linearGradient></defs>",
    ]
    for hour, v in enumerate(s.hour_histogram):
        bh = (v / peak) * (h - pad_b - 14)
        x = hour * bar_w + 3
        y = h - pad_b - bh
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w - 6:.1f}" height="{max(bh, 1.5):.1f}" '
            f'rx="3" fill="url(#hg)" opacity="{0.35 + 0.65 * v / peak:.2f}">'
            f"<title>{hour:02d}:00 ¥{v:,.0f} · {s.hour_counts[hour]}笔</title></rect>"
        )
        if hour % 3 == 0:
            parts.append(
                f'<text x="{hour * bar_w + bar_w / 2:.1f}" y="{h - 6}" font-size="10" '
                f'fill="#8b949e" text-anchor="middle">{hour:02d}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)


def _svg_donut(s: BillStats) -> str:
    size, r, stroke = 180, 70, 26
    c = 2 * 3.141592653589793 * r
    total = sum(a for _, _, _, a, _ in s.categories) or 1
    offset = 0.0
    parts = [
        f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" '
        'xmlns="http://www.w3.org/2000/svg" style="transform:rotate(-90deg)">'
    ]
    for name, _emoji, color, amount, _cnt in s.categories:
        frac = amount / total
        dash = max(frac * c - 2, 0.5)
        parts.append(
            f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-dasharray="{dash:.2f} {c - dash:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}"><title>{_esc(name)} {frac * 100:.1f}%</title></circle>'
        )
        offset += frac * c
    parts.append("</svg>")
    return "".join(parts)


def _cat_legend(s: BillStats) -> str:
    total = sum(a for _, _, _, a, _ in s.categories) or 1
    rows = []
    for name, emoji, color, amount, cnt in s.categories:
        pct = amount / total * 100
        rows.append(
            '<div class="lang-row">'
            f'<span class="dot" style="background:{color}"></span>'
            f'<span class="lang-name">{emoji} {_esc(name)}</span>'
            f'<span class="lang-pct">{pct:.1f}%</span>'
            f'<span class="lang-lines">¥{_yuan(amount)} · {cnt}笔</span>'
            "</div>"
        )
    return "".join(rows)


def _merchants(s: BillStats) -> str:
    if not s.top_merchants:
        return ""
    peak = s.top_merchants[0][1] or 1
    rows = []
    for name, amount, cnt in s.top_merchants:
        pct = amount / peak * 100
        short = name if len(name) <= 22 else name[:21] + "\u2026"
        rows.append(
            '<div class="file-row">'
            f'<div class="file-bar" style="width:{pct:.0f}%"></div>'
            f'<span class="file-path" title="{_esc(name)}">{_esc(short)}</span>'
            f'<span class="file-meta">¥{_yuan(amount)} · {cnt}笔</span>'
            "</div>"
        )
    return "".join(rows)


def render(s: BillStats) -> str:
    personas = "".join(
        '<div class="persona">'
        f'<span class="persona-emoji">{p.emoji}</span>'
        f'<div><div class="persona-title">{_esc(p.title)}</div>'
        f'<div class="persona-desc">{_esc(p.desc)}</div></div></div>'
        for p in s.personas
    )

    highlights = []
    if s.max_tx:
        what = s.max_tx.description or s.max_tx.counterparty or "一笔神秘消费"
        what = what if len(what) <= 40 else what[:39] + "\u2026"
        highlights.append(
            '<div class="hl-card"><div class="hl-emoji">\U0001F4B8</div>'
            f'<div><div class="hl-title">年度最大单笔</div>'
            f'<div class="hl-desc">{s.max_tx.when.strftime("%m月%d日")} · '
            f'<b>¥{s.max_tx.amount:,.2f}</b><br>{_esc(what)}</div></div></div>'
        )
    if s.busiest_day:
        highlights.append(
            '<div class="hl-card"><div class="hl-emoji">\U0001F525</div>'
            f'<div><div class="hl-title">最疯狂的一天</div>'
            f'<div class="hl-desc">{s.busiest_day.isoformat()} · 消费 {s.busiest_day_count} 笔，'
            f'共 <b>¥{s.busiest_day_amount:,.2f}</b></div></div></div>'
        )
    if s.latest_night_tx:
        nt = s.latest_night_tx
        what = nt.counterparty or nt.description or ""
        what = what if len(what) <= 24 else what[:23] + "\u2026"
        highlights.append(
            '<div class="hl-card"><div class="hl-emoji">\U0001F319</div>'
            f'<div><div class="hl-title">深夜剁手时刻</div>'
            f'<div class="hl-desc">{nt.when.strftime("%m月%d日 %H:%M")}，你在'
            f'「{_esc(what)}」花了 <b>¥{nt.amount:,.2f}</b>'
            f'<br>这一年深夜下单共 {s.night_count} 次</div></div></div>'
        )

    counters = []
    if s.delivery_count:
        counters.append(f'<div class="mini">\U0001F35C 外卖 <b>{s.delivery_count}</b> 单</div>')
    if s.coffee_count:
        counters.append(f'<div class="mini">\u2615 咖啡奶茶 <b>{s.coffee_count}</b> 杯</div>')
    if s.taxi_count:
        counters.append(f'<div class="mini">\U0001F697 打车 <b>{s.taxi_count}</b> 次</div>')
    counters_html = f'<div class="minis">{"".join(counters)}</div>' if counters else ""

    platform_names = {"alipay": "支付宝", "wechat": "微信支付"}
    src = " + ".join(platform_names.get(p, p) for p in s.platforms) or "账单"

    if s.spend_count == 0:
        body = '<div class="card empty-card">该时间范围内没有找到支出记录</div>'
    else:
        body = f"""
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-num gold">{s.spend_count}</div><div class="stat-label">消费笔数</div></div>
      <div class="stat-card"><div class="stat-num blue">{s.active_days}</div><div class="stat-label">有消费的天数</div></div>
      <div class="stat-card"><div class="stat-num gold">¥{_yuan(s.avg_per_active_day)}</div><div class="stat-label">日均消费</div></div>
      <div class="stat-card"><div class="stat-num green">¥{_yuan(s.total_income)}</div><div class="stat-label">总收入</div></div>
    </div>

    <div class="card"><h2>月度消费曲线</h2>{_svg_months(s)}</div>

    <div class="card">
      <h2>消费热力图 <span class="hint">颜色越亮，花得越多</span></h2>
      <div class="heatmap-wrap">{_svg_heatmap(s)}</div>
    </div>

    <div class="two-col">
      <div class="card"><h2>一天中的花钱时刻</h2>{_svg_hours(s)}</div>
      <div class="card">
        <h2>消费类别</h2>
        <div class="lang-flex">{_svg_donut(s)}<div class="lang-legend">{_cat_legend(s)}</div></div>
      </div>
    </div>

    <div class="card"><h2>最烧钱的商家</h2>{_merchants(s)}{counters_html}</div>

    <div class="card persona-card">
      <h2>你的年度消费人格</h2>
      <div class="personas">{personas}</div>
    </div>

    <div class="highlights">{''.join(highlights)}</div>
"""

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{s.year_label} 年度消费报告</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", Roboto, sans-serif;
    background: radial-gradient(1200px 500px at 50% -10%, #2b2010 0%, #0d1117 55%) #0d1117;
    color: #c9d1d9; padding: 40px 16px 60px;
  }}
  .wrap {{ max-width: 960px; margin: 0 auto; }}
  .hero {{ text-align: center; padding: 30px 0 36px; animation: rise .7s ease both; }}
  .hero .repo {{
    font-size: clamp(26px, 5vw, 40px); font-weight: 800; letter-spacing: -0.5px;
    background: linear-gradient(90deg, #ffc94d, #f0883e, #ff7b72);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .hero .sub {{ margin-top: 8px; color: #8b949e; font-size: 15px; letter-spacing: 2px; }}
  .hero .big {{ margin-top: 22px; font-size: clamp(48px, 9vw, 88px); font-weight: 800; color: #fff; line-height: 1; }}
  .hero .big small {{ font-size: 20px; color: #8b949e; font-weight: 500; margin-left: 8px; }}
  .stat-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px; margin-bottom: 16px; animation: rise .7s .08s ease both;
  }}
  .stat-card {{
    background: #161b22; border: 1px solid #21262d; border-radius: 14px;
    padding: 18px 14px; text-align: center;
  }}
  .stat-num {{ font-size: 24px; font-weight: 800; }}
  .stat-label {{ margin-top: 6px; font-size: 12.5px; color: #8b949e; }}
  .gold {{ color: #ffc94d; }} .green {{ color: #39d353; }} .blue {{ color: #58a6ff; }}
  .card {{
    background: #161b22; border: 1px solid #21262d; border-radius: 14px;
    padding: 22px; margin-bottom: 16px; animation: rise .7s .12s ease both;
  }}
  .card h2 {{ font-size: 16px; color: #e6edf3; margin-bottom: 16px; }}
  .card h2 .hint {{ font-size: 12px; color: #8b949e; font-weight: 400; margin-left: 8px; }}
  .heatmap-wrap {{ overflow-x: auto; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  @media (max-width: 760px) {{ .two-col {{ grid-template-columns: 1fr; }} }}
  .lang-flex {{ display: flex; align-items: center; gap: 20px; flex-wrap: wrap; }}
  .lang-legend {{ flex: 1; min-width: 200px; }}
  .lang-row {{ display: flex; align-items: center; gap: 8px; padding: 5px 0; font-size: 13px; }}
  .dot {{ width: 10px; height: 10px; border-radius: 50%; flex: none; }}
  .lang-name {{ flex: 1; color: #e6edf3; }}
  .lang-pct {{ color: #8b949e; width: 52px; text-align: right; }}
  .lang-lines {{ color: #6e7681; font-size: 11.5px; width: 110px; text-align: right; }}
  .file-row {{ position: relative; display: flex; justify-content: space-between; gap: 10px;
    padding: 7px 10px; margin: 4px 0; border-radius: 8px; overflow: hidden; font-size: 13px; }}
  .file-bar {{ position: absolute; inset: 0 auto 0 0; background: rgba(255,201,77,.10); border-radius: 8px; }}
  .file-path {{ position: relative; color: #e6edf3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .file-meta {{ position: relative; color: #8b949e; flex: none; font-size: 12px; }}
  .minis {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 14px; }}
  .mini {{ background: #1c2733; border: 1px solid #21262d; border-radius: 999px;
    padding: 6px 14px; font-size: 13px; color: #8b949e; }}
  .mini b {{ color: #ffc94d; }}
  .persona-card {{ background: linear-gradient(135deg, #161b22 0%, #221c10 100%); }}
  .personas {{ display: flex; flex-wrap: wrap; gap: 12px; }}
  .persona {{ display: flex; align-items: center; gap: 12px; background: rgba(255,201,77,.06);
    border: 1px solid rgba(255,201,77,.25); padding: 12px 18px; border-radius: 12px; }}
  .persona-emoji {{ font-size: 26px; }}
  .persona-title {{ font-weight: 700; color: #e6edf3; font-size: 14px; }}
  .persona-desc {{ font-size: 12px; color: #8b949e; margin-top: 3px; }}
  .highlights {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }}
  .hl-card {{ display: flex; gap: 14px; align-items: flex-start; background: #161b22;
    border: 1px solid #21262d; border-radius: 14px; padding: 18px; }}
  .hl-emoji {{ font-size: 26px; }}
  .hl-title {{ font-weight: 700; color: #e6edf3; margin-bottom: 4px; font-size: 14px; }}
  .hl-desc {{ font-size: 13px; color: #8b949e; line-height: 1.7; }}
  .hl-desc b {{ color: #ffc94d; }}
  .empty-card {{ text-align: center; color: #8b949e; padding: 60px 20px; }}
  footer {{ text-align: center; margin-top: 36px; color: #484f58; font-size: 12.5px; line-height: 2; }}
  footer a {{ color: #ffc94d; text-decoration: none; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div class="repo">\U0001F9E7 {s.year_label} 年度消费报告</div>
    <div class="sub">{_esc(src)} · {s.range_start.isoformat()} ~ {s.range_end.isoformat()}</div>
    <div class="big">¥{_yuan(s.total_spend)}<small>总支出</small></div>
  </div>
{body}
  <footer>
    由 BillWrapped 生成 · 完全本地运行，账单数据不出你的电脑<br>
    \u2B50 <a href="https://github.com/Qkilig/bill-wrapped">觉得有趣？去 GitHub 点个 Star 吧</a>
  </footer>
</div>
</body>
</html>
"""

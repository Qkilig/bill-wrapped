"""Analyze transactions into the statistics that power the spending report."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional, Tuple

from bill_wrapped.parser import Transaction

# Category name -> (emoji, color, keywords matched against merchant+description+raw category)
# NOTE: order matters — specific brand rules (coffee) must precede generic ones (dining).
CATEGORY_RULES: List[Tuple[str, str, str, Tuple[str, ...]]] = [
    ("咖啡奶茶", "\u2615", "#d2a86a",
     ("瑞幸", "星巴克", "库迪", "喜茶", "奈雪", "蜜雪", "霸王茶姬", "茶百道", "古茗",
      "沪上阿姨", "一点点", "奶茶", "咖啡", "coco", "益禾堂")),
    ("餐饮外卖", "\U0001F35C", "#f0883e",
     ("美团", "饿了么", "外卖", "餐饮", "餐厅", "麦当劳", "肯德基", "汉堡", "米线", "面馆",
      "火锅", "烧烤", "炸鸡", "披萨", "食堂", "早餐", "小吃", "粥", "饭", "美食")),
    ("交通出行", "\U0001F697", "#58a6ff",
     ("滴滴", "高德打车", "T3出行", "曹操", "地铁", "公交", "打车", "出行", "火车票",
      "12306", "航空", "机票", "高铁", "加油", "停车", "共享单车", "哈啰", "青桔")),
    ("购物消费", "\U0001F6CD", "#bc8cff",
     ("淘宝", "天猫", "京东", "拼多多", "抖音电商", "唯品会", "购物", "超市", "便利店",
      "商城", "旗舰店", "专卖店", "服饰", "数码", "百货", "日用")),
    ("娱乐充值", "\U0001F3AE", "#ff7b72",
     ("腾讯视频", "爱奇艺", "优酷", "哔哩哔哩", "bilibili", "网易云", "QQ音乐", "会员",
      "游戏", "steam", "充值", "电影", "影城", "KTV", "演出", "门票", "娱乐")),
    ("生活缴费", "\U0001F4A1", "#39d353",
     ("电费", "水费", "燃气", "话费", "宽带", "物业", "房租", "缴费", "中国移动",
      "中国联通", "中国电信", "生活缴费")),
    ("医疗健康", "\U0001F48A", "#2dd4bf",
     ("医院", "药房", "药店", "诊所", "体检", "医疗", "健康", "大药房")),
    ("学习教育", "\U0001F4DA", "#79c0ff",
     ("教育", "课程", "培训", "书店", "当当", "图书", "考试", "学费")),
    ("转账红包", "\U0001F9E7", "#f778ba",
     ("转账", "红包", "亲情卡", "AA收款", "群收款")),
]

OTHER_CATEGORY = ("其他", "\U0001F4B3", "#8b949e")


@dataclass
class Persona:
    key: str
    emoji: str
    title: str
    desc: str


@dataclass
class BillStats:
    year_label: str
    range_start: date
    range_end: date
    platforms: List[str] = field(default_factory=list)

    total_spend: float = 0.0
    total_income: float = 0.0
    spend_count: int = 0
    active_days: int = 0
    avg_per_active_day: float = 0.0

    max_tx: Optional[Transaction] = None
    busiest_day: Optional[date] = None
    busiest_day_amount: float = 0.0
    busiest_day_count: int = 0
    latest_night_tx: Optional[Transaction] = None
    night_count: int = 0

    hour_histogram: List[float] = field(default_factory=lambda: [0.0] * 24)
    hour_counts: List[int] = field(default_factory=lambda: [0] * 24)
    weekday_totals: List[float] = field(default_factory=lambda: [0.0] * 7)
    monthly_totals: List[float] = field(default_factory=lambda: [0.0] * 12)
    daily_totals: Dict[date, float] = field(default_factory=dict)

    # (category, emoji, color, amount, count)
    categories: List[Tuple[str, str, str, float, int]] = field(default_factory=list)
    # (merchant, amount, count)
    top_merchants: List[Tuple[str, float, int]] = field(default_factory=list)

    delivery_count: int = 0
    coffee_count: int = 0
    taxi_count: int = 0

    personas: List[Persona] = field(default_factory=list)


def categorize(tx: Transaction) -> Tuple[str, str, str]:
    """Return (category, emoji, color) for a transaction."""
    haystack = f"{tx.counterparty} {tx.description} {tx.raw_category}".lower()
    for name, emoji, color, keywords in CATEGORY_RULES:
        for kw in keywords:
            if kw.lower() in haystack:
                return name, emoji, color
    return OTHER_CATEGORY


def _night_rank(hour: int) -> int:
    # distance from 4am walking back through the night: 4am is "latest"
    return (4 - hour) % 24


def _detect_personas(s: BillStats, cat_amount: Dict[str, float]) -> List[Persona]:
    personas: List[Persona] = []
    spend = s.total_spend or 1.0

    if s.delivery_count >= 60:
        personas.append(Persona(
            "delivery", "\U0001F35C", "外卖重度依赖",
            f"一年点了 {s.delivery_count} 单外卖，骑手都认识你了"))
    if s.coffee_count >= 50:
        personas.append(Persona(
            "caffeine", "\u2615", "咖啡因驱动型人类",
            f"{s.coffee_count} 杯咖啡奶茶下肚，代码和快乐都是它给的"))
    if s.night_count >= 30:
        personas.append(Persona(
            "night", "\U0001F319", "深夜剁手党",
            f"深夜下单 {s.night_count} 次，购物车是你的睡前故事"))
    if s.taxi_count >= 80:
        personas.append(Persona(
            "taxi", "\U0001F697", "打车自由践行者",
            f"打车 {s.taxi_count} 次，时间比车费更贵"))
    if cat_amount.get("生活缴费", 0) / spend >= 0.25:
        personas.append(Persona(
            "homebody", "\U0001F3E0", "居家过日子选手",
            "账单里都是水电房租，稳稳的幸福"))
    if not personas:
        personas.append(Persona(
            "rational", "\U0001F9D8", "理性消费大师",
            "没有明显的败家倾向，钱包对你表示感谢"))
    return personas[:3]


def analyze(txs: List[Transaction], year_label: str,
            range_start: date, range_end: date) -> BillStats:
    s = BillStats(year_label=year_label, range_start=range_start, range_end=range_end)
    if not txs:
        return s
    s.platforms = sorted({t.platform for t in txs})

    spends = [t for t in txs if t.direction == "支出"]
    incomes = [t for t in txs if t.direction == "收入"]

    s.total_income = sum(t.amount for t in incomes)
    s.total_spend = sum(t.amount for t in spends)
    s.spend_count = len(spends)
    if not spends:
        return s

    daily: Counter = Counter()
    daily_cnt: Counter = Counter()
    merchants_amt: Counter = Counter()
    merchants_cnt: Counter = Counter()
    cat_amount: Counter = Counter()
    cat_count: Counter = Counter()
    cat_meta: Dict[str, Tuple[str, str]] = {}
    best_night = (99, None)

    for t in spends:
        d = t.when.date()
        daily[d] += t.amount
        daily_cnt[d] += 1
        s.hour_histogram[t.when.hour] += t.amount
        s.hour_counts[t.when.hour] += 1
        s.weekday_totals[d.weekday()] += t.amount
        s.monthly_totals[t.when.month - 1] += t.amount

        cat, emoji, color = categorize(t)
        cat_amount[cat] += t.amount
        cat_count[cat] += 1
        cat_meta[cat] = (emoji, color)

        if t.counterparty:
            merchants_amt[t.counterparty] += t.amount
            merchants_cnt[t.counterparty] += 1

        if t.when.hour in (22, 23, 0, 1, 2, 3, 4):
            s.night_count += 1
            rank = _night_rank(t.when.hour)
            if rank < best_night[0]:
                best_night = (rank, t)

        if cat == "餐饮外卖" and any(k in t.counterparty for k in ("美团", "饿了么")):
            s.delivery_count += 1
        if cat == "咖啡奶茶":
            s.coffee_count += 1
        if cat == "交通出行" and any(
                k in f"{t.counterparty}{t.description}" for k in ("滴滴", "打车", "出行", "T3", "曹操")):
            s.taxi_count += 1

    s.daily_totals = dict(daily)
    s.active_days = len(daily)
    s.avg_per_active_day = s.total_spend / s.active_days
    s.max_tx = max(spends, key=lambda t: t.amount)
    busiest = max(daily.items(), key=lambda kv: kv[1])
    s.busiest_day, s.busiest_day_amount = busiest
    s.busiest_day_count = daily_cnt[s.busiest_day]
    s.latest_night_tx = best_night[1]

    s.categories = sorted(
        [(name, cat_meta[name][0], cat_meta[name][1], amt, cat_count[name])
         for name, amt in cat_amount.items()],
        key=lambda x: x[3], reverse=True,
    )
    s.top_merchants = [
        (name, amt, merchants_cnt[name]) for name, amt in merchants_amt.most_common(8)
    ]
    s.personas = _detect_personas(s, dict(cat_amount))
    return s

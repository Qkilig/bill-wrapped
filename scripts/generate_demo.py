"""Generate fake Alipay + WeChat bill CSV files for demo/testing.

    python scripts/generate_demo.py demo-bills 2026
    bill-wrapped demo-bills/alipay.csv demo-bills/wechat.csv --open
"""

from __future__ import annotations

import os
import random
import sys
from datetime import datetime, timedelta

MERCHANTS = [
    # (counterparty, description, category-ish, min, max, weight)
    ("美团平台商户", "美团外卖订单", "餐饮美食", 15, 45, 22),
    ("饿了么", "外卖订单", "餐饮美食", 15, 40, 10),
    ("瑞幸咖啡", "生椰拿铁", "餐饮美食", 9, 20, 12),
    ("蜜雪冰城", "柠檬水", "餐饮美食", 4, 12, 6),
    ("霸王茶姬", "伯牙绝弦", "餐饮美食", 15, 22, 5),
    ("滴滴出行", "滴滴快车", "交通出行", 9, 45, 10),
    ("哈啰单车", "骑行卡", "交通出行", 1, 3, 6),
    ("中国石化", "加油", "交通出行", 150, 400, 2),
    ("淘宝-某某旗舰店", "商品订单", "服饰装扮", 30, 400, 8),
    ("京东商城", "自营商品", "数码电器", 50, 800, 5),
    ("拼多多平台商户", "拼单商品", "日用百货", 8, 120, 8),
    ("罗森便利店", "便利店消费", "日用百货", 5, 35, 9),
    ("永辉超市", "超市购物", "日用百货", 30, 200, 5),
    ("腾讯视频", "VIP会员", "充值缴费", 25, 30, 2),
    ("哔哩哔哩", "大会员", "充值缴费", 25, 25, 1),
    ("Steam", "游戏购买", "充值缴费", 30, 200, 2),
    ("万达影城", "电影票", "休闲娱乐", 35, 90, 2),
    ("国家电网", "电费", "充值缴费", 80, 250, 1),
    ("中国移动", "话费充值", "充值缴费", 30, 100, 1),
    ("某某物业", "房租", "生活服务", 1800, 1800, 1),
    ("老百姓大药房", "药品", "医疗健康", 15, 120, 2),
]

WEIGHTS = [m[5] for m in MERCHANTS]


def pick_hour() -> int:
    r = random.random()
    if r < 0.28:
        return random.choice([11, 12, 12, 13])          # lunch
    if r < 0.55:
        return random.choice([17, 18, 18, 19, 20])      # dinner / evening
    if r < 0.75:
        return random.choice([8, 9, 10, 14, 15, 16])    # day
    return random.choice([21, 22, 22, 23, 23, 0, 1])    # night owl shopping


def gen_transactions(year: int):
    day = datetime(year, 1, 1)
    end = min(datetime(year, 12, 31), datetime.now())
    txs = []
    while day <= end:
        n = random.choices([0, 1, 2, 3, 4, 5], weights=[8, 22, 30, 22, 12, 6])[0]
        if day.weekday() >= 5:
            n = min(n + random.choice([0, 1, 1]), 6)
        for _ in range(n):
            who, desc, cat, lo, hi, _w = random.choices(MERCHANTS, weights=WEIGHTS)[0]
            amount = round(random.uniform(lo, hi), 2)
            when = day.replace(hour=pick_hour(), minute=random.randint(0, 59),
                               second=random.randint(0, 59))
            txs.append((when, cat, who, desc, "支出", amount))
        # occasional income
        if day.day == 10:
            txs.append((day.replace(hour=9), "转账", "某某科技有限公司", "工资",
                        "收入", round(random.uniform(8000, 9000), 2)))
        day += timedelta(days=1)
    txs.sort(key=lambda t: t[0])
    return txs


def write_alipay(path: str, txs) -> None:
    lines = [
        f"支付宝交易明细（{txs[0][0]:%Y%m%d}-{txs[-1][0]:%Y%m%d}）",
        "姓名：演示用户",
        "支付宝账户：demo@example.com",
        "---------------------------------交易记录明细列表------------------------------------",
        "交易时间,交易分类,交易对方,对方账号,商品说明,收/支,金额,收/付款方式,交易状态,交易订单号,商家订单号,备注,",
    ]
    for i, (when, cat, who, desc, direction, amount) in enumerate(txs):
        lines.append(
            f"{when:%Y-%m-%d %H:%M:%S},{cat},{who},,{desc},{direction},{amount:.2f},"
            f"余额宝,交易成功,2026{i:016d},,,"
        )
    with open(path, "w", encoding="gb18030", newline="") as fh:
        fh.write("\n".join(lines))


def write_wechat(path: str, txs) -> None:
    lines = [
        "微信支付账单明细,,,,,,,,",
        "微信昵称：[演示用户],,,,,,,,",
        f"起始时间：[{txs[0][0]:%Y-%m-%d %H:%M:%S}] 终止时间：[{txs[-1][0]:%Y-%m-%d %H:%M:%S}],,,,,,,,",
        "----------------------微信支付账单明细列表--------------------,,,,,,,,",
        "交易时间,交易类型,交易对方,商品,收/支,金额(元),支付方式,当前状态,交易单号,商户单号,备注",
    ]
    for i, (when, cat, who, desc, direction, amount) in enumerate(txs):
        lines.append(
            f"{when:%Y-%m-%d %H:%M:%S},商户消费,{who},{desc},{direction},¥{amount:.2f},"
            f"零钱,支付成功,10002026{i:012d},,\"/\""
        )
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write("\n".join(lines))


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "demo-bills"
    year = int(sys.argv[2]) if len(sys.argv) > 2 else datetime.now().year
    random.seed(2026)
    os.makedirs(target, exist_ok=True)

    txs = gen_transactions(year)
    # split roughly 60/40 between the two platforms
    ali = [t for i, t in enumerate(txs) if i % 5 < 3]
    wx = [t for i, t in enumerate(txs) if i % 5 >= 3]
    write_alipay(os.path.join(target, "alipay.csv"), ali)
    write_wechat(os.path.join(target, "wechat.csv"), wx)
    print(f"created {len(ali)} alipay + {len(wx)} wechat transactions in {target}/")


if __name__ == "__main__":
    main()

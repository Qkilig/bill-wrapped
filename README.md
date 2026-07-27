<div align="center">

# 🧧 BillWrapped

**把支付宝 / 微信账单，一条命令变成你的「年度消费报告」**

支持支付宝 + 微信账单混合解析 · 零第三方依赖 · 单文件 HTML 报告 · 数据 100% 不出你的电脑

[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](pyproject.toml)

<img src="assets/preview.png" alt="BillWrapped 报告预览" width="760">

</div>

---

每年年底，网易云、B 站、Steam 都会给你一份"年度报告"，但最该有报告的——**你的钱包**——却从来没有。

支付宝和微信官方的年度账单要么姗姗来迟，要么只给几个干巴巴的数字。BillWrapped 让你随时把两边的账单合在一起，生成一份好看、好玩、可分享的消费报告：

- 📊 **月度消费曲线** — 哪个月花钱最狠，一眼看穿
- 🔥 **消费热力图** — GitHub 提交热力图的钱包版
- ⏰ **花钱时刻分布** — 你是午餐档剁手，还是深夜下单选手？
- 🍩 **消费类别环形图** — 餐饮外卖 / 咖啡奶茶 / 交通出行……钱都去哪了
- 🏆 **最烧钱商家排行** — 点名批评你最爱的那几家
- 🎭 **年度消费人格** — 「外卖重度依赖」「咖啡因驱动型人类」「深夜剁手党」……
- ✨ **高光时刻** — 年度最大单笔、最疯狂的一天、最深夜的一次下单

## 🔒 隐私优先

账单是最敏感的个人数据。BillWrapped 从设计上保证：

- **零网络请求** — 纯 Python 标准库实现，不联网、无埋点、无 CDN
- **本地运行** — 解析、分析、渲染全部在你自己的电脑上完成
- **输出自包含** — 生成的报告是单个 HTML 文件，样式全部内联，不加载任何外部资源
- `.gitignore` 默认排除 `*.csv`，防止你把账单误提交进 git

## 🚀 快速开始

```bash
pip install -e .          # 或者直接 clone 后用 python -m bill_wrapped 运行
```

**第一步：导出账单**

| 平台 | 导出路径 |
| --- | --- |
| 支付宝 | App → 我的 → 账单 → 右上角「···」→ 开具交易流水证明 → 用于个人对账（CSV 会发到邮箱） |
| 微信 | App → 我 → 服务 → 钱包 → 账单 → 常见问题 → 下载账单 → 用于个人对账 |

**第二步：一条命令生成报告**

```bash
# 支付宝、微信账单可以混着传，编码/格式自动识别
bill-wrapped alipay.csv wechat.csv --open
```

```
  🧧 2026 年度消费报告
  ──────────────────────────────────────────────
  总支出        ¥39,956.52
  总收入        ¥60,071.55
  消费笔数      498
  日均消费      ¥203.86
  最大类别      购物消费 (¥20,656)
  最大单笔      ¥1,800.00 (03-01)
  消费人格      🍜 外卖重度依赖  ☕ 咖啡因驱动型人类  🌙 深夜剁手党
  ──────────────────────────────────────────────
  ✅ 报告已生成: bill-2026.wrapped.html
```

### 命令行选项

```
bill-wrapped <账单.csv> [更多账单.csv ...] [选项]

  --year YEAR    指定报告年份（默认：账单中记录最多的年份）
  -o, --output   输出 HTML 路径（默认：bill-{year}.wrapped.html）
  --open         生成后自动用浏览器打开
```

## 🧪 没有账单？先玩玩演示数据

仓库自带一个模拟账单生成器，会生成以假乱真的支付宝（GB18030 编码）+ 微信（UTF-8）账单：

```bash
python scripts/generate_demo.py demo-bills 2026
bill-wrapped demo-bills/alipay.csv demo-bills/wechat.csv --open
```

## 🛠️ 工作原理

1. **解析** — 自动识别账单来自支付宝还是微信，自动探测编码（UTF-8 / GB18030），通过列名定位表头行，兼容不同版本的导出格式
2. **分析** — 基于关键词规则给每笔交易分类（品牌规则优先于泛化规则），统计月度/星期/时段分布，识别消费人格
3. **渲染** — 用内联 CSS + 手写 SVG 生成单文件报告，不依赖任何图表库

## ❓ FAQ

**Q: 支持信用卡 / 银行账单吗？**
暂不支持，欢迎 PR。解析器按平台插件化设计，加新格式只需在 `parser.py` 里加一个探测 + 列映射。

**Q: 分类不准怎么办？**
分类规则在 [`bill_wrapped/stats.py`](bill_wrapped/stats.py) 的 `CATEGORY_RULES` 里，纯关键词列表，改起来非常简单。

**Q: 为什么不用 pandas / matplotlib？**
为了让「分析我的账单」这件事不需要装 200MB 依赖。整个工具只用 Python 标准库。

## 🎁 姊妹项目

- [repo-wrapped](https://github.com/Qkilig/repo-wrapped) — 给你的 Git 仓库生成年度编码报告

## 📄 License

[MIT](LICENSE) © Qkilig

---

<div align="center">

**觉得有趣？点个 ⭐ Star 支持一下！**

</div>

# ashare_quantsplaybook_timing2_failureprove

**QuantsPlaybook 复现的另外几个券商研报择时（扩散指标、净新高占比、ICU 均线、价量共振）：A股第十轮的 4 条失败。** 属于 [A股量化失败合集 ashare-failure-archive](https://github.com/runningshark/ashare-failure-archive)。

同一轮的 J04（QRS）按登记的标准是“待观察”，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 74 | J01 | 扩散指标：沪深300 成分股站上 160 日均线的比例，150 日均线做快线、再 25 日均线做慢线，快线在上持有 | 确认失败（不显著） | 择时超额 +5.07%/年（t = 1.96）；训练段 / 验证段 t 0.92 / 1.93；平移检验 p = 0.067 | [详情](reports/J01_diffusion_index_ma160.md) |
| 75 | J02 | 净新高占比反转：沪深300 成分股（新高数 − 新低数）÷ 总数从 −20% 以下回升那天的下一天收盘买，止损、最多持有 30 天 | 确认失败（为负） | 择时超额 −1.11%/年（t = −0.67）；训练段 / 验证段 t −1.00 / 0.27；平移检验 p = 0.652 | [详情](reports/J02_net_new_high_reversal.md) |
| 76 | J03 | ICU 均线：最近 5 天收盘价的重复中位数回归线，收盘上穿买、下穿卖 | 确认失败（为负） | 择时超额 −3.61%/年（t = −1.55）；训练段 / 验证段 t −0.24 / −2.44；平移检验 p = 0.270 | [详情](reports/J03_icu_moving_average.md) |
| 78 | J05 | 价量共振：沪深300 50 日均价 3 天变化 × 5 日均量 ÷ 100 日均量，按多空市场用 1.125 或 1.275 的阈值 | 确认失败（不显著） | 择时超额 +4.24%/年（t = 1.78）；训练段 / 验证段 t 1.49 / 0.86；平移检验 p = 0.015 | [详情](reports/J05_price_volume_resonance.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；登记和代码在 `r10/`（引擎沿用前几轮）
- 数据约 570 MB，不随仓库转发，`py verify.py` 第一次运行时自动下载固定版本并核对 SHA-256

```bash
git clone https://github.com/runningshark/ashare_quantsplaybook_timing2_failureprove
cd ashare_quantsplaybook_timing2_failureprove
pip install numpy pandas
py verify.py
```

不构成任何投资建议。

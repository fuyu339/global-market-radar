# global-market-radar

Quantitative backtest and validation project for 全球关键位置雷达 v4.2-V 1.1.

## Scope statement (required by the research spec, chapter 03)

本研究验证的是任务说明文件定义的、可被程序机械执行的量化规则（PA0、GR0、GB0 及其增强版本）。这些规则是对裸K线交易法与老耿交易法的一种简化翻译，原方法中依赖主观判断的部分无法被完整还原。因此：

1. 回测结果为负，只能说明这套量化翻译未显示优势，不能证明原作者方法无效。
2. 回测结果为正，只能说明这套量化翻译在所测样本中表现良好，不构成未来盈利保证，也不能直接外推到原方法的主观操作。

本项目不构成投资建议。

## Layout

- `scripts/` Python scripts (data probing, download, cleaning, dataset build)
- `.github/workflows/` GitHub Actions workflows (all manually triggered)
- `results/` summaries written by the workflows (no raw market data is committed)

Raw market data is kept only in the GitHub Actions cache and is never committed.

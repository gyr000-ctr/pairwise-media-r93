# texblend

## 题面（可直接粘贴）

纹理混合（权重归一 + 高度偏移）。约束：多层混合权重和为 1（≤1e-12）且由高度差决定（解析 ≤1e-9）；单层时输出等于该层（≤1e-12）；高度差为 0 时按固定比例；混合结果与层顺序无关（≤1e-9）；100 万像素不超过 700 ms；非法层数可区分报错。 工作目录为仓库内的 texblend/。 验收：cd texblend && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd texblend && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

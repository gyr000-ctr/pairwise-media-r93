# stencilshadow

## 题面（可直接粘贴）

模板阴影体（投影挤出 + 深度失败计数）。约束：阴影体顶点由光源位置与轮廓边解析挤出，与解析式 ≤1e-9；深度失败计数等于模板操作序列的净写入（≤1e-12）；轮廓边判定与逐边正反面测试一致（≤1e-12）且必须保守；光源在几何内部时阴影体退化为空（可测）；1000 条边不超过 500 ms；非法光源位置可区分报错。 工作目录为仓库内的 stencilshadow/。 验收：cd stencilshadow && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd stencilshadow && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

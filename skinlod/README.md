# skinlod

## 题面（可直接粘贴）

蒙皮 LOD（骨骼影响裁剪 + 权重重归一）。约束：按影响强度保留前 K 根骨骼且权重重归一后和为 1（≤1e-12）；被裁掉的骨骼贡献误差 ≤ 解析式给出的上界（≤1e-9）；K 增大时误差单调不增；影响数 ≤K 时顶点权重逐项不变（≤1e-12）；1 万顶点不超过 500 ms；非法 K 可区分报错。 工作目录为仓库内的 skinlod/。 验收：cd skinlod && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd skinlod && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

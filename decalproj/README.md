# decalproj

## 题面（可直接粘贴）

贴花投影（正交投影 + 裁剪）。约束：投影矩阵将贴花盒映射到接收面且与解析式 ≤1e-9；盒外片元被裁剪（覆盖率 0，≤1e-12）且盒内不被误裁；法线朝向背面的片元跳过（可测）；投影后面积与解析 ≤1%；10 万片元不超过 500 ms；非法盒尺寸可区分报错。 工作目录为仓库内的 decalproj/。 验收：cd decalproj && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd decalproj && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

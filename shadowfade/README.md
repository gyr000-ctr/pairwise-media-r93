# shadowfade

## 题面（可直接粘贴）

阴影淡出（距离与角度双因子）。约束：淡出因子由阴影距离与光源夹角共同决定且与解析式 ≤1e-9；距离为 0 时因子为 1、超过远端为 0（≤1e-12）；两因子乘积单调不增（逐段可测）；在 [0,1] 且无台阶（相邻差有上界）；10 万次求值不超过 300 ms；非法远端距离可区分报错。 工作目录为仓库内的 shadowfade/。 验收：cd shadowfade && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd shadowfade && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

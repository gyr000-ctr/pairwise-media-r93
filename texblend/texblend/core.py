"""texblend 核心 API（仅标准库）。

纹理混合：权重由高度差解析决定（softmax，平移不变 => 只依赖高度差），
权重和归一为 1；高度差为 0 时退化为固定等比例 1/n；单层时输出即该层。
所有求和使用 math.fsum（精确舍入、与顺序无关），保证混合结果与层顺序无关。
"""

import math

__all__ = ["TexBlend"]


def _is_finite_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


class TexBlend:
    def __init__(self, layers):
        """构造。layers 必须为 >= 1 的整数。

        非整数类型 -> TypeError；非正整数 -> ValueError（可区分报错）。
        """
        if isinstance(layers, bool) or not isinstance(layers, int):
            raise TypeError("layers 必须是整数, 得到 %r" % (layers,))
        if layers < 1:
            raise ValueError("layers 必须 >= 1, 得到 %d" % layers)
        self.layers = layers

    def weights(self, heights):
        """混合权重。heights 长度必须等于层数，返回和为 1 的权重列表。"""
        heights = list(heights)
        if len(heights) != self.layers:
            raise ValueError(
                "heights 数量 (%d) 与层数 (%d) 不一致" % (len(heights), self.layers)
            )
        for h in heights:
            if not _is_finite_number(h):
                raise ValueError("高度必须是有限数值, 得到 %r" % (h,))
        n = self.layers
        if n == 1:
            return [1.0]
        hs = [float(h) for h in heights]
        m = max(hs)
        # softmax(h)：平移不变，权重只由高度差决定；高度全等时自然得到 1/n。
        exps = [math.exp(h - m) for h in hs]
        total = math.fsum(exps)  # 精确舍入求和，与顺序无关
        return [e / total for e in exps]

    def apply(self, samples):
        """混合。samples 为 [(value, height), ...]，数量必须等于层数。"""
        n = self.layers
        if len(samples) != n:
            raise ValueError(
                "样本数量 (%d) 与层数 (%d) 不一致" % (len(samples), n)
            )
        isfinite = math.isfinite
        if n == 1:
            try:
                v, h = samples[0]
                fv = float(v)
                fh = float(h)
            except (TypeError, ValueError):
                raise ValueError("样本必须是有限数值的 (value, height) 对")
            if not (isfinite(fv) and isfinite(fh)):
                raise ValueError("样本值与高度必须是有限数值")
            return fv
        vals = [0.0] * n
        hs = [0.0] * n
        i = 0
        for s in samples:
            try:
                v, h = s
                fv = float(v)
                fh = float(h)
            except (TypeError, ValueError):
                raise ValueError("样本必须是有限数值的 (value, height) 对")
            if not (isfinite(fv) and isfinite(fh)):
                raise ValueError("样本值与高度必须是有限数值, 得到 %r" % (s,))
            vals[i] = fv
            hs[i] = fh
            i += 1
        # softmax 权重（平移不变 => 只由高度差决定），融合成分子/分母两次
        # fsum 精确舍入求和：结果与层顺序无关。
        m = max(hs)
        exp = math.exp
        exps = [exp(h - m) for h in hs]
        num = math.fsum([e * v for e, v in zip(exps, vals)])
        den = math.fsum(exps)
        return num / den

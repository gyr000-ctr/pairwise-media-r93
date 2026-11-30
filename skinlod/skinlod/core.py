"""skinlod 核心 API（仅使用 Python 标准库）。

蒙皮 LOD：按影响强度保留前 K 根骨骼，对保留权重重新归一化，
并给出被裁剪骨骼贡献的解析式误差上界。
"""

import math

__all__ = ["SkinLod"]


class SkinLod:
    """骨骼影响裁剪器。

    Parameters
    ----------
    k:
        每个顶点保留的骨骼数，必须为正整数。
    """

    def __init__(self, k):
        """构造。"""
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError("K 必须为整数")
        if k <= 0:
            raise ValueError("K 必须为正整数")
        self.k = k

    @staticmethod
    def _validate(weights):
        """校验权重向量，返回 (浮点副本, 权重总和)。"""
        if not isinstance(weights, list):
            raise TypeError("weights 必须为 list")
        if len(weights) == 0:
            raise ValueError("weights 不能为空")
        values = []
        total = 0.0
        for w in weights:
            if isinstance(w, bool) or not isinstance(w, (int, float)):
                raise TypeError("权重必须为数值")
            f = float(w)
            if not math.isfinite(f):
                raise ValueError("权重必须为有限值（不能为 NaN/Inf）")
            if f < 0.0:
                raise ValueError("权重不能为负")
            values.append(f)
            total += f
        if total <= 0.0:
            raise ValueError("权重总和必须大于 0")
        return values, total

    def _top_k(self, values):
        """返回按 (权重降序, 索引升序) 排列的前 K 个索引。"""
        k = self.k
        order = sorted(range(len(values)), key=lambda i: (-values[i], i))
        return order[:k]

    def trim(self, weights):
        """裁剪权重并重新归一化。

        影响数不超过 K 时逐项原样返回（仅转为 float 副本）；
        否则保留强度前 K 的骨骼，按保留权重和归一化，
        结果按权重降序排列，且权重和为 1。
        """
        values, _ = self._validate(weights)

        # 影响数 <= K：逐项不变
        if len(values) <= self.k:
            return [float(w) for w in values]

        top = self._top_k(values)
        kept_sum = 0.0
        result = []
        for i in top:
            kept_sum += values[i]
        inv = 1.0 / kept_sum
        for i in top:
            result.append(values[i] * inv)

        # 残差修正：保证重归一后和严格为 1（误差在机器精度量级）
        residual = 1.0 - math.fsum(result)
        if residual:
            result[0] += residual
        return result

    def error(self, weights):
        """被裁掉骨骼贡献的解析式误差上界。

        上界取被裁掉骨骼的权重总质量 ``d = S - sum(top-K)``
        （归一化输入下 S = 1）。它同时是仅依据权重可给出的最紧上界：
        裁剪直接丢失的权重贡献恰为 d，且重归一化后权重向量的
        L1 变化为 2d。K 增大时 top-K 质量不减，故误差单调不增。
        """
        values, total = self._validate(weights)

        if len(values) <= self.k:
            return 0.0

        top = self._top_k(values)
        kept_mass = math.fsum(values[i] for i in top)
        return float(total - kept_mass)

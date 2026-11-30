"""shadowfade: 阴影淡出（距离与角度双因子），仅标准库。

淡出因子为两个独立因子的乘积：

    factor(dist, cosang) = distance_fade(dist) * angle_fade(cosang)

- 距离因子：以 ``near`` 为 1、``far`` 为 0 的 smoothstep 衰减；
  距离不大于 ``near`` 时为 1，不小于 ``far`` 时为 0。
- 角度因子：以 ``angle``（余弦阈值）为 0、1 为 1 的 smoothstep 上升；
  光源越正对表面（``cosang`` 越大）阴影越实。

两者均为 [0, 1] 上的连续可微函数，乘积保持有界、无台阶，
且对 ``dist`` 单调不增。
"""

import math

__all__ = [
    "ShadowFade",
    "ShadowFadeError",
    "FarDistanceError",
    "AngleError",
    "DistanceError",
]


class ShadowFadeError(ValueError):
    """阴影淡出参数非法（ValueError 子类，便于区分具体原因）。"""


class FarDistanceError(ShadowFadeError):
    """非法远端距离：``far`` 必须严格大于 ``near``。"""


class AngleError(ShadowFadeError):
    """非法夹角阈值：``angle`` 必须位于 [0, 1]。"""


class DistanceError(ShadowFadeError):
    """非法距离：必须为有限非负数。"""


def _check_real(value, name, exc=ShadowFadeError):
    """校验并返回有限实数，否则抛出 ``exc``。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise exc("%s must be a real number, got %r" % (name, value))
    value = float(value)
    if not math.isfinite(value):
        raise exc("%s must be finite, got %r" % (name, value))
    return value


def _smoothstep(t):
    """标准 smoothstep：在 [0, 1] 上 0 -> 1，且两端导数为 0。"""
    return t * t * (3.0 - 2.0 * t)


class ShadowFade:
    """阴影淡出计算器。

    参数
    ----
    near: 阴影完全可见处的距离起点（因子为 1）。
    far:  阴影完全淡出处（因子为 0），必须严格大于 ``near``。
    angle: 光源夹角余弦阈值，取值 [0, 1]；``cosang <= angle`` 时角度因子为 0。
    """

    def __init__(self, near, far, angle):
        near = _check_real(near, "near")
        far = _check_real(far, "far")
        angle = _check_real(angle, "angle")

        if near < 0.0:
            raise DistanceError("near must be non-negative, got %r" % (near,))
        if far <= near:
            # 非法远端距离：独立的错误类型，调用方可精确区分。
            raise FarDistanceError(
                "far must be strictly greater than near (got near=%r, far=%r)"
                % (near, far)
            )
        if not 0.0 <= angle <= 1.0:
            raise AngleError("angle must be within [0, 1], got %r" % (angle,))

        self.near = near
        self.far = far
        self.angle = angle
        # 预计算，避免每帧重复除法。
        self._span = far - near
        self._angle_span = 1.0 - angle

    def distance_factor(self, dist):
        """距离因子：``dist <= near`` 为 1，``dist >= far`` 为 0。"""
        dist = _check_real(dist, "dist", DistanceError)
        if dist < 0.0:
            raise DistanceError("dist must be non-negative, got %r" % (dist,))
        if dist <= self.near:
            return 1.0
        if dist >= self.far:
            return 0.0
        t = (dist - self.near) / self._span
        return 1.0 - _smoothstep(t)

    def angle_factor(self, cosang):
        """角度因子：``cosang <= angle`` 为 0，``cosang >= 1`` 为 1。"""
        cosang = _check_real(cosang, "cosang", AngleError)
        # 允许略微越界的输入，按 [-1, 1] 截断。
        if cosang < -1.0:
            cosang = -1.0
        elif cosang > 1.0:
            cosang = 1.0
        if cosang <= self.angle:
            return 0.0
        if cosang >= 1.0:
            return 1.0
        u = (cosang - self.angle) / self._angle_span
        return _smoothstep(u)

    def factor(self, dist, cosang):
        """返回阴影淡出因子，取值 [0, 1]。"""
        # 同时校验两个参数，非法输入抛出对应异常。
        dist = _check_real(dist, "dist", DistanceError)
        cosang = _check_real(cosang, "cosang", AngleError)
        return self.distance_factor(dist) * self.angle_factor(cosang)

    def fade(self, dist, cosang):
        """应用淡出，返回 float 因子（供调用方乘到阴影强度上）。"""
        return float(self.factor(dist, cosang))

"""shadowfade 核心 API（初始未实现，仅标准库）。"""


class ShadowFade:
    def __init__(self, near, far, angle):
        """构造"""
        raise NotImplementedError

    def factor(self, dist, cosang):
        """淡出因子"""
        raise NotImplementedError

    def fade(self, dist, cosang):
        """应用"""
        raise NotImplementedError

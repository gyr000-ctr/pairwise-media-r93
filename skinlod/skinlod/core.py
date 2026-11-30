"""skinlod 核心 API（初始未实现，仅标准库）。"""


class SkinLod:
    def __init__(self, k):
        """构造"""
        raise NotImplementedError

    def trim(self, weights):
        """裁剪权重"""
        raise NotImplementedError

    def error(self, weights):
        """误差上界"""
        raise NotImplementedError

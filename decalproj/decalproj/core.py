"""decalproj 核心 API（初始未实现，仅标准库）。"""


class DecalProj:
    def __init__(self, box):
        """构造"""
        raise NotImplementedError

    def project(self, p):
        """投影"""
        raise NotImplementedError

    def inside(self, p):
        """是否在盒内"""
        raise NotImplementedError

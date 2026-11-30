"""stencilshadow 核心 API（初始未实现，仅标准库）。"""


class StencilShadow:
    def __init__(self, w):
        """构造"""
        raise NotImplementedError

    def silhouette(self, faces, light):
        """轮廓边"""
        raise NotImplementedError

    def volume(self, faces, light):
        """阴影体"""
        raise NotImplementedError

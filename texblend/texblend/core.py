"""texblend 核心 API（初始未实现，仅标准库）。"""


class TexBlend:
    def __init__(self, layers):
        """构造"""
        raise NotImplementedError

    def weights(self, heights):
        """混合权重"""
        raise NotImplementedError

    def apply(self, samples):
        """混合"""
        raise NotImplementedError

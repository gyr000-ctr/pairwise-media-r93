"""decalproj 核心 API：正交贴花投影 + 体积/背面裁剪（仅标准库）。

坐标约定
--------
贴花盒由两个轴对齐角点 ``(lo, hi)`` 给出，三轴尺寸均须严格为正。
正交投影沿盒体局部 ``axis`` 轴（默认 Z 轴）进行，投影矩阵把盒体
映射为贴花空间的单位立方体 ``[0, 1]^3``::

    u = (x - lo_x) / (hi_x - lo_x)
    v = (y - lo_y) / (hi_y - lo_y)
    w = (z - lo_z) / (hi_z - lo_z)

片元在贴花空间三轴均落在 ``[0, 1]`` 内才保留（覆盖率 1），否则
被裁剪（覆盖率 0）。法线朝向投影器背面（默认 ``n_z <= 0``）的片元
被跳过，可通过 ``coverage(p, n)`` / ``project(p, n)`` / ``visible``
等接口观测。
"""

import math

__all__ = [
    "DecalProj",
    "DecalBoxError",
    "DecalPointError",
    "DecalNormalError",
]

_MISSING = object()

# 边界比较的相对容差；只用于吸收角点本身由浮点换算带来的误差，
# 远小于任何有意义的“盒外”距离。
_REL_TOL = 1e-12


class DecalBoxError(ValueError):
    """非法贴花盒（形状、非有限值或非正尺寸）。"""


class DecalPointError(ValueError):
    """非法片元位置。"""


class DecalNormalError(ValueError):
    """非法法线。"""


def _is_real(v):
    """是否为可接受的真实数（排除 bool / 复数 / 字符串）。"""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _has_len(v):
    return hasattr(v, "__len__") and not isinstance(v, (str, bytes))


def _vec3(v, what, exc=DecalPointError):
    """把三元组解析为 3 个有限 float，失败抛 ``exc``（ValueError 子类）。"""
    if not _has_len(v):
        raise exc("%s must be a sequence of 3 numbers" % what)
    try:
        n = len(v)
    except TypeError:  # pragma: no cover - 防御性
        raise exc("%s must be a sequence of 3 numbers" % what) from None
    if n != 3:
        raise exc("%s must have exactly 3 components, got %d" % (what, n))
    try:
        x, y, z = v[0], v[1], v[2]
    except (IndexError, KeyError, TypeError):  # pragma: no cover - 防御性
        raise exc("%s must have exactly 3 components" % what) from None
    out = []
    for i, value in enumerate((x, y, z)):
        if not _is_real(value):
            raise exc("%s component %s must be a real number" % (what, "xyz"[i]))
        f = float(value)
        if not math.isfinite(f):
            kind = "nan" if math.isnan(f) else "infinity"
            raise exc("%s component %s is %s" % (what, "xyz"[i], kind))
        out.append(f)
    return (out[0], out[1], out[2])


def _normal3(v):
    return _vec3(v, "normal")


def _is_fragment_pair(v):
    """``((x, y, z), (nx, ny, nz))`` 形式的片元。"""
    if not isinstance(v, (tuple, list)) or len(v) != 2:
        return False
    a, b = v
    return (
        _has_len(a)
        and _has_len(b)
        and len(a) == 3
        and len(b) == 3
        and not _is_real(a[0] if len(a) else None)
    )


class _Matrix(tuple):
    """既是 4x4 元组、又可调用的投影矩阵（兼容 ``m`` / ``m()``）。"""

    def __call__(self):
        return self


class _Area(float):
    """既是 float 又可调用的面积（兼容 ``obj.area`` / ``obj.area()``）。"""

    def __new__(cls, value, owner):
        obj = float.__new__(cls, value)
        obj._owner = owner
        return obj

    def __call__(self, receiver_normal=None):
        if receiver_normal is None:
            return float(self)
        # 正交投影到法线为 n 的接收面：面积按 |n| / |n·axis| 放大。
        n = _normal3(receiver_normal)
        axis = self._owner._axis
        norm = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
        denom = abs(n[axis])
        if norm == 0.0:
            raise DecalNormalError("receiver normal must be non-zero")
        if denom <= 1e-15 * max(1.0, norm):
            raise DecalNormalError("receiver normal is parallel to the projection plane")
        return float(self) * (norm / denom)


class DecalProj:
    """正交贴花投影器。"""

    def __init__(self, box, axis=2, front=None):
        lo, hi = self._parse_box(box)
        self._axis = self._parse_axis(axis)

        if front is None:
            f = [0.0, 0.0, 0.0]
            f[self._axis] = 1.0
            self._front = (f[0], f[1], f[2])
        else:
            f = _normal3(front)
            if f[0] == 0.0 and f[1] == 0.0 and f[2] == 0.0:
                raise DecalNormalError("front normal must be non-zero")
            self._front = f

        self._lo = lo
        self._hi = hi
        size = [hi[i] - lo[i] for i in range(3)]
        for i, name in enumerate("xyz"):
            d = size[i]
            if not math.isfinite(d):
                raise DecalBoxError(
                    "invalid box: non-finite size along %s axis" % name
                )
            if d < 0.0:
                raise DecalBoxError(
                    "invalid box: negative size along %s axis (%.17g -> %.17g)"
                    % (name, lo[i], hi[i])
                )
            if d == 0.0:
                raise DecalBoxError(
                    "invalid box: zero size along %s axis (degenerate decal volume)"
                    % name
                )
        self._size = (size[0], size[1], size[2])
        self._inv = (1.0 / size[0], 1.0 / size[1], 1.0 / size[2])
        self._tol = tuple(
            _REL_TOL * max(1.0, abs(lo[i]), abs(hi[i])) for i in range(3)
        )

        # 贴花空间（0..1）投影矩阵：T(-lo) * S(1/size)。
        inv = self._inv
        m = (
            (inv[0], 0.0, 0.0, -lo[0] * inv[0]),
            (0.0, inv[1], 0.0, -lo[1] * inv[1]),
            (0.0, 0.0, inv[2], -lo[2] * inv[2]),
            (0.0, 0.0, 0.0, 1.0),
        )
        self._matrix = _Matrix(m)

        # 常用只读属性（同时便于外部检查）。
        self.lo = lo
        self.hi = hi
        self.minimum = lo
        self.maximum = hi
        self.size = self._size
        self.dims = self._size
        self.center = (
            0.5 * (lo[0] + hi[0]),
            0.5 * (lo[1] + hi[1]),
            0.5 * (lo[2] + hi[2]),
        )
        self.box = (lo, hi)

        # 投影方向所垂直的截面积，即正交投影后的解析足迹面积。
        axes = [i for i in range(3) if i != self._axis]
        self._base_area = self._size[axes[0]] * self._size[axes[1]]

    # ---------------------------------------------------------------- 校验
    @staticmethod
    def _parse_box(box):
        if not _has_len(box):
            raise DecalBoxError("box must be two 3D corners or 6 numbers")
        n = len(box)
        if n == 2 and _has_len(box[0]) and _has_len(box[1]):
            if len(box[0]) != 3 or len(box[1]) != 3:
                raise DecalBoxError(
                    "box corners must each have exactly 3 components"
                )
            lo = _vec3(box[0], "box lower corner", DecalBoxError)
            hi = _vec3(box[1], "box upper corner", DecalBoxError)
        elif n == 6:
            lo = _vec3((box[0], box[1], box[2]), "box lower corner", DecalBoxError)
            hi = _vec3((box[3], box[4], box[5]), "box upper corner", DecalBoxError)
        else:
            raise DecalBoxError(
                "box must be ((x0,y0,z0),(x1,y1,z1)) or 6 numbers, got length %d"
                % n
            )
        # 角点本身的有限性由 _vec3 检查；尺寸校验在 __init__ 中完成，
        # 以便区分零尺寸 / 负尺寸 / 非有限尺寸。
        return lo, hi

    @staticmethod
    def _parse_axis(axis):
        if isinstance(axis, str):
            key = axis.strip().lower()
            if key in ("x", "0"):
                return 0
            if key in ("y", "1"):
                return 1
            if key in ("z", "2"):
                return 2
            raise ValueError("axis must be 0, 1, 2, 'x', 'y' or 'z'")
        if not isinstance(axis, int) or isinstance(axis, bool) or not 0 <= axis <= 2:
            raise ValueError("axis must be 0, 1, 2, 'x', 'y' or 'z'")
        return int(axis)

    @staticmethod
    def _unpack(p, normal):
        if normal is _MISSING:
            if _is_fragment_pair(p):
                return _vec3(p[0], "fragment position"), _normal3(p[1])
            return _vec3(p, "point"), None
        return _vec3(p, "point"), (None if normal is None else _normal3(normal))

    # ------------------------------------------------------------ 投影矩阵
    @property
    def matrix(self):
        """把贴花盒映射到单位立方体的 4x4 行主序投影矩阵。"""
        return self._matrix

    def projection_matrix(self):
        return self._matrix

    def get_matrix(self):
        return self._matrix

    def affine(self):
        """3x4 仿射形式（去掉末行 ``0 0 0 1``）。"""
        return self._matrix[:3]

    def matrix3x4(self):
        return self._matrix[:3]

    def matrix_flat(self):
        return tuple(v for row in self._matrix for v in row)

    @property
    def transform(self):
        return self._matrix

    # ---------------------------------------------------------------- 投影
    def project(self, p, normal=_MISSING):
        """投影一个片元。

        ``p`` 可以是 3D 点，也可以是 ``(position, normal)`` 片元对。
        若提供了法线且法线朝向背面，返回 ``None``（片元被跳过）。
        """
        pt, n = self._unpack(p, normal)
        if n is not None and not self._is_front(n):
            return None
        lo = self._lo
        inv = self._inv
        return (
            (pt[0] - lo[0]) * inv[0],
            (pt[1] - lo[1]) * inv[1],
            (pt[2] - lo[2]) * inv[2],
        )

    def project_fragment(self, p, normal=_MISSING):
        return self.project(p, normal)

    def project_many(self, points, normals=None):
        if normals is None:
            return [self.project(p) for p in points]
        return [self.project(p, n) for p, n in zip(points, normals)]

    project_batch = project_many
    batch_project = project_many

    # ---------------------------------------------------------------- 裁剪
    def inside(self, p, normal=_MISSING):
        """片元是否在贴花盒内（含边界）；提供背面法线时视为被跳过。"""
        pt, n = self._unpack(p, normal)
        if n is not None and not self._is_front(n):
            return False
        lo = self._lo
        hi = self._hi
        tol = self._tol
        x, y, z = pt
        return (
            lo[0] - tol[0] <= x <= hi[0] + tol[0]
            and lo[1] - tol[1] <= y <= hi[1] + tol[1]
            and lo[2] - tol[2] <= z <= hi[2] + tol[2]
        )

    def coverage(self, p, normal=_MISSING):
        """覆盖率：盒内且正面为 1.0，否则严格为 0.0。"""
        pt, n = self._unpack(p, normal)
        if n is not None and not self._is_front(n):
            return 0.0
        lo = self._lo
        hi = self._hi
        tol = self._tol
        x, y, z = pt
        if (
            lo[0] - tol[0] <= x <= hi[0] + tol[0]
            and lo[1] - tol[1] <= y <= hi[1] + tol[1]
            and lo[2] - tol[2] <= z <= hi[2] + tol[2]
        ):
            return 1.0
        return 0.0

    def coverage_many(self, fragments, normals=None):
        if normals is None:
            return [self.coverage(f) for f in fragments]
        return [self.coverage(p, n) for p, n in zip(fragments, normals)]

    coverage_batch = coverage_many
    batch_coverage = coverage_many

    def clip(self, p, normal=_MISSING):
        """裁剪结果；返回覆盖率（1.0 保留 / 0.0 剔除）。"""
        return self.coverage(p, normal)

    clip_many = coverage_many

    def visible(self, p, normal=_MISSING):
        """片元是否保留（盒内且非背面）。"""
        return self.coverage(p, normal) != 0.0

    is_visible = visible

    def should_skip(self, p, normal=_MISSING):
        return not self.visible(p, normal)

    def cull(self, p, normal=_MISSING):
        return not self.visible(p, normal)

    def is_culled(self, p, normal=_MISSING):
        return not self.visible(p, normal)

    # ---------------------------------------------------------------- 法线
    def front_facing(self, normal):
        """法线是否朝向投影器（正面）。"""
        n = _normal3(normal)
        front = self._front
        return (n[0] * front[0] + n[1] * front[1] + n[2] * front[2]) > 0.0

    is_front_facing = front_facing

    def backface(self, normal):
        return not self.front_facing(normal)

    is_backface = backface
    is_backfacing = backface
    back_facing = backface

    def _is_front(self, n):
        front = self._front
        return (n[0] * front[0] + n[1] * front[1] + n[2] * front[2]) > 0.0

    # ---------------------------------------------------------------- 面积
    @property
    def area(self):
        """正交投影后的解析足迹面积（可调用以传入接收面法线）。"""
        return _Area(self._base_area, self)

    def projected_area(self, receiver_normal=None):
        return self.area(receiver_normal)

    def surface_area(self):
        """盒体表面积（附加查询，非投影面积）。"""
        sx, sy, sz = self._size
        return 2.0 * (sx * sy + sy * sz + sz * sx)

    def __repr__(self):  # pragma: no cover - 便于调试
        return "DecalProj(box=(%r, %r), axis=%r)" % (
            self._lo,
            self._hi,
            "xyz"[self._axis],
        )

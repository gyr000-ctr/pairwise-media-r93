"""模板阴影体核心实现（仅使用 Python 标准库）。

几何约定
--------
- ``face`` 为三元组 ``(v0, v1, v2)``，每个顶点是长度为 3 的实数序列 ``(x, y, z)``。
- ``light`` 为长度 3 的有限实数序列。
- 面的朝向使用单位几何法线：``N = normalize(cross(v1-v0, v2-v0))``，
  光照符号 ``s = dot(N, normalize(L-v0))``：``s >  w`` 为正面（朝光），
  ``s < -w`` 为背面（背光），``|s| <= w`` 为歧义面。构造参数 ``w`` 即该保守容差。

解析挤出
--------
对轮廓边上的每个顶点 ``v``，沿光源射线解析挤出到固定长度 ``D``：

    d = (v - L) / |v - L|
    v_far = L + D * d

近封盖保留原始顶点，远封盖为挤出顶点，侧面为每条轮廓边挤出的四边形。

深度失败计数
------------
``fail_count`` 对封闭阴影体做一次确定性的正交软件光栅化：遮挡体写入深度缓冲，
阴影体正面深度失败 ``+1``、背面深度失败 ``-1``，所有写入按遍历顺序构成模板
操作序列（``stencil_ops``），计数即该序列的净写入 ``sum(ops)``。
"""

import math

__all__ = [
    "StencilShadow",
    "StencilShadowError",
    "InvalidLightError",
    "InvalidGeometryError",
    "InvalidParameterError",
    "EXTRUDE_LENGTH",
    "GRID_SIZE",
]

#: 默认解析挤出长度 D（世界单位）。
EXTRUDE_LENGTH = 1000.0
#: 软件模板光栅化的每轴网格分辨率。
GRID_SIZE = 48
#: 深度比较 / 平行判定的浮点容差。
_EPS = 1e-12


# ---------------------------------------------------------------------------
# 可区分的异常类型（均为 ValueError 子类，兼容 ``except ValueError``）
# ---------------------------------------------------------------------------
class StencilShadowError(ValueError):
    """stencilshadow 包所有参数错误的基类。"""


class InvalidLightError(StencilShadowError):
    """光源位置非法（维度错误、NaN/Inf、与顶点重合等）。"""


class InvalidGeometryError(StencilShadowError):
    """遮挡体几何非法（空面列表、顶点维度错误、退化面等）。"""


class InvalidParameterError(StencilShadowError):
    """构造参数非法。"""


# ---------------------------------------------------------------------------
# 向量小工具（标准库）
# ---------------------------------------------------------------------------
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(a):
    return math.sqrt(_dot(a, a))


def _normalize(a):
    n = _norm(a)
    if n <= _EPS:
        raise InvalidLightError("零长度方向：光源与几何顶点重合，无法解析挤出")
    return _scale(a, 1.0 / n)


def _finite(v):
    return all(isinstance(c, (int, float)) and math.isfinite(c) for c in v)


# ---------------------------------------------------------------------------
# 光线 / 三角形求交（Möller–Trumbore），返回沿射线的参数 t，未命中返回 None
# ---------------------------------------------------------------------------
def _ray_triangle(origin, direction, tri, eps=1e-9):
    a, b, c = tri
    e1 = _sub(b, a)
    e2 = _sub(c, a)
    p = _cross(direction, e2)
    det = _dot(e1, p)
    if abs(det) < eps:
        return None
    tvec = _sub(origin, a)
    u = _dot(tvec, p) / det
    if u < -eps or u > 1.0 + eps:
        return None
    q = _cross(tvec, e1)
    v = _dot(direction, q) / det
    if v < -eps or u + v > 1.0 + eps:
        return None
    t = _dot(e2, q) / det
    if t < -eps:
        return None
    return t


class StencilShadow:
    """模板阴影体：轮廓边、解析挤出阴影体与深度失败模板计数。"""

    def __init__(self, w, length=EXTRUDE_LENGTH, grid=GRID_SIZE):
        """
        :param w: 轮廓边正反面判定的保守容差（余弦单位，``w >= 0`` 且有限）。
        :param length: 解析挤出长度 ``D``（正有限实数）。
        :param grid: 深度失败软件光栅化的每轴网格分辨率（正整数）。
        """
        if not isinstance(w, (int, float)) or not math.isfinite(w) or w < 0.0:
            raise InvalidParameterError("容差 w 必须为非负有限实数")
        if not isinstance(length, (int, float)) or not math.isfinite(length) or length <= 0.0:
            raise InvalidParameterError("挤出长度 length 必须为正有限实数")
        if not isinstance(grid, int) or grid <= 0:
            raise InvalidParameterError("网格分辨率 grid 必须为正整数")
        self.w = float(w)
        self.length = float(length)
        self.grid = int(grid)

    # ------------------------------------------------------------------
    # 输入校验
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_light(light):
        if not isinstance(light, (tuple, list)) or len(light) != 3:
            raise InvalidLightError("光源必须是长度为 3 的向量 (x, y, z)")
        if not all(isinstance(c, (int, float)) for c in light):
            raise InvalidLightError("光源分量必须为实数")
        if not all(math.isfinite(c) for c in light):
            raise InvalidLightError("光源分量必须有限（不允许 NaN/Inf）")
        return (float(light[0]), float(light[1]), float(light[2]))

    @staticmethod
    def _validate_faces(faces):
        if not isinstance(faces, (tuple, list)) or len(faces) == 0:
            raise InvalidGeometryError("面列表为空或类型非法")
        clean = []
        for face in faces:
            if not isinstance(face, (tuple, list)) or len(face) != 3:
                raise InvalidGeometryError("每个面必须是恰好 3 个顶点")
            tri = []
            for v in face:
                if not isinstance(v, (tuple, list)) or len(v) != 3:
                    raise InvalidGeometryError("每个顶点必须是长度为 3 的向量")
                if not _finite(v):
                    raise InvalidGeometryError("顶点分量必须为有限实数")
                tri.append((float(v[0]), float(v[1]), float(v[2])))
            if _norm(_cross(_sub(tri[1], tri[0]), _sub(tri[2], tri[0]))) <= _EPS:
                raise InvalidGeometryError("退化三角形（零面积）不参与阴影体构造")
            clean.append((tri[0], tri[1], tri[2]))
        return clean

    # ------------------------------------------------------------------
    # 内部：索引化、逐面 / 逐边朝向
    # ------------------------------------------------------------------
    @staticmethod
    def _index(faces):
        """顶点元组 -> 紧凑下标，返回 (下标化面, 顶点表)。"""
        index = {}
        verts = []
        out = []
        for face in faces:
            row = []
            for v in face:
                i = index.get(v)
                if i is None:
                    i = len(verts)
                    index[v] = i
                    verts.append(v)
                row.append(i)
            out.append((row[0], row[1], row[2]))
        return out, verts

    def _face_signs(self, faces, light):
        """逐面光照符号：+1 正面 / -1 背面 / 0 歧义（保守带内）。"""
        signs = []
        w = self.w
        for a, b, c in faces:
            n = _normalize(_cross(_sub(b, a), _sub(c, a)))
            s = _dot(n, _normalize(_sub(light, a)))
            if s > w:
                signs.append(1)
            elif s < -w:
                signs.append(-1)
            else:
                signs.append(0)
        return signs

    def _edge_data(self, faces, light):
        """构造边邻接信息并做封闭流形判定。

        返回 ``(edges, closed)``：``edges`` 为排序后的
        ``(边键, [(面下标, 该面朝向), ...])`` 列表。
        """
        idx_faces, verts = self._index(faces)
        signs = self._face_signs(faces, light)
        adj = {}
        for fi, (i, j, k) in enumerate(idx_faces):
            for e in ((i, j), (j, k), (k, i)):
                key = (e[0], e[1]) if e[0] < e[1] else (e[1], e[0])
                adj.setdefault(key, []).append((fi, signs[fi]))
        edges = sorted(adj.items())
        closed = all(len(inc) == 2 for _, inc in edges)
        return edges, verts, closed

    def _edge_facings(self, incident):
        """逐边正反面测试：返回该边邻接面的朝向集合（+1/-1/0）。

        轮廓边判定与本函数严格一致——``silhouette`` 直接消费其结果，
        不存在第二套判定路径。
        """
        return {sign for _, sign in incident}

    @staticmethod
    def _point_inside_closed(faces, point, eps=1e-9):
        """封闭多面体内点判定：多方向射线奇偶投票。"""
        directions = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
                      (1.0, 0.37, 0.19), (0.23, 1.0, 0.41))
        votes = []
        for d in directions:
            parity = 0
            boundary = False
            for tri in faces:
                t = _ray_triangle(point, d, tri, eps)
                if t is None:
                    continue
                if t <= eps:
                    # 起点贴在面上 → 点在边界上，不属于“内部”
                    boundary = True
                    break
                parity ^= 1
            if boundary:
                return False
            votes.append(parity)
        return sum(votes) > len(votes) // 2

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------
    def silhouette(self, faces, light):
        """保守轮廓边列表，元素为 ``(顶点a, 顶点b)``，按顶点下标确定序。"""
        faces = self._validate_faces(faces)
        light = self._validate_light(light)
        edges, _verts, closed = self._edge_data(faces, light)

        if closed and self._point_inside_closed(faces, light):
            # 光源位于封闭几何内部：阴影体退化为空
            return []

        result = []
        for (i, j), incident in edges:
            facing = self._edge_facings(incident)
            is_sil = False
            if 0 in facing:
                # 保守：正反面测试落入歧义带的边一律保留
                is_sil = True
            elif len(incident) == 1:
                # 边界边：邻接面朝光（或歧义，已在上面处理）时保留
                is_sil = 1 in facing
            elif 1 in facing and -1 in facing:
                # 内部边：正反面同时出现 → 轮廓边
                is_sil = True
            if is_sil:
                result.append((_verts[i], _verts[j]))
        return result

    def _extrude(self, v, light):
        """解析挤出：v_far = L + D * normalize(v - L)。"""
        d = _normalize(_sub(v, light))
        return _add(light, _scale(d, self.length))

    def _volume_parts(self, faces, light):
        """返回 (三角形列表, 是否退化空体)。"""
        faces = self._validate_faces(faces)
        light = self._validate_light(light)
        edges, verts, closed = self._edge_data(faces, light)

        if closed and self._point_inside_closed(faces, light):
            return [], True

        signs = self._face_signs(faces, light)
        far = {}

        def far_of(v):
            if v not in far:
                far[v] = self._extrude(v, light)
            return far[v]

        tris = []

        # 近封盖：所有朝光面（含歧义面，保守处理），保持原绕序
        cap_faces = [f for f, s in zip(faces, signs) if s >= 0]
        for a, b, c in cap_faces:
            tris.append((a, b, c))

        # 侧面：每条轮廓边挤出一个朝外绕序的四边形（两个三角形）
        for (i, j), incident in edges:
            facing = self._edge_facings(incident)
            is_sil = (0 in facing or
                      (len(incident) == 1 and 1 in facing) or
                      (1 in facing and -1 in facing))
            if not is_sil:
                continue
            a, b = verts[i], verts[j]
            ap, bp = far_of(a), far_of(b)
            t1 = (a, b, bp)
            n = _cross(_sub(b, a), _sub(bp, a))
            mid = _scale(_add(_add(a, b), _add(ap, bp)), 0.25)
            if _dot(n, _sub(mid, light)) < 0.0:
                t1 = (b, a, ap)
                t2 = (b, bp, ap)
            else:
                t2 = (a, bp, ap)
            tris.append(t1)
            tris.append(t2)

        # 远封盖：封盖面的挤出副本，反向绕序
        for a, b, c in cap_faces:
            ap, bp, cp = far_of(a), far_of(b), far_of(c)
            tris.append((ap, cp, bp))

        return tris, False

    def volume(self, faces, light):
        """阴影体三角形列表（近封盖 + 轮廓边侧面 + 远封盖）；退化时为 ``[]``。"""
        tris, _empty = self._volume_parts(faces, light)
        return tris

    def _ortho_basis(self, view):
        helper = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        ax = min(range(3), key=lambda k: abs(view[k]))
        u = _normalize(_cross(helper[ax], view))
        v = _cross(view, u)
        return u, v

    def stencil_ops(self, faces, light, eye=None):
        """深度失败模板操作序列：每个写入为 ``+1``（正面）/``-1``（背面）。

        采用确定性正交相机：视线沿 ``eye -> 几何重心``，遮挡体光栅化到
        深度缓冲，阴影体片段深度失败时按朝向写入。``fail_count`` 严格
        等于 ``sum(stencil_ops(...))``。
        """
        faces = self._validate_faces(faces)
        light = self._validate_light(light)
        tris, empty = self._volume_parts(faces, light)
        if empty:
            return []

        all_points = [v for tri in faces for v in tri]
        g = (
            sum(v[0] for v in all_points) / len(all_points),
            sum(v[1] for v in all_points) / len(all_points),
            sum(v[2] for v in all_points) / len(all_points),
        )
        if eye is None:
            eye = _add(light, _sub(light, g))
        else:
            if not isinstance(eye, (tuple, list)) or len(eye) != 3 or not _finite(eye):
                raise InvalidLightError("eye 必须是长度为 3 的有限向量")
            eye = tuple(float(c) for c in eye)
        if _norm(_sub(g, eye)) <= _EPS:
            eye = _add(eye, (0.0, 0.0, 1.0))

        n = _normalize(_sub(g, eye))
        u, vdir = self._ortho_basis(n)

        def project(p):
            rel = _sub(p, eye)
            return _dot(rel, u), _dot(rel, vdir), _dot(rel, n)

        proj_occ = [[project(p) for p in tri] for tri in faces]
        proj_vol = [[project(p) for p in tri] for tri in tris]

        # 视口只框定遮挡体：阴影体远封盖在千里之外，纳入视口会让
        # 栅格单元远大于遮挡体本身，导致深度缓冲采样落空。
        xs = [q[0] for q in proj_occ for q in q]
        ys = [q[1] for q in proj_occ for q in q]
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        span_x = max(xmax - xmin, _EPS)
        span_y = max(ymax - ymin, _EPS)
        margin = 0.05
        xmin -= span_x * margin
        xmax += span_x * margin
        ymin -= span_y * margin
        ymax += span_y * margin
        nx = ny = self.grid
        dx = (xmax - xmin) / nx
        dy = (ymax - ymin) / ny

        depth = [[math.inf] * nx for _ in range(ny)]

        def fill(pts):
            (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
            area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
            if abs(area) <= _EPS:
                return
            cx0 = min(x0, x1, x2)
            cx1 = max(x0, x1, x2)
            cy0 = min(y0, y1, y2)
            cy1 = max(y0, y1, y2)
            c0 = max(int((cx0 - xmin) / dx) - 1, 0)
            c1 = min(int((cx1 - xmin) / dx) + 1, nx - 1)
            r0 = max(int((cy0 - ymin) / dy) - 1, 0)
            r1 = min(int((cy1 - ymin) / dy) + 1, ny - 1)
            for r in range(r0, r1 + 1):
                sy = ymin + (r + 0.5) * dy
                for c in range(c0, c1 + 1):
                    sx = xmin + (c + 0.5) * dx
                    w0 = ((x1 - sx) * (y2 - sy) - (y1 - sy) * (x2 - sx)) / area
                    w1 = ((x2 - sx) * (y0 - sy) - (y2 - sy) * (x0 - sx)) / area
                    w2 = ((x0 - sx) * (y1 - sy) - (y0 - sy) * (x1 - sx)) / area
                    if w0 >= -1e-9 and w1 >= -1e-9 and w2 >= -1e-9:
                        yield r, c, w0, w1, w2

        # 遮挡体 → 深度缓冲（正交线下深度在屏幕空间线性，重心插值精确）
        for pts in proj_occ:
            for r, c, w0, w1, w2 in fill(pts):
                t = w0 * pts[0][2] + w1 * pts[1][2] + w2 * pts[2][2]
                if t < depth[r][c]:
                    depth[r][c] = t

        # 阴影体 → 深度失败模板写入
        ops = []
        for tri, pts in zip(tris, proj_vol):
            a, b, cc = tri
            normal = _cross(_sub(b, a), _sub(cc, a))
            if _norm(normal) <= _EPS:
                continue
            front = _dot(normal, _sub(eye, a)) > 0.0
            inc = 1 if front else -1
            for r, c, w0, w1, w2 in fill(pts):
                t = w0 * pts[0][2] + w1 * pts[1][2] + w2 * pts[2][2]
                if t > depth[r][c] + 1e-9:
                    ops.append(inc)
        return ops

    def fail_count(self, faces, light, eye=None):
        """深度失败计数：模板操作序列的净写入（整数）。"""
        return int(sum(self.stencil_ops(faces, light, eye)))

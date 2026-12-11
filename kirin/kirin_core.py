# -*- coding: utf-8 -*-
r"""キリン方式の土台の道具: 面・壁・穴・箱を bmesh で組む小さな部品集。

座標は three.js の向き(+y 上・+z 正面)で渡す。Blender (x, y, z) へは T3() で (x, -z, y) に直す。
"""
import math

import bmesh
import bpy
from mathutils import Vector


def T3(x, y, z):
    return Vector((x, -z, y))


def lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)



class Part:
    """1つの部品(1つの mesh)。座標は three の向き(+y 上・+z 正面)で渡す"""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []

    def poly(self, pts, m, uvs, normal=None):
        """面を1枚。normal(three の向き)を渡すと、点の順をその向きに合わせる(裏返り防止)"""
        pts = [Vector(p) for p in pts]
        uvs = list(uvs)
        if normal is not None:
            c = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if c.length < 1e-9 and len(pts) > 3:
                c = (pts[2] - pts[0]).cross(pts[3] - pts[0])
            if c.dot(Vector(normal)) < 0:
                pts.reverse()
                uvs.reverse()
        if m not in self.mats:
            self.mats.append(m)
        vs = [self.bm.verts.new(T3(*p)) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mats.index(m)
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def obj(self, smooth=False):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5) if smooth else None
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        if smooth:
            for poly in me.polygons:
                poly.use_smooth = True
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------- 建物の道具

class Face:
    """壁1面の座標系。s = 右へ(外から見て)・t = 上へ・d = 外へ。three の座標を返す"""

    def __init__(self, origin, u, n):
        self.o, self.u, self.n = Vector(origin), Vector(u), Vector(n)
        self.up = Vector((0, 1, 0))

    def P(self, s, t, d=0.0):
        return tuple(self.o + self.u * s + self.up * t + self.n * d)


def wall(p, F, s0, s1, t0, t1, holes, m, tile):
    """穴のあいた壁。穴の角で格子に切り、穴の中の升だけ抜く。くり返しの絵は tile(m)ごとに1枚"""
    xs = sorted({s0, s1} | {h[0] for h in holes} | {h[2] for h in holes})
    ys = sorted({t0, t1} | {h[1] for h in holes} | {h[3] for h in holes})
    xs = [x for x in xs if s0 <= x <= s1]
    ys = [y for y in ys if t0 <= y <= t1]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]
            cx, cy = (a + b) / 2, (c + d) / 2
            if any(h[0] < cx < h[2] and h[1] < cy < h[3] for h in holes):
                continue
            p.poly([F.P(a, c), F.P(b, c), F.P(b, d), F.P(a, d)], m,
                   [(a / tile, c / tile), (b / tile, c / tile), (b / tile, d / tile), (a / tile, d / tile)], F.n)


def opening(p, F, h, depth, m_side, m_back, tile):
    """壁の穴を奥へへこませる: 上下左右のわきの面 + 奥の絵(窓・ドア)"""
    s0, t0, s1, t1 = h
    up, n, u = Vector((0, 1, 0)), F.n, F.u
    sides = [  # (4点, 内向きの面の向き)
        ([F.P(s0, t0), F.P(s1, t0), F.P(s1, t0, -depth), F.P(s0, t0, -depth)], up),  # 下(窓台)
        ([F.P(s0, t1), F.P(s1, t1), F.P(s1, t1, -depth), F.P(s0, t1, -depth)], -up),  # 上
        ([F.P(s0, t0), F.P(s0, t1), F.P(s0, t1, -depth), F.P(s0, t0, -depth)], u),  # 左
        ([F.P(s1, t0), F.P(s1, t1), F.P(s1, t1, -depth), F.P(s1, t0, -depth)], -u),  # 右
    ]
    for pts, nn in sides:
        L = (Vector(pts[1]) - Vector(pts[0])).length
        p.poly(pts, m_side, [(0, 0), (L / tile, 0), (L / tile, depth / tile), (0, depth / tile)], nn)
    p.poly([F.P(s0, t0, -depth), F.P(s1, t0, -depth), F.P(s1, t1, -depth), F.P(s0, t1, -depth)], m_back,
           [(0, 0), (1, 0), (1, 1), (0, 1)], n)


def box(p, x0, y0, z0, x1, y1, z1, m, tile=None, skip=()):
    """箱。tile を渡すと絵は tile(m)ごとにくり返し、無ければ面ごとに 0〜1。skip で面を省く('-y' など)"""
    faces = {
        "+x": ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0)),
        "-x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
        "+y": ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0)),
        "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        "-z": ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1)),
    }
    for k, (pts, nn) in faces.items():
        if k in skip:
            continue
        mm = m[k] if isinstance(m, dict) else m
        if tile:
            a, b, d = Vector(pts[0]), Vector(pts[1]), Vector(pts[3])
            L, Hh = (b - a).length, (d - a).length
            uvs = [(0, 0), (L / tile, 0), (L / tile, Hh / tile), (0, Hh / tile)]
        else:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        p.poly(pts, mm, uvs, nn)



def pick(seed, n):
    """決まった乱数(同じ建物は毎回同じ窓の並び)"""
    x = math.sin(seed * 12.9898) * 43758.5453
    return int((x - math.floor(x)) * n)


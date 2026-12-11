# -*- coding: utf-8 -*-
r"""「キリン方式」: 絵を貼らず、全部を本物の形で組んで1色ずつ塗る建物と車。

壁に絵や写真を貼ると、近くで見た時に「板に描いた絵(張りぼて)」に見える。ここでは:
  建物:窓枠・窓台・ガラス・カーテンの帯・ベランダの床・手すりの柱1本ずつ・花の箱と花・室外機・雨どい・
        ひさし・日よけ・屋上の小屋と水槽まで全部を形で作り、色は部品ごとに1色。陰は本物の光が作る
  車:   丸めた車体(角を丸める + タイヤの所をくり抜く)・窓ガラス・タイヤとホイール・灯り・バンパー・
        ナンバー・ミラー・取っ手を別の部品で作り、最後に1つにまとめる。4面図は大きさを決める下書きだけ
部品はどれも「足もとのまん中が原点・正面は +Z(three の座標)」。three (x, y, z) → Blender (x, -z, y)。
使い方(包みは リポジトリ直下の run.py):
  組む → output\kirin.blend・kirin.glb + 写真 output\view_*.png
  --no-draco  Draco 圧縮をしない(古いビューアで開く時)
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kirin_core as bs  # noqa: E402  Part・Face・wall・box・opening・T3 を使う

OUT = os.path.join(os.path.dirname(HERE), "output")
GLB = os.path.join(OUT, "kirin.glb")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
T3 = bs.T3
UP = Vector((0, 1, 0))

# ---------------------------------------------------------------- 色(絵の具1色ずつ)

_MAT = {}


def paint(name, color, rough=0.85, emit=0.0, metal=0.0):
    """1色の絵の具。emit を渡すと少し光る(灯りのついた窓・前の灯り)"""
    if name in _MAT:
        return _MAT[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = bs.lin(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.3
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = bs.lin(color)
        bsdf.inputs["Emission Strength"].default_value = emit
    _MAT[name] = m
    return m


def fbox(p, F, s0, s1, t0, t1, d0, d1, m):
    """壁の座標系(Face)での箱。s 右・t 上・d 外。6面とも外向き"""
    c = {(i, j, k): F.P((s0, s1)[i], (t0, t1)[j], (d0, d1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    quads = [
        ([c[0, 0, 1], c[1, 0, 1], c[1, 1, 1], c[0, 1, 1]], F.n),
        ([c[1, 0, 0], c[0, 0, 0], c[0, 1, 0], c[1, 1, 0]], -F.n),
        ([c[0, 0, 0], c[0, 0, 1], c[0, 1, 1], c[0, 1, 0]], -F.u),
        ([c[1, 0, 1], c[1, 0, 0], c[1, 1, 0], c[1, 1, 1]], F.u),
        ([c[0, 1, 1], c[1, 1, 1], c[1, 1, 0], c[0, 1, 0]], UP),
        ([c[0, 0, 0], c[1, 0, 0], c[1, 0, 1], c[0, 0, 1]], -UP),
    ]
    for pts, nn in quads:
        p.poly(pts, m, [(0, 0), (1, 0), (1, 1), (0, 1)], tuple(nn))


def blob(p, c, r, m, seg=8, rings=5):
    """丸いかたまり(花・しげみ・灯り)。r = (rx, ry, rz)"""
    cx, cy, cz = c
    rx, ry, rz = r
    pts = []
    for i in range(rings + 1):
        th = math.pi * i / rings
        row = []
        for j in range(seg):
            ph = 2 * math.pi * j / seg
            row.append((cx + rx * math.sin(th) * math.cos(ph), cy + ry * math.cos(th), cz + rz * math.sin(th) * math.sin(ph)))
        pts.append(row)
    for i in range(rings):
        for j in range(seg):
            a, b = pts[i][j], pts[i][(j + 1) % seg]
            d, e = pts[i + 1][j], pts[i + 1][(j + 1) % seg]
            mid = Vector(((a[0] + b[0] + d[0] + e[0]) / 4, (a[1] + b[1] + d[1] + e[1]) / 4, (a[2] + b[2] + d[2] + e[2]) / 4))
            nn = tuple(mid - Vector(c))
            if i == 0:
                p.poly([a, e, d], m, [(0, 0), (1, 1), (0, 1)], nn)
            elif i == rings - 1:
                p.poly([a, b, d], m, [(0, 0), (1, 0), (0, 1)], nn)
            else:
                p.poly([a, b, e, d], m, [(0, 0), (1, 0), (1, 1), (0, 1)], nn)


def cyl(p, c, r, h, m, seg=12):
    """立った筒(水槽・雨どい)。c = 底のまん中"""
    cx, cy, cz = c
    ring = [(cx + r * math.cos(2 * math.pi * j / seg), cz + r * math.sin(2 * math.pi * j / seg)) for j in range(seg)]
    for j in range(seg):
        (x0, z0), (x1, z1) = ring[j], ring[(j + 1) % seg]
        nn = ((x0 + x1) / 2 - cx, 0, (z0 + z1) / 2 - cz)
        p.poly([(x0, cy, z0), (x1, cy, z1), (x1, cy + h, z1), (x0, cy + h, z0)], m, [(0, 0), (1, 0), (1, 1), (0, 1)], nn)
    p.poly([(x, cy + h, z) for x, z in ring], m, [(0, 0)] * seg, (0, 1, 0))


# ---------------------------------------------------------------- 建物の色

def palette():
    return {
        "wall": paint("k_wall_cream", (0.94, 0.86, 0.72)),
        "band": paint("k_white", (0.97, 0.96, 0.93)),
        "stone": paint("k_stone", (0.80, 0.73, 0.64)),
        "roof": paint("k_roof", (0.72, 0.71, 0.69)),
        "frame": paint("k_frame", (0.42, 0.40, 0.40), rough=0.5),
        "glass": [paint("k_glass_sky", (0.55, 0.72, 0.84), rough=0.12),
                  paint("k_glass_deep", (0.36, 0.50, 0.64), rough=0.12),
                  paint("k_glass_lit", (1.0, 0.84, 0.55), rough=0.3, emit=0.6)],
        "curtain": [paint("k_curtain_cream", (0.98, 0.93, 0.80)), paint("k_curtain_pink", (0.96, 0.78, 0.76))],
        "rail": paint("k_rail", (0.93, 0.93, 0.91), rough=0.45),
        "pot": paint("k_pot", (0.78, 0.45, 0.32)),
        "leaf": paint("k_leaf", (0.40, 0.66, 0.36)),
        "flower": [paint("k_fl_pink", (0.97, 0.62, 0.72)), paint("k_fl_white", (0.99, 0.97, 0.94)),
                   paint("k_fl_yellow", (1.0, 0.84, 0.36))],
        "ac": paint("k_ac", (0.90, 0.90, 0.88)),
        "dark": paint("k_dark", (0.20, 0.20, 0.22)),
        "pipe": paint("k_pipe", (0.66, 0.64, 0.62), rough=0.5),
        "awning": paint("k_awning", (0.80, 0.40, 0.32)),
        "door": paint("k_door_wood", (0.55, 0.38, 0.26), rough=0.6),
    }


def window(p, F, h, depth, C, seed, mullion=True, sill=True, curtain=True):
    """本物の窓: へこみ(わきの面)+ 奥のガラス + 枠4本 + まん中の桟 + 窓台 + カーテンの帯"""
    s0, t0, s1, t1 = h
    glass = C["glass"][bs.pick(seed, 10) % 3 if bs.pick(seed, 7) < 5 else 0]
    bs.opening(p, F, h, depth, C["wall_side"], glass, 3.0)
    fw, ft = 0.07, 0.07  # 枠の幅・厚み
    d0 = -depth
    fbox(p, F, s0, s0 + fw, t0, t1, d0, d0 + ft, C["frame"])
    fbox(p, F, s1 - fw, s1, t0, t1, d0, d0 + ft, C["frame"])
    fbox(p, F, s0 + fw, s1 - fw, t0, t0 + fw, d0, d0 + ft, C["frame"])
    fbox(p, F, s0 + fw, s1 - fw, t1 - fw, t1, d0, d0 + ft, C["frame"])
    if mullion and s1 - s0 > 0.9:
        mid = (s0 + s1) / 2
        fbox(p, F, mid - 0.035, mid + 0.035, t0 + fw, t1 - fw, d0, d0 + ft + 0.02, C["frame"])
    if curtain and bs.pick(seed + 3, 10) < 6:
        cm = C["curtain"][bs.pick(seed + 5, 2)]
        fbox(p, F, s0 + fw, s1 - fw, t1 - fw - 0.32, t1 - fw, d0 + 0.005, d0 + 0.03, cm)
        side = s0 + fw if bs.pick(seed + 9, 2) else s1 - fw - 0.28
        fbox(p, F, side, side + 0.28, t0 + fw, t1 - fw - 0.32, d0 + 0.005, d0 + 0.03, cm)
    if sill:
        fbox(p, F, s0 - 0.08, s1 + 0.08, t0 - 0.09, t0, -0.02, 0.1, C["band"])


def flowers(p, x0, x1, y, z, C, seed):
    """花の箱(素焼きの色)+ 上に葉と花のかたまり。x0..x1 の幅・y は箱の底・z は箱の前後のまん中"""
    fbox_xyz(p, x0, y, z - 0.13, x1, y + 0.26, z + 0.13, C["pot"])
    n = max(3, int((x1 - x0) / 0.32))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        bs_r = 0.15 + 0.04 * (bs.pick(seed + i, 3))
        blob(p, (x, y + 0.33, z), (bs_r, bs_r * 0.8, 0.15), C["leaf"], seg=7, rings=4)
        fl = C["flower"][bs.pick(seed + i * 7, 3)]
        blob(p, (x + 0.05, y + 0.44, z + 0.07), (0.08, 0.07, 0.08), fl, seg=6, rings=3)


def fbox_xyz(p, x0, y0, z0, x1, y1, z1, m):
    bs.box(p, x0, y0, z0, x1, y1, z1, m)


def railing(p, a, b, y, C, step=0.13):
    """手すり: 上の笠木・下の横棒・柱1本ずつ。a→b は three の床の上の2点(x, z)"""
    a, b = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    L = (b - a).length
    u = (b - a) / L
    F = bs.Face((a.x, 0, a.z), tuple(u), tuple(UP.cross(u)))
    fbox(p, F, -0.03, L + 0.03, y + 1.04, y + 1.12, -0.05, 0.05, C["rail"])
    fbox(p, F, 0, L, y + 0.12, y + 0.17, -0.02, 0.02, C["rail"])
    k = max(2, int(L / step))
    for i in range(k + 1):
        s = L * i / k
        fbox(p, F, s - 0.018, s + 0.018, y + 0.02, y + 1.04, -0.018, 0.018, C["rail"])


# ---------------------------------------------------------------- マンション

def build_mansion(name="mansionK", W=19.4, D=13.0):
    GF, FL, NF = 4.2, 3.1, 8
    TOP = GF + FL * NF  # 29.0
    C = palette()
    p = bs.Part(name)
    hw, hd = W / 2, D / 2
    front = bs.Face((-hw, 0, hd), (1, 0, 0), (0, 0, 1))
    back = bs.Face((hw, 0, -hd), (-1, 0, 0), (0, 0, -1))
    left = bs.Face((-hw, 0, -hd), (0, 0, 1), (-1, 0, 0))
    right = bs.Face((hw, 0, hd), (0, 0, -1), (1, 0, 0))

    # ---- 正面の1階: 石の壁・玄関(深いへこみ+ガラスの2枚戸)・両わきの店の窓(枠+日よけ)
    bays = [W * 0.25, W * 0.75]
    door = (hw - 1.3, 0.0, hw + 1.3, 2.9)
    shops = [(bc - 2.0, 0.7, bc + 2.0, 3.0) for bc in bays]
    bs.wall(p, front, 0, W, 0, GF, [door] + shops, C["stone"], 2.0)
    C["wall_side"] = C["stone"]
    bs.opening(p, front, door, 1.4, C["stone"], C["glass"][2], 2.0)
    dd = -1.4
    for s0, s1 in ((door[0], hw), (hw, door[2])):  # 2枚戸の枠と取っ手
        fbox(p, front, s0, s0 + 0.09, 0, 2.9, dd, dd + 0.1, C["frame"])
        fbox(p, front, s1 - 0.09, s1, 0, 2.9, dd, dd + 0.1, C["frame"])
        fbox(p, front, s0, s1, 2.81, 2.9, dd, dd + 0.1, C["frame"])
        fbox(p, front, s0, s1, 0, 0.12, dd, dd + 0.1, C["frame"])
    for hx in (hw - 0.25, hw + 0.21):
        fbox(p, front, hx, hx + 0.04, 0.9, 1.5, dd + 0.1, dd + 0.16, C["pipe"])
    fbox(p, front, door[0] - 0.3, door[2] + 0.3, -0.02, 0.12, -1.4, 0.6, C["stone"])  # 玄関の段
    for k, h in enumerate(shops):
        window(p, front, h, 0.35, C, 900 + k, curtain=False)
        s0, t0, s1, t1 = h
        x0, x1 = -hw + s0 - 0.15, -hw + s1 + 0.15
        # 日よけ: 壁から前へ下がる板(上と下の面+前の垂れ)
        ya, yb, zb = t1 + 0.55, t1 + 0.1, hd + 1.1
        p.poly([(x0, ya, hd), (x1, ya, hd), (x1, yb, zb), (x0, yb, zb)], C["awning"], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 1, 0.8))
        p.poly([(x0, ya - 0.05, hd), (x1, ya - 0.05, hd), (x1, yb - 0.05, zb), (x0, yb - 0.05, zb)], C["awning"], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, -1, -0.8))
        bs.box(p, x0, yb - 0.3, zb - 0.03, x1, yb, zb + 0.01, C["awning"])
        for sx in (x0, x1 - 0.04):
            p.poly([(sx, ya, hd), (sx, yb, zb), (sx, yb - 0.05, zb), (sx, ya - 0.05, hd)], C["awning"], [(0, 0), (1, 0), (1, 1), (0, 1)], (-1 if sx == x0 else 1, 0, 0))
        # 店の前の植え込み
        flowers(p, x0 + 0.4, x1 - 0.4, 0.0, hd + 0.35, C, 70 + k * 13)

    # ---- 2階から上: ベランダの掃き出し窓(左右2列 × 2枚)
    C["wall_side"] = C["wall"]
    up_holes = []
    for fi in range(NF):
        y = GF + FL * fi
        for bi, bc in enumerate(bays):
            for k, dx in enumerate((-1.75, 1.75)):
                up_holes.append(((bc + dx - 0.75, y + 0.1, bc + dx + 0.75, y + 2.35), fi * 10 + bi * 2 + k))
    bs.wall(p, front, 0, W, GF, TOP, [h for h, _ in up_holes], C["wall"], 3.0)
    for h, seed in up_holes:
        window(p, front, h, 0.3, C, seed, sill=False)

    # ベランダ: 床(1.3m 張り出す)・手すり(柱1本ずつ)・花の箱・室外機・仕切り
    BD = 1.3
    for fi in range(NF):
        y = GF + FL * fi
        for bi, bc in enumerate(bays):
            x0, x1 = -hw + bc - 4.0, -hw + bc + 4.0
            bs.box(p, x0, y - 0.24, hd, x1, y + 0.02, hd + BD, C["band"])
            railing(p, (x0 + 0.06, hd + BD - 0.06), (x1 - 0.06, hd + BD - 0.06), y, C)
            railing(p, (x0 + 0.06, hd + 0.02), (x0 + 0.06, hd + BD - 0.06), y, C)
            railing(p, (x1 - 0.06, hd + 0.02), (x1 - 0.06, hd + BD - 0.06), y, C)
            seed = fi * 7 + bi * 3
            fx = -hw + bc + (-2.6 if bs.pick(seed, 2) else 0.9)
            flowers(p, fx, fx + 1.7, y + 0.78, hd + BD + 0.2, C, seed)
            ax = -hw + bc + (2.4 if bs.pick(seed + 1, 2) else -3.6)  # 室外機(白い箱+黒い丸窓)
            bs.box(p, ax, y + 0.02, hd + 0.12, ax + 0.8, y + 0.62, hd + 0.42, C["ac"])
            blob(p, (ax + 0.4, y + 0.32, hd + 0.43), (0.2, 0.2, 0.012), C["dark"], seg=12, rings=2)
    # 列のあいだの柱(壁より前へ)
    bs.box(p, -0.5, GF, hd, 0.5, TOP, hd + 0.35, C["band"], skip=("-z",))

    # ---- 横と裏: 各階の窓(枠・桟・窓台・カーテン)。1階は石
    for F, L, n_win, sd in ((left, D, 3, 100), (right, D, 3, 200), (back, W, 4, 300)):
        gh = []
        if F is back:
            gh = [(L * (i + 0.5) / 4 - 0.9, 1.0, L * (i + 0.5) / 4 + 0.9, 2.8) for i in range(4)]
        bs.wall(p, F, 0, L, 0, GF, gh, C["stone"], 2.0)
        C["wall_side"] = C["stone"]
        for k, h in enumerate(gh):
            window(p, F, h, 0.3, C, sd + 500 + k)
        hs = []
        for fi in range(NF):
            y = GF + FL * fi
            for i in range(n_win):
                c = L * (i + 0.5) / n_win
                hs.append(((c - 0.65, y + 0.85, c + 0.65, y + 2.45), sd + fi * 10 + i))
        bs.wall(p, F, 0, L, GF, TOP, [h for h, _ in hs], C["wall"], 3.0)
        C["wall_side"] = C["wall"]
        for h, seed in hs:
            window(p, F, h, 0.25, C, seed)
        # 雨どい(裏の角の近く・上から下まで)
        q = F.P(L - 0.45, 0, 0.12)
        cyl(p, (q[0], 0, q[2]), 0.07, TOP + 0.2, C["pipe"], seg=8)

    # ---- 階ごとの帯・1階の上の太い帯・上の軒
    for fi in range(1, NF):
        y = GF + FL * fi
        bs.box(p, -hw - 0.12, y - 0.26, -hd - 0.12, hw + 0.12, y - 0.02, hd + 0.12, C["band"])
    bs.box(p, -hw - 0.2, GF - 0.45, -hd - 0.2, hw + 0.2, GF, hd + 0.2, C["band"])
    bs.box(p, -hw - 0.4, TOP, -hd - 0.4, hw + 0.4, TOP + 0.3, hd + 0.4, C["band"])
    bs.box(p, -hw - 0.25, TOP + 0.3, -hd - 0.25, hw + 0.25, TOP + 0.45, hd + 0.25, C["band"])
    # 屋上: 立ち上がり・床・小屋(戸つき)・水槽・室外機
    yT, yP = TOP + 0.45, TOP + 1.3
    t = 0.3
    for (a, b, c, d) in ((-hw, -hd, hw, -hd + t), (-hw, hd - t, hw, hd), (-hw, -hd + t, -hw + t, hd - t), (hw - t, -hd + t, hw, hd - t)):
        bs.box(p, a, yT, b, c, yP, d, C["band"], skip=("-y",))
    p.poly([(-hw + t, yT, hd - t), (hw - t, yT, hd - t), (hw - t, yT, -hd + t), (-hw + t, yT, -hd + t)], C["roof"],
           [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 1, 0))
    bs.box(p, -2.6, yT, -hd + 1.2, 2.6, yT + 2.8, -hd + 4.6, C["wall"], skip=("-y",))
    bs.box(p, -2.8, yT + 2.8, -hd + 1.0, 2.8, yT + 3.05, -hd + 4.8, C["band"])
    bs.box(p, -0.5, yT, -hd + 4.6, 0.5, yT + 2.1, -hd + 4.66, C["door"])
    cyl(p, (5.5, yT, -hd + 3.0), 1.0, 2.2, C["ac"], seg=16)
    for k in range(3):
        ax = -7.5 + k * 1.4
        bs.box(p, ax, yT, -hd + 1.5, ax + 1.0, yT + 0.75, -hd + 2.2, C["ac"], skip=("-y",))
        blob(p, (ax + 0.5, yT + 0.37, -hd + 2.21), (0.25, 0.25, 0.012), C["dark"], seg=12, rings=2)
    # 玄関のひさし(白い板+細い柱2本)
    bs.box(p, -2.4, 3.05, hd, 2.4, 3.3, hd + 1.8, C["band"], skip=("-z",))
    for sx in (-2.2, 2.05):
        bs.box(p, sx, 0.1, hd + 1.55, sx + 0.15, 3.05, hd + 1.7, C["rail"])
    ob = p.obj()
    print("INFO mansionK faces", len(ob.data.polygons), "size", tuple(round(v, 2) for v in ob.dimensions))
    return ob


# ---------------------------------------------------------------- 車(部品を形で作り、最後に1つへ)

def _link(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def hexa(name, lo, hi, mat, bevel=0.0, seg=3):
    """8つの角を three の座標で渡す箱。lo = 下の4点・hi = 上の4点([左前, 右前, 右後, 左後] の順)"""
    bm = bmesh.new()
    vs = [bm.verts.new(T3(*q)) for q in list(lo) + list(hi)]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(name, bm, mat)
    if bevel > 0:
        b = ob.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = seg
        b.limit_method = "NONE"
    return ob


def cbox(name, c, size, mat, bevel=0.0, seg=3):
    """まん中 c・大きさ size(three の座標)の箱"""
    x, y, z = c
    a, b, d = size[0] / 2, size[1] / 2, size[2] / 2
    lo = [(x - a, y - b, z + d), (x + a, y - b, z + d), (x + a, y - b, z - d), (x - a, y - b, z - d)]
    hi = [(x - a, y + b, z + d), (x + a, y + b, z + d), (x + a, y + b, z - d), (x - a, y + b, z - d)]
    return hexa(name, lo, hi, mat, bevel, seg)


def wheel_cyl(name, c, r, w, mat, seg=24, bevel=0.0):
    """横を向いた筒(タイヤ・ホイール)。c = まん中(three)・w = 幅(x の向き)"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=w,
                          matrix=Matrix.Translation(T3(*c)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    ob = _link(name, bm, mat)
    if bevel > 0:
        b = ob.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
    return ob


def ball(name, c, r, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0,
                              matrix=Matrix.Translation(T3(*c)) @ Matrix.Diagonal((r[0], r[2], r[1], 1)))
    return _link(name, bm, mat)


def lerp(a, b, t):
    return a + (b - a) * t


# 車8台。形は車の横から見た下絵から読んだ。
# z は前が +(hl = 長さの半分)。f0/f1 = 前の窓の下/上の位置・r0/r1 = 後ろの窓の下/上の位置・belt = 車体の下半分の上の高さ(前/後ろ)
# roof = 屋根の高さ・panes = 横の窓の数・WZ = タイヤの前後の位置・WR = タイヤの半径・cabin = 上半分の色(2色の車)
CAR_SPECS = {
    "carK": dict(L=3.6, W=2.1, body=(0.96, 0.80, 0.28), sign=True),  # タクシー(黄)
    "car2K": dict(L=4.4, W=2.1, body=(0.40, 0.60, 0.60), belt=(0.95, 1.05), roof=1.72,
                  f0=0.6, f1=-0.1, r0=-1.35, r1=-1.05, WZ=1.42),  # セダン(青緑・後ろにトランク)
    "car3K": dict(L=3.9, W=2.1, body=(0.94, 0.47, 0.42), belt=(1.0, 1.15), roof=1.86,
                  f0=0.75, f1=0.0, r0=-1.85, r1=-1.6, WZ=1.25),  # ハッチバック(さんご色)
    "car4K": dict(L=4.4, W=2.15, body=(0.94, 0.92, 0.87), belt=(1.0, 1.1), roof=2.12,
                  f0=1.3, f1=0.6, r0=-2.15, r1=-2.08, WZ=1.45, panes=3, bev_hi=0.2),  # ミニバン(白)
    "car5K": dict(L=3.4, W=2.0, body=(0.66, 0.80, 0.91), belt=(0.95, 1.0), roof=1.85,
                  f0=0.45, f1=-0.15, r0=-1.45, r1=-1.05, WZ=1.1, WR=0.4, bev_lo=0.3, bev_hi=0.3),  # 丸い車(水色)
    "car6K": dict(L=4.3, W=2.15, body=(0.96, 0.86, 0.62), cabin=(0.97, 0.94, 0.85), belt=(1.05, 1.05), roof=2.2,
                  f0=1.95, f1=1.8, r0=-2.12, r1=-2.05, WZ=1.4, panes=4, bev_hi=0.25),  # ワゴンバス(クリーム・屋根は白)
    "car7K": dict(L=4.4, W=2.15, body=(0.22, 0.27, 0.47), belt=(1.1, 1.2), roof=2.0,
                  f0=0.85, f1=0.15, r0=-2.1, r1=-2.0, WZ=1.4, WR=0.46, rack=True, clad=(0.42, 0.42, 0.45)),  # SUV(紺)
    "car8K": dict(L=2.7, W=1.9, body=(0.89, 0.32, 0.29), cabin=(0.96, 0.90, 0.78), belt=(0.95, 1.1), roof=1.85,
                  f0=0.95, f1=0.35, r0=-1.3, r1=-1.25, WZ=0.85, WR=0.38, panes=1, bev_lo=0.25, bev_hi=0.25),  # 2人乗り(赤)
}


def build_car(name="carK", L=3.6, W=2.1, body=(0.96, 0.80, 0.28), belt=(1.02, 1.14), roof=1.86,
              f0=0.55, f1=-0.05, r0=-1.55, r1=-1.42, WZ=1.15, WR=0.42, panes=2, bev_lo=0.18, bev_hi=0.14,
              cabin=None, sign=False, rack=False, clad=None):
    """丸い小さな車。形は CAR_SPECS の数字で変えられる"""
    m_body = paint(f"{name}_body", body, rough=0.35)
    m_cab = paint(f"{name}_cabin", cabin, rough=0.35) if cabin else m_body
    m_dark = paint("car_dark", (0.16, 0.16, 0.18), rough=0.7)
    m_glass = paint("car_glass", (0.26, 0.36, 0.46), rough=0.08)
    m_gray = paint("car_gray", (0.86, 0.86, 0.84), rough=0.4)
    m_red = paint("car_red", (0.88, 0.22, 0.22), rough=0.3, emit=0.3)
    m_lamp = paint("car_lamp", (1.0, 0.97, 0.86), rough=0.2, emit=0.8)
    m_white = paint("car_white", (0.98, 0.98, 0.97), rough=0.5)
    m_trim = paint(f"{name}_clad", clad, rough=0.7) if clad else m_gray
    hl, hw = L / 2, W / 2
    WX, WT = hw - 0.2, 0.32  # タイヤの横の位置・幅
    bf, br = belt
    parts = []
    # 車体の下半分(前へ少し下がるボンネット)
    lo = [(-hw, 0.30, hl), (hw, 0.30, hl), (hw, 0.30, -hl), (-hw, 0.30, -hl)]
    hi = [(-hw, bf, hl), (hw, bf, hl), (hw, br, -hl), (-hw, br, -hl)]
    bodyo = hexa(f"{name}_lower", lo, hi, m_body, bevel=bev_lo, seg=4)
    # タイヤの所をくり抜く(くり抜いた内側は暗い色)
    bm = bmesh.new()
    for z in (WZ, -WZ):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=WR + 0.09, radius2=WR + 0.09, depth=W + 0.6,
                              matrix=Matrix.Translation(T3(0, WR, z)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    cutter = _link(f"{name}_cut", bm, m_dark)
    cutter.hide_render = True
    bo = bodyo.modifiers.new("arch", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = cutter
    bo.solver = "EXACT"
    try:
        bo.material_mode = "TRANSFER"
    except Exception:
        pass
    parts.append(bodyo)
    # 窓のある上半分(前へ寝た窓・上がすぼまる)
    zf0, zr0, zf1, zr1 = f0, r0, f1, r1
    xb, xt, yb, yt = hw - 0.07, hw - 0.25, min(bf, br) - 0.02, roof
    lo = [(-xb, yb, zf0), (xb, yb, zf0), (xb, yb, zr0), (-xb, yb, zr0)]
    hi = [(-xt, yt, zf1), (xt, yt, zf1), (xt, yt, zr1), (-xt, yt, zr1)]
    parts.append(hexa(f"{name}_cabin", lo, hi, m_cab, bevel=bev_hi, seg=4))
    # 窓ガラス(上半分の面より少し外。横は前後2枚・前・後ろ)
    gp = bs.Part(f"{name}_glass")

    def side_pt(sx, t, which, inset):
        y = lerp(yb, yt, t)
        x = sx * (lerp(xb, xt, t) + 0.012)
        z = lerp(zf0, zf1, t) - inset if which == "f" else lerp(zr0, zr1, t) + inset
        return (x, y, z)

    for sx in (-1, 1):
        t0, t1 = 0.22, 0.86
        pf0, pf1 = side_pt(sx, t0, "f", 0.18), side_pt(sx, t1, "f", 0.16)
        pr0, pr1 = side_pt(sx, t0, "r", 0.16), side_pt(sx, t1, "r", 0.14)
        for i in range(panes):  # 横の窓を panes 枚に分ける(間に 0.14 の柱)
            a, b = i / panes, (i + 1) / panes
            za0 = lerp(pf0[2], pr0[2], a) - (0.07 if i > 0 else 0)
            za1 = lerp(pf1[2], pr1[2], a) - (0.07 if i > 0 else 0)
            zb0 = lerp(pf0[2], pr0[2], b) + (0.07 if i < panes - 1 else 0)
            zb1 = lerp(pf1[2], pr1[2], b) + (0.07 if i < panes - 1 else 0)
            q = [(pf0[0], pf0[1], za0), (pf0[0], pf0[1], zb0), (pf1[0], pf1[1], zb1), (pf1[0], pf1[1], za1)]
            gp.poly(q, m_glass, [(0, 0), (1, 0), (1, 1), (0, 1)], (sx, 0.15, 0))
    for front_side, za, zb2, sgn in ((True, zf0, zf1, 1), (False, zr0, zr1, -1)):
        q = []
        for t, xs in ((0.2, -1), (0.2, 1), (0.84, 1), (0.84, -1)):
            y = lerp(yb, yt, t)
            x = xs * (lerp(xb, xt, t) - 0.2)
            z = lerp(za, zb2, t) + sgn * 0.015
            q.append((x, y, z))
        gp.poly(q, m_glass, [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0.5, sgn))
    parts.append(gp.obj())
    # バンパー(白っぽい灰)・前の網(暗い)・ナンバー(白)・前の灯り・後ろの赤い灯り
    for z in (hl - 0.02, -hl + 0.02):
        parts.append(cbox(f"{name}_bumper", (0, 0.42, z), (W - 0.1, 0.24, 0.22), m_trim, bevel=0.08))
        parts.append(cbox(f"{name}_plate", (0, 0.43, z + (0.12 if z > 0 else -0.12)), (0.56, 0.16, 0.03), m_white, bevel=0.01))
    parts.append(cbox(f"{name}_grille", (0, bf - 0.3, hl - 0.02), (0.8, 0.2, 0.1), m_dark, bevel=0.06))
    zd0, zd1 = zf0 - 0.15, zr0 + 0.15  # 扉のある所(前の窓の下から後ろの窓の下まで)
    for sx in (-1, 1):
        parts.append(ball(f"{name}_lamp", (sx * (hw - 0.42), bf - 0.2, hl - 0.06), (0.21, 0.17, 0.08), m_lamp))
        parts.append(cbox(f"{name}_tail", (sx * (hw - 0.22), br - 0.22, -hl + 0.03), (0.26, 0.24, 0.08), m_red, bevel=0.04))
        # ミラー・取っ手・扉の切れ目
        parts.append(cbox(f"{name}_mirror", (sx * hw, yb + 0.16, zf0 - 0.08), (0.2, 0.13, 0.22), m_cab, bevel=0.04))
        nd = 1 if panes == 1 else 2
        for k in range(nd):
            z = lerp(zd0, zd1, (k + 0.75) / nd)
            parts.append(cbox(f"{name}_handle", (sx * hw, yb - 0.26, z), (0.04, 0.05, 0.2), m_gray, bevel=0.015))
        if nd == 2:
            parts.append(cbox(f"{name}_seam", (sx * (hw - 0.005), yb - 0.33, lerp(zd0, zd1, 0.5)), (0.03, 0.34, 0.02), m_dark))
        if clad:  # 下の縁(SUV の灰色の張り出し)
            parts.append(cbox(f"{name}_skirt", (sx * (hw - 0.02), 0.42, 0), (0.08, 0.22, 2 * WZ - 2 * WR - 0.25), m_trim, bevel=0.03))
    if sign:  # タクシーの屋根の行灯
        zc = lerp(zf1, zr1, 0.4)
        parts.append(cbox(f"{name}_sign", (0, yt + 0.13, zc), (0.62, 0.24, 0.32), paint("car_sign", (1.0, 0.86, 0.45), rough=0.3, emit=0.25), bevel=0.05))
    if rack:  # SUV の屋根の荷台(左右の棒と足)
        for sx in (-1, 1):
            parts.append(cbox(f"{name}_rail", (sx * (xt - 0.18), yt + 0.12, lerp(zf1, zr1, 0.5)), (0.07, 0.06, (zf1 - zr1) * 0.85), m_dark, bevel=0.02))
            for t in (0.12, 0.88):
                parts.append(cbox(f"{name}_foot", (sx * (xt - 0.18), yt + 0.05, lerp(zf1, zr1, t)), (0.08, 0.12, 0.08), m_dark))
    for sx in (-1, 1):  # タイヤ(暗い)+ ホイール(灰)+ まん中の丸
        for z in (WZ, -WZ):
            parts.append(wheel_cyl(f"{name}_tire", (sx * WX, WR, z), WR, WT, m_dark, bevel=0.06))
            parts.append(wheel_cyl(f"{name}_rim", (sx * (WX + 0.02), WR, z), WR * 0.6, WT, m_gray, seg=16))
            parts.append(wheel_cyl(f"{name}_cap", (sx * (WX + 0.04), WR, z), WR * 0.18, WT, m_body, seg=12))
    # 1つにまとめる(角を丸めた形・くり抜きを確定してから)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception as e:
        print("INFO smooth fallback", repr(e))
        bpy.ops.object.shade_smooth()
    print("INFO", name, "faces", len(ob.data.polygons), "size", tuple(round(v, 2) for v in ob.dimensions))
    return ob


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_mansion()
    for cname, spec in CAR_SPECS.items():  # 車8台(carK は car1 のタクシー)
        build_car(cname, **spec)
    import build_kirin_city as kc  # 残りの建物7種(tower・brick・modern・cafe・bakery・townhouse・round)
    kc.setup(sys.modules[__name__])
    kc.build_all()
    import build_kirin_road as kr  # 夕方の道の道の建物8種(houseK・apartK・terraK・glassK・clockK・hotelK・floristK・coralK)
    kr.build_all(kc)


def export():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kirin.blend"))
    bpy.ops.object.select_all(action="SELECT")
    # Draco で形を圧縮(17.3MB が重くスマホの最初の読み込みが遅いため)。
    # サイトの useGLTF は Draco を既定で読む(解読部品は drei の既定の配信元 gstatic)。--no-draco で圧縮なし
    draco = "--no-draco" not in ARGV
    bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=False, export_apply=True,
                              export_draco_mesh_compression_enable=draco,
                              export_draco_mesh_compression_level=6,
                              export_draco_position_quantization=14,
                              export_draco_normal_quantization=10)
    print("EXPORT", GLB, os.path.getsize(GLB))


def render_views():
    """書き出しの後に写真を撮る(glb には入らない)。光は太陽1つ+空の明るさ"""
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.62, 0.74, 0.9, 1)
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=1)
    fl = bpy.context.active_object
    fl.scale = (400, 400, 1)
    fl.data.materials.append(paint("ground", (0.85, 0.84, 0.8)))
    # 車8台を横に並べる(carK は x=30。前は Blender の -y を向く)
    for i, cname in enumerate(CAR_SPECS):
        car = bpy.data.objects.get(cname)
        if car:
            car.location = (30 + i * 5.5, 40, 0)  # 建物の並び(y=0)の奥に置く
    # 7種を横に並べる(Blender の座標: x 右・y 奥・z 上。写真だけの並べ替えで glb には効かない)
    x = 0.0
    for n in ("townhouseK", "cafeK", "bakeryK", "brickK", "roundK", "modernK", "towerK"):
        ob = bpy.data.objects.get(n)
        if not ob:
            continue
        w = ob.dimensions.x
        ob.location = (60 + x + w / 2, 0, 0)
        x += w + 4
    row_mid = 60 + x / 2
    # 夕方の道の8種を奥(y=80)に並べる
    x2 = 0.0
    for n in ("floristK", "houseK", "apartK", "clockK", "terraK", "hotelK", "coralK", "glassK"):
        ob = bpy.data.objects.get(n)
        if not ob:
            continue
        w = ob.dimensions.x
        ob.location = (60 + x2 + w / 2, 80, 0)
        x2 += w + 4
    road_mid = 60 + x2 / 2
    views = {
        "row": (Vector((row_mid - 10, -95, 30)), Vector((row_mid, 0, 12)), 35),
        "low_close": (Vector((60 + 12, -22, 6)), Vector((60 + 14, 0, 4.5)), 30),
        "low_side": (Vector((60 + 36, -16, 5)), Vector((60 + 22, 2, 4)), 30),
        "tower_close": (Vector((row_mid + 26, -26, 22)), Vector((60 + x - 14, 0, 20)), 35),
        "mansion": (Vector((-22, -38, 18)), Vector((0, 0, 14)), 35),
        "mansion_close": (Vector((-9, -15, 13)), Vector((-3, -6, 12)), 30),
        "car_front": (Vector((30 + 4.5, 40 - 5.5, 2.2)), Vector((30, 40, 0.9)), 45),
        "car_back": (Vector((30 - 4.5, 40 + 5.5, 2.6)), Vector((30, 40, 0.9)), 45),
        "road_row": (Vector((road_mid - 10, 80 - 100, 30)), Vector((road_mid, 80, 12)), 35),
        "road_low": (Vector((60 + 14, 80 - 24, 5)), Vector((60 + 18, 80, 5)), 30),
        "road_mid": (Vector((60 + 46, 80 - 30, 10)), Vector((60 + 50, 80, 9)), 30),
        "cars_front": (Vector((49 - 30, 40 - 30, 8)), Vector((49, 40, 0.9)), 35),
        "cars_back": (Vector((49 + 30, 40 + 30, 8)), Vector((49, 40, 0.9)), 35),
        "cars_close": (Vector((30 + 5.5 * 4 - 7, 40 - 8, 3)), Vector((30 + 5.5 * 5, 40, 1.0)), 30),
    }
    for vname, (pos, target, lens) in views.items():
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        scene.render.filepath = os.path.join(OUT, f"view_{vname}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", vname)


if __name__ == "__main__":
    print("STEP build")
    build()
    print("STEP export")
    export()
    print("STEP render")
    render_views()

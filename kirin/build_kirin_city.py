# -*- coding: utf-8 -*-
r"""キリン方式の街の建物7種(tower・brick・modern・cafe・bakery・townhouse・round)。build_kirin.py の build() から呼ぶ。

7 種とも 4 面すべてに本物の窓(へこみ・枠・桟・窓台)を開け、
帯・柱・ひさし・手すり・花の箱・屋根の瓦の段まで形で作る。
部品はどれも「足もとのまん中が原点・正面は +Z(three の座標)」。
"""
import math

from mathutils import Vector

import kirin_core as bs

K = None  # build_kirin のモジュール(setup で受け取る。二重読み込みで絵の具が増えないように)
UP = Vector((0, 1, 0))


def setup(mod):
    global K
    K = mod


def fbox(*a):
    K.fbox(*a)


def paint(*a, **kw):
    return K.paint(*a, **kw)


# ---------------------------------------------------------------- 外まわり(角の丸い建物も同じ道具で)

def edges(W, D, R=0.0, seg=6):
    """外まわりの壁の面を、外から見て左から右へ回る順に。[(Face, 長さ, 札)]。札 = front / side / back / arc"""
    hw, hd = W / 2, D / 2
    pts = []  # (始点, 終点, 札)
    if R > 0:
        pts.append(((-hw + R, hd), (hw - R, hd), "front"))
        pts += _arc((hw - R, hd - R), R, 90, 0, seg)
        pts.append(((hw, hd - R), (hw, -hd), "side"))
        pts.append(((hw, -hd), (-hw, -hd), "back"))
        pts.append(((-hw, -hd), (-hw, hd - R), "side"))
        pts += _arc((-hw + R, hd - R), R, 180, 90, seg)
    else:
        pts = [((-hw, hd), (hw, hd), "front"), ((hw, hd), (hw, -hd), "side"),
               ((hw, -hd), (-hw, -hd), "back"), ((-hw, -hd), (-hw, hd), "side")]
    out = []
    for (sx, sz), (ex, ez), tag in pts:
        L = math.hypot(ex - sx, ez - sz)
        ux, uz = (ex - sx) / L, (ez - sz) / L
        out.append((bs.Face((sx, 0, sz), (ux, 0, uz), (-uz, 0, ux)), L, tag))
    return out


def _arc(c, R, a0, a1, seg):
    out = []
    for i in range(seg):
        t0, t1 = math.radians(a0 + (a1 - a0) * i / seg), math.radians(a0 + (a1 - a0) * (i + 1) / seg)
        out.append(((c[0] + R * math.cos(t0), c[1] + R * math.sin(t0)), (c[0] + R * math.cos(t1), c[1] + R * math.sin(t1)), "arc"))
    return out


def story(p, C, E, t0, t1, spec, wall, seed):
    """1つの階(t0..t1)を外まわり全部に。spec(札, 長さ, 何面目) → [(s0, s1, b0, b1, 種類)](b は t0 からの高さ)"""
    for k, (F, L, tag) in enumerate(E):
        hs = [(s0, t0 + b0, s1, t0 + b1, kind) for s0, s1, b0, b1, kind in spec(tag, L, k)]
        bs.wall(p, F, 0, L, t0, t1, [h[:4] for h in hs], wall, 3.0)
        C["wall_side"] = wall
        for j, h in enumerate(hs):
            fill(p, F, C, h[:4], h[4], seed + k * 37 + j * 7 + int(t0 * 13))


def fill(p, F, C, h, kind, seed):
    if kind == "win":
        K.window(p, F, h, 0.25, C, seed)
    elif kind == "winS":  # 窓 + よろい戸 + 花の箱
        K.window(p, F, h, 0.22, C, seed, sill=True)
        shutters(p, F, h, C)
        fflowers(p, F, h[0] - 0.1, h[2] + 0.1, h[1] - 0.1, C, seed)
    elif kind == "winF":  # 窓 + 花の箱
        K.window(p, F, h, 0.22, C, seed, sill=True)
        fflowers(p, F, h[0] - 0.1, h[2] + 0.1, h[1] - 0.1, C, seed)
    elif kind == "ribbon":
        ribbon(p, F, h, 0.3, C, seed)
    elif kind == "arcglass":  # 丸い角の窓(面いっぱい・桟なし)
        ribbon(p, F, h, 0.3, C, seed, step=99, ends=False)
    elif kind == "shop":
        shop(p, F, h, C, seed)
    elif kind == "bakery":
        shop(p, F, h, C, seed, bread=True)
    elif kind == "door":
        door2(p, F, h, C)
    elif kind == "doorW":
        door1(p, F, h, C)
    elif kind == "lattice":
        lattice(p, F, h, C)


# ---------------------------------------------------------------- 窓・戸・店の窓

def ribbon(p, F, h, depth, C, seed, step=1.25, ends=True):
    """横に長い帯の窓: へこみ + ガラス + 上下の枠 + 縦の桟(step ごと)+ ところどころカーテン + 窓台"""
    s0, t0, s1, t1 = h
    g = C["glass"][0 if bs.pick(seed, 10) < 6 else 1]
    bs.opening(p, F, h, depth, C["wall_side"], g, 3.0)
    d0, fw, ft = -depth, 0.07, 0.08
    fbox(p, F, s0, s1, t0, t0 + fw, d0, d0 + ft, C["frame"])
    fbox(p, F, s0, s1, t1 - fw, t1, d0, d0 + ft, C["frame"])
    n = max(1, round((s1 - s0) / step))
    for i in range(n + 1):
        if not ends and i in (0, n):
            continue
        s = s0 + (s1 - s0) * i / n
        fbox(p, F, max(s0, s - 0.04), min(s1, s + 0.04), t0 + fw, t1 - fw, d0, d0 + ft + 0.02, C["frame"])
    for i in range(n):
        if bs.pick(seed + i * 3, 10) < 3:
            cm = C["curtain"][bs.pick(seed + i, 2)]
            a = s0 + (s1 - s0) * i / n + 0.06
            fbox(p, F, a, a + min(0.5, (s1 - s0) / n * 0.45), t0 + fw, t1 - fw, d0 + 0.005, d0 + 0.03, cm)
    fbox(p, F, s0 - 0.06, s1 + 0.06, t0 - 0.08, t0, -0.02, 0.09, C["band"])


def shop(p, F, h, C, seed, bread=False):
    """1階の店の窓: 深いへこみ + 灯りのガラス + 太い枠と桟 + 中に下がった灯り(+ パンの棚)"""
    s0, t0, s1, t1 = h
    depth = 0.45
    bs.opening(p, F, h, depth, C["wall_side"], C["glass"][2], 3.0)
    d0, fw = -depth + 0.12, 0.09
    for a, b in ((s0, s0 + fw), (s1 - fw, s1)):
        fbox(p, F, a, b, t0, t1, d0, d0 + 0.1, C["frame2"])
    fbox(p, F, s0, s1, t0, t0 + 0.35, d0, d0 + 0.1, C["frame2"])  # 腰の板
    fbox(p, F, s0, s1, t1 - fw, t1, d0, d0 + 0.1, C["frame2"])
    n = max(1, round((s1 - s0) / 1.4))
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n
        fbox(p, F, s - 0.04, s + 0.04, t0 + 0.35, t1 - fw, d0, d0 + 0.1, C["frame2"])
    fbox(p, F, s0 + fw, s1 - fw, t1 - 0.7, t1 - 0.64, d0, d0 + 0.08, C["frame2"])  # 上の欄間の桟
    for i in range(n):  # 下がった灯り
        s = s0 + (s1 - s0) * (i + 0.5) / n
        fbox(p, F, s - 0.01, s + 0.01, t1 - 1.2, t1 - 0.05, -depth + 0.02, -depth + 0.04, C["dark"])
        K.blob(p, F.P(s, t1 - 1.3, -depth + 0.03), (0.16, 0.12, 0.16), C["lamp"], seg=8, rings=3)
    if bread:  # 棚2段 + 丸いパン
        for k, tt in enumerate((t0 + 0.55, t0 + 1.15)):
            fbox(p, F, s0 + 0.15, s1 - 0.15, tt - 0.05, tt, -depth + 0.02, -depth + 0.35, C["door"])
            m = int((s1 - s0) / 0.36)
            for i in range(m):
                s = s0 + 0.3 + i * (s1 - s0 - 0.6) / max(1, m - 1)
                K.blob(p, F.P(s, tt + 0.08, -depth + 0.2), (0.14, 0.09, 0.11), C["bread"][bs.pick(seed + i + k * 5, 2)], seg=7, rings=3)
    fbox(p, F, s0 - 0.1, s1 + 0.1, t0 - 0.1, t0, -0.02, 0.12, C["band"])


def door2(p, F, h, C):
    """ガラスの2枚戸: 深いへこみ + 枠 + 取っ手 + 段"""
    s0, t0, s1, t1 = h
    depth = 0.9
    bs.opening(p, F, h, depth, C["wall_side"], C["glass"][2], 2.0)
    dd, mid = -depth, (s0 + s1) / 2
    for a, b in ((s0, mid), (mid, s1)):
        fbox(p, F, a, a + 0.08, t0, t1, dd, dd + 0.1, C["frame2"])
        fbox(p, F, b - 0.08, b, t0, t1, dd, dd + 0.1, C["frame2"])
        fbox(p, F, a, b, t1 - 0.09, t1, dd, dd + 0.1, C["frame2"])
        fbox(p, F, a, b, t0, t0 + 0.12, dd, dd + 0.1, C["frame2"])
    for hx in (mid - 0.2, mid + 0.16):
        fbox(p, F, hx, hx + 0.04, t0 + 0.9, t0 + 1.5, dd + 0.1, dd + 0.16, C["pipe"])
    fbox(p, F, s0 - 0.25, s1 + 0.25, t0 - 0.02, t0 + 0.12, -depth, 0.45, C["stone"])


def door1(p, F, h, C):
    """1枚の色の戸: へこみ + 板の戸(上にガラス)+ 取っ手"""
    s0, t0, s1, t1 = h
    depth = 0.3
    bs.opening(p, F, h, depth, C["wall_side"], C["doorc"], 2.0)
    dd = -depth
    fbox(p, F, s0 + 0.12, s1 - 0.12, t1 - 0.9, t1 - 0.15, dd, dd + 0.03, C["glass"][2])
    fbox(p, F, s0 + 0.12, s1 - 0.12, t0 + 0.3, t1 - 1.05, dd, dd + 0.04, C["doorc"])  # 腰の板の盛り上がり
    fbox(p, F, s1 - 0.28, s1 - 0.2, t0 + 0.95, t0 + 1.05, dd, dd + 0.1, C["pipe"])
    fbox(p, F, s0 - 0.12, s1 + 0.12, t1, t1 + 0.14, -0.02, 0.1, C["band"])
    fbox(p, F, s0 - 0.15, s1 + 0.15, t0 - 0.02, t0 + 0.1, -depth, 0.35, C["stone"])


def lattice(p, F, h, C):
    """和の格子窓: へこみ + 灯りの障子 + 縦の木の格子"""
    s0, t0, s1, t1 = h
    bs.opening(p, F, h, 0.2, C["wall_side"], C["glass"][2], 2.0)
    fbox(p, F, s0, s1, t0, t0 + 0.07, -0.2, 0.02, C["wood"])
    fbox(p, F, s0, s1, t1 - 0.07, t1, -0.2, 0.02, C["wood"])
    n = max(3, int((s1 - s0) / 0.12))
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        fbox(p, F, s - 0.022, s + 0.022, t0, t1, -0.06, 0.0, C["lat"])


def shutters(p, F, h, C):
    """よろい戸(左右)。羽根板の段まで形で"""
    s0, t0, s1, t1 = h
    w = (s1 - s0) * 0.45
    for a, b in ((s0 - w - 0.05, s0 - 0.05), (s1 + 0.05, s1 + w + 0.05)):
        fbox(p, F, a, b, t0, t1, 0.0, 0.05, C["shutter"])
        n = int((t1 - t0) / 0.14)
        for i in range(1, n):
            t = t0 + (t1 - t0) * i / n
            fbox(p, F, a + 0.05, b - 0.05, t - 0.025, t + 0.02, 0.05, 0.08, C["shutter"])


def fflowers(p, F, s0, s1, t, C, seed):
    """壁の面の花の箱(素焼き)+ 葉と花のかたまり。t は箱の底"""
    fbox(p, F, s0, s1, t - 0.24, t, 0.02, 0.3, C["pot"])
    n = max(3, int((s1 - s0) / 0.3))
    for i in range(n):
        s = s0 + (i + 0.5) * (s1 - s0) / n
        r = 0.14 + 0.03 * bs.pick(seed + i, 3)
        K.blob(p, F.P(s, t + 0.06, 0.17), (r, r * 0.8, 0.14), C["leaf"], seg=7, rings=4)
        K.blob(p, F.P(s + 0.04, t + 0.17, 0.25), (0.08, 0.07, 0.08), C["flower"][bs.pick(seed + i * 7, 3)], seg=6, rings=3)


# ---------------------------------------------------------------- 帯・柱・屋上・屋根

def bands(p, E, y0, y1, out, m):
    """外まわりをぐるりと回る帯(張り出し out)"""
    for F, L, tag in E:
        ext = 0.03 if tag == "arc" else out
        fbox(p, F, -ext, L + ext, y0, y1, -0.01, out, m)


def flat_top(p, E, y, C, m_par, h=0.85):
    """軒の帯 + 立ち上がり(笠木つき)+ 屋上の床"""
    bands(p, E, y, y + 0.3, 0.32, C["band"])
    for F, L, tag in E:
        e = 0.03 if tag == "arc" else 0.05
        fbox(p, F, -e, L + e, y + 0.3, y + 0.3 + h, -0.28, 0.02, m_par)
    bands(p, E, y + 0.3 + h, y + 0.42 + h, 0.08, C["band"])
    p.poly([F.P(0, y + 0.3) for F, L, tag in E], C["roof"], [(0, 0)] * len(E), (0, 1, 0))


def penthouse(p, x0, z0, x1, z1, y, h, C, m):
    """屋上の小屋(戸つき)"""
    bs.box(p, x0, y, z0, x1, y + h, z1, m, skip=("-y",))
    bs.box(p, x0 - 0.2, y + h, z0 - 0.2, x1 + 0.2, y + h + 0.22, z1 + 0.2, C["band"])
    cx = (x0 + x1) / 2
    bs.box(p, cx - 0.45, y, z1, cx + 0.45, y + 2.0, z1 + 0.06, C["door"])


def roof_units(p, x, z, y, C, n=2):
    """屋上の室外機(白い箱 + 黒い丸窓)"""
    for k in range(n):
        ax = x + k * 1.3
        bs.box(p, ax, y, z, ax + 1.0, y + 0.75, z + 0.7, C["ac"], skip=("-y",))
        K.blob(p, (ax + 0.5, y + 0.37, z + 0.71), (0.25, 0.25, 0.012), C["dark"], seg=12, rings=2)


def pilasters(p, F, ss, t0, t1, w, out, m):
    for s in ss:
        fbox(p, F, s - w / 2, s + w / 2, t0, t1, -0.01, out, m)


def slope(p, F, s0, s1, a, b, n, m, ribs=0.0, th=0.08):
    """瓦の屋根の片面: a = (d, t) 棟の側・b = (d, t) 軒の側。n 段の瓦の段(下の端が少し厚い)+ ribs ごとの縦の筋"""
    vd, vt = b[0] - a[0], b[1] - a[1]
    nn = tuple(F.n * (-vt) + UP * vd)
    q = lambda k: (a[0] + vd * k / n, a[1] + vt * k / n)  # noqa: E731
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for k in range(n):
        (da, ta), (db, tb) = q(k), q(k + 1)
        p.poly([F.P(s0, tb + th + 0.06, db), F.P(s1, tb + th + 0.06, db), F.P(s1, ta + th, da), F.P(s0, ta + th, da)], m, sq, nn)
        p.poly([F.P(s0, tb, db), F.P(s1, tb, db), F.P(s1, tb + th + 0.06, db), F.P(s0, tb + th + 0.06, db)], m, sq, tuple(F.n))
        for s, nrm in ((s0, -F.u), (s1, F.u)):
            p.poly([F.P(s, ta, da), F.P(s, tb, db), F.P(s, tb + th + 0.06, db), F.P(s, ta + th, da)], m, sq, tuple(nrm))
    p.poly([F.P(s0, a[1], a[0]), F.P(s1, a[1], a[0]), F.P(s1, b[1], b[0]), F.P(s0, b[1], b[0])], m, sq, tuple(-Vector(nn)))
    if ribs > 0:  # 縦の筋(丸瓦の列)
        k = int((s1 - s0) / ribs)
        lift = 0.07
        for i in range(1, k):
            s = s0 + (s1 - s0) * i / k
            A, B = (a[0], a[1] + th + 0.06), (b[0], b[1] + th + 0.06 + 0.02)
            for sa, sb, nrm in ((s - 0.05, s + 0.05, nn), (s - 0.05, s - 0.05, tuple(-F.u)), (s + 0.05, s + 0.05, tuple(F.u))):
                if sa == sb:
                    p.poly([F.P(sa, A[1], A[0]), F.P(sa, B[1], B[0]), F.P(sa, B[1] + lift, B[0]), F.P(sa, A[1] + lift, A[0])], m, sq, nrm)
                else:
                    p.poly([F.P(sa, B[1] + lift, B[0]), F.P(sb, B[1] + lift, B[0]), F.P(sb, A[1] + lift, A[0]), F.P(sa, A[1] + lift, A[0])], m, sq, nrm)


def gable(p, W, D, y_e, y_r, ov, C, m_roof, m_gable, along="x", n=9, ribs=0.3):
    """切妻の屋根。along = 棟の向き(x = 正面と平行・z = 正面へ向かう)。妻の三角の壁も作る"""
    E = edges(W, D)
    if along == "x":
        slopes, tris, half, ridge = (E[0], E[2]), (E[1], E[3]), D / 2, (W, 0)
    else:
        slopes, tris, half, ridge = (E[1], E[3]), (E[0], E[2]), W / 2, (0, D)
    k = (y_r - y_e) / half
    for F, L, tag in slopes:
        slope(p, F, -ov, L + ov, (-half, y_r), (ov, y_e - ov * k), n, m_roof, ribs=ribs)
    for F, L, tag in tris:
        p.poly([F.P(0, y_e), F.P(L, y_e), F.P(L / 2, y_r)], m_gable, [(0, 0), (1, 0), (0.5, 1)], tuple(F.n))
    t = y_r + 0.14
    if along == "x":
        bs.box(p, -W / 2 - ov, t - 0.1, -0.16, W / 2 + ov, t + 0.14, 0.16, m_roof)
    else:
        bs.box(p, -0.16, t - 0.1, -D / 2 - ov, 0.16, t + 0.14, D / 2 + ov, m_roof)


def tree_pot(p, x, z, C, h=2.2):
    """鉢の木: 素焼きの鉢 + 幹 + 葉のかたまり3つ"""
    bs.box(p, x - 0.4, 0, z - 0.4, x + 0.4, 0.6, z + 0.4, C["stone"])
    K.cyl(p, (x, 0.6, z), 0.06, h - 0.9, C["door"], seg=6)
    for dx, dy, r in ((0, h - 0.1, 0.55), (-0.3, h - 0.45, 0.42), (0.32, h - 0.4, 0.4)):
        K.blob(p, (x + dx, dy, z + 0.05), (r, r * 0.85, r), C["leaf"], seg=8, rings=5)


def pot_plant(p, x, z, C):
    K.cyl(p, (x, 0, z), 0.28, 0.5, C["pot"], seg=10)
    K.blob(p, (x, 0.75, z), (0.42, 0.4, 0.42), C["leaf"], seg=8, rings=5)


def near(L, k, s0, s1):
    """横の面で「正面に近い側」を同じ数で言う(右の面 k=1 は s=0 が正面側・左の面 k=3 は s=L が正面側)"""
    return (s0, s1) if k == 1 else (L - s1, L - s0)


def pal(**over):
    C = dict(K.palette())
    C.update(
        frame2=paint("k_frame_teal", (0.30, 0.50, 0.50), rough=0.5),
        lamp=paint("k_lamp", (1.0, 0.86, 0.56), rough=0.4, emit=2.0),
        bread=[paint("k_bread", (0.86, 0.58, 0.30)), paint("k_bread2", (0.76, 0.48, 0.24))],
        doorc=paint("k_door_teal", (0.30, 0.55, 0.55), rough=0.5),
        wood=paint("k_wood", (0.50, 0.34, 0.22), rough=0.7),
        lat=paint("k_lattice", (0.70, 0.50, 0.30), rough=0.7),
        shutter=paint("k_shutter", (0.36, 0.56, 0.50), rough=0.6),
        # 白い帯が多いと全体が灰色に見えたので、新しい建物の帯は少しクリームに(マンションの k_white は変えない)
        band=paint("k_band_cream", (0.97, 0.93, 0.85)),
        # 灰色に見える一番の原因は濃い青のガラスと濃い灰の枠だった → 元の絵の窓(明るい空色・夕焼け色)に寄せる
        glass=[paint("k_glass_sky2", (0.66, 0.82, 0.92), rough=0.12),
               paint("k_glass_sunset", (0.98, 0.84, 0.62), rough=0.15),
               paint("k_glass_lit", (1.0, 0.84, 0.55), rough=0.3, emit=0.6)],
        frame=paint("k_frame_soft", (0.66, 0.62, 0.58), rough=0.5),
    )
    C.update(over)
    return C


def bays(L, n, margin=1.0, gap=0.8):
    bw = (L - 2 * margin - (n - 1) * gap) / n
    return [(margin + i * (bw + gap), margin + i * (bw + gap) + bw) for i in range(n)]


def cols(L, n, w):
    return [(L * (i + 0.5) / n - w / 2, L * (i + 0.5) / n + w / 2) for i in range(n)]


def done(p, name):
    ob = p.obj()
    print("INFO", name, "faces", len(ob.data.polygons), "size", tuple(round(v, 2) for v in ob.dimensions))
    return ob


# ---------------------------------------------------------------- 建物7種

def build_tower(name="towerK", W=19.0, D=16.0):
    """2列目の高いビル(絵の左上)。各階に横長の窓の帯が3つ・間に柱・階ごとの帯・1階は石とガラスの戸"""
    GF, FL, NF = 4.0, 3.1, 11
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_tower", (0.95, 0.86, 0.72)))
    p = bs.Part(name)
    E = edges(W, D)

    def ground(tag, L, k):
        if tag == "front":
            return [(1.2, L / 2 - 2.4, 0.6, 3.1, "shop"), (L / 2 - 1.5, L / 2 + 1.5, 0, 3.0, "door"),
                    (L / 2 + 2.4, L - 1.2, 0.6, 3.1, "shop")]
        return [(s0, s1, 0.9, 2.9, "win") for s0, s1 in cols(L, 3, 1.8)]

    story(p, C, E, 0, GF, ground, C["stone"], 10)
    for fi in range(NF):
        y = GF + FL * fi
        story(p, C, E, y, y + FL, lambda tag, L, k: [(a, b, 0.75, 2.65, "ribbon") for a, b in bays(L, 3)], C["wall"], 100 + fi * 50)
    for F, L, tag in E:  # 窓の帯の間の柱・角の柱
        gaps = [(bays(L, 3)[i][1] + bays(L, 3)[i + 1][0]) / 2 for i in range(2)]
        pilasters(p, F, gaps, GF, TOP, 0.95, 0.2, C["band"])
        pilasters(p, F, (0.4, L - 0.4), GF, TOP, 0.8, 0.2, C["band"])
    for fi in range(1, NF):
        y = GF + FL * fi
        bands(p, E, y - 0.22, y + 0.02, 0.26, C["band"])
    bands(p, E, GF - 0.45, GF, 0.38, C["band"])
    flat_top(p, E, TOP, C, C["wall"])
    yR = TOP + 0.3
    penthouse(p, -3.0, -D / 2 + 1.5, 3.0, -D / 2 + 5.0, yR, 3.0, C, C["wall"])
    K.cyl(p, (5.5, yR, -D / 2 + 3.0), 1.1, 2.4, C["ac"], seg=16)
    roof_units(p, -8.0, 2.0, yR, C, 3)
    hw, hd = W / 2, D / 2
    bs.box(p, -2.3, 3.25, hd, 2.3, 3.5, hd + 1.6, C["band"], skip=("-z",))  # 玄関のひさし
    K.flowers(p, -hw + 1.4, -hw + 4.4, 0.0, hd + 0.4, C, 31)
    K.flowers(p, hw - 4.4, hw - 1.4, 0.0, hd + 0.4, C, 37)
    return done(p, name)


def build_brick(name="brickK", W=15.1, D=13.0):
    """レンガの中層ビル(絵の上の段 3つ目)。1階はカフェのガラス・上は4階・クリームの窓まわりと角の石"""
    GF, FL, NF = 4.6, 3.3, 4
    TOP = GF + FL * NF
    brick = paint("k_brick", (0.82, 0.50, 0.40))
    C = pal(wall=brick)
    p = bs.Part(name)
    E = edges(W, D)

    def ground(tag, L, k):
        if tag == "front":
            return [(0.8, L / 2 - 1.5, 0.4, 3.4, "shop"), (L / 2 - 1.1, L / 2 + 1.1, 0, 3.0, "door"),
                    (L / 2 + 1.5, L - 0.8, 0.4, 3.4, "shop")]
        if tag == "side":
            a, b = near(L, k, 1.0, 4.4)
            c, d = near(L, k, L - 3.2, L - 1.6)
            return [(a, b, 0.6, 3.2, "shop"), (c, d, 1.0, 2.9, "win")]
        return [(s0, s1, 1.0, 2.9, "win") for s0, s1 in cols(L, 4, 1.5)]

    story(p, C, E, 0, GF, ground, C["band"], 20)
    for fi in range(NF):
        y = GF + FL * fi
        story(p, C, E, y, y + FL, lambda tag, L, k: [(a, b, 0.8, 2.7, "win") for a, b in
                                                     cols(L, 3 if tag != "back" else 4, 2.8 if tag == "front" else 1.6)],
              brick, 200 + fi * 50)
        for F, L, tag in E:  # 窓の上のクリームのまぐさ
            for a, b in cols(L, 3 if tag != "back" else 4, 2.8 if tag == "front" else 1.6):
                fbox(p, F, a - 0.15, b + 0.15, y + 2.7, y + 2.95, -0.01, 0.08, C["band"])
    for F, L, tag in E:  # 角の石(互い違い)
        for i in range(int((TOP - GF) / 0.55)):
            t = GF + i * 0.55
            w = 0.8 if i % 2 == 0 else 0.5
            fbox(p, F, 0, w, t + 0.03, t + 0.5, -0.01, 0.05, C["band"])
            fbox(p, F, L - w, L, t + 0.03, t + 0.5, -0.01, 0.05, C["band"])
    bands(p, E, GF - 0.4, GF, 0.34, C["band"])
    flat_top(p, E, TOP, C, brick, h=0.6)
    hw, hd = W / 2, D / 2
    bs.box(p, -2.8, TOP + 0.9, hd - 0.3, 2.8, TOP + 1.9, hd + 0.02, brick)  # まん中の高い所
    bs.box(p, -3.0, TOP + 1.9, hd - 0.45, 3.0, TOP + 2.05, hd + 0.12, C["band"])
    penthouse(p, -1.8, -hd + 1.2, 1.8, -hd + 3.8, TOP + 0.3, 2.6, C, C["band"])
    roof_units(p, 2.8, -hd + 1.5, TOP + 0.3, C, 2)
    return done(p, name)


def build_modern(name="modernK", W=15.9, D=15.0):
    """白い中層ビル(絵の上の段 4つ目)。横長の窓(小・大・小)・階ごとの白い帯・玄関わきに鉢の木"""
    GF, FL, NF = 4.4, 2.9, 6
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_modern", (0.96, 0.89, 0.77)))
    p = bs.Part(name)
    E = edges(W, D)

    def ground(tag, L, k):
        if tag == "front":
            return [(0.9, L / 2 - 2.6, 0.5, 3.3, "shop"), (L / 2 - 1.4, L / 2 + 1.4, 0, 3.1, "door"),
                    (L / 2 + 2.6, L - 0.9, 0.5, 3.3, "shop")]
        return [(s0, s1, 0.9, 3.0, "win") for s0, s1 in cols(L, 3, 1.6)]

    def upper(tag, L, k):
        if tag == "front":
            return [(1.0, 2.8, 0.7, 2.35, "ribbon"), (4.0, L - 4.0, 0.7, 2.35, "ribbon"), (L - 2.8, L - 1.0, 0.7, 2.35, "ribbon")]
        return [(a, b, 0.7, 2.35, "ribbon") for a, b in bays(L, 2, 1.0, 1.4)]

    story(p, C, E, 0, GF, ground, C["stone"], 30)
    for fi in range(NF):
        y = GF + FL * fi
        story(p, C, E, y, y + FL, upper, C["wall"], 300 + fi * 50)
        bands(p, E, y - 0.2, y + 0.1, 0.3, C["band"])
    flat_top(p, E, TOP, C, C["wall"])
    hw, hd = W / 2, D / 2
    penthouse(p, -2.5, -hd + 1.5, 2.5, -hd + 4.5, TOP + 0.3, 2.8, C, C["wall"])
    roof_units(p, 3.2, -hd + 1.6, TOP + 0.3, C, 2)
    bs.box(p, -2.2, 3.5, hd, 2.2, 3.75, hd + 1.8, C["band"], skip=("-z",))
    tree_pot(p, -hw + 0.9, hd + 0.9, C)
    tree_pot(p, hw - 0.9, hd + 0.9, C)
    return done(p, name)


def build_cafe(name="cafeK", W=8.3, D=9.0):
    """カフェ(絵の中の段 1つ目)。赤白しまの日よけ・1階はガラスと緑の戸・2階はよろい戸と花の箱・赤い瓦の屋根・煙突"""
    G1, G2, YE, YR = 3.4, 6.3, 6.5, 9.0
    C = pal(wall=paint("k_wall_cafe", (0.97, 0.88, 0.74)), doorc=paint("k_door_green", (0.30, 0.52, 0.46), rough=0.5))
    white = paint("k_wall_white", (0.97, 0.92, 0.83))
    p = bs.Part(name)
    E = edges(W, D)

    def ground(tag, L, k):
        if tag == "front":
            return [(0.45, 3.05, 0.5, 2.9, "shop"), (3.45, 4.85, 0, 2.6, "doorW"), (5.25, 7.85, 0.5, 2.9, "shop")]
        if tag == "side":
            a, b = near(L, k, 0.8, 3.6)
            c, d = near(L, k, L - 2.6, L - 1.4)
            return [(a, b, 0.6, 2.8, "shop"), (c, d, 1.0, 2.6, "win")]
        return [(1.0, 2.2, 1.0, 2.6, "win"), (L - 2.4, L - 1.4, 0, 2.3, "doorW")]

    def upper(tag, L, k):
        if tag == "back":
            return [(a, b, 0.7, 2.2, "win") for a, b in cols(L, 2, 1.2)]
        return [(a, b, 0.7, 2.2, "winS") for a, b in cols(L, 2, 1.3)]

    story(p, C, E, 0, G1, ground, white, 40)
    story(p, C, E, G1, G2, upper, C["wall"], 400)
    bands(p, E, G1 - 0.12, G1 + 0.1, 0.16, C["band"])
    bands(p, E, G2, YE, 0.22, C["band"])
    gable(p, W, D, YE, YR, 0.55, C, paint("k_roof_terracotta", (0.86, 0.46, 0.34), rough=0.7), C["wall"], along="x", n=9)
    hw, hd = W / 2, D / 2
    bs.box(p, hw - 2.0, YE + 1.0, -1.6, hw - 1.2, YR + 0.9, -0.8, C["wall"])  # 煙突
    bs.box(p, hw - 2.1, YR + 0.9, -1.7, hw - 1.1, YR + 1.05, -0.7, C["band"])
    # 赤白しまの日よけ(上の面・下の面・前の垂れ・両わき)
    ya, yb, z0, z1 = 3.3, 2.65, hd, hd + 1.4
    xs = [-hw + 0.25 + i * (W - 0.5) / 14 for i in range(15)]
    red = paint("k_awning_red", (0.90, 0.44, 0.40), rough=0.7)
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(14):
        a, b, m = xs[i], xs[i + 1], (red if i % 2 == 0 else C["band"])
        p.poly([(a, ya, z0), (b, ya, z0), (b, yb, z1), (a, yb, z1)], m, sq, (0, 1, 0.9))
        p.poly([(a, ya - 0.04, z0), (b, ya - 0.04, z0), (b, yb - 0.04, z1), (a, yb - 0.04, z1)], m, sq, (0, -1, -0.9))
        bs.box(p, a, yb - 0.32, z1 - 0.02, b, yb, z1 + 0.02, m)
        K.blob(p, ((a + b) / 2, yb - 0.32, z1), ((b - a) / 2, 0.1, 0.025), m, seg=8, rings=2)  # 垂れの丸い裾
    for sx in (xs[0], xs[-1]):
        p.poly([(sx, ya, z0), (sx, yb, z1), (sx, yb - 0.32, z1), (sx, ya - 0.04, z0)], red, sq, (-1 if sx < 0 else 1, 0, 0))
    pot_plant(p, -hw - 0.1, hd + 0.5, C)
    pot_plant(p, hw + 0.1, hd + 0.5, C)
    return done(p, name)


def build_bakery(name="bakeryK", W=8.5, D=9.0):
    """パン屋(絵の中の段 2つ目)。黄色い壁・パンの並ぶ大きな店の窓・青緑の戸・花の箱・妻が正面の屋根に半円の窓"""
    G1, G2, YE, YR = 3.4, 6.2, 6.35, 9.5
    yellow = paint("k_wall_yellow", (0.98, 0.86, 0.56))
    C = pal(wall=yellow)
    p = bs.Part(name)
    E = edges(W, D)

    def ground(tag, L, k):
        if tag == "front":
            return [(0.5, 5.6, 0.45, 2.75, "bakery"), (6.15, 7.65, 0, 2.65, "doorW")]
        if tag == "side":
            a, b = near(L, k, 1.0, 2.4)
            return [(a, b, 0.9, 2.6, "win")]
        return [(1.2, 2.4, 1.0, 2.6, "win"), (L - 2.5, L - 1.5, 0, 2.3, "doorW")]

    def upper(tag, L, k):
        if tag == "front":
            return [(a, b, 0.6, 2.1, "winF") for a, b in cols(L, 2, 1.4)]
        return [(a, b, 0.6, 2.1, "win") for a, b in cols(L, 2, 1.2)]

    story(p, C, E, 0, G1, ground, yellow, 50)
    story(p, C, E, G1, G2, upper, yellow, 500)
    bands(p, E, G1 - 0.1, G1 + 0.12, 0.14, C["band"])
    bands(p, E, G2, YE, 0.18, C["band"])
    gable(p, W, D, YE, YR, 0.5, C, paint("k_roof_orange", (0.90, 0.54, 0.36), rough=0.7), yellow, along="z", n=9)
    F = E[0][0]
    fbox(p, F, 0.35, 5.75, 2.95, 3.3, -0.01, 0.2, C["band"])  # 看板の帯
    # 妻の半円の窓(ガラス + 枠の弧 + 窓台)
    cx, t0, r = W / 2, 7.0, 0.6
    glass = C["glass"][2]
    arc = [F.P(cx + r * math.cos(math.pi * i / 10), t0 + r * math.sin(math.pi * i / 10), 0.03) for i in range(11)]
    p.poly([F.P(cx + r, t0 - 0.5, 0.03)] + arc + [F.P(cx - r, t0 - 0.5, 0.03)], glass, [(0, 0)] * 13, tuple(F.n))
    for i in range(10):
        a0, a1 = math.pi * i / 10, math.pi * (i + 1) / 10
        sm, tm = cx + (r + 0.05) * math.cos((a0 + a1) / 2), t0 + (r + 0.05) * math.sin((a0 + a1) / 2)
        fbox(p, F, sm - 0.11, sm + 0.11, tm - 0.07, tm + 0.07, 0.0, 0.08, C["band"])
    for s in (cx - r - 0.08, cx + r - 0.02, cx - 0.03):
        fbox(p, F, s, s + 0.1, t0 - 0.5, t0, 0.0, 0.08, C["band"])
    fbox(p, F, cx - r - 0.12, cx + r + 0.12, t0 - 0.6, t0 - 0.5, -0.01, 0.14, C["band"])
    return done(p, name)


def build_townhouse(name="townhouseK", W=7.4, D=8.0):
    """和の町家(絵の中の段 3つ目)。3階・各階に青い瓦のひさし・木の柱と梁・格子の窓・のれん・鉢の木"""
    Y = [(0, 3.0), (3.6, 6.4), (7.0, 9.3)]
    YR = 11.0
    plaster = paint("k_wall_plaster", (0.96, 0.91, 0.81))
    C = pal(wall=plaster)
    p = bs.Part(name)
    E = edges(W, D)
    kawara = paint("k_roof_kawara", (0.38, 0.45, 0.56), rough=0.6)

    def floor_spec(i):
        def spec(tag, L, k):
            if tag == "front":
                if i == 0:
                    return [(2.3, 4.7, 0.0, 2.6, "lattice"), (5.0, 6.9, 0.7, 2.5, "lattice")]
                return [(0.6, L - 0.6, 0.5, 2.3 if i == 1 else 2.0, "lattice")]
            if tag == "back":
                return [(L / 2 - 1.0, L / 2 + 1.0, 0.8, 2.0, "lattice")]
            a, b = near(L, k, 1.6, 3.0)
            return [(a, b, 0.9, 2.0, "lattice")]
        return spec

    for i, (t0, t1) in enumerate(Y):
        story(p, C, E, t0, t1, floor_spec(i), plaster, 600 + i * 50)
        for F, L, tag in E:  # 柱(角とまん中)・上下の梁
            pilasters(p, F, (0.1, L / 2, L - 0.1), t0, t1, 0.2, 0.1, C["wood"])
            fbox(p, F, -0.05, L + 0.05, t1 - 0.22, t1, -0.01, 0.12, C["wood"])
            fbox(p, F, -0.05, L + 0.05, t0, t0 + 0.18, -0.01, 0.12, C["wood"])
    for t0, t1 in ((3.0, 3.6), (6.4, 7.0)):  # 階の間の板壁 + 前と後ろのひさし
        story(p, C, E, t0, t1, lambda tag, L, k: [], C["wood"], 0)
        for F, L, tag in (E[0], E[2]):
            slope(p, F, -0.2, L + 0.2, (0.0, t1 + 0.05), (0.95, t0 + 0.05), 4, kawara, ribs=0.26)
    gable(p, W, D, 9.3, YR, 0.75, C, kawara, plaster, along="x", n=8, ribs=0.26)
    F = E[0][0]
    navy = paint("k_noren", (0.30, 0.42, 0.60), rough=0.8)
    for j in range(4):  # のれん(4枚に分かれた布)
        s = 2.35 + j * 0.59
        fbox(p, F, s, s + 0.55, 1.7, 2.55, 0.05, 0.08, navy)
    fbox(p, F, 2.25, 4.75, 2.55, 2.62, 0.02, 0.12, C["wood"])
    pot_plant(p, -W / 2 + 0.9, D / 2 + 0.5, C)
    return done(p, name)


def build_round(name="roundK", W=13.3, D=14.0):
    """角の丸いビル(絵の中の段 4つ目)。窓の帯が丸い角を回り込む・階ごとの帯・1階は灯りのガラス"""
    R, GF, FL, NF = 3.2, 4.0, 3.1, 3
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_round", (0.96, 0.88, 0.75)))
    p = bs.Part(name)
    E = edges(W, D, R=R, seg=6)

    def ground(tag, L, k):
        if tag == "front":
            return [(0.3, L / 2 - 1.5, 0.5, 3.1, "shop"), (L / 2 - 1.2, L / 2 + 1.2, 0, 3.0, "door"),
                    (L / 2 + 1.5, L - 0.3, 0.5, 3.1, "shop")]
        if tag == "arc":
            return [(0, L, 0.5, 3.1, "shop")]
        if tag == "side":
            a, b = (0.0, 4.5) if k < len(E) // 2 else (L - 4.5, L)
            return [(a, b, 0.5, 3.1, "shop")]
        return [(s0, s1, 0.9, 3.0, "win") for s0, s1 in cols(L, 3, 1.6)]

    def upper(tag, L, k):
        if tag == "front":
            return [(0, L, 0.7, 2.45, "ribbon")]
        if tag == "arc":
            return [(0, L, 0.7, 2.45, "arcglass")]
        if tag == "side":
            a, b = (0.0, L - 2.0) if k < len(E) // 2 else (2.0, L)
            return [(a, b, 0.7, 2.45, "ribbon")]
        return [(a, b, 0.7, 2.45, "ribbon") for a, b in bays(L, 2, 1.0, 1.4)]

    story(p, C, E, 0, GF, ground, C["band"], 70)
    for fi in range(NF):
        y = GF + FL * fi
        story(p, C, E, y, y + FL, upper, C["wall"], 700 + fi * 50)
        bands(p, E, y - 0.22, y + 0.12, 0.34, C["band"])
    flat_top(p, E, TOP, C, C["wall"], h=0.9)
    penthouse(p, -2.2, -D / 2 + 1.2, 2.2, -D / 2 + 4.0, TOP + 0.3, 2.5, C, C["wall"])
    roof_units(p, 2.4, -D / 2 + 1.4, TOP + 0.3, C, 2)
    K.flowers(p, -W / 2 + 1.0, -W / 2 + 3.4, 0.0, D / 2 + 0.4, C, 77)
    K.flowers(p, W / 2 - 3.4, W / 2 - 1.0, 0.0, D / 2 + 0.4, C, 79)
    return done(p, name)


def build_all():
    out = []
    for f in (build_tower, build_brick, build_modern, build_cafe, build_bakery, build_townhouse, build_round):
        out.append(f())
    return out

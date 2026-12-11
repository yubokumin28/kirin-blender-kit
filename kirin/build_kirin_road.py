# -*- coding: utf-8 -*-
r"""夕方の道ぞいの建物8種(house・apart・terra・glass・clock・hotel・florist・coral)をキリン方式で。

道具は build_kirin_city.py(kc)の edges・story・fill・bands・flat_top・gable などをそのまま使う。
場面3 は夕方なので、窓は灯りの色を多めにした(pal の glass の先頭を灯りに)。
build_kirin.py の build() から kr.build_all(kc) で呼ぶ。名前は houseK など(元の名前 + K)
"""
import math

import kirin_core as bs

kc = None
K = None


def paint(*a, **kw):
    return K.paint(*a, **kw)


def fbox(*a):
    K.fbox(*a)


def pal(**over):
    C = kc.pal()
    C["glass"] = [paint("k_glass_lit", (1.0, 0.84, 0.55), rough=0.3, emit=0.6),
                  paint("k_glass_sunset", (0.98, 0.84, 0.62), rough=0.15),
                  paint("k_glass_lit", (1.0, 0.84, 0.55), rough=0.3, emit=0.6)]
    C.update(over)
    return C


def balcony(p, x0, x1, y, zf, C, seed, depth=0.9, flowers=True):
    """正面の小さなベランダ: 床の板 + 手すり3方(柱1本ずつ)+ 笠木の上の花の箱"""
    bs.box(p, x0, y - 0.15, zf, x1, y, zf + depth, C["band"])
    K.railing(p, (x0, zf + depth), (x1, zf + depth), y, C)
    K.railing(p, (x0, zf), (x0, zf + depth), y, C)
    K.railing(p, (x1, zf + depth), (x1, zf), y, C)
    if flowers:
        K.flowers(p, x0 + 0.15, x1 - 0.15, y + 1.12, zf + depth, C, seed)


def awning(p, x0, x1, z0, ya, yb, depth, m1, m2, n=12):
    """しまの日よけ(上の面・下の面・前の垂れ・両わき)。m1 と m2 を交互に"""
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    z1 = z0 + depth
    xs = [x0 + i * (x1 - x0) / n for i in range(n + 1)]
    for i in range(n):
        a, b, m = xs[i], xs[i + 1], (m1 if i % 2 == 0 else m2)
        p.poly([(a, ya, z0), (b, ya, z0), (b, yb, z1), (a, yb, z1)], m, sq, (0, 1, 0.9))
        p.poly([(a, ya - 0.04, z0), (b, ya - 0.04, z0), (b, yb - 0.04, z1), (a, yb - 0.04, z1)], m, sq, (0, -1, -0.9))
        bs.box(p, a, yb - 0.3, z1 - 0.02, b, yb, z1 + 0.02, m)
        K.blob(p, ((a + b) / 2, yb - 0.3, z1), ((b - a) / 2, 0.1, 0.025), m, seg=8, rings=2)
    for sx in (x0, x1):
        p.poly([(sx, ya, z0), (sx, yb, z1), (sx, yb - 0.3, z1), (sx, ya - 0.04, z0)], m1, sq, (-1 if sx < 0 else 1, 0, 0))


def wall_lamp(p, x, y, z, C):
    """戸のわきの壁の灯り(腕 + 光る玉)"""
    bs.box(p, x - 0.04, y - 0.04, z, x + 0.04, y + 0.04, z + 0.25, C["dark"])
    K.blob(p, (x, y - 0.1, z + 0.28), (0.11, 0.15, 0.11), C["lamp"], seg=8, rings=4)


def simple_ground(front, side_n=3, side_w=1.5):
    def ground(tag, L, k):
        if tag == "front":
            return front(L)
        return [(a, b, 1.0, 2.8, "win") for a, b in kc.cols(L, side_n, side_w)]
    return ground


# ---------------------------------------------------------------- 8種

def build_house(name="houseK", W=7.6, D=9.0):
    """クリームの2階の家(上の段 1つ目)。緑のよろい戸と花の箱・木の戸と壁の灯り・赤い瓦の屋根・煙突"""
    G1, G2, YE, YR = 3.2, 6.0, 6.15, 8.5
    C = pal(wall=paint("k_wall_house", (0.97, 0.90, 0.76)), shutter=paint("k_shutter_sage", (0.52, 0.62, 0.50), rough=0.6))
    C["doorc"] = C["door"]  # 絵どおり木の戸
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.6, 2.4, 0.7, 2.5, "winF"), (L / 2 - 0.6, L / 2 + 0.6, 0, 2.4, "doorW"),
                                      (L - 2.4, L - 0.6, 0.7, 2.5, "winF")], 2, 1.2)
    kc.story(p, C, E, 0, G1, ground, C["wall"], 810)
    kc.story(p, C, E, G1, G2, lambda tag, L, k: [(a, b, 0.6, 2.1, "winS" if tag == "front" else "win")
                                                 for a, b in kc.cols(L, 2, 1.2)], C["wall"], 820)
    kc.bands(p, E, G1 - 0.12, G1 + 0.1, 0.16, C["band"])
    kc.bands(p, E, G2, YE, 0.2, C["band"])
    kc.gable(p, W, D, YE, YR, 0.55, C, paint("k_roof_terracotta", (0.86, 0.46, 0.34), rough=0.7), C["wall"], along="x", n=8)
    hw, hd = W / 2, D / 2
    bs.box(p, hw - 1.9, YE + 0.8, -1.4, hw - 1.1, YR + 0.8, -0.6, C["wall"])  # 煙突
    bs.box(p, hw - 2.0, YR + 0.8, -1.5, hw - 1.0, YR + 0.95, -0.5, C["band"])
    for x in (-1.05, 1.05):
        wall_lamp(p, x, 2.2, hd, C)
    bs.box(p, -0.9, 0, hd, 0.9, 0.18, hd + 0.6, C["stone"])  # 戸の前の段
    return kc.done(p, name)


def build_apart(name="apartK", W=10.6, D=11.0):
    """桃色の4階(上の段 2つ目)。上の階は窓ごとに小さなベランダと花・1階は灯りの店の窓と緑の戸・鉢の木"""
    GF, FL, NF = 3.6, 2.6, 4
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_peach", (0.96, 0.70, 0.60)), doorc=paint("k_door_green", (0.30, 0.52, 0.46), rough=0.5))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.7, L / 2 - 1.2, 0.5, 2.9, "shop"), (L / 2 - 0.9, L / 2 + 0.9, 0, 2.8, "door"),
                                      (L / 2 + 1.2, L - 0.7, 0.5, 2.9, "shop")])
    kc.story(p, C, E, 0, GF, ground, C["stone"], 830)
    front_cols = [(1.4, 4.0), (W - 4.0, W - 1.4)]
    for fi in range(NF):
        y = GF + FL * fi
        kc.story(p, C, E, y, y + FL, lambda tag, L, k: ([(a, b, 0.25, 2.2, "win") for a, b in front_cols] if tag == "front"
                                                        else [(a, b, 0.8, 2.2, "win") for a, b in kc.cols(L, 3, 1.3)]),
                 C["wall"], 840 + fi * 50)
        for a, b in front_cols:
            balcony(p, -W / 2 + a - 0.2, -W / 2 + b + 0.2, y + 0.25, D / 2, C, 850 + fi * 7 + int(a), depth=0.6)
    kc.bands(p, E, GF - 0.3, GF, 0.25, C["band"])
    kc.flat_top(p, E, TOP, C, C["wall"], h=0.7)
    kc.penthouse(p, -1.6, -D / 2 + 1.2, 1.6, -D / 2 + 3.6, TOP + 0.3, 2.4, C, C["band"])
    kc.tree_pot(p, -W / 2 + 0.6, D / 2 + 0.7, C, h=1.8)
    kc.tree_pot(p, W / 2 - 0.6, D / 2 + 0.7, C, h=1.8)
    return kc.done(p, name)


def build_terra(name="terraK", W=13.0, D=13.0):
    """赤レンガの5階(上の段 3つ目)。半円の上の窓(クリームの弧)・1階はカフェのガラスと灯り・まん中の緑の戸"""
    GF, FL, NF = 3.8, 2.9, 4
    TOP = GF + FL * NF
    brick = paint("k_brick_red", (0.80, 0.44, 0.34))
    C = pal(wall=brick)
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.6, L / 2 - 1.1, 0.4, 3.0, "shop"), (L / 2 - 0.9, L / 2 + 0.9, 0, 2.9, "door"),
                                      (L / 2 + 1.1, L - 0.6, 0.4, 3.0, "shop")])
    kc.story(p, C, E, 0, GF, ground, C["band"], 860)
    for fi in range(NF):
        y = GF + FL * fi

        def upper(tag, L, k):
            return [(a, b, 0.7, 2.3, "win") for a, b in kc.cols(L, 3, 1.5 if tag == "front" else 1.3)]

        kc.story(p, C, E, y, y + FL, upper, brick, 870 + fi * 50)
        for F, L, tag in E:  # 窓の上の半円の弧(クリームの石を並べる)
            for a, b in kc.cols(L, 3, 1.5 if tag == "front" else 1.3):
                cx, r, t0 = (a + b) / 2, (b - a) / 2 + 0.08, y + 2.3
                for i in range(7):
                    ang = math.pi * (i + 0.5) / 7
                    s, t = cx + r * math.cos(ang), t0 + r * 0.55 * math.sin(ang)
                    fbox(p, F, s - 0.13, s + 0.13, t - 0.06, t + 0.1, -0.01, 0.08, C["band"])
        kc.bands(p, E, y - 0.12, y + 0.06, 0.16, C["band"])
    kc.bands(p, E, GF - 0.35, GF, 0.3, C["band"])
    kc.flat_top(p, E, TOP, C, C["band"], h=0.75)
    kc.penthouse(p, -1.8, -D / 2 + 1.2, 1.8, -D / 2 + 3.6, TOP + 0.3, 2.4, C, C["band"])
    kc.tree_pot(p, -W / 2 + 0.6, D / 2 + 0.7, C, h=1.6)
    kc.tree_pot(p, W / 2 - 0.6, D / 2 + 0.7, C, h=1.6)
    return kc.done(p, name)


def build_glass(name="glassK", W=18.3, D=15.0):
    """2列目のガラスの高いビル(上の段 4つ目)。各階が横いっぱいの夕焼けのガラスの帯・クリームの床の帯と縦の柱"""
    GF, FL, NF = 4.0, 2.9, 10
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_glass_tower", (0.96, 0.90, 0.78)))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(1.0, L / 2 - 2.0, 0.5, 3.1, "shop"), (L / 2 - 1.4, L / 2 + 1.4, 0, 3.0, "door"),
                                      (L / 2 + 2.0, L - 1.0, 0.5, 3.1, "shop")], 4, 2.0)
    kc.story(p, C, E, 0, GF, ground, C["stone"], 880)
    for fi in range(NF):
        y = GF + FL * fi
        kc.story(p, C, E, y, y + FL, lambda tag, L, k: [(a, b, 0.55, 2.55, "ribbon") for a, b in kc.bays(L, 4, 0.8, 0.6)],
                 C["wall"], 890 + fi * 50)
        kc.bands(p, E, y - 0.2, y + 0.08, 0.22, C["band"])
    kc.flat_top(p, E, TOP, C, C["wall"], h=1.0)
    kc.penthouse(p, -3.0, -D / 2 + 1.5, 3.0, -D / 2 + 5.0, TOP + 0.3, 2.8, C, C["wall"])
    kc.roof_units(p, 4.0, 1.0, TOP + 0.3, C, 3)
    hw, hd = W / 2, D / 2
    bs.box(p, -2.2, 3.4, hd, 2.2, 3.65, hd + 1.6, C["band"], skip=("-z",))  # 玄関のひさし
    K.flowers(p, -hw + 1.0, -hw + 4.0, 0.0, hd + 0.4, C, 891)
    K.flowers(p, hw - 4.0, hw - 1.0, 0.0, hd + 0.4, C, 893)
    return kc.done(p, name)


def build_clock(name="clockK", W=11.8, D=12.0):
    """時計の建物(中の段 1つ目)。クリームの石・3階・上に三角の妻と丸い時計・1階は半円の窓とアーチの戸"""
    GF, FL, NF = 3.8, 2.9, 3
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_ivory", (0.96, 0.91, 0.80)), doorc=paint("k_door_green", (0.30, 0.52, 0.46), rough=0.5))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(1.0, 2.6, 0.8, 3.0, "win"), (L / 2 - 1.0, L / 2 + 1.0, 0, 3.0, "door"),
                                      (L - 2.6, L - 1.0, 0.8, 3.0, "win")])
    kc.story(p, C, E, 0, GF, ground, C["stone"], 900)
    for fi in range(NF):
        y = GF + FL * fi
        kc.story(p, C, E, y, y + FL, lambda tag, L, k: [(a, b, 0.7, 2.2, "win") for a, b in kc.cols(L, 4 if tag == "front" else 3, 1.1)],
                 C["wall"], 910 + fi * 50)
        kc.bands(p, E, y - 0.12, y + 0.08, 0.16, C["band"])
    for F, L, tag in E:  # 角の石(互い違い)
        for i in range(int(TOP / 0.6)):
            t = i * 0.6
            w = 0.7 if i % 2 == 0 else 0.45
            fbox(p, F, 0, w, t + 0.03, t + 0.55, -0.01, 0.05, C["band"])
            fbox(p, F, L - w, L, t + 0.03, t + 0.55, -0.01, 0.05, C["band"])
    kc.flat_top(p, E, TOP, C, C["wall"], h=0.6)
    # 正面の三角の妻(厚みのある三角 + 縁)と丸い時計
    hd = D / 2
    yb, yt, hx = TOP + 0.6, TOP + 2.6, 3.6
    sq = [(0, 0), (1, 0), (1, 1)]
    for z, n in ((hd + 0.05, 1), (hd - 0.55, -1)):
        p.poly([(-hx, yb, z), (hx, yb, z), (0, yt, z)][::n], C["wall"], sq, (0, 0, n))
    for sgn in (-1, 1):
        a, b = (sgn * hx, yb), (0, yt)
        p.poly([(a[0], a[1], hd + 0.05), (b[0], b[1], hd + 0.05), (b[0], b[1], hd - 0.55), (a[0], a[1], hd - 0.55)][::sgn],
               C["band"], [(0, 0), (1, 0), (1, 1), (0, 1)], (sgn * 0.5, 1, 0))
    bs.box(p, -hx - 0.2, yb - 0.15, hd - 0.6, hx + 0.2, yb, hd + 0.2, C["band"])
    cy = yb + 0.9
    K.blob(p, (0, cy, hd + 0.1), (0.78, 0.78, 0.08), C["band"], seg=20, rings=3)  # 縁
    K.blob(p, (0, cy, hd + 0.16), (0.66, 0.66, 0.06), paint("k_clock_face", (0.99, 0.97, 0.90)), seg=20, rings=3)
    bs.box(p, -0.03, cy, hd + 0.2, 0.03, cy + 0.5, hd + 0.24, C["dark"])  # 長い針
    bs.box(p, 0, cy - 0.03, hd + 0.2, 0.34, cy + 0.03, hd + 0.24, C["dark"])  # 短い針
    kc.pot_plant(p, -W / 2 + 0.8, hd + 0.5, C)
    kc.pot_plant(p, W / 2 - 0.8, hd + 0.5, C)
    return kc.done(p, name)


def build_hotel(name="hotelK", W=16.9, D=14.0):
    """クリームの石のホテル(中の段 2つ目)。6階・窓ごとに花の箱・1階は赤白しまの日よけと灯りのガラス"""
    GF, FL, NF = 4.0, 2.75, 6
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_sand", (0.95, 0.87, 0.73)))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.8, L / 2 - 1.6, 0.4, 3.0, "shop"), (L / 2 - 1.1, L / 2 + 1.1, 0, 2.9, "door"),
                                      (L / 2 + 1.6, L - 0.8, 0.4, 3.0, "shop")], 4, 1.4)
    kc.story(p, C, E, 0, GF, ground, C["stone"], 920)
    for fi in range(NF):
        y = GF + FL * fi
        kc.story(p, C, E, y, y + FL, lambda tag, L, k: [(a, b, 0.6, 2.1, "winF" if tag == "front" else "win")
                                                        for a, b in kc.cols(L, 4 if tag != "side" else 3, 1.3)],
                 C["wall"], 930 + fi * 50)
    kc.bands(p, E, GF - 0.3, GF, 0.25, C["band"])
    kc.flat_top(p, E, TOP, C, C["wall"], h=0.8)
    kc.penthouse(p, -2.0, -D / 2 + 1.2, 2.0, -D / 2 + 4.0, TOP + 0.3, 2.6, C, C["band"])
    kc.roof_units(p, 3.0, -D / 2 + 1.5, TOP + 0.3, C, 2)
    hw, hd = W / 2, D / 2
    awning(p, -hw + 0.4, hw - 0.4, hd, 3.7, 3.05, 1.4, paint("k_awning_red", (0.90, 0.44, 0.40), rough=0.7), C["band"], n=18)
    kc.pot_plant(p, -hw - 0.1, hd + 0.5, C)
    kc.pot_plant(p, hw + 0.1, hd + 0.5, C)
    return kc.done(p, name)


def build_florist(name="floristK", W=6.5, D=7.0):
    """花屋(中の段 3つ目)。平屋・緑の日よけ・大きな灯りの窓と緑の戸・妻が正面の赤い瓦の屋根と半円の窓・店先の花の鉢"""
    G1, YE, YR = 3.3, 3.45, 5.2
    C = pal(wall=paint("k_wall_house", (0.97, 0.90, 0.76)), doorc=paint("k_door_green", (0.30, 0.52, 0.46), rough=0.5))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.4, 2.55, 0.5, 2.7, "shop"), (2.75, 3.75, 0, 2.5, "doorW"),
                                      (3.95, L - 0.4, 0.5, 2.7, "shop")], 2, 1.2)
    kc.story(p, C, E, 0, G1, ground, C["wall"], 940)
    kc.bands(p, E, G1 - 0.05, YE, 0.18, C["band"])
    kc.gable(p, W, D, YE, YR, 0.45, C, paint("k_roof_terracotta", (0.86, 0.46, 0.34), rough=0.7), C["wall"], along="z", n=7)
    hw, hd = W / 2, D / 2
    awning(p, -hw + 0.3, hw - 0.3, hd, 3.15, 2.75, 1.0, paint("k_awning_green", (0.40, 0.60, 0.50), rough=0.7),
           paint("k_awning_green2", (0.52, 0.70, 0.58), rough=0.7), n=10)
    # 妻の半円の窓(灯り)
    F = E[0][0]
    cx, t0, r = W / 2, 3.95, 0.5
    arc = [F.P(cx + r * math.cos(math.pi * i / 10), t0 + r * math.sin(math.pi * i / 10), 0.03) for i in range(11)]
    p.poly([F.P(cx + r, t0, 0.03)] + arc + [F.P(cx - r, t0, 0.03)], C["glass"][0], [(0, 0)] * 13, tuple(F.n))
    fbox(p, F, cx - r - 0.1, cx + r + 0.1, t0 - 0.1, t0, -0.01, 0.12, C["band"])
    # 店先の花の鉢(大きめ)
    for x in (-hw + 0.5, hw - 0.5):
        bs.box(p, x - 0.4, 0, hd + 0.3, x + 0.4, 0.55, hd + 1.0, C["pot"])
        for i in range(5):
            K.blob(p, (x - 0.25 + 0.12 * i, 0.75 + 0.05 * (i % 2), hd + 0.65), (0.18, 0.16, 0.18),
                   C["flower"][i % 3] if i % 2 else C["leaf"], seg=7, rings=4)
    return kc.done(p, name)


def build_coral(name="coralK", W=16.8, D=12.0):
    """さんご色の高いマンション(中の段 4つ目)。8階・各階の窓に小さなベランダと花・1階は灯りのガラス"""
    GF, FL, NF = 3.8, 2.75, 8
    TOP = GF + FL * NF
    C = pal(wall=paint("k_wall_coral", (0.95, 0.66, 0.56)))
    p = bs.Part(name)
    E = kc.edges(W, D)
    ground = simple_ground(lambda L: [(0.8, L / 2 - 1.4, 0.4, 2.9, "shop"), (L / 2 - 1.0, L / 2 + 1.0, 0, 2.8, "door"),
                                      (L / 2 + 1.4, L - 0.8, 0.4, 2.9, "shop")], 3, 1.4)
    kc.story(p, C, E, 0, GF, ground, C["stone"], 950)
    front_cols = [(1.6, 4.6), (W / 2 - 1.5, W / 2 + 1.5), (W - 4.6, W - 1.6)]
    for fi in range(NF):
        y = GF + FL * fi
        kc.story(p, C, E, y, y + FL, lambda tag, L, k: ([(a, b, 0.25, 2.2, "win") for a, b in front_cols] if tag == "front"
                                                        else [(a, b, 0.8, 2.2, "win") for a, b in kc.cols(L, 3, 1.2)]),
                 C["wall"], 960 + fi * 50)
        for j, (a, b) in enumerate(front_cols):
            balcony(p, -W / 2 + a - 0.2, -W / 2 + b + 0.2, y + 0.25, D / 2, C, 970 + fi * 11 + j, depth=0.7,
                    flowers=(fi + j) % 2 == 0)
    kc.bands(p, E, GF - 0.3, GF, 0.25, C["band"])
    kc.flat_top(p, E, TOP, C, C["band"], h=0.8)
    kc.penthouse(p, -2.0, -D / 2 + 1.2, 2.0, -D / 2 + 3.8, TOP + 0.3, 2.6, C, C["band"])
    kc.roof_units(p, 3.0, -D / 2 + 1.4, TOP + 0.3, C, 2)
    K.flowers(p, -W / 2 + 0.8, -W / 2 + 3.2, 0.0, D / 2 + 0.4, C, 981)
    K.flowers(p, W / 2 - 3.2, W / 2 - 0.8, 0.0, D / 2 + 0.4, C, 983)
    return kc.done(p, name)


NAMES = ("houseK", "apartK", "terraK", "glassK", "clockK", "hotelK", "floristK", "coralK")


def build_all(city_mod):
    global kc, K
    kc = city_mod
    K = city_mod.K
    out = []
    for f in (build_house, build_apart, build_terra, build_glass, build_clock, build_hotel, build_florist, build_coral):
        out.append(f())
    return out

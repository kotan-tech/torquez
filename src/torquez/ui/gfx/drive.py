"""Clutch, gearboxes, planetary set, differential and driveline as renderer nodes.  Shafts run along x."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from ...core import chassis as C
from . import mesh as M
from .mesh import R, S, T
from .render import (BRASS, BRONZE, CAST_ALU, DARK_STEEL, FORGED, GROUND, POLISHED, RUBBER, SPRING_BLUE, STEEL,
                     ZINC, Mat, Node)

Array = np.ndarray
AX = R("y", 90)                     # part axis z -> world x; local angle 0 points down, 180 degrees up
FLOW = (1.0, 0.16, 0.012)           # tint of parts that carry torque
GEAR = Mat((0.60, 0.60, 0.61), 1.0, 0.24)
OILY = Mat((0.36, 0.15, 0.012), 0.0, 0.08, 0.6)


def mesh_angle(phi1: float, z1: int, z2: int, psi: float) -> float:
    """Angle of gear 2 (tooth 0) so that it meshes with gear 1; psi = direction from centre 1 to centre 2 (rad)."""
    return psi + math.pi + math.pi / z2 - (phi1 - psi) * z1 / z2


def hot(m: Mat, on: bool, u: float = 0.55) -> Mat:
    return m.tint(FLOW, u) if on else m


# ------------------------------------------------------------------ meshes
def bearing(ri: float, ro: float, w: float, balls: int = 10) -> Array:
    rm = (ri + ro) / 2
    rb = (ro - ri) * 0.27
    g = rb * 0.55
    inner = [(ri, 0), (rm - g, 0), (rm - g, w * 0.28), (rm - g - rb * 0.32, w / 2), (rm - g, w * 0.72), (rm - g, w), (ri, w), (ri, 0)]
    outer = [(rm + g, 0), (ro - 0.8, 0), (ro, 0.8), (ro, w - 0.8), (ro - 0.8, w), (rm + g, w), (rm + g, w * 0.72), (rm + g + rb * 0.32, w / 2), (rm + g, w * 0.28), (rm + g, 0)]
    p = [M.lathe(inner, 48), M.lathe(outer, 48)]
    b = M.sphere(rb, 14)
    p += [M.xform(b, R("z", 360 * k / balls) @ T(rm, 0, w / 2)) for k in range(balls)]
    return M.merge(p)


def dog_ring(r: float, w: float, n: int = 30) -> Array:
    a = M.TAU * np.arange(n * 4) / (n * 4)
    rr = np.where((np.arange(n * 4) % 4) < 2, r, r - 2.6)
    return M.extrude(np.column_stack([rr * np.cos(a), rr * np.sin(a)]), w, 0.8, 15)


def sleeve(r: float) -> Array:
    """Shift sleeve with the fork groove, centred on z = 0."""
    pr = [(r - 7, -13), (r + 3, -13), (r + 4, -12), (r + 4, -5.5), (r - 1, -5), (r - 1, 5), (r + 4, 5.5), (r + 4, 12), (r + 3, 13), (r - 7, 13), (r - 7, -13)]
    return M.lathe(pr, 64)


def hub(r: float, bore: float) -> Array:
    p = [M.lathe([(bore, -11), (bore + 9, -11), (bore + 9, -5), (r - 9, -5), (r - 9, -9), (r - 7.4, -9), (r - 7.4, 9), (r - 9, 9), (r - 9, 5), (bore + 9, 5), (bore + 9, 11), (bore, 11), (bore, -11)], 64, 25)]
    key = M.rbox(5, 9, 19, 1.5, 1)
    p += [M.xform(key, R("z", 120 * k) @ T(r - 6.6, 0, 0)) for k in range(3)]
    return M.merge(p)


def fork(r: float, up: float) -> Array:
    """Selector fork around the sleeve, rail ``up`` above the shaft; thickness along z, up = local angle 180 degrees."""
    a = np.radians(np.linspace(98, 262, 30))
    o = np.vstack([np.column_stack([(r + 13) * np.cos(a), (r + 13) * np.sin(a)]), np.column_stack([(r + 0.5) * np.cos(a), (r + 0.5) * np.sin(a)])[::-1]])
    arm = np.array([(-(r + 9), 13), (-(up - 8), 9), (-(up - 8), -9), (-(r + 9), -13)])
    return M.merge([M.extrude(o, 9, 2, 40, -4.5), M.extrude(arm, 11, 2.5, 30, -5.5), M.xform(M.cyl(14, 34, 3, 7.6), T(-up, 0, -17))])


def stepped(segs: list[tuple[float, float]], bevel: float = 1.0) -> Array:
    """Shaft from (radius, length) steps along +z."""
    p, z = [], 0.0
    for r, ln in segs:
        p.append(M.xform(M.cyl(r, ln, min(bevel, r * 0.2), seg=36), T(0, 0, z)))
        z += ln
    return M.merge(p)


# ------------------------------------------------------------------ clutch (z towards the gearbox)
def clutch_parts(ro: float, ri: float) -> dict[str, Array]:
    rf = ro + 26
    fly = [M.lathe([(28, 0), (rf - 3, 0), (rf, 3), (rf, 24), (rf - 3, 27), (ri - 8, 27), (ri - 12, 21), (62, 21), (60, 25), (28, 25), (28, 0)], 96, 25),
           M.xform(M.gear(int(rf * 2 / 2.8), 2 * (rf + 7) / int(rf * 2 / 2.8), 12, 0, rf - 6, slices=2), T(0, 0, 11))]
    fly += [M.xform(M.bolt(11), R("z", 60 * k) @ T(44, 0, 25)) for k in range(6)]
    fr = []
    n = 24
    for z0 in (0.0, 6.4):
        fr.append(M.lathe([(ri, z0), (ro, z0), (ro, z0 + 3.2), (ri, z0 + 3.2), (ri, z0)], 96))
    groove = []
    for k in range(n):
        g = M.extrude(np.array([(ri + 1, -1.3), (ro - 1, -1.3), (ro - 1, 1.3), (ri + 1, 1.3)]), 0.25, 0, z0=9.62)
        groove.append(M.xform(g, R("z", 360 * k / n)))
        groove.append(M.xform(M.lathe([(3.4, 0.3), (0, 0.3)][::1], 12), R("z", 360 * (k + 0.5) / n) @ T(ri + (ro - ri) * (0.3 if k % 2 else 0.7), 0, 9.6)))
    disc = [M.lathe([(26, 2), (ri + 5, 3.4), (ri + 5, 6.2), (64, 6.2), (64, 12), (30, 12), (28, 20), (15, 20), (15, -4), (26, -4), (26, 2)], 72, 25)]
    springs = []
    for k in range(6):
        m = R("z", 60 * k) @ T((ri + 34) / 2 + 8, -19, 8.5) @ R("x", -90)
        springs.append(M.xform(M.spring(min(11.0, (ri - 40) * 0.22), 2.6, 38, 6, 10, 20), m))
    disc += [M.xform(M.cyl(4, 13, 1, seg=12), R("z", 60 * k + 30) @ T((ri + 34) / 2 + 8, 0, 1)) for k in range(6)]
    plate = [M.lathe([(ri - 4, 0), (ro + 2, 0), (ro + 3, 1), (ro + 3, 12), (ro - 2, 15), (ri + 14, 15), (ri + 12, 19), (ri + 7, 19), (ri + 4, 12), (ri - 4, 10), (ri - 4, 0)], 96, 25)]
    cover = [M.lathe([(ro + 24, 0), (ro + 24, 3), (ro + 11, 3), (ro + 8, 26), (ro - 12, 34), (ri + 4, 35), (ri + 4, 32), (ro - 14, 31), (ro + 5, 24), (ro + 8, 0), (ro + 24, 0)], 96, 25)]
    cover += [M.xform(M.bolt(8), R("z", 40 * k) @ T(ro + 17, 0, 3)) for k in range(9)]
    fing = []
    nf = 18
    for k in range(nf):
        w0, w1 = 2 * math.pi * 36 / nf * 0.72, 2 * math.pi * (ri + 6) / nf * 0.86
        o = np.array([(36, -w0 / 2), (ri + 6, -w1 / 2), (ri + 6, w1 / 2), (36, w0 / 2)])
        fing.append(M.xform(M.extrude(o, 2.6, 0.5), R("z", 360 * k / nf)))
    rim = [M.lathe([(ri + 2, 0), (ro - 6, 0), (ro - 6, 2.6), (ri + 2, 2.6), (ri + 2, 0)], 96)]
    rel = [bearing(24, 40, 15, 14), M.lathe([(20, 4), (24, 4), (24, 44), (20, 44), (20, 4)], 40), M.lathe([(24, 16), (46, 16), (46, 21), (24, 21), (24, 16)], 48)]
    return {"fly": M.merge(fly), "lining": M.merge(fr), "groove": M.merge(groove), "disc": M.merge(disc), "dsp": M.merge(springs), "plate": M.merge(plate), "cover": M.merge(cover),
            "fing": M.merge(fing), "drim": M.merge(rim), "rel": M.merge(rel)}


_mem: dict[Any, Any] = {}


def _once(k: Any, f: Any) -> Any:
    if k not in _mem:
        if len(_mem) > 50:
            _mem.clear()
        _mem[k] = f()
    return _mem[k]


LINING = Mat((0.17, 0.125, 0.095), 0.0, 0.85, kind=3)


def clutch_nodes(d: Any, x: float, m: Array, engine_a: float, disc_a: float, release: float, active: bool) -> list[Node]:
    """Clutch with the flywheel's engine side at ``x``; ``release`` 0 = clamped, 1 = pedal down."""
    tr = d.transmission
    ro, ri = tr.clutch_outer / 2, tr.clutch_inner / 2
    k = ("clutch", round(ro), round(ri))
    g = lambda q: (lambda: _once(k, lambda: clutch_parts(ro, ri))[q])     # noqa: E731
    e = m @ T(x, 0, 0) @ AX @ R("z", engine_a)
    gap = 5.0 * release
    dm = m @ T(x + 27.3 + gap * 0.45, 0, 0) @ AX @ R("z", disc_a)
    out = [Node((k, "fly"), g("fly"), STEEL, e, "flywheel"), Node((k, "lining"), g("lining"), LINING, dm, "clutch_disc"),
           Node((k, "groove"), g("groove"), Mat((0.03, 0.025, 0.02), 0, 0.9), dm, "clutch_disc"),
           Node((k, "disc"), g("disc"), hot(ZINC, active, 0.35), dm, "clutch_disc"), Node((k, "dsp"), g("dsp"), SPRING_BLUE, dm, "clutch_disc"),
           Node((k, "plate"), g("plate"), DARK_STEEL.tint((0.4, 0.4, 0.42), 0.4), e @ T(0, 0, 37.2 + gap), "pressure_plate"),
           Node((k, "cover"), g("cover"), CAST_ALU, e @ T(0, 0, 27), "pressure_plate"),
           Node((k, "drim"), g("drim"), SPRING_BLUE, e @ T(0, 0, 56 + gap * 0.6), "pressure_plate")]
    # diaphragm fingers lean from the ring to the release bearing
    zf = 74 - 13 * release
    slope = math.degrees(math.atan2(zf - 57.0, ri + 6 - 36))
    base = _once((k, "f1"), lambda: M.extrude(np.array([(36, -4.4), (ri + 6, -0.86 * math.pi * (ri + 6) / 18), (ri + 6, 0.86 * math.pi * (ri + 6) / 18), (36, 4.4)]), 2.6, 0.5))
    sl = round(slope, 1)
    out.append(Node((k, "fing", sl), lambda: M.merge(M.xform(base, R("z", 20 * q) @ T(ri + 6, 0, 0) @ R("y", sl) @ T(-ri - 6, 0, 0)) for q in range(18)), SPRING_BLUE,
                    e @ T(0, 0, 57 + gap * 0.6), "pressure_plate"))
    out.append(Node((k, "rel"), g("rel"), GROUND, m @ T(x + zf + 2.5, 0, 0) @ AX @ R("z", engine_a if release > 0.05 else 0), "release_bearing"))
    return out


# ------------------------------------------------------------------ three-shaft gearbox
CD = 82.0
K0 = 1.45
X0, DX = 128.0, 66.0


def _box_shell(x0: float, x1: float, rx: float) -> dict[str, Array]:
    """Gearbox casing: a ribbed barrel round both shafts with end plates, and the bell housing."""
    w, h = 176.0, CD + 190.0
    zc = -CD / 2
    n = 9
    E = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    o, i = M.rounded_rect(w, h, 62, n, 0, zc), M.rounded_rect(w - 18, h - 18, 54, n, 0, zc)
    p = [M.xform(M.ring_extrude(o, i, x1 - x0, 2, x0), E)]
    k = int((x1 - x0) / 56)
    for q in range(1, k + 1):
        x = x0 + (x1 - x0) * q / (k + 1)
        p.append(M.xform(M.ring_extrude(M.rounded_rect(w + 13, h + 13, 67, n, 0, zc), o, 7, 2, x - 3.5), E))
    for x, t in ((x0, 14.0), (x1 - 14, 14.0)):
        # end wall with openings for the two shafts: two rings and a plate split at the middle
        for cz, rr in ((0.0, 36.0), (-CD, 32.0)):
            p.append(M.xform(M.lathe([(rr, 0), (rr + 11, 0), (rr + 11, t + 6), (rr, t + 6), (rr, 0)], 48), T(x - 3, 0, cz) @ AX))
        q = M.rounded_rect(w - 16, h - 16, 52, n, 0, zc)
        for cz, lo, hi in ((0.0, zc, zc + h), (-CD, zc - h, zc)):
            half = np.column_stack([q[:, 0], np.clip(q[:, 1], lo, hi)])
            a = np.arctan2(half[:, 1] - cz, half[:, 0])
            half = half[np.argsort(a)]
            a = np.sort(a)
            rr = 36.0 + 9 if cz == 0 else 32.0 + 9
            p.append(M.xform(M.ring_extrude(half, np.column_stack([rr * np.cos(a), cz + rr * np.sin(a)]), t, 0, x), E))
    for q in range(8):
        a = math.tau * (q + 0.5) / 8
        p.append(M.xform(M.bolt(10), T(x1 + 0.5, math.cos(a) * (w / 2 - 14), zc + math.sin(a) * (h / 2 - 14)) @ AX))
    bell = M.xform(M.lathe([(rx + 26, -188), (rx + 26, -178), (rx + 13, -174), (rx + 9, -120), (92, -14), (92, 0), (82, 0), (82, -18), (rx, -124), (rx + 3, -188), (rx + 26, -188)], 96, 25), T(x0, 0, 0) @ AX)
    bb = [M.xform(M.bolt(11), T(x0 - 177, 0, 0) @ R("x", 30 * q) @ T(0, 0, rx + 19) @ AX) for q in range(12)]
    return {"box": M.merge(p), "bell": M.merge([bell] + bb)}


def gearbox_nodes(d: Any, angle: float, sel: int, release: float, sleeves: dict[int, float], syncing: int | None, sync_dir: int) -> tuple[list[Node], dict[str, Any]]:
    tr = d.transmission
    gears = tr.gears
    n = len(gears)
    slip = release > 0.5
    live = not slip
    ndeg = math.degrees
    x_end = X0 + DX * n + 20
    out: list[Node] = []

    def add(k: Any, me: Any, mat: Mat, m: Array, pid: str, **kw: Any) -> None:
        out.append(Node(k, me, mat, m, pid, **kw))
    up, dn = np.eye(4), T(0, 0, -CD)
    # input side
    z1, z2 = 22, int(round(22 * K0))
    m0 = 2 * CD / (z1 + z2)
    a_in = angle
    a_c = mesh_angle(a_in, z1, z2, 0.0)
    xc = 46.0
    add(("gb", "cm1", m0), lambda: M.gear(z1, m0, 24, 26, 12), hot(GEAR, live), T(xc, 0, 0) @ AX @ R("z", ndeg(a_in)), "gear_pair")
    add(("gb", "cm2", m0), lambda: M.gear(z2, m0, 24, -26, 14, 24, 13), hot(GEAR, live), dn @ T(xc, 0, 0) @ AX @ R("z", ndeg(a_c)), "gear_pair")
    ins = [(12, 60), (14.5, 40), (15, 52), (21, 22), (26, 18), (19, 22)]
    add(("gb", "in"), lambda: M.merge([stepped(ins), M.xform(M.splines(14.6, 34, 22, 1.4), T(0, 0, 14))]), hot(STEEL, live, 0.5), T(-150, 0, 0) @ AX @ R("z", ndeg(a_in)), "input_shaft")
    # layshaft
    rmin = 14.0
    add(("gb", "lay", n), lambda: stepped([(13, 22), (rmin + 3, x_end - 44), (13, 22)]), hot(STEEL, live, 0.45), dn @ T(6, 0, 0) @ AX @ R("z", ndeg(a_c)), "countershaft")
    # output shaft
    drive = sel > 0 and live
    if sel > 0:
        zo, zc = C.gear_teeth(gears[sel - 1] / K0, 48)
        a_o = mesh_angle(a_c, zc, zo, math.pi)
    else:
        a_o = angle * 0.12
    xs0 = 74.0
    add(("gb", "out", n), lambda: M.merge([stepped([(11, 14), (17, x_end - xs0 - 34), (15.5, 60), (13.5, 74)]), M.xform(M.splines(15.4, 58, 24, 1.5), T(0, 0, x_end - xs0 + 70))]),
        hot(STEEL, drive, 0.5), T(xs0, 0, 0) @ AX @ R("z", ndeg(a_o)), "output_shaft")
    gx = [X0 + DX * i for i in range(n)]
    for i, g in enumerate(gears):
        zo, zc = C.gear_teeth(g / K0, 48)
        md = 2 * CD / (zo + zc)
        ao = mesh_angle(a_c, zc, zo, math.pi)
        on = sel == i + 1 and live
        ro = md * zo / 2
        add(("gb", "go", zo, zc), lambda zo=zo, md=md, ro=ro: M.gear(zo, md, 20, 24, 17.6, 29, 11 if ro > 52 else 0, 6 if ro > 62 else 0), hot(GEAR, on),
            T(gx[i], 0, 0) @ AX @ R("z", ndeg(ao)), "gear_pair")
        add(("gb", "gc", zo, zc), lambda zc=zc, md=md: M.gear(zc, md, 20, -24, 16, 26, 11 if md * zc / 2 > 52 else 0), hot(GEAR, live, 0.35 if not on else 0.55),
            dn @ T(gx[i], 0, 0) @ AX @ R("z", ndeg(a_c)), "gear_pair")
        # dog ring and brass synchro cone face the sleeve
        s = 1 if i % 2 == 0 else -1
        side = T(gx[i] + s * 10, 0, 0) @ AX @ R("z", ndeg(ao)) @ (np.eye(4) if s > 0 else R("x", 180))
        add(("gb", "dog"), lambda: dog_ring(34, 5), DARK_STEEL, side, "synchro")
        glow = syncing == (i // 2) * 2 and (sync_dir < 0) == (i % 2 == 0)
        add(("gb", "cone"), lambda: M.merge([dog_ring(33.5, 3.6), M.lathe([(26, 3), (31, 3), (29, 9), (25, 9), (26, 3)], 56)]),
            BRASS.tint((1.6, 0.45, 0.05), 0.8) if glow else BRASS, side @ T(0, 0, 5.8), "synchro")
    for k in range(0, n, 2):
        xh = gx[k] + DX / 2 if k + 1 < n else gx[k] + 33
        v = sleeves.get(k, 0.0)
        hm = T(xh, 0, 0) @ AX @ R("z", ndeg(a_o))
        add(("gb", "hub"), lambda: hub(34, 16.6), DARK_STEEL, hm, "synchro")
        add(("gb", "sleeve"), lambda: sleeve(34), hot(POLISHED, v != 0.0, 0.5), T(xh + v * 11, 0, 0) @ AX @ R("z", ndeg(a_o)), "synchro")
        add(("gb", "fork"), lambda: fork(34, 76), BRONZE, T(xh + v * 11, 0, 0) @ AX, "selector")
    add(("gb", "rail", n), lambda: M.cyl(7.4, x_end - 40, 1), POLISHED, T(50, 0, 76) @ AX, "selector")
    for x, z, ri, ro_ in ((4, 0, 19, 36), (x_end - 2, 0, 15.5, 34), (6, -CD, 13, 32), (x_end - 2, -CD, 13, 32)):
        add(("gb", "brg", ri, ro_), lambda ri=ri, ro_=ro_: bearing(ri, ro_, 17), STEEL, T(x, 0, z) @ AX, "output_shaft" if z == 0 else "countershaft")
    # casing: opened towards the viewer
    pl = (0.0, -1.0, 0.0, 0.0)
    rx = tr.clutch_outer / 2 + 52
    sh = lambda q: (lambda: _once(("shell", n, round(rx)), lambda: _box_shell(0.0, x_end + 20, rx))[q])     # noqa: E731
    add(("gb", "box", n, round(rx)), sh("box"), CAST_ALU, up, "block", plane=pl)
    add(("gb", "bell", n, round(rx)), sh("bell"), CAST_ALU, up, "block", plane=pl)
    add(("gb", "oil", n), lambda: M.extrude(M.rounded_rect(x_end - 6, 150, 20), 26), OILY, T(x_end / 2 + 10, 0, -CD - 82), "sump", plane=pl, cap=(0.42, 0.17, 0.012))
    out += clutch_nodes(d, -182.0, up, ndeg(angle) if not slip else ndeg(angle) * 7, ndeg(a_in), release, live)
    info = {"gx": gx, "x_end": x_end, "a_c": a_c, "a_o": a_o, "xc": xc}
    return out, info


def flow_path(sel: int, info: dict[str, Any]) -> list[tuple[float, float, float]]:
    if sel <= 0:
        return []
    g = info["gx"][sel - 1]
    y = -30.0
    return [(-150, y, 0), (info["xc"], y, 0), (info["xc"], y, -CD), (g, y, -CD), (g, y, 0), (info["x_end"] + 120, y, 0)]


# ------------------------------------------------------------------ one pair
def pair_nodes(z1: int, z2: int, m: float, a1: float) -> list[Node]:
    r1, r2 = m * z1 / 2, m * z2 / 2
    cx1, cx2 = -(r1 + r2) / 2 - (r2 - r1) / 2, (r1 + r2) / 2 - (r2 - r1) / 2
    a2 = mesh_angle(a1, z1, z2, 0.0)
    fr = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)       # gear axis towards the viewer (-y)
    w = m * 9
    out = []
    for z, r, cx, a, h, mt in ((z1, r1, cx1, a1, 18, GEAR), (z2, r2, cx2, a2, -18, GEAR.tint(FLOW, 0.45))):
        out.append(Node(("pair", z, m, h), lambda z=z, h=h, r=r: M.gear(z, m, w, h, r * 0.18, r * 0.34, w * 0.42 if r > 60 else 0, 6 if r > 80 else 0, slices=9), mt,
                        T(cx, 0, 0) @ fr @ R("z", math.degrees(a)), "gear_pair"))
        out.append(Node(("pairs", round(r * 0.18, 1)), lambda r=r: M.merge([stepped([(r * 0.175, w * 2.2)]), M.xform(M.rbox(r * 0.10, r * 0.06, w * 1.05, 1), T(r * 0.18, 0, w * 1.1))]), STEEL,
                        T(cx, 0, 0) @ fr @ R("z", math.degrees(a)) @ T(0, 0, -w * 1.1), "output_shaft"))
    return out


# ------------------------------------------------------------------ dual clutch
def dct_nodes(d: Any, angle: float, cur: int, target: int, k1: float, k2: float) -> tuple[list[Node], dict[int, float]]:
    gears = d.transmission.gears
    n = len(gears)
    cd = 92.0
    evens, odds = list(range(2, n + 1, 2)), list(range(1, n + 1, 2))
    xs = {g: -26.0 + 58 * i for i, g in enumerate(evens)}
    xo = -26.0 + 58 * len(evens) + 26
    xs.update({g: xo + 58 * i for i, g in enumerate(odds)})
    x_end = max(xs.values()) + 40
    out: list[Node] = []
    dn = T(0, 0, -cd)
    act = target if (k1 if target % 2 else k2) > 0.5 else cur
    r_act = gears[act - 1]
    za, zb = C.gear_teeth(r_act, 56)
    a_out = angle / max(r_act, 0.3)
    a_shaft = {}
    for g in range(1, n + 1):
        zo, zi = C.gear_teeth(gears[g - 1], 56)
        a_shaft[g] = (zo, zi)
    del za, zb
    # the shaft of the pre-selected gear turns at its own speed, driven from the output
    lead = {0: act if act % 2 == 0 else (target if target % 2 == 0 else (cur if cur % 2 == 0 else evens[0] if evens else 1)),
            1: act if act % 2 == 1 else (target if target % 2 == 1 else (cur if cur % 2 == 1 else odds[0]))}
    ain = {}
    for par in (0, 1):
        zo, zi = a_shaft[lead[par]]
        ain[par] = mesh_angle(a_out, zo, zi, math.pi)
    for g, x in xs.items():
        zo, zi = a_shaft[g]
        md = 2 * cd / (zo + zi)
        par = g % 2
        on = g == act
        wait = g == target or g == cur
        out.append(Node(("dct", "i", zi, zo), lambda zi=zi, md=md, par=par: M.gear(zi, md, 19, 22, 25 if par == 0 else 15, 0), hot(GEAR, on, 0.55 if on else 0.0), T(x, 0, 0) @ AX @ R("z", math.degrees(ain[par])), "gear_pair"))
        ao = mesh_angle(ain[par], zi, zo, 0.0)
        ro = md * zo / 2
        mt = hot(GEAR, True, 0.55) if on else GEAR.tint((1.0, 0.55, 0.05), 0.35) if wait else GEAR
        out.append(Node(("dct", "o", zi, zo), lambda zo=zo, md=md, ro=ro: M.gear(zo, md, 19, -22, 17, 28, 10 if ro > 50 else 0, 6 if ro > 64 else 0), mt, dn @ T(x, 0, 0) @ AX @ R("z", math.degrees(ao)), "gear_pair"))
        out.append(Node(("dct", "dog"), lambda: dog_ring(30, 5), DARK_STEEL, dn @ T(x + 9.5, 0, 0) @ AX @ R("z", math.degrees(ao)), "synchro"))
        v = 1.0 if wait else 0.0
        out.append(Node(("dct", "slv"), lambda: M.xform(sleeve(30), S(1, 1, 0.62)), hot(POLISHED, on, 0.45) if not (wait and not on) else POLISHED.tint((1.0, 0.55, 0.05), 0.4),
                        dn @ T(x + 27 - v * 8, 0, 0) @ AX @ R("z", math.degrees(a_out)), "synchro"))
        out.append(Node(("dct", "hub"), lambda: M.xform(hub(30, 16.4), S(1, 1, 0.55)), DARK_STEEL, dn @ T(x + 27, 0, 0) @ AX @ R("z", math.degrees(a_out)), "synchro"))
    # concentric input shafts: solid for the odd gears, hollow for the even ones
    x_hollow = -26 + 58 * len(evens) - 8
    out.append(Node(("dct", "in1", n), lambda: M.merge([stepped([(12, x_end + 175)]), M.xform(M.splines(13.2, 26, 22, 1.2), T(0, 0, 6))]), hot(POLISHED, k1 > 0.5, 0.55), T(-165, 0, 0) @ AX @ R("z", math.degrees(ain[1])), "input_shaft"))
    out.append(Node(("dct", "in2", n), lambda: M.merge([M.cyl(23, x_hollow + 92, 1, 16), M.xform(M.cyl(27, 10, 1, 16), T(0, 0, 30))]), hot(STEEL, k2 > 0.5, 0.55), T(-92, 0, 0) @ AX @ R("z", math.degrees(ain[0])), "input_shaft"))
    out.append(Node(("dct", "out", n), lambda: M.merge([stepped([(13, 24), (16.5, x_end + 40), (15, 60), (13, 30)]), M.xform(M.splines(15, 50, 24, 1.4), T(0, 0, x_end + 70))]), hot(STEEL, True, 0.4), dn @ T(-64, 0, 0) @ AX @ R("z", math.degrees(a_out)), "output_shaft"))
    # clutch packs K1 (outer) and K2 (inner)
    def pack(r0: float, r1: float, nn: int, steel: bool) -> Array:
        p = []
        for j in range(nn):
            z = j * 7.6 + (3.6 if steel else 0.0)
            p.append(M.lathe([(r0, z), (r1 - 0.4, z), (r1, z + 0.4), (r1, z + 2.6), (r1 - 0.4, z + 3.0), (r0, z + 3.0), (r0, z)], 80))
            t = [M.xform(M.rbox(5, 9, 3, 1, 0.4), R("z", 360 * q / 16) @ T((r1 + 1.5) if steel else (r0 - 1.5), 0, z + 1.5)) for q in range(16)]
            p += t
        return M.merge(p)
    for nm, r0, r1, k, par in (("K1", 86, 122, k1, 1), ("K2", 44, 76, k2, 0)):
        gap = 1.0 + 0.10 * (1 - k)
        ph = math.degrees(ain[par])
        out.append(Node(("dct", nm, "s"), lambda r0=r0, r1=r1: pack(r0 + 4, r1 + 3, 6, True), STEEL, T(-158, 0, 0) @ AX @ R("z", math.degrees(angle)) @ S(1, 1, gap), "dct"))
        out.append(Node(("dct", nm, "f"), lambda r0=r0, r1=r1: pack(r0, r1, 6, False), LINING.tint(FLOW, 0.75 * k), T(-158, 0, 0) @ AX @ R("z", ph) @ S(1, 1, gap), "dct"))
        out.append(Node(("dct", nm, "hub"), lambda r0=r0, par=par: M.lathe([(13 if par else 23.5, 40), (r0 - 8, 44), (r0 - 5, 44), (r0 - 5, -2), (r0 - 2, -2), (r0 - 2, 48), (13 if par else 23.5, 48), (13 if par else 23.5, 40)], 72, 25),
                        hot(DARK_STEEL, k > 0.5, 0.4), T(-158, 0, 0) @ AX @ R("z", ph), "dct"))
    out.append(Node(("dct", "drum"), lambda: M.merge([M.lathe([(127, -4), (133, -4), (133, 52), (127, 52), (127, -4)], 96), M.lathe([(18, -14), (124, -14), (133, -6), (133, -2), (126, -2), (120, -8), (18, -8), (18, -14)], 96, 25),
                                                             M.xform(M.gear(98, 2.8, 12, 0, 125, slices=2), T(0, 0, 6))]), CAST_ALU, T(-158, 0, 0) @ AX @ R("z", math.degrees(angle)), "dct", plane=(0.0, -1.0, 0.0, 0.0)))
    for x, z, a, b in ((-62, 0, 23, 42), (x_end - 4, 0, 12, 30), (-60, -cd, 13, 32), (x_end - 4, -cd, 15, 34)):
        out.append(Node(("gb", "brg", a, b), lambda a=a, b=b: bearing(a, b, 17), STEEL, T(x, 0, z) @ AX, "output_shaft"))
    return out, xs


# ------------------------------------------------------------------ planetary set (axis z towards the viewer, -y)
def planetary_nodes(zs: int, zp: int, zr: int, a_s: float, a_c: float, a_r: float, tints: dict[str, tuple[tuple[float, float, float], float]]) -> list[Node]:
    m = 2.6
    rs, rp, rr = zs * m / 2, zp * m / 2, zr * m / 2
    fr = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    D = math.degrees

    def mt(b: Mat, k: str) -> Mat:
        return b.tint(*tints[k]) if k in tints else b
    ro = rr + 25

    def ring() -> Array:
        p = [M.ring_gear(zr, m, 30, ro)]
        p += [M.xform(M.rbox(7, 11, 26, 2, 1.5), R("z", 360 * k / 24) @ T(ro + 1.5, 0, 0)) for k in range(24)]
        return M.merge(p)
    out = [Node(("pl", "ring"), ring, mt(GEAR, "ring"), fr @ R("z", D(a_r)), "ring_gear_auto"),
           Node(("pl", "sun"), lambda: M.merge([M.gear(zs, m, 34, 20, 15), M.xform(M.cyl(24, 9, 1, 15), T(0, 0, 17))]), mt(GEAR, "sun"), fr @ R("z", D(a_s)), "sun_gear"),
           Node(("pl", "sshaft"), lambda: M.merge([stepped([(14.6, 150)]), M.xform(M.splines(15.4, 26, 24, 1.3), T(0, 0, 122))]), mt(STEEL, "sun"), fr @ R("z", D(a_s)) @ T(0, 0, -104), "sun_gear")]
    cc = rs + rp

    def carrier() -> Array:
        o = M.hull(np.vstack([M.circle(25, 40, cc * math.cos(math.tau * k / 3), cc * math.sin(math.tau * k / 3)) for k in range(3)]))
        a = np.arctan2(o[:, 1], o[:, 0])
        o = o[np.argsort(a)]
        a = np.sort(a)
        inn = np.column_stack([27 * np.cos(a), 27 * np.sin(a)])
        p = [M.ring_extrude(o, inn, 11, 2, -32)]
        for k in range(3):
            an = math.tau * k / 3
            p.append(M.xform(M.lathe([(9.2, 0), (15, 0), (15.6, 0.6), (15.6, 3), (15, 3.6), (9.2, 3.6), (9.2, 0)], 32), T(cc * math.cos(an), cc * math.sin(an), 16.5)))
        p.append(M.xform(M.cyl(30, 54, 2, 19), T(0, 0, -82)))
        p.append(M.xform(M.lathe([(28, 0), (60, 0), (60, 8), (28, 8), (28, 0)], 60), T(0, 0, -38)))
        return M.merge(p)
    out.append(Node(("pl", "carrier"), carrier, mt(CAST_ALU, "carrier"), fr @ R("z", D(a_c)), "carrier"))
    # planets stay in mesh with sun and ring
    for k in range(3):
        psi = a_c + math.tau * k / 3
        ap = mesh_angle(a_s, zs, zp, psi)
        c = fr @ T(cc * math.cos(psi), cc * math.sin(psi), 0)
        out.append(Node(("pl", "planet"), lambda: M.gear(zp, m, 30, -20, 9.5), GEAR, c @ R("z", D(ap)), "planets"))
        out.append(Node(("pl", "pin"), lambda: M.xform(M.cyl(9, 56, 2, 3), T(0, 0, -32)), POLISHED, c, "carrier"))
    return out


# ------------------------------------------------------------------ final drive and differential (axle along y)
AY = R("x", -90)                    # local z -> +y


def diff_nodes(d: Any, case_a: float, spin: float, sa: tuple[float, float], base: Array | None = None, cut: bool = True) -> list[Node]:
    """``case_a`` = angle of the crown wheel, ``spin`` = angle of the spider gears on their pin, ``sa`` = side gear angles
    (left -y, right +y), radians."""
    fd = d.transmission.final_drive
    kind = d.driveline.differential
    base = np.eye(4) if base is None else base
    D = math.degrees
    z1 = 11 if fd > 3.2 else 13
    z2 = int(round(z1 * fd))
    Rr = 100.0
    c2 = math.degrees(math.atan(z2 / z1))
    c1 = 90 - c2
    r1 = Rr * z1 / z2
    out: list[Node] = []

    def add(k: Any, me: Any, mat: Mat, m: Array, pid: str, **kw: Any) -> None:
        out.append(Node(k, me, mat, base @ m, pid, **kw))
    # crown wheel at +y, teeth towards the apex (-y … origin)
    add(("df", "ring", z1, z2), lambda: M.merge([M.bevel_gear(z2, Rr, c2, 27, 15, 62, spiral=22),
                                                 M.merge(M.xform(M.bolt(10), R("z", 36 * k) @ T(76, 0, Rr / math.tan(math.radians(c2)) + 16)) for k in range(10))]),
        GEAR, AY @ R("z", D(case_a)), "ring_gear")
    pa = -case_a * z2 / z1 + math.pi / z1
    pf = R("y", -90)                 # local z -> -x (towards the front)
    add(("df", "pinion", z1, z2), lambda: M.merge([M.bevel_gear(z1, r1, c1, 27, 8, 6, spiral=-22 * z2 / z1), M.xform(stepped([(r1 * 0.74, 20), (r1 * 0.62, 34), (r1 * 0.55, 58), (r1 * 0.50, 44)]), T(0, 0, Rr + 6))]),
        GEAR.tint(FLOW, 0.35), pf @ R("z", D(pa)), "pinion")
    for q in (28, 84):
        add(("df", "pb", round(r1)), lambda: bearing(r1 * 0.60, r1 * 0.60 + 24, 20, 12), STEEL, pf @ T(0, 0, Rr + q), "pinion")

    def flange() -> Array:
        p = [M.lathe([(r1 * 0.5, 0), (52, 0), (54, 2), (54, 11), (30, 13), (28, 34), (r1 * 0.5, 34), (r1 * 0.5, 0)], 56, 25)]
        p += [M.xform(M.bolt(10), R("z", 60 * k) @ T(42, 0, 11) @ T(0, 0, 0)) for k in range(6)]
        return M.merge(p)
    add(("df", "flange", round(r1)), flange, FORGED, pf @ R("z", D(pa)) @ T(0, 0, Rr + 162) @ R("x", 180) @ T(0, 0, -8), "propshaft")
    # differential case with windows, opened towards the viewer (+x)
    pl = tuple((base[:3, :3] @ np.array((1.0, 0, 0))).tolist())
    pl = (*pl, -float(np.dot(pl, base[:3, 3])))
    y_r = Rr / math.tan(math.radians(c2)) + 15

    def case() -> Array:
        pr = [(30, -92), (34, -92), (36, -64), (62, -58), (72, -40), (72, y_r - 2), (78, y_r), (90, y_r), (90, y_r + 11), (66, y_r + 11), (60, 58), (36, 64), (34, 92), (30, 92),
              (22, 92), (22, 60), (52, 50), (63, 36), (63, -36), (52, -50), (22, -60), (22, -92), (30, -92)]
        return M.lathe(pr, 84, 25)
    add(("df", "case", round(y_r)), case, CAST_ALU, AY @ R("z", D(case_a)), "spider", clip=cut, plane=pl if cut else None)
    for s in (-1, 1):
        add(("df", "cb"), lambda: bearing(34, 58, 18, 14), STEEL, T(0, s * 86 - (0 if s < 0 else 18), 0) @ AY, "ring_gear")
    cm = AY @ R("z", D(case_a)) @ np.linalg.inv(AY)
    zs, zp = 18, 10
    ds = math.degrees(math.atan(zs / zp))
    rs = 41.0
    if kind != "torsen":
        for s, a in ((-1, sa[0]), (1, sa[1])):
            fr = AY if s > 0 else R("x", 90)
            add(("df", "side"), lambda: M.merge([M.bevel_gear(zs, rs, ds, 17, 7, 14), M.xform(M.cyl(24, 26, 1.5, 14), T(0, 0, rs / math.tan(math.radians(ds)) + 5))]), GEAR.tint((0.1, 0.55, 0.75), 0.28),
                fr @ R("z", D(a) * (1 if s > 0 else -1)), "side_gears")
        for q in (0, 1):
            fr = cm @ (np.eye(4) if q == 0 else R("x", 180))
            moving = abs(sa[1] - sa[0]) > 1e-9
            add(("df", "spider"), lambda: M.bevel_gear(zp, rs * zp / zs, 90 - ds, 17, 6, 8.2), GEAR.tint(FLOW, 0.5 if moving else 0.2), fr @ R("z", D(spin) * (1 if q == 0 else -1) + 180 / zp), "spider")
        add(("df", "pin"), lambda: M.xform(M.cyl(8, 136, 2), T(0, 0, -68)), POLISHED, cm, "spider")
    else:
        for s, a in ((-1, sa[0]), (1, sa[1])):
            add(("df", "worm", s), lambda s=s: M.gear(14, 2.9, 38, 42 * s, 14, slices=12), GEAR.tint((0.1, 0.55, 0.75), 0.28), T(0, s * 23, 0) @ AY @ R("z", D(a)), "side_gears")
            for q in range(3):
                e = cm @ R("y", 120 * q + 30) @ T(0, s * 21, 39)
                w = (a - case_a) * 1.4
                add(("df", "elem", s), lambda s=s: M.merge([M.gear(9, 3.0, 40, 40 * s, 5, slices=12), M.xform(M.gear(12, 2.6, 7, 0, 5, slices=2), T(0, 0, 25)), M.xform(M.gear(12, 2.6, 7, 0, 5, slices=2), T(0, 0, -25))]),
                    BRASS.tint(FLOW, 0.2), e @ R("y", 90) @ R("z", D(w)), "torsen")
    if kind == "lsd":
        for s in (-1, 1):
            def plates(steel: bool) -> Array:
                p = []
                for j in range(5):
                    z = j * 3.6 + (1.8 if steel else 0)
                    p.append(M.lathe([(26, z), (50, z), (50, z + 1.5), (26, z + 1.5), (26, z)], 64))
                return M.merge(p)
            fr = (AY if s > 0 else R("x", 90)) @ T(0, 0, 37)
            add(("df", "lp", 1), lambda: plates(True), STEEL, fr, "lsd")
            add(("df", "lp", 0), lambda: plates(False), LINING.tint(FLOW, 0.35), fr, "lsd")
    if kind == "locked":
        add(("df", "lock"), lambda: M.merge([M.xform(M.rbox(26, 96, 26, 5), np.eye(4))]), Mat((0.55, 0.02, 0.015), 0.2, 0.35, 0.5), cm, "spider")
    return out


def cv_joint(r: float) -> tuple[Array, Array]:
    """(outer race, boot) along +z: race at z=0, boot narrowing to z = 2.6 r."""
    race = M.lathe([(0, -r * 0.5), (r * 0.8, -r * 0.5), (r, -r * 0.3), (r, r * 0.6), (r * 0.94, r * 0.7), (r * 0.7, r * 0.7), (0, r * 0.7)], 44, 28)
    pr = [(r * 0.70, r * 0.62), (r * 0.98, r * 0.62), (r * 0.98, r * 0.80)]
    n = 6
    for k in range(n):
        u, v = (k + 0.35) / n, (k + 0.85) / n
        pr += [(r * (0.99 - 0.55 * u), r * (0.85 + 1.6 * u)), (r * (0.72 - 0.42 * v), r * (0.85 + 1.6 * v))]
    pr += [(r * 0.40, r * 2.5), (r * 0.40, r * 2.7), (0, r * 2.7)]
    return race, M.lathe(pr, 44, 60)


def halfshaft_nodes(p0: Any, p1: Any, angle: float, rc: float = 42.0, rs: float = 14.0, tint: float = 0.0, key: Any = "") -> list[Node]:
    """Drive shaft with a CV joint at each end between two points."""
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(b - a))
    f0, f1 = M.frame(a, b - a, (0, 0, 1)), M.frame(b, a - b, (0, 0, 1))
    sp = R("z", math.degrees(angle))
    ns = [Node(("hs", rs, round(ln)), lambda: M.merge([M.cyl(rs, ln, 1, seg=24), M.xform(M.splines(rs * 1.12, 26, 20, 1), T(0, 0, rc * 2.7)), M.xform(M.splines(rs * 1.12, 26, 20, 1), T(0, 0, ln - rc * 2.7 - 26))]),
               STEEL.tint(FLOW, tint), f0 @ sp, "halfshaft")]
    for f, s in ((f0, 1), (f1, -1)):
        g = lambda i: (lambda: _once(("cv", rc), lambda: cv_joint(rc))[i])           # noqa: E731
        ns.append(Node(("cv", rc, 0), g(0), DARK_STEEL, f @ R("z", math.degrees(angle) * s), "halfshaft"))
        ns.append(Node(("cv", rc, 1), g(1), RUBBER, f @ R("z", math.degrees(angle) * s), "halfshaft"))
    return ns


def propshaft_nodes(p0: Any, p1: Any, angle: float, r: float = 36.0, tint: float = 0.0) -> list[Node]:
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(b - a))
    f = M.frame(a, b - a, (0, 0, 1)) @ R("z", math.degrees(angle))

    def tube_() -> Array:
        return M.lathe([(0, 30), (r * 0.5, 30), (r * 0.62, 52), (r, 78), (r, ln - 78), (r * 0.62, ln - 52), (r * 0.5, ln - 30), (0, ln - 30)], 44, 28)

    def joints() -> Array:
        p = []
        for z, s in ((0.0, 1), (ln, -1)):
            m = T(0, 0, z) @ (np.eye(4) if s > 0 else R("x", 180))
            p.append(M.xform(M.merge([M.lathe([(0, -4), (52, -4), (52, 6), (0, 6)], 48), M.rod((-40, 0, 18), (40, 0, 18), 9, 1), M.rod((0, -40, 18), (0, 40, 18), 9, 1), M.sphere(14, 18) @ np.eye(6, dtype=np.float32)]), m))
            for q in (-1, 1):
                p.append(M.xform(M.rbox(12, 26, 34, 5, 2), m @ T(q * 34, 0, 12)))
                p.append(M.xform(M.rbox(26, 12, 34, 5, 2), m @ T(0, q * 34, 24)))
        return M.merge(p)
    return [Node(("ps", r, round(ln)), tube_, Mat((0.10, 0.105, 0.115), 0.7, 0.4).tint(FLOW, tint), f, "propshaft"),
            Node(("psj", round(ln)), joints, FORGED, f, "propshaft")]


def gearbox_case(ln: float, r0: float, r1: float, rb: float) -> Array:
    """Closed gearbox seen from outside, along +x from the bell housing."""
    rows = []
    E = []
    for x, w, h, zc in ((0, rb, rb, 0), (14, rb, rb, 0), (18, rb * 0.93, rb * 0.93, 0), (110, r0 * 1.25, r0 * 1.32, -12), (128, r0 * 1.05, r0 * 1.2, -18), (ln * 0.72, r0 * 0.98, r0 * 1.12, -18),
                        (ln * 0.76, r1 * 1.05, r1 * 1.15, -8), (ln * 0.96, r1 * 0.82, r1 * 0.85, 0), (ln, r1 * 0.70, r1 * 0.70, 0)):
        q = M.rounded_rect(2 * w, 2 * h, min(w, h) * 0.86, 8)
        rows.append(np.column_stack([np.full(len(q), x), q[:, 0], q[:, 1] + zc]))
        E.append(x)
    r = np.stack(rows)
    p = [M._wall(r[i], r[i + 1], 35) for i in range(len(rows) - 1)]
    for q, up in ((r[0], False), (r[-1], True)):
        c = q.mean(0)
        t = np.stack([np.repeat(c[None], len(q), 0), q, np.roll(q, -1, 0)], 1)
        p.append(M.flat(t if up else t[:, ::-1]))
    for k in range(7):
        x = 150 + (ln * 0.70 - 160) * k / 6
        p.append(M.xform(M.torus(1.0, 0.045, 48, 8), T(x, 0, -18) @ AX @ S(r0 * 1.10, r0 * 0.98, 60)))
    for k in range(12):
        a = math.tau * k / 12
        p.append(M.xform(M.bolt(12), T(14, 0, 0) @ R("x", math.degrees(a)) @ T(0, 0, rb * 0.955) @ AX))
    return M.merge(p)


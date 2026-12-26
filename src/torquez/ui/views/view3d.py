"""A small software 3D renderer (QPainter, flat shading, painter's algorithm) and the models
built from the design: the engine's moving parts and the whole car."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPolygonF, QWheelEvent

from ...core import chassis as C
from ...core import engine as E
from ..theme import THEME
from ..widgets import Canvas, cpen, mix

Vec = tuple[float, float, float]


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s, a[2] * s)


def cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a: Vec) -> Vec:
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


@dataclass
class Mesh:
    verts: list[Vec] = field(default_factory=list)
    faces: list[tuple[int, ...]] = field(default_factory=list)
    color: QColor = field(default_factory=lambda: QColor("#888"))
    pid: str = ""
    alpha: int = 255
    edges: bool = False
    cull: bool = True

    def extend(self, other: "Mesh") -> None:
        off = len(self.verts)
        self.verts.extend(other.verts)
        self.faces.extend(tuple(i + off for i in f) for f in other.faces)


def box(center: Vec, size: Vec, axes: tuple[Vec, Vec, Vec] = ((1, 0, 0), (0, 1, 0), (0, 0, 1))) -> Mesh:
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    ax, ay, az = axes
    vs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                vs.append(add(center, add(mul(ax, sx * hx), add(mul(ay, sy * hy), mul(az, sz * hz)))))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return Mesh(vs, faces)


def cylinder(p0: Vec, p1: Vec, r: float, seg: int = 14, caps: bool = True) -> Mesh:
    axis = sub(p1, p0)
    a = norm(axis)
    helper = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = norm(cross(a, helper))
    v = cross(a, u)
    vs: list[Vec] = []
    for k in range(seg):
        ang = 2 * math.pi * k / seg
        off = add(mul(u, r * math.cos(ang)), mul(v, r * math.sin(ang)))
        vs.append(add(p0, off))
        vs.append(add(p1, off))
    faces: list[tuple[int, ...]] = []
    for k in range(seg):
        k2 = (k + 1) % seg
        faces.append((2 * k, 2 * k2, 2 * k2 + 1, 2 * k + 1))
    if caps:
        faces.append(tuple(2 * k for k in reversed(range(seg))))
        faces.append(tuple(2 * k + 1 for k in range(seg)))
    return Mesh(vs, faces)


def oriented(m: Mesh, color: QColor, pid: str, alpha: int = 255, cull: bool = True) -> Mesh:
    m.color = color
    m.pid = pid
    m.alpha = alpha
    m.cull = cull
    return m


class Scene3D(Canvas):
    """Orbit camera over a list of meshes supplied by :meth:`build_meshes`."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-1, -1, 2, 2))
        self.page = page
        self.yaw = math.radians(-35)
        self.pitch = math.radians(22)
        self.dist = 3.0
        self.radius = 1000.0
        self.target: Vec = (0.0, 0.0, 0.0)
        self._orbit: QPointF | None = None
        self.grid = False

    def build_meshes(self) -> list[Mesh]:     # pragma: no cover - overridden
        return []

    def reset_view(self) -> None:
        self.yaw = math.radians(-35)
        self.pitch = math.radians(22)
        self.dist = 3.0
        self.update()

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)  # text direction follows its own script
        p.setRenderHint(QPainter.RenderHint.Antialiasing, bool(self.ctx.settings["antialias"]))
        bg = THEME.c("canvas")
        p.fillRect(self.rect(), bg)
        self.hits = []
        meshes = self.build_meshes()
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        f = min(self.width(), self.height()) * 0.9
        cam_d = self.radius * self.dist
        W2, H2 = self.width() / 2, self.height() / 2 + 10
        light = norm((-0.4, 0.8, 0.45))
        polys = []
        tx, ty, tz = self.target
        # floor grid (z-up world: x forward, y left, z up)
        self._floor(p, cy, sy, cp, sp, f, cam_d, W2, H2)
        for m in meshes:
            cam = []
            for (x, y, z) in m.verts:
                x -= tx
                y -= ty
                z -= tz
                # yaw around z, then pitch around the camera x axis
                xr = x * cy - y * sy
                yr = x * sy + y * cy
                zc = z * cp - yr * sp
                yc = yr * cp + z * sp
                cam.append((xr, zc, yc + cam_d))
            base = m.color
            for face in m.faces:
                pts = [cam[i] for i in face]
                if any(pt[2] <= 1.0 for pt in pts):
                    continue
                n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
                if len(pts) > 3 and dot(n, n) < 1e-12:
                    n = cross(sub(pts[2], pts[0]), sub(pts[3], pts[0]))
                nn = norm(n)
                view = norm(mul(pts[0], -1.0))
                facing = dot(nn, view)
                if m.cull and facing <= 0:
                    continue
                # world-space lambert using camera-space normal against a camera-space light
                lam = abs(dot(nn, light)) if not m.cull else max(0.0, dot(nn, light))
                shade = 0.38 + 0.62 * lam
                col = QColor(min(255, int(base.red() * shade)), min(255, int(base.green() * shade)),
                             min(255, int(base.blue() * shade)), m.alpha)
                proj = QPolygonF([QPointF(W2 + pt[0] / pt[2] * f, H2 - pt[1] / pt[2] * f) for pt in pts])
                depth = sum(pt[2] for pt in pts) / len(pts)
                polys.append((depth, proj, col, m))
        polys.sort(key=lambda q: -q[0])
        line = THEME.c("line")
        for depth, proj, col, m in polys:
            if m.edges:
                p.setPen(cpen(mix(col, line, 0.5), 0.6))
            elif col.alpha() < 255:
                p.setPen(Qt.PenStyle.NoPen)
            else:
                p.setPen(cpen(col, 0.6))
            p.setBrush(col)
            p.drawPolygon(proj)
            if m.pid:
                path = QPainterPath()
                path.addPolygon(proj)
                self.hits.append((path, m.pid))
        if self.hover:
            for path, pid in self.hits:
                if pid == self.hover:
                    p.setPen(cpen(THEME.c("selection", 140), 1))
                    p.setBrush(THEME.c("selection", 22))
                    p.drawPath(path)
        self.paint_overlay(p)
        p.end()

    def _floor(self, p: QPainter, cy: float, sy: float, cp: float, sp: float, f: float, cam_d: float,
               W2: float, H2: float) -> None:
        r = self.radius * 1.6
        z = self.floor_z() - self.target[2]
        step = r / 8
        p.setPen(cpen(THEME.c("grid"), 1))

        def pr(x: float, y: float) -> QPointF | None:
            x -= self.target[0]
            y -= self.target[1]
            xr = x * cy - y * sy
            yr = x * sy + y * cy
            zc = z * cp - yr * sp
            yc = yr * cp + z * sp + cam_d
            if yc <= 1:
                return None
            return QPointF(W2 + xr / yc * f, H2 - zc / yc * f)

        k = -r
        while k <= r + 1e-6:
            a, b = pr(k, -r), pr(k, r)
            if a and b:
                p.drawLine(a, b)
            a, b = pr(-r, k), pr(r, k)
            if a and b:
                p.drawLine(a, b)
            k += step

    def floor_z(self) -> float:
        return -self.radius * 0.5

    # orbit controls replace the 2D pan
    def mousePressEvent(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.MouseButton.LeftButton:
            self._orbit = ev.position()
            self._moved = False

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        if self._orbit is not None:
            d = ev.position() - self._orbit
            if abs(d.x()) + abs(d.y()) > 2:
                self._moved = True
            self.yaw += d.x() * 0.008
            self.pitch = max(math.radians(-80), min(math.radians(85), self.pitch + d.y() * 0.006))
            self._orbit = ev.position()
            self.update()
            return
        h = self._hit(ev.position())
        if h != self.hover:
            self.hover = h
            self.setCursor(Qt.CursorShape.PointingHandCursor if h else Qt.CursorShape.OpenHandCursor)
            self.update()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.MouseButton.LeftButton:
            if not self._moved:
                h = self._hit(ev.position())
                if h:
                    self.partClicked.emit(h, ev.globalPosition().toPoint())
            self._orbit = None

    def wheelEvent(self, ev: QWheelEvent) -> None:
        self.dist = max(1.2, min(8.0, self.dist * (0.999 ** ev.angleDelta().y())))
        self.update()


# ============================================================================ engine model
class Engine3D(Scene3D):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, page)
        self.dist = 1.75
        self.pitch = math.radians(26)
        self.yaw = math.radians(-42)

    def floor_z(self) -> float:
        e = self.ctx.design.engine
        return -e.stroke * 0.5 - 90

    def build_meshes(self) -> list[Mesh]:
        e = self.ctx.design.engine
        g = E.geometry(e)
        n = int(e.cylinders)
        a = e.stroke / 2
        L = e.rod_length
        B = e.bore
        phases = E.cylinder_phases(e)
        pitch = B + 12
        twin = e.layout in ("v", "boxer")
        throws = (n + 1) // 2 if twin else n
        length = throws * pitch
        explode = self.page.demo.get("explode", 0.0)
        self.radius = max(length + 140, (a + L + B) * 2) * 0.62
        self.target = (0.0, 0.0, (a + L) * 0.35 if e.layout != "boxer" else 0.0)
        th = self.page.theta
        out: list[Mesh] = []
        metal = THEME.c("metal")
        dark = THEME.c("metal_dark")
        hot = THEME.c("hot")
        # main journal
        out.append(oriented(cylinder((-length / 2 - 40, 0, 0), (length / 2 + 40, 0, 0), 14, 12), dark, "crankshaft"))
        fly_x = -length / 2 - 60
        out.append(oriented(cylinder((fly_x - 18, 0, 0), (fly_x, 0, 0), a + 70, 28), mix(dark, metal, 0.3), "flywheel"))
        for i in range(n):
            slot = i // 2 if twin else i
            x = -length / 2 + pitch * (slot + 0.5) + (10 if twin and i % 2 else 0)
            d = math.radians(E.bank_direction(e, i))
            local = (th - phases[i]) % 720.0
            pin_ang = d + math.radians(local)
            # world: x along the crank, y lateral, z up
            pin = (x, a * math.sin(pin_ang), a * math.cos(pin_ang))
            ax = (0.0, math.sin(d), math.cos(d))
            tr = math.radians(local)
            s = a * math.cos(tr) + math.sqrt(L * L - (a * math.sin(tr)) ** 2)
            pin_w = mul(ax, s)
            pin_w = (x, pin_w[1], pin_w[2])
            ex = mul(ax, explode * 140)
            # crank throw (web + pin)
            web_c = mul(add(pin, (x, 0, 0)), 0.5)
            web_c = (x - B * 0.22, web_c[1], web_c[2])
            arm = norm((0.0, pin[1], pin[2]))
            perp = (0.0, -arm[2], arm[1])
            out.append(oriented(box(web_c, (14, a + 34, 46), ((1, 0, 0), arm, perp)), dark, "crankshaft"))
            out.append(oriented(box((x + B * 0.22, web_c[1], web_c[2]), (14, a + 34, 46), ((1, 0, 0), arm, perp)),
                                dark, "crankshaft"))
            cw = mul(arm, -(a * 0.7 + 10))
            out.append(oriented(box((x - B * 0.22, cw[1], cw[2]), (14, a * 0.9 + 20, B * 0.9), ((1, 0, 0), arm, perp)),
                                mix(dark, THEME.c("cast"), 0.4), "counterweight"))
            out.append(oriented(box((x + B * 0.22, cw[1], cw[2]), (14, a * 0.9 + 20, B * 0.9), ((1, 0, 0), arm, perp)),
                                mix(dark, THEME.c("cast"), 0.4), "counterweight"))
            out.append(oriented(cylinder((x - B * 0.2, pin[1], pin[2]), (x + B * 0.2, pin[1], pin[2]), B * 0.14, 10),
                                metal, "crankshaft"))
            # rod
            rd = norm(sub(pin_w, pin))
            rperp = norm(cross(rd, (1.0, 0.0, 0.0)))
            mid = mul(add(add(pin, ex), add(pin_w, ex)), 0.5)
            out.append(oriented(box(mid, (B * 0.12, L, B * 0.2), ((1, 0, 0), rd, rperp)), mix(metal, dark, 0.35), "conrod"))
            # piston
            crown = add(add(pin_w, ex), mul(ax, B * 0.34))
            skirt = add(add(pin_w, ex), mul(ax, -B * 0.32))
            stroke = E.stroke_name(local)
            col = mix(metal, hot, 0.55) if stroke == "power" and local < 420 else metal
            out.append(oriented(cylinder(skirt, crown, B / 2 - 1, 20), col, "piston"))
            # cylinder liner (see-through)
            deck = mul(ax, a + L + B * 0.34 + g.vc / g.area * 1000)
            liner_top = (x, deck[1], deck[2])
            liner_bot = add((x, 0, 0), mul(ax, L - a))
            out.append(oriented(cylinder(liner_bot, liner_top, B / 2 + 3, 20, caps=False), THEME.c("accent2"),
                                "cylinder", alpha=46, cull=False))
        # block castings: one per bank, along that bank's cylinder axis (see-through)
        banks = sorted({E.bank_direction(e, i) for i in range(n)})
        deck_h = a + L + B * 0.34 + g.vc / g.area * 1000
        for dirdeg in banks:
            d = math.radians(dirdeg)
            ax = (0.0, math.sin(d), math.cos(d))
            perp = (0.0, math.cos(d), -math.sin(d))
            lo = L - a - B * 0.2
            mid_r = (lo + deck_h) / 2
            centre = (0.0, ax[1] * mid_r, ax[2] * mid_r)
            out.append(oriented(box(centre, (length + 30, deck_h - lo, B + 34), ((1, 0, 0), ax, perp)),
                                THEME.c("cast"), "block", alpha=40, cull=False))
            hc = deck_h + B * 0.45
            out.append(oriented(box((0.0, ax[1] * hc, ax[2] * hc), (length + 30, B * 0.9, B + 40), ((1, 0, 0), ax, perp)),
                                mix(THEME.c("cast"), THEME.c("metal"), 0.2), "head", alpha=55, cull=False))
        if self.radius < 1:
            self.radius = 1
        return out

    def paint_overlay(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        from ..i18n import t
        self.label(p, QPointF(20, 26), f"{t('e.' + e.layout)}{e.cylinders}  ·  {E.geometry(e).displacement_cc:,.0f} cm³"
                   .replace(",", " "), THEME.c("text"), 11, bold=True)
        self.label(p, QPointF(20, 48), f"θ = {self.page.theta % 720:6.1f}°", THEME.c("dim"), 9, mono=True)


# ============================================================================ car model
def _profile_z(prof: list[list[float]], u: float) -> float:
    """Catmull-Rom through the profile points (x and z as fractions), sampled at x = u."""
    pts = sorted(prof, key=lambda q: q[0])
    for i in range(len(pts) - 1):
        x1, z1 = pts[i]
        x2, z2 = pts[i + 1]
        if x1 <= u <= x2:
            z0 = pts[i - 1][1] if i > 0 else z1
            z3 = pts[i + 2][1] if i + 2 < len(pts) else z2
            s = 0.0 if x2 == x1 else (u - x1) / (x2 - x1)
            s2, s3 = s * s, s * s * s
            z = 0.5 * ((2 * z1) + (-z0 + z2) * s + (2 * z0 - 5 * z1 + 4 * z2 - z3) * s2 + (-z0 + 3 * z1 - 3 * z2 + z3) * s3)
            return max(min(z, max(z1, z2) + 0.03), min(z1, z2) - 0.03)
    return pts[-1][1]


def body_sections(design, n: int = 52) -> list[tuple[float, float, float, float]]:
    """(x, top z, belt z, half width) stations along the car, in mm, x from the front bumper."""
    b = design.body
    out = []
    for k in range(n + 1):
        u = k / n
        top = b.height * _profile_z(b.profile, u)
        belt = min(top, b.height * 0.62)
        taper = 1.0 - 0.10 * (abs(u - 0.5) * 2) ** 3
        out.append((u * b.length, top, belt, b.width / 2 * taper))
    return out


class Car3D(Scene3D):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, page)
        self.dist = 2.2
        self.pitch = math.radians(18)

    def floor_z(self) -> float:
        return 0.0

    def build_meshes(self) -> list[Mesh]:
        d = self.ctx.design
        b = d.body
        self.radius = b.length * 0.6
        self.target = (b.length / 2, 0.0, b.height * 0.4)
        demo = self.page.demo
        xray = demo.get("xray", False)
        explode = demo.get("explode", 0.0)
        alpha = 70 if xray else 255
        secs = body_sections(d)
        clr = b.ground_clearance
        lower = Mesh()
        glass = Mesh()
        for (x, top, belt, hw) in secs:
            roof_w = hw * 0.74
            mid = belt * 0.55 + clr * 0.45
            ring_low = [(x, -hw * 0.86, clr), (x, -hw * 0.97, clr + (mid - clr) * 0.35), (x, -hw, mid),
                        (x, -hw * 0.97, belt), (x, hw * 0.97, belt), (x, hw, mid),
                        (x, hw * 0.97, clr + (mid - clr) * 0.35), (x, hw * 0.86, clr)]
            lower.verts.extend(ring_low)
            gtop = max(top, belt)
            ring_g = [(x, -hw * 0.97, belt), (x, -roof_w, gtop), (x, roof_w, gtop), (x, hw * 0.97, belt)]
            glass.verts.extend(ring_g)
        nl = 8
        ng = 4
        for k in range(len(secs) - 1):
            for j in range(nl):
                j2 = (j + 1) % nl
                a0, a1 = k * nl + j, k * nl + j2
                b0, b1 = (k + 1) * nl + j, (k + 1) * nl + j2
                lower.faces.append((a0, b0, b1, a1))
            for j in range(ng - 1):
                a0, a1 = k * ng + j, k * ng + j + 1
                b0, b1 = (k + 1) * ng + j, (k + 1) * ng + j + 1
                glass.faces.append((a0, b0, b1, a1))
        lower.faces.append(tuple(range(nl)))
        last = (len(secs) - 1) * nl
        lower.faces.append(tuple(last + j for j in reversed(range(nl))))
        paint = THEME.c("accent")
        out = [oriented(lower, paint, "profile", alpha, cull=not xray)]
        # lights
        for side in (-1, 1):
            out.append(oriented(box((22, side * b.width * 0.33, b.height * 0.50), (14, b.width * 0.18, 70)),
                                THEME.c("warn"), "profile", 255))
            out.append(oriented(box((b.length - 16, side * b.width * 0.36, b.height * 0.58), (14, b.width * 0.16, 60)),
                                THEME.c("bad"), "profile", 255))
        gcol = mix(THEME.c("accent2"), THEME.c("canvas"), 0.55)
        out.append(oriented(glass, gcol, "profile", min(alpha, 150), cull=False))
        # wheels
        tf = C.safe_tyre(d.tyres.front)
        trr = C.safe_tyre(d.tyres.rear)
        x_f = b.front_overhang
        x_r = b.front_overhang + b.wheelbase
        for (x, size, track, pid) in ((x_f, tf, b.track_front, "contact"), (x_r, trr, b.track_rear, "contact")):
            rr = size.diameter / 2
            if not xray:
                for side in (-1, 1):
                    arch = Mesh()
                    yy = side * (b.width / 2 * 0.985 + 3)
                    seg = 14
                    arch.verts.append((x, yy, rr))
                    for k in range(seg + 1):
                        a = math.pi * k / seg
                        arch.verts.append((x - (rr + 45) * math.cos(a), yy, rr + (rr + 45) * math.sin(a)))
                    for k in range(seg):
                        arch.faces.append((0, k + 1, k + 2))
                    out.append(oriented(arch, mix(THEME.c("rubber"), THEME.c("canvas"), 0.4), "profile", 255, cull=False))
            for side in (-1, 1):
                yc = side * (track / 2) + side * explode * 160
                y0 = yc - size.width / 2
                y1 = yc + size.width / 2
                out.append(oriented(cylinder((x, y0, rr), (x, y1, rr), rr, 22), THEME.c("rubber"), "tread"))
                rim = size.rim * 25.4 / 2
                out.append(oriented(cylinder((x, y1 if side > 0 else y0, rr), (x, (y1 + 2) if side > 0 else (y0 - 2), rr),
                                             rim, 18), THEME.c("metal"), "rim"))
                disc = (d.brakes.disc_front if x == x_f else d.brakes.disc_rear) / 2
                out.append(oriented(cylinder((x, yc - side * size.width * 0.25, rr), (x, yc - side * size.width * 0.1, rr),
                                             disc, 16), THEME.c("metal_dark"), "disc"))
        if demo.get("engine", True):
            e = d.engine
            eng_len = (e.bore + 12) * ((e.cylinders + 1) // 2 if e.layout in ("v", "boxer") else e.cylinders) + 120
            eh = e.stroke + e.rod_length + e.bore * 1.4
            ew = e.bore * (2.6 if e.layout == "v" else 3.4 if e.layout == "boxer" else 1.6) + 120
            ex = b.front_overhang * 0.62 + (0 if d.driveline.drive == "fwd" else eng_len * 0.15)
            ez = clr + eh / 2 + 70 + explode * 380
            transverse = d.driveline.drive == "fwd"
            size = (ew, eng_len, eh) if transverse else (eng_len, ew, eh)
            out.append(oriented(box((ex, 0, ez), size), THEME.c("cast"), "block", 255))
            gb = (ex + (0 if transverse else eng_len / 2 + 220), (eng_len / 2 + 160) if transverse else 0, clr + 220 + explode * 220)
            out.append(oriented(box(gb, (300, 320, 300) if transverse else (440, 260, 260)), mix(THEME.c("cast"), THEME.c("metal"), 0.3),
                                "countershaft", 255))
            rr_f = tf.diameter / 2
            rr_r = trr.diameter / 2
            if d.driveline.drive in ("rwd", "awd"):
                out.append(oriented(cylinder((gb[0] + 220, 0, clr + 200), (x_r - 150, 0, rr_r), 40, 10),
                                    THEME.c("metal_dark"), "propshaft"))
                out.append(oriented(box((x_r, 0, rr_r), (260, 300, 240)), THEME.c("metal_dark"), "ring_gear"))
                out.append(oriented(cylinder((x_r, -b.track_rear / 2 + 120, rr_r), (x_r, b.track_rear / 2 - 120, rr_r), 22, 8),
                                    THEME.c("metal"), "halfshaft"))
            if d.driveline.drive in ("fwd", "awd"):
                out.append(oriented(cylinder((x_f, -b.track_front / 2 + 120, rr_f), (x_f, b.track_front / 2 - 120, rr_f), 22, 8),
                                    THEME.c("metal"), "halfshaft"))
            # springs/dampers
            for x, track, rr in ((x_f, b.track_front, rr_f), (x_r, b.track_rear, rr_r)):
                for side in (-1, 1):
                    y = side * (track / 2 - 140)
                    out.append(oriented(cylinder((x, y, rr + 40), (x, y * 0.95, rr + 420), 48, 10), THEME.c("accent2"),
                                        "spring", 255))
            # fuel tank
            out.append(oriented(box((x_r - 420, 0, clr + 130), (520, b.width * 0.6, 220)), mix(THEME.c("metal_dark"), THEME.c("fuel"), 0.3),
                                "fuel_tank", 255))
        if d.aero.wing:
            wy = b.width * 0.42
            wx = b.length * 0.94
            wz = b.height * 0.86 + 60
            out.append(oriented(box((wx, 0, wz), (300, 2 * wy, 18),
                                    ((math.cos(math.radians(d.aero.wing_angle)), 0, -math.sin(math.radians(d.aero.wing_angle))),
                                     (0, 1, 0), (math.sin(math.radians(d.aero.wing_angle)), 0, math.cos(math.radians(d.aero.wing_angle))))),
                                THEME.c("rubber"), "wing", 255))
            for side in (-1, 1):
                out.append(oriented(box((wx, side * wy * 0.6, wz - 70), (40, 12, 130)), THEME.c("rubber"), "wing", 255))
        return out

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        from ..i18n import t
        rep = self.ctx.analysis.report
        pw, unit = self.ctx.power(rep.engine.peak_power_kw)
        self.label(p, QPointF(20, 26), d.name, THEME.c("text"), 13, bold=True)
        self.label(p, QPointF(20, 50), f"{t('e.' + d.body.style)} · {t('e.' + d.driveline.drive)} · {pw:.0f} {unit} · "
                   f"{rep.mass:,.0f} kg".replace(",", " "), THEME.c("dim"), 9)

"""Everything between the flywheel and the road, plus the body around it:
clutch, gearbox, differential, tyres, aerodynamics, suspension, brakes and steering."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .design import CarDesign
from .engine import clamp

G = 9.81

# ================================================================ tyres
COMPOUNDS = {
    #             mu peak, Pacejka B, C, E, load sensitivity
    "eco": (0.90, 9.0, 1.65, 0.20, 0.10),
    "street": (1.00, 10.0, 1.65, 0.10, 0.10),
    "sport": (1.10, 11.5, 1.60, 0.00, 0.11),
    "semi_slick": (1.25, 13.0, 1.55, -0.10, 0.12),
    "winter": (0.80, 8.0, 1.70, 0.30, 0.08),
}


@dataclass
class TyreSize:
    width: float        # mm
    aspect: float       # %
    rim: float          # inch
    construction: str = "R"

    @property
    def sidewall(self) -> float:
        return self.width * self.aspect / 100.0

    @property
    def diameter(self) -> float:
        return self.rim * 25.4 + 2.0 * self.sidewall

    @property
    def radius_m(self) -> float:
        # loaded rolling radius is ~97 % of the free radius
        return self.diameter / 2000.0 * 0.97

    @property
    def circumference(self) -> float:
        return math.pi * self.diameter / 1000.0

    def label(self) -> str:
        return f"{self.width:g}/{self.aspect:g} {self.construction}{self.rim:g}"


_TYRE_RE = re.compile(r"^\s*(\d{3})\s*/\s*(\d{2})\s*([RZB]?)\s*R?\s*(\d{2}(?:\.\d)?)\s*$", re.I)


def parse_tyre(text: str) -> TyreSize:
    m = _TYRE_RE.match(text.replace("ZR", "R").replace("zr", "R"))
    if not m:
        raise ValueError(f"tyre size not understood: {text!r} (expected e.g. 225/45 R17)")
    return TyreSize(float(m.group(1)), float(m.group(2)), float(m.group(4)), (m.group(3) or "R").upper())


def safe_tyre(text: str) -> TyreSize:
    try:
        return parse_tyre(text)
    except ValueError:
        return TyreSize(205.0, 55.0, 16.0)


def tyre_mu(design: CarDesign, load: float, nominal: float = 4000.0) -> float:
    mu, _, _, _, sens = COMPOUNDS.get(design.tyres.compound, COMPOUNDS["street"])
    t = safe_tyre(design.tyres.front)
    width_gain = 1.0 + (t.width - 205.0) * 0.0009
    p = design.tyres.pressure
    pressure = 1.0 - 0.06 * abs(p - 2.3)
    return mu * width_gain * pressure * (1.0 - sens * (load - nominal) / nominal)


def pacejka(slip: float, load: float, design: CarDesign, lateral: bool = False) -> float:
    """Magic formula force (N) for a slip ratio (longitudinal) or slip angle in degrees (lateral)."""
    _, b, c, e, _ = COMPOUNDS.get(design.tyres.compound, COMPOUNDS["street"])
    mu = tyre_mu(design, load)
    d = mu * load
    x = slip * 100.0 if not lateral else slip
    if lateral:
        b = b * 0.115
    else:
        b = b * 0.1
    bx = b * x
    return d * math.sin(c * math.atan(bx - e * (bx - math.atan(bx))))


# ================================================================ aero
def frontal_area(design: CarDesign) -> float:
    if design.aero.frontal_area > 0:
        return design.aero.frontal_area
    b = design.body
    return (b.width / 1000.0) * ((b.height - b.ground_clearance) / 1000.0) * 0.86


def wing_cl(design: CarDesign) -> float:
    if not design.aero.wing:
        return 0.0
    a = clamp(design.aero.wing_angle, -5.0, 25.0)
    return -(0.25 + 0.09 * a) * design.aero.wing_area / max(frontal_area(design), 0.1)


def wing_cd(design: CarDesign) -> float:
    if not design.aero.wing:
        return 0.0
    cl = wing_cl(design)
    return 0.02 + 0.12 * cl * cl


@dataclass
class AeroForces:
    drag: float          # N
    lift_front: float    # N (negative = downforce)
    lift_rear: float
    power: float         # W to push through the air


def aero_forces(design: CarDesign, v: float) -> AeroForces:
    a = design.aero
    q = 0.5 * a.air_density * v * v
    area = frontal_area(design)
    cd = a.cd + wing_cd(design)
    drag = q * cd * area
    lf = q * a.cl_front * area
    lr = q * (a.cl_rear + wing_cl(design)) * area
    return AeroForces(drag, lf, lr, drag * v)


def drag_coefficient(design: CarDesign) -> float:
    return design.aero.cd + wing_cd(design)


# ================================================================ mass
def total_mass(design: CarDesign) -> float:
    return design.body.curb_mass + design.body.driver_mass


MATERIAL_FACTOR = {"steel": 1.0, "aluminium": 0.86, "carbon": 0.74}


def body_in_white(design: CarDesign) -> float:
    b = design.body
    volume = b.length * b.width * b.height / 1e9
    return volume * 26.0 * MATERIAL_FACTOR.get(b.material, 1.0)


@dataclass
class AxleLoads:
    front: float      # N
    rear: float       # N


def static_loads(design: CarDesign) -> AxleLoads:
    w = total_mass(design) * G
    f = design.body.front_weight
    return AxleLoads(w * f, w * (1.0 - f))


def loads(design: CarDesign, v: float, ax: float) -> AxleLoads:
    """Axle loads with longitudinal acceleration ``ax`` (m/s², + = speeding up) and aero."""
    s = static_loads(design)
    m = total_mass(design)
    h = design.body.cog_height / 1000.0
    l = design.body.wheelbase / 1000.0
    transfer = m * ax * h / l
    a = aero_forces(design, v)
    return AxleLoads(max(s.front - transfer - a.lift_front, 0.0), max(s.rear + transfer - a.lift_rear, 0.0))


# ================================================================ clutch & gearbox
def clutch_capacity(design: CarDesign) -> float:
    t = design.transmission
    ro = t.clutch_outer / 2000.0
    ri = t.clutch_inner / 2000.0
    r_eff = 2.0 / 3.0 * (ro ** 3 - ri ** 3) / (ro ** 2 - ri ** 2)
    return t.clutch_mu * t.clutch_clamp * r_eff * t.clutch_surfaces


def driveline_efficiency(design: CarDesign, gear_ratio: float) -> float:
    eff = design.transmission.mesh_efficiency
    meshes = 1 if abs(gear_ratio - 1.0) < 1e-6 else 2
    e = eff ** (meshes + 1)          # gear pair(s) + final drive
    if design.driveline.drive == "awd":
        e *= 0.97
    elif design.driveline.drive == "rwd":
        e *= 0.985
    return e


def wheel_radius(design: CarDesign) -> float:
    if design.driveline.drive == "fwd":
        return safe_tyre(design.tyres.front).radius_m
    return safe_tyre(design.tyres.rear).radius_m


def speed_at(design: CarDesign, rpm: float, gear: int) -> float:
    """Road speed (m/s) at an engine speed in a gear (1-based)."""
    r = design.transmission.gears[gear - 1] * design.transmission.final_drive
    return rpm * 2.0 * math.pi / 60.0 / r * wheel_radius(design)


def rpm_at(design: CarDesign, v: float, gear: int) -> float:
    r = design.transmission.gears[gear - 1] * design.transmission.final_drive
    return v / wheel_radius(design) * r * 60.0 / (2.0 * math.pi)


@dataclass
class GearRow:
    gear: int
    ratio: float
    overall: float
    top_kmh: float       # at redline
    kmh_per_1000: float
    drop_rpm: float      # engine rpm after an upshift at shift_rpm


def gear_table(design: CarDesign) -> list[GearRow]:
    t = design.transmission
    rows = []
    for i, r in enumerate(t.gears):
        nxt = t.gears[i + 1] if i + 1 < len(t.gears) else None
        rows.append(GearRow(
            gear=i + 1, ratio=r, overall=r * t.final_drive,
            top_kmh=speed_at(design, design.engine.redline, i + 1) * 3.6,
            kmh_per_1000=speed_at(design, 1000.0, i + 1) * 3.6,
            drop_rpm=t.shift_rpm * nxt / r if nxt else 0.0,
        ))
    return rows


def gear_teeth(ratio: float, total: int = 60) -> tuple[int, int]:
    """A drive/driven tooth pair whose ratio is close to ``ratio`` and whose sum is ``total``."""
    best = (20, 20)
    err = 1e9
    for z1 in range(12, total - 11):
        z2 = total - z1
        e = abs(z2 / z1 - ratio)
        if e < err:
            err = e
            best = (z1, z2)
    return best


# ================================================================ differential
@dataclass
class DiffSplit:
    left: float          # Nm
    right: float         # Nm
    locked_fraction: float


def differential_split(design: CarDesign, torque: float, grip_left: float, grip_right: float) -> DiffSplit:
    """How the differential divides ``torque`` between two wheels whose grip limits
    (Nm at the wheel) are ``grip_left`` / ``grip_right``."""
    d = design.driveline
    low = min(grip_left, grip_right)
    if d.differential == "locked":
        left = min(torque / 2.0 + max(0.0, torque / 2.0 - grip_right), grip_left)
        right = min(torque - left, grip_right)
        return DiffSplit(left, right, 1.0)
    if d.differential == "open":
        each = min(torque / 2.0, low)
        return DiffSplit(each, each, 0.0)
    if d.differential == "torsen":
        high = min(low * d.torsen_bias, max(grip_left, grip_right))
        tl = low if grip_left <= grip_right else high
        tr = high if grip_left <= grip_right else low
        s = tl + tr
        k = min(1.0, torque / s) if s > 0 else 0.0
        return DiffSplit(tl * k, tr * k, (d.torsen_bias - 1.0) / d.torsen_bias)
    # clutch-type LSD: locking torque = preload + ramp * input
    lock = d.lsd_preload + d.lsd_ramp * torque
    weak = min(torque / 2.0, low)
    strong = min(torque - weak, weak + lock, max(grip_left, grip_right))
    if grip_left <= grip_right:
        return DiffSplit(weak, strong, clamp(lock / max(torque, 1.0), 0.0, 1.0))
    return DiffSplit(strong, weak, clamp(lock / max(torque, 1.0), 0.0, 1.0))


def corner_wheel_speeds(design: CarDesign, v: float, radius: float) -> tuple[float, float]:
    """Inner and outer driven-wheel speeds (m/s) in a turn of path radius ``radius``."""
    track = (design.body.track_front if design.driveline.drive == "fwd" else design.body.track_rear) / 1000.0
    if radius <= 0:
        return v, v
    return v * (radius - track / 2.0) / radius, v * (radius + track / 2.0) / radius


# ================================================================ suspension
@dataclass
class CornerRates:
    spring: float        # N/m at the wheel
    natural_freq: float  # Hz (sprung)
    damping_ratio: float
    wheel_hop: float     # Hz (unsprung)
    sprung_mass: float   # kg per corner


def corner_rates(design: CarDesign, front: bool = True) -> CornerRates:
    s = design.suspension
    k_spring = (s.spring_front if front else s.spring_rear) * 1000.0
    mr = s.motion_ratio_front if front else s.motion_ratio_rear
    k_wheel = k_spring * mr * mr
    k_tyre = s.tyre_rate * 1000.0
    k_ride = k_wheel * k_tyre / (k_wheel + k_tyre)
    st = static_loads(design)
    unsprung = s.unsprung_front if front else s.unsprung_rear
    corner = (st.front if front else st.rear) / G / 2.0 - unsprung
    corner = max(corner, 50.0)
    c = s.damper_front if front else s.damper_rear
    fn = math.sqrt(k_ride / corner) / (2.0 * math.pi)
    zeta = c / (2.0 * math.sqrt(k_ride * corner))
    hop = math.sqrt((k_wheel + k_tyre) / unsprung) / (2.0 * math.pi)
    return CornerRates(k_wheel, fn, zeta, hop, corner)


@dataclass
class QuarterCarRun:
    t: list[float] = field(default_factory=list)
    road: list[float] = field(default_factory=list)     # m
    body: list[float] = field(default_factory=list)     # m
    wheel: list[float] = field(default_factory=list)    # m
    body_acc: list[float] = field(default_factory=list) # m/s^2
    tyre_load: list[float] = field(default_factory=list)  # N (dynamic)


def road_profile(kind: str, x: float) -> float:
    if kind == "bump":
        return 0.05 * math.sin(math.pi * (x - 2.0) / 0.6) ** 2 if 2.0 <= x <= 2.6 else 0.0
    if kind == "pothole":
        return -0.04 * math.sin(math.pi * (x - 2.0) / 0.5) ** 2 if 2.0 <= x <= 2.5 else 0.0
    if kind == "step":
        return 0.03 if x >= 2.0 else 0.0
    if kind == "washboard":
        return 0.012 * math.sin(2.0 * math.pi * x / 0.9) if x >= 1.0 else 0.0
    if kind == "speed_hump":
        return 0.08 * math.sin(math.pi * (x - 2.0) / 3.7) ** 2 if 2.0 <= x <= 5.7 else 0.0
    return 0.0


def quarter_car(design: CarDesign, front: bool = True, road: str = "bump", speed_kmh: float = 30.0,
                duration: float = 2.5, dt: float = 0.0005) -> QuarterCarRun:
    s = design.suspension
    r = corner_rates(design, front)
    ms = r.sprung_mass
    mu = s.unsprung_front if front else s.unsprung_rear
    ks = r.spring
    kt = s.tyre_rate * 1000.0
    c = s.damper_front if front else s.damper_rear
    v = speed_kmh / 3.6
    zb = vb = zw = vw = 0.0
    out = QuarterCarRun()
    n = int(duration / dt)
    every = max(1, int(0.004 / dt))
    for i in range(n):
        t = i * dt
        zr = road_profile(road, v * t)
        fs = ks * (zw - zb) + c * (vw - vb)
        ft = kt * (zr - zw)
        if ft < -(ms + mu) * G:          # tyre leaves the road
            ft = -(ms + mu) * G
        ab = fs / ms
        aw = (-fs + ft) / mu
        vb += ab * dt
        zb += vb * dt
        vw += aw * dt
        zw += vw * dt
        if i % every == 0:
            out.t.append(t)
            out.road.append(zr)
            out.body.append(zb)
            out.wheel.append(zw)
            out.body_acc.append(ab)
            out.tyre_load.append(ft)
    return out


@dataclass
class LinkagePose:
    travel: float                     # mm (+ = bump)
    camber: float                     # deg
    lower_outer: tuple[float, float]
    upper_outer: tuple[float, float]
    lower_inner: tuple[float, float]
    upper_inner: tuple[float, float]
    track_change: float               # mm


def wishbone_pose(design: CarDesign, travel: float) -> LinkagePose:
    """Front double-wishbone (or MacPherson) geometry in the front view, solved as a four-bar
    linkage.  Coordinates in mm, y up, x outward from the car centre."""
    s = design.suspension
    half = design.body.track_front / 2.0
    wheel_c = 300.0
    li = (half - s.lower_arm - 60.0, 150.0)
    lo0 = (li[0] + s.lower_arm, 150.0)
    if s.front_type == "macpherson":
        top = (half - 140.0, 150.0 + s.upright + 380.0)
        ang = math.asin(clamp(travel / s.lower_arm, -0.9, 0.9))
        lo = (li[0] + s.lower_arm * math.cos(ang), li[1] + s.lower_arm * math.sin(ang))
        dx, dy = top[0] - lo[0], top[1] - lo[1]
        tilt = math.degrees(math.atan2(dx, dy))
        base = math.degrees(math.atan2(top[0] - lo0[0], top[1] - lo0[1]))
        camber = s.static_camber + (tilt - base)
        uo = (lo[0] + dx * s.upright / math.hypot(dx, dy), lo[1] + dy * s.upright / math.hypot(dx, dy))
        return LinkagePose(travel, camber, lo, uo, li, top, (lo[0] - lo0[0]) * 2.0)
    ui = (half - s.upper_arm - 40.0, 150.0 + s.upright - 20.0)
    ang = math.asin(clamp(travel / s.lower_arm, -0.9, 0.9))
    lo = (li[0] + s.lower_arm * math.cos(ang), li[1] + s.lower_arm * math.sin(ang))
    # upper ball joint: distance upright from lo and upper_arm from ui
    d = math.hypot(ui[0] - lo[0], ui[1] - lo[1])
    r0, r1 = s.upright, s.upper_arm
    a = (r0 * r0 - r1 * r1 + d * d) / (2.0 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    px = lo[0] + a * (ui[0] - lo[0]) / d
    py = lo[1] + a * (ui[1] - lo[1]) / d
    uo = (px + h * (ui[1] - lo[1]) / d, py - h * (ui[0] - lo[0]) / d)
    if uo[1] < lo[1]:
        uo = (px - h * (ui[1] - lo[1]) / d, py + h * (ui[0] - lo[0]) / d)
    tilt = math.degrees(math.atan2(uo[0] - lo[0], uo[1] - lo[1]))
    camber = s.static_camber + tilt
    _ = wheel_c
    return LinkagePose(travel, camber, lo, uo, li, ui, (lo[0] - lo0[0]) * 2.0)


def camber_curve(design: CarDesign, lo: float = -80.0, hi: float = 80.0, n: int = 33) -> list[tuple[float, float]]:
    base = wishbone_pose(design, 0.0).camber
    out = []
    for i in range(n):
        tr = lo + (hi - lo) * i / (n - 1)
        out.append((tr, wishbone_pose(design, tr).camber - base + design.suspension.static_camber))
    return out


def bump_steer(design: CarDesign, travel: float) -> float:
    """Toe change (deg, + = toe-in) of a front wheel at a wheel travel (mm).

    A tie rod whose inner pivot is not on the line through the arm pivots sweeps a different arc
    from the arm, so the wheel steers as it moves up and down."""
    s = design.suspension
    arm = s.lower_arm if s.front_type == "macpherson" else (s.lower_arm + s.upper_arm) / 2.0
    steer_arm = 140.0
    lin = math.degrees(math.atan(s.tie_rod_offset * travel / (arm * steer_arm)))
    quad = 2.0e-5 * travel * travel * (1.0 if s.front_type == "macpherson" else 0.5)
    return lin - quad


def bump_steer_curve(design: CarDesign, lo: float = -80.0, hi: float = 80.0, n: int = 33) -> list[tuple[float, float]]:
    return [(lo + (hi - lo) * i / (n - 1), bump_steer(design, lo + (hi - lo) * i / (n - 1))) for i in range(n)]


def pitch_gradient(design: CarDesign) -> float:
    """Body pitch in degrees per g of longitudinal acceleration (nose up under acceleration)."""
    b = design.body
    kf = corner_rates(design, True).spring
    kr = corner_rates(design, False).spring
    L = b.wheelbase / 1000.0
    a = L * (1.0 - b.front_weight)       # CoG to front axle
    c = L * b.front_weight               # CoG to rear axle
    k_pitch = 2.0 * kf * a * a + 2.0 * kr * c * c
    m = total_mass(design)
    return math.degrees(m * G * (b.cog_height / 1000.0) / k_pitch)


def roll_gradient(design: CarDesign) -> float:
    """Body roll in degrees per g of lateral acceleration."""
    s = design.suspension
    b = design.body
    kf = corner_rates(design, True).spring
    kr = corner_rates(design, False).spring
    tf = b.track_front / 1000.0
    tr = b.track_rear / 1000.0
    k_roll = (kf * tf * tf / 2.0 + s.arb_front * 1000.0 * tf * tf / 2.0
              + kr * tr * tr / 2.0 + s.arb_rear * 1000.0 * tr * tr / 2.0)
    roll_axis = 0.08
    m = total_mass(design)
    moment = m * G * (b.cog_height / 1000.0 - roll_axis)
    return math.degrees(moment / k_roll)


def understeer_balance(design: CarDesign) -> float:
    """Front share of total roll stiffness minus front weight share.  Positive means the
    front axle saturates first (understeer)."""
    s = design.suspension
    b = design.body
    kf = corner_rates(design, True).spring * (b.track_front / 1000.0) ** 2 + s.arb_front * 1000.0 * (b.track_front / 1000.0) ** 2
    kr = corner_rates(design, False).spring * (b.track_rear / 1000.0) ** 2 + s.arb_rear * 1000.0 * (b.track_rear / 1000.0) ** 2
    return kf / (kf + kr) - b.front_weight


# ================================================================ brakes
@dataclass
class BrakeReport:
    pedal_force: float          # N needed for a 1 g stop
    line_pressure: float        # bar at 1 g
    torque_front: float         # Nm per wheel at 1 g
    torque_rear: float
    ideal_bias: float           # front share that locks both axles together at 1 g
    stop_100: float             # m from 100 km/h
    decel: float                # g achieved
    disc_temp_rise: float       # K per stop from 100 km/h, front discs
    front_locks_first: bool


def brake_report(design: CarDesign) -> BrakeReport:
    b = design.brakes
    m = total_mass(design)
    h = design.body.cog_height / 1000.0
    l = design.body.wheelbase / 1000.0
    mu = tyre_mu(design, m * G / 4.0)
    if not b.abs:
        mu *= 0.85
    decel = mu
    # dynamic axle loads during the stop
    wf = m * G * (design.body.front_weight + decel * h / l)
    ideal = clamp(wf / (m * G), 0.3, 0.95)
    eff_r_f = (b.disc_front / 2.0 - 22.0) / 1000.0
    (b.disc_rear / 2.0 - 18.0) / 1000.0
    a_f = b.pistons_front * math.pi / 4.0 * (b.piston_dia_front / 1000.0) ** 2 * 2.0
    b.pistons_rear * math.pi / 4.0 * (b.piston_dia_rear / 1000.0) ** 2 * 2.0
    rw = safe_tyre(design.tyres.front).radius_m
    t_total = m * G * decel * rw
    tf = t_total * b.bias_front / 2.0
    tr = t_total * (1.0 - b.bias_front) / 2.0
    p_f = tf / (b.pad_mu * a_f * eff_r_f) if a_f > 0 else 0.0
    mc = math.pi / 4.0 * (b.master_cylinder / 1000.0) ** 2
    pedal = p_f * mc / (b.pedal_ratio * max(b.booster, 1.0))
    # when bias is off the ideal, the axle that locks first limits the stop
    mismatch = abs(b.bias_front - ideal)
    usable = decel * (1.0 - 1.4 * mismatch) if not b.abs else decel * (1.0 - 0.4 * mismatch)
    usable = max(usable, 0.3)
    v = 100.0 / 3.6
    stop = v * v / (2.0 * usable * G) + v * 0.15   # 0.15 s system build-up
    energy = 0.5 * m * v * v * b.bias_front / 2.0
    disc_mass = math.pi / 4.0 * ((b.disc_front / 1000.0) ** 2 - (b.disc_front * 0.55 / 1000.0) ** 2) \
        * (b.disc_thickness_front / 1000.0) * 7200.0 * 0.62
    rise = energy / (disc_mass * 460.0) if disc_mass > 0 else 0.0
    return BrakeReport(pedal, p_f / 1e5, tf, tr, ideal, stop, usable, rise, b.bias_front > ideal)


# ================================================================ steering
@dataclass
class SteerGeometry:
    max_wheel_angle: float      # deg (inner)
    outer_angle: float          # deg
    ideal_outer: float          # deg for full Ackermann
    turning_circle: float       # m kerb to kerb diameter
    rack_travel: float          # mm each way


def steering_geometry(design: CarDesign, wheel_input: float | None = None) -> SteerGeometry:
    st = design.steering
    b = design.body
    l = b.wheelbase / 1000.0
    t = b.track_front / 1000.0
    max_sw = st.lock_to_lock * 360.0 / 2.0
    sw = max_sw if wheel_input is None else clamp(wheel_input, -max_sw, max_sw)
    inner = abs(sw) / st.ratio
    inner = clamp(inner, 0.1, 50.0)
    ri = l / math.tan(math.radians(inner))
    ideal_outer = math.degrees(math.atan(l / (ri + t)))
    outer = inner + (ideal_outer - inner) * clamp(st.ackermann, 0.0, 1.2)
    r_outer_wheel = l / math.sin(math.radians(outer))
    circle = 2.0 * (r_outer_wheel + 0.12)
    rack = 2.0 * math.pi * 8.0 * abs(sw) / 360.0     # 8 mm pinion radius
    return SteerGeometry(inner, outer, ideal_outer, circle, rack)

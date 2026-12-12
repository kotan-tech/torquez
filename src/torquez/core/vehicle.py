"""Whole-car tests: standing start with gear changes, top speed, braking, cornering,
cruise consumption.  Time-stepped, so the run can be played back frame by frame."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import chassis as C
from . import engine as E
from .design import CarDesign
from .engine import clamp

G = 9.81


@dataclass
class RunFrame:
    t: float
    v: float          # m/s
    x: float          # m
    a: float          # m/s^2
    gear: int
    rpm: float
    torque: float     # Nm engine
    drive_force: float  # N at the road
    drag: float       # N
    slip: bool        # wheelspin (traction limited)
    shifting: bool
    load_front: float
    load_rear: float


@dataclass
class RunResult:
    frames: list[RunFrame] = field(default_factory=list)
    t_0_60: float = 0.0     # 0-60 mph
    t_0_100: float = 0.0
    t_0_200: float = 0.0
    t_80_120: float = 0.0
    quarter_time: float = 0.0
    quarter_speed: float = 0.0   # km/h
    km_time: float = 0.0
    top_speed: float = 0.0       # km/h
    top_speed_gear: int = 0
    top_limited_by: str = ""     # drag | redline


def _drive_axle_load(design: CarDesign, lf: float, lr: float) -> float:
    d = design.driveline.drive
    if d == "fwd":
        return lf
    if d == "rwd":
        return lr
    return lf + lr


def accelerate(design: CarDesign, curve: list[E.CurvePoint] | None = None, max_time: float = 60.0,
               dt: float = 0.01, record_every: int = 2) -> RunResult:
    curve = curve or E.torque_curve(design)
    t_cfg = design.transmission
    e = design.engine
    m = C.total_mass(design)
    rw = C.wheel_radius(design)
    crr = design.tyres.rolling_resistance
    # rotating inertia expressed as extra mass per gear
    i_eng = e.flywheel_inertia
    i_wheels = 4 * 0.9 * 1.2 * rw * rw
    res = RunResult()
    v = 0.0
    x = 0.0
    gear = 1
    t = 0.0
    shift_left = 0.0
    a_prev = 0.0
    clutch_cap = C.clutch_capacity(design)
    marks = {"60": None, "100": None, "200": None, "80": None, "120": None, "q": None, "km": None}
    i = 0
    while t < max_time:
        ratio = t_cfg.gears[gear - 1] * t_cfg.final_drive
        wheel_rpm = v / rw * 60.0 / (2.0 * math.pi)
        rpm_road = wheel_rpm * ratio
        slipping_clutch = rpm_road < t_cfg.launch_rpm and gear == 1
        if t_cfg.kind == "automatic":
            rpm = max(rpm_road, t_cfg.converter_stall * clamp(1.0 - rpm_road / t_cfg.converter_stall, 0.0, 1.0)) \
                if rpm_road < t_cfg.converter_stall else rpm_road
        else:
            rpm = max(rpm_road, t_cfg.launch_rpm) if slipping_clutch else rpm_road
        rpm = max(rpm, e.idle)
        torque = E.torque_at(curve, min(rpm, e.redline)) if rpm < e.redline + 50 else 0.0
        if t_cfg.kind == "automatic" and rpm_road < t_cfg.converter_stall:
            mult = 1.0 + (t_cfg.converter_ratio - 1.0) * clamp(1.0 - rpm_road / t_cfg.converter_stall, 0.0, 1.0)
            torque *= mult
        elif slipping_clutch:
            torque = min(torque, clutch_cap)
        shifting = shift_left > 0.0
        if shifting:
            torque = 0.0
            shift_left -= dt
        eff = C.driveline_efficiency(design, t_cfg.gears[gear - 1])
        f_drive = torque * ratio * eff / rw
        loads = C.loads(design, v, a_prev)
        f_grip = C.tyre_mu(design, _drive_axle_load(design, loads.front, loads.rear) / 2.0) \
            * _drive_axle_load(design, loads.front, loads.rear)
        slip = f_drive > f_grip
        f = min(f_drive, f_grip)
        aero = C.aero_forces(design, v)
        f_roll = crr * (m * G - aero.lift_front - aero.lift_rear)
        m_eff = m + (i_wheels + (0.0 if shifting else i_eng * ratio * ratio)) / (rw * rw)
        a = (f - aero.drag - f_roll) / m_eff
        if v <= 0.0 and a < 0.0:
            a = 0.0
        v += a * dt
        x += a * 0.0 + v * dt
        t += dt
        a_prev = a
        kmh = v * 3.6
        if marks["60"] is None and kmh >= 96.56:
            marks["60"] = t
        if marks["100"] is None and kmh >= 100.0:
            marks["100"] = t
        if marks["200"] is None and kmh >= 200.0:
            marks["200"] = t
        if marks["80"] is None and kmh >= 80.0:
            marks["80"] = t
        if marks["120"] is None and kmh >= 120.0:
            marks["120"] = t
        if marks["q"] is None and x >= 402.336:
            marks["q"] = t
            res.quarter_speed = kmh
        if marks["km"] is None and x >= 1000.0:
            marks["km"] = t
        if i % record_every == 0:
            res.frames.append(RunFrame(t, v, x, a, gear, rpm, torque, f, aero.drag, slip, shifting,
                                       loads.front, loads.rear))
        i += 1
        # gear change
        if not shifting and gear < len(t_cfg.gears):
            rpm_now = v / rw * 60.0 / (2.0 * math.pi) * ratio
            if rpm_now >= min(t_cfg.shift_rpm, e.redline):
                gear += 1
                shift_left = t_cfg.shift_time if t_cfg.kind == "manual" else (0.05 if t_cfg.kind == "dct" else 0.18)
        if t > 8.0 and abs(a) < 0.005 and marks["km"] is not None:
            break
    res.t_0_60 = marks["60"] or 0.0
    res.t_0_100 = marks["100"] or 0.0
    res.t_0_200 = marks["200"] or 0.0
    res.t_80_120 = (marks["120"] - marks["80"]) if marks["120"] and marks["80"] else 0.0
    res.quarter_time = marks["q"] or 0.0
    res.km_time = marks["km"] or 0.0
    ts = top_speed(design, curve)
    res.top_speed, res.top_speed_gear, res.top_limited_by = ts
    return res


def top_speed(design: CarDesign, curve: list[E.CurvePoint] | None = None) -> tuple[float, int, str]:
    curve = curve or E.torque_curve(design)
    t_cfg = design.transmission
    e = design.engine
    m = C.total_mass(design)
    rw = C.wheel_radius(design)
    best = (0.0, 1, "redline")
    for gi, r in enumerate(t_cfg.gears):
        ratio = r * t_cfg.final_drive
        eff = C.driveline_efficiency(design, r)
        v_lim = e.redline * 2.0 * math.pi / 60.0 / ratio * rw
        v = 1.0
        found = None
        while v <= v_lim:
            rpm = v / rw * 60.0 / (2.0 * math.pi) * ratio
            if rpm >= e.idle:
                f = E.torque_at(curve, rpm) * ratio * eff / rw
                aero = C.aero_forces(design, v)
                res = aero.drag + design.tyres.rolling_resistance * (m * G - aero.lift_front - aero.lift_rear)
                if f < res:
                    found = v
                    break
            v += 0.1
        if found is not None:
            if found > best[0]:
                best = (found, gi + 1, "drag")
        elif v_lim > best[0]:
            best = (v_lim, gi + 1, "redline")
    return best[0] * 3.6, best[1], best[2]


@dataclass
class Cornering:
    skidpad_g: float          # steady lateral g on a 40 m radius
    g_at_200: float           # with aero at 200 km/h
    roll_deg: float           # body roll at the skidpad limit
    balance: str              # understeer | neutral | oversteer


def cornering(design: CarDesign) -> Cornering:
    m = C.total_mass(design)
    lf_static = C.static_loads(design)

    def axle_g(v: float) -> float:
        a = C.aero_forces(design, v)
        fz_f = lf_static.front - a.lift_front
        fz_r = lf_static.rear - a.lift_rear
        # lateral load transfer loses some grip through load sensitivity
        mu_f = C.tyre_mu(design, fz_f / 2.0 * 1.25)
        mu_r = C.tyre_mu(design, fz_r / 2.0 * 1.25)
        wf = design.body.front_weight
        # each axle must supply its share of m*a_y; the weaker one sets the limit
        return min(mu_f * fz_f / (m * G * wf), mu_r * fz_r / (m * G * (1.0 - wf)))

    camber_bonus = clamp(-design.suspension.static_camber, 0.0, 3.0) * 0.012
    v40 = math.sqrt(1.0 * G * 40.0)
    g40 = axle_g(v40) * (1.0 + camber_bonus)
    g200 = axle_g(200.0 / 3.6) * (1.0 + camber_bonus)
    ub = C.understeer_balance(design)
    bal = "understeer" if ub > 0.03 else "oversteer" if ub < -0.03 else "neutral"
    return Cornering(g40, g200, C.roll_gradient(design) * g40, bal)


@dataclass
class Cruise:
    speed: float           # km/h
    road_power: float      # kW
    rpm: float
    gear: int
    l_per_100: float


def cruise(design: CarDesign, speed_kmh: float) -> Cruise:
    v = speed_kmh / 3.6
    m = C.total_mass(design)
    a = C.aero_forces(design, v)
    f = a.drag + design.tyres.rolling_resistance * (m * G - a.lift_front - a.lift_rear)
    p_wheel = f * v
    gear = len(design.transmission.gears)
    rpm = C.rpm_at(design, v, gear)
    while rpm < design.engine.idle * 1.6 and gear > 1:
        gear -= 1
        rpm = C.rpm_at(design, v, gear)
    eff_dl = C.driveline_efficiency(design, design.transmission.gears[gear - 1])
    p_eng = p_wheel / eff_dl + 600.0          # accessories
    torque = p_eng / max(rpm * 2.0 * math.pi / 60.0, 1.0)
    g = E.geometry(design.engine)
    bmep = torque * 4.0 * math.pi / (g.vd * g.cylinders)
    up = E.mean_piston_speed(design.engine, rpm)
    fmep = (0.30 + 0.005 * 35.0 + 0.09 * up + 0.0009 * up * up) * 1e5
    cr = design.engine.compression_ratio
    eta_ind = (1.0 - cr ** (1.0 - 1.30)) * (0.74 if design.engine.fuel != "diesel" else 0.80)
    if design.engine.fuel != "diesel":
        eta_ind *= 1.0 - 0.18 * clamp(1.0 - bmep / 8e5, 0.0, 1.0)    # throttling loss at light load
    eta = eta_ind * bmep / (bmep + fmep) if bmep > 0 else 0.05
    afr, lhv, dens = E.FUELS.get(design.engine.fuel, E.FUELS["petrol"])
    _ = afr
    fuel_kg_s = p_eng / max(eta, 0.05) / lhv
    l_per_100 = fuel_kg_s / dens / v * 100000.0
    return Cruise(speed_kmh, p_wheel / 1000.0, rpm, gear, l_per_100)


@dataclass
class Report:
    mass: float
    power_to_weight: float   # kW per tonne
    engine: E.EngineSummary
    run: RunResult
    cornering: Cornering
    brakes: C.BrakeReport
    cruise_90: Cruise
    cruise_120: Cruise
    drag_area: float         # Cd*A m^2


def full_report(design: CarDesign) -> Report:
    curve = E.torque_curve(design)
    eng = E.summary(design, curve)
    run = accelerate(design, curve)
    m = C.total_mass(design)
    return Report(
        mass=m,
        power_to_weight=eng.peak_power_kw / (m / 1000.0),
        engine=eng,
        run=run,
        cornering=cornering(design),
        brakes=C.brake_report(design),
        cruise_90=cruise(design, 90.0),
        cruise_120=cruise(design, 120.0),
        drag_area=C.drag_coefficient(design) * C.frontal_area(design),
    )

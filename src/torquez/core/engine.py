"""Four-stroke engine model, crank angle by crank angle.

The cycle runs over 720 degrees of crank rotation:

    0   - 180  intake       (piston goes down, intake valve open)
    180 - 360  compression  (both valves shut after IVC)
    360 - 540  power        (combustion near 360 = firing TDC)
    540 - 720  exhaust      (exhaust valve opens at EVO)

Inside the closed part of the cycle the single-zone first-law equation

    dp/dθ = (γ-1)/V · dQ/dθ  -  γ · p/V · dV/dθ

is integrated with a Wiebe heat-release curve.  Everything is written as plain
loops over floats, on purpose: the JavaScript and Rust ports in ``js/`` and
``rust/`` repeat the very same steps, and the golden tests check that all three
agree.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .design import CarDesign, Engine, Induction

R_AIR = 287.0
GAMMA = 1.32
STEP = 0.5            # crank degrees per integration step
WOSCHNI_SCALE = 1.5   # calibration of the heat-transfer coefficient

FUELS = {
    #            AFR stoich, lower heating value J/kg, density kg/l
    "petrol": (14.7, 43.5e6, 0.745),
    "e85": (9.8, 29.2e6, 0.781),
    "diesel": (14.5, 42.8e6, 0.832),
}


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def smoothstep(x: float) -> float:
    x = clamp(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


# ---------------------------------------------------------------- geometry
@dataclass
class Geometry:
    bore: float          # m
    stroke: float        # m
    crank_radius: float  # m
    rod: float           # m
    area: float          # m^2 piston crown
    vd: float            # m^3 swept per cylinder
    vc: float            # m^3 clearance
    cylinders: int

    @property
    def displacement_cc(self) -> float:
        return self.vd * self.cylinders * 1e6

    @property
    def rod_ratio(self) -> float:
        return self.rod / self.crank_radius


def geometry(e: Engine) -> Geometry:
    b = e.bore / 1000.0
    s = e.stroke / 1000.0
    a = s / 2.0
    area = math.pi / 4.0 * b * b
    vd = area * s
    vc = vd / (e.compression_ratio - 1.0)
    rod = max(e.rod_length / 1000.0, a * 1.2)
    return Geometry(b, s, a, rod, area, vd, vc, int(e.cylinders))


def piston_x(g: Geometry, theta_deg: float) -> float:
    """Distance of the piston below TDC (m) at a crank angle (deg)."""
    t = math.radians(theta_deg)
    a, l = g.crank_radius, g.rod
    s = math.sin(t)
    return a + l - (a * math.cos(t) + math.sqrt(l * l - a * a * s * s))


def piston_dxdtheta(g: Geometry, theta_deg: float) -> float:
    """d x / d θ in m per radian (piston velocity divided by ω)."""
    t = math.radians(theta_deg)
    a, l = g.crank_radius, g.rod
    s = math.sin(t)
    c = math.cos(t)
    return a * s * (1.0 + a * c / math.sqrt(l * l - a * a * s * s))


def piston_accel_factor(g: Geometry, theta_deg: float) -> float:
    """d²x/dθ² in m per rad² (multiply by ω² for acceleration)."""
    t = math.radians(theta_deg)
    a, l = g.crank_radius, g.rod
    s = math.sin(t)
    c = math.cos(t)
    root = math.sqrt(l * l - a * a * s * s)
    return a * c + a * a * (c * c - s * s) / root + (a ** 4) * s * s * c * c / root ** 3


def volume(g: Geometry, theta_deg: float) -> float:
    return g.vc + g.area * piston_x(g, theta_deg)


def rod_angle(g: Geometry, theta_deg: float) -> float:
    """Angle of the connecting rod from the cylinder axis (rad)."""
    t = math.radians(theta_deg)
    return math.asin(clamp(g.crank_radius * math.sin(t) / g.rod, -1.0, 1.0))


# ---------------------------------------------------------------- valves
def _window_lift(theta: float, start: float, end: float, peak: float) -> float:
    span = end - start
    u = (theta - start) % 720.0
    if u >= span:
        return 0.0
    v = math.sin(math.pi * u / span)
    return peak * v * v


def cam_phase(e: Engine, rpm: float | None) -> tuple[float, float]:
    """Variable valve timing: (intake advance, exhaust retard) in crank degrees at this rpm.

    The controller uses the full range at low speed (early intake closing keeps the charge in,
    late exhaust closing gives internal EGR and longer expansion) and none near 80 % of redline."""
    if rpm is None or (e.vvt_intake <= 0.0 and e.vvt_exhaust <= 0.0):
        return 0.0, 0.0
    span = max(0.8 * e.redline - e.idle, 1.0)
    u = clamp((rpm - e.idle) / span, 0.0, 1.0)
    k = 1.0 - smoothstep(u)
    return e.vvt_intake * k, e.vvt_exhaust * k


def timing(e: Engine, rpm: float | None = None) -> tuple[float, float, float, float]:
    """Effective (IVO, IVC, EVO, EVC) after cam phasing."""
    adv, ret = cam_phase(e, rpm)
    return e.intake_open + adv, e.intake_close - adv, e.exhaust_open - ret, e.exhaust_close + ret


def intake_window(e: Engine, rpm: float | None = None) -> tuple[float, float]:
    ivo, ivc, _, _ = timing(e, rpm)
    return (-ivo, 180.0 + ivc)


def exhaust_window(e: Engine, rpm: float | None = None) -> tuple[float, float]:
    _, _, evo, evc = timing(e, rpm)
    return (540.0 - evo, 720.0 + evc)


def intake_lift(e: Engine, theta: float, rpm: float | None = None) -> float:
    s, en = intake_window(e, rpm)
    return _window_lift(theta, s, en, e.intake_lift)


def exhaust_lift(e: Engine, theta: float, rpm: float | None = None) -> float:
    s, en = exhaust_window(e, rpm)
    return _window_lift(theta, s, en, e.exhaust_lift)


def intake_duration(e: Engine) -> float:
    return 180.0 + e.intake_open + e.intake_close


def exhaust_duration(e: Engine) -> float:
    return 180.0 + e.exhaust_open + e.exhaust_close


def overlap(e: Engine, rpm: float | None = None) -> float:
    ivo, _, _, evc = timing(e, rpm)
    return ivo + evc


# ---------------------------------------------------------------- breathing
def boost_bar(ind: Induction, rpm: float, redline: float) -> float:
    if ind.kind == "turbo":
        span = max(ind.spool_full - ind.spool_start, 1.0)
        return ind.boost * smoothstep((rpm - ind.spool_start) / span)
    if ind.kind == "supercharger":
        return ind.boost * (0.70 + 0.30 * clamp(rpm / max(redline, 1.0), 0.0, 1.0))
    return 0.0


def manifold_state(e: Engine, ind: Induction, rpm: float, throttle: float) -> tuple[float, float, float]:
    """Returns (pressure Pa, temperature K, boost bar)."""
    t_amb = ind.ambient_temp + 273.15
    p_amb = ind.ambient_pressure * 1e5
    boost = boost_bar(ind, rpm, e.redline)
    p_up = p_amb + boost * 1e5
    t_up = t_amb
    if boost > 0.0:
        pr = p_up / p_amb
        t_comp = t_amb + t_amb * (pr ** ((1.4 - 1.0) / 1.4) - 1.0) / 0.72
        t_up = t_comp - clamp(ind.intercooler, 0.0, 1.0) * (t_comp - t_amb)
    if e.fuel == "diesel":
        p_man = p_up
    else:
        p_man = p_up * (0.12 + 0.88 * clamp(throttle, 0.0, 1.0))
    return p_man, t_up, boost


def mean_piston_speed(e: Engine, rpm: float) -> float:
    return 2.0 * e.stroke / 1000.0 * rpm / 60.0


def intake_valves(e: Engine) -> int:
    return max(1, (int(e.valves_per_cylinder) + 1) // 2)


def exhaust_valves(e: Engine) -> int:
    return max(1, int(e.valves_per_cylinder) - intake_valves(e))


def mach_index(e: Engine, rpm: float) -> float:
    """Taylor's inlet Mach index Z; volumetric efficiency falls quickly above ~0.6."""
    d_eff = e.intake_valve_diameter * math.sqrt(intake_valves(e))
    lift_factor = clamp(e.intake_lift / (0.25 * e.intake_valve_diameter), 0.3, 1.0)
    ratio = (e.bore / d_eff) ** 2 / lift_factor
    return ratio * mean_piston_speed(e, rpm) / (0.35 * 345.0)


def tuned_rpm(e: Engine, rpm: float | None = None) -> float:
    _, ivc, _, _ = timing(e, rpm)
    return clamp(1800.0 + (intake_duration(e) - 200.0) * 35.0 + (450.0 - e.intake_runner) * 8.0
                 + (ivc - e.intake_close) * 40.0, 1500.0, 12000.0)


def exhaust_tuned_rpm(e: Engine) -> float:
    """Speed at which the reflected wave of a tuned header primary helps scavenging."""
    return 4.4e6 / e.exhaust_primary if e.exhaust_primary > 0 else 0.0


def volumetric_efficiency(e: Engine, rpm: float) -> float:
    dur = intake_duration(e)
    peak = tuned_rpm(e, rpm)
    width = 2600.0 + (dur - 200.0) * 12.0
    u = (rpm - peak) / width
    ve = 0.66 + 0.30 * math.exp(-u * u)
    z = mach_index(e, rpm)
    if z > 0.6:
        ve = ve / (1.0 + 1.6 * (z - 0.6) * (z - 0.6) + 0.4 * (z - 0.6))
    # long overlap loses charge at low speed
    ov = overlap(e, rpm)
    if ov > 20.0:
        ve -= (ov - 20.0) * 0.004 * clamp(1.0 - rpm / peak, 0.0, 1.0)
    if e.exhaust_primary > 0.0:
        rx = exhaust_tuned_rpm(e)
        a = (rpm - rx) / 1800.0
        b = (rpm - rx * 0.62) / 900.0
        ve += 0.045 * math.exp(-a * a) - 0.02 * math.exp(-b * b)
    return clamp(ve, 0.2, 1.15)


def knock_limit_bar(e: Engine) -> float:
    if e.fuel == "diesel":
        return 220.0
    limit = 62.0 + (e.octane - 91.0) * 5.5
    if e.fuel == "e85":
        limit += 24.0
    return limit


# ---------------------------------------------------------------- the cycle
@dataclass
class CycleResult:
    rpm: float
    throttle: float
    theta: list[float] = field(default_factory=list)
    volume: list[float] = field(default_factory=list)      # m^3
    pressure: list[float] = field(default_factory=list)    # Pa
    temperature: list[float] = field(default_factory=list) # K
    burned: list[float] = field(default_factory=list)      # mass fraction burned 0..1
    lift_in: list[float] = field(default_factory=list)     # mm
    lift_ex: list[float] = field(default_factory=list)     # mm
    imep: float = 0.0          # Pa (net)
    imep_gross: float = 0.0    # Pa
    pmep: float = 0.0          # Pa (pumping, positive = loss)
    fmep: float = 0.0          # Pa
    bmep: float = 0.0          # Pa
    torque: float = 0.0        # Nm, whole engine
    power: float = 0.0         # W
    p_max: float = 0.0         # Pa
    theta_pmax: float = 0.0    # deg
    t_max: float = 0.0         # K
    ve: float = 0.0
    boost: float = 0.0         # bar
    manifold_pressure: float = 0.0  # Pa
    charge_temp: float = 0.0   # K
    air_mass: float = 0.0      # kg per cylinder per cycle
    fuel_mass: float = 0.0     # kg per cylinder per cycle
    heat: float = 0.0          # J released per cylinder per cycle
    heat_wall: float = 0.0     # J lost to the walls during the closed part (Woschni)
    bsfc: float = 0.0          # g/kWh
    efficiency: float = 0.0    # brake thermal efficiency
    indicated_efficiency: float = 0.0
    knock_index: float = 0.0   # p_max / knock limit, > 1 knocks
    egt: float = 0.0           # K
    piston_speed: float = 0.0  # m/s mean
    mach: float = 0.0


def wiebe(theta: float, start: float, duration: float, a: float = 5.0, m: float = 2.0) -> float:
    if theta <= start:
        return 0.0
    u = (theta - start) / duration
    if u >= 1.0:
        return 1.0 - math.exp(-a)
    return 1.0 - math.exp(-a * u ** (m + 1.0))


def run_cycle(design: CarDesign, rpm: float, throttle: float = 1.0, step: float = STEP) -> CycleResult:
    e = design.engine
    ind = design.induction
    g = geometry(e)
    rpm = max(rpm, 300.0)
    afr_s, lhv, _ = FUELS.get(e.fuel, FUELS["petrol"])
    res = CycleResult(rpm=rpm, throttle=throttle)

    p_man, t_man, boost = manifold_state(e, ind, rpm, throttle)
    ve = volumetric_efficiency(e, rpm)
    rho = p_man / (R_AIR * t_man)
    m_air = ve * rho * g.vd
    t_charge = t_man + 25.0
    m_total = m_air * 1.05                       # 5 % residual gas
    lam = e.lambda_
    if e.fuel == "diesel":
        lam = e.lambda_ / max(throttle, 0.05)
    m_fuel = m_air / (afr_s * lam)
    eta_comb = 0.98 * min(1.0, lam)
    woschni = e.heat_model == "woschni"
    if woschni:
        q_total = m_fuel * lhv * eta_comb
    else:
        wall = 0.12 + 0.08 * clamp(3000.0 / rpm, 0.0, 1.5)
        q_total = m_fuel * lhv * eta_comb * (1.0 - wall)

    _, ivc_t, evo_t, _ = timing(e, rpm)
    ivc = 180.0 + ivc_t
    evo = 540.0 - evo_t
    if e.fuel == "diesel":
        start = 360.0 - e.spark_advance + 6.0     # ignition delay
        wa, wm = 6.0, 1.6
    else:
        start = 360.0 - e.spark_advance
        wa, wm = 5.0, 2.0
    duration = max(e.burn_duration, 10.0)

    p_amb = ind.ambient_pressure * 1e5
    p_exh = p_amb * (1.0 + 0.12 * (rpm / 6000.0) ** 2) + boost * 0.85e5
    dp_in = 0.05e5 * (rpm / 6000.0) ** 2 * (0.4 + 0.6 * throttle)

    n = int(round(720.0 / step))
    v_ivc = volume(g, ivc)
    p_ivc = m_total * R_AIR * t_charge / v_ivc
    sp = mean_piston_speed(e, rpm)
    dt = step / (6.0 * rpm)                       # seconds per step
    q_wall = 0.0
    p = p_man - dp_in
    p_evo = 0.0
    work = 0.0
    work_gross = 0.0
    p_prev = p
    v_prev = volume(g, 0.0)
    q_prev = 0.0
    p_max = 0.0
    th_max = 0.0
    t_max = 0.0
    t_evo = t_charge
    for i in range(n + 1):
        th = i * step
        v = volume(g, th)
        if th < ivc:
            p = p_man - dp_in
            xb = 0.0
        elif th < evo:
            if th - step < ivc:
                p = p_ivc * (volume(g, ivc) / v) ** GAMMA
                q_prev = q_total * wiebe(th, start, duration, wa, wm) / (1.0 - math.exp(-wa))
            else:
                q = q_total * wiebe(th, start, duration, wa, wm) / (1.0 - math.exp(-wa))
                dq = q - q_prev
                dv = v - v_prev
                dqw = 0.0
                if woschni:
                    # Woschni (1967): h = 3.26 B^-0.2 p^0.8 T^-0.55 w^0.8, p in kPa
                    tg = p * v / (m_total * R_AIR)
                    p_mot = p_ivc * (v_ivc / v) ** GAMMA
                    w = 2.28 * sp
                    if th >= start:
                        w += 3.24e-3 * g.vd * t_charge / (p_ivc * v_ivc) * max(p - p_mot, 0.0)
                    h = 3.26 * g.bore ** -0.2 * (p / 1000.0) ** 0.8 * tg ** -0.55 * w ** 0.8
                    area = 2.2 * g.area + math.pi * g.bore * (v - g.vc) / g.area
                    dqw = WOSCHNI_SCALE * h * area * (tg - e.wall_temp) * dt
                    q_wall += dqw
                p = p + (GAMMA - 1.0) / v * (dq - dqw) - GAMMA * p / v * dv
                q_prev = q
            p_evo = p
            xb = wiebe(th, start, duration, wa, wm) / (1.0 - math.exp(-wa))
        else:
            tau = 22.0
            p = p_exh + (p_evo - p_exh) * math.exp(-(th - evo) / tau)
            xb = 1.0
        if th < ivc:
            temp = t_charge
        elif th < evo:
            temp = p * v / (m_total * R_AIR)
            t_evo = temp
        else:
            temp = t_evo * (p / p_evo) ** ((GAMMA - 1.0) / GAMMA)
        if i > 0:
            dw = 0.5 * (p + p_prev) * (v - v_prev)
            work += dw
            if 180.0 < th <= 540.0:
                work_gross += dw
        if p > p_max:
            p_max = p
            th_max = th
        if ivc <= th < evo and temp > t_max:
            t_max = temp
        res.theta.append(th)
        res.volume.append(v)
        res.pressure.append(p)
        res.temperature.append(temp)
        res.burned.append(xb)
        res.lift_in.append(intake_lift(e, th, rpm))
        res.lift_ex.append(exhaust_lift(e, th, rpm))
        p_prev = p
        v_prev = v

    up = mean_piston_speed(e, rpm)
    fmep_bar = 0.30 + 0.005 * (p_max / 1e5) + 0.09 * up + 0.0009 * up * up
    if e.fuel == "diesel":
        fmep_bar += 0.25
    fmep_bar += 0.04 * (e.valves_per_cylinder - 2)
    imep = work / g.vd
    imep_g = work_gross / g.vd
    fmep = fmep_bar * 1e5
    bmep = imep - fmep
    torque = bmep * g.vd * g.cylinders / (4.0 * math.pi)
    omega = rpm * 2.0 * math.pi / 60.0
    power = torque * omega
    fuel_rate = m_fuel * g.cylinders * rpm / 120.0      # kg/s

    res.imep = imep
    res.imep_gross = imep_g
    res.pmep = imep_g - imep
    res.fmep = fmep
    res.bmep = bmep
    res.torque = torque
    res.power = power
    res.p_max = p_max
    res.theta_pmax = th_max
    res.t_max = t_max
    res.ve = ve
    res.boost = boost
    res.manifold_pressure = p_man
    res.charge_temp = t_charge
    res.air_mass = m_air
    res.fuel_mass = m_fuel
    res.heat = q_total
    res.heat_wall = q_wall
    res.bsfc = fuel_rate / power * 3.6e9 if power > 1.0 else 0.0
    res.efficiency = power / (fuel_rate * lhv) if fuel_rate > 0 else 0.0
    res.indicated_efficiency = work * g.cylinders * rpm / 120.0 / (fuel_rate * lhv) if fuel_rate > 0 else 0.0
    res.knock_index = (p_max / 1e5) / knock_limit_bar(e)
    res.egt = t_evo * 0.82
    res.piston_speed = up
    res.mach = mach_index(e, rpm)
    return res


# ---------------------------------------------------------------- curves
@dataclass
class CurvePoint:
    rpm: float
    torque: float      # Nm
    power: float       # kW
    bmep: float        # bar
    ve: float
    boost: float       # bar
    bsfc: float        # g/kWh
    efficiency: float
    knock: float
    p_max: float       # bar


def curve_rpms(e: Engine, step: float = 250.0) -> list[float]:
    lo = max(1000.0, math.floor(e.idle / step) * step)
    out = []
    r = lo
    while r <= e.redline + 1e-6:
        out.append(r)
        r += step
    return out


def torque_curve(design: CarDesign, step: float = 250.0, throttle: float = 1.0,
                 cycle_step: float = 1.0) -> list[CurvePoint]:
    pts = []
    for rpm in curve_rpms(design.engine, step):
        r = run_cycle(design, rpm, throttle, cycle_step)
        pts.append(CurvePoint(rpm, r.torque, r.power / 1000.0, r.bmep / 1e5, r.ve, r.boost,
                              r.bsfc, r.efficiency, r.knock_index, r.p_max / 1e5))
    return pts


@dataclass
class EngineSummary:
    displacement_cc: float
    peak_torque: float
    peak_torque_rpm: float
    peak_power_kw: float
    peak_power_rpm: float
    specific_output: float       # kW per litre
    max_piston_speed: float      # m/s at redline
    bore_stroke: float
    rod_ratio: float
    best_bsfc: float
    knock_peak: float


def summary(design: CarDesign, curve: list[CurvePoint] | None = None) -> EngineSummary:
    e = design.engine
    g = geometry(e)
    curve = curve or torque_curve(design)
    tq = max(curve, key=lambda c: c.torque)
    pw = max(curve, key=lambda c: c.power)
    bs = [c.bsfc for c in curve if c.bsfc > 0]
    return EngineSummary(
        displacement_cc=g.displacement_cc,
        peak_torque=tq.torque,
        peak_torque_rpm=tq.rpm,
        peak_power_kw=pw.power,
        peak_power_rpm=pw.rpm,
        specific_output=pw.power / (g.displacement_cc / 1000.0),
        max_piston_speed=mean_piston_speed(e, e.redline),
        bore_stroke=e.bore / e.stroke,
        rod_ratio=g.rod_ratio,
        best_bsfc=min(bs) if bs else 0.0,
        knock_peak=max(c.knock for c in curve),
    )


def torque_at(curve: list[CurvePoint], rpm: float) -> float:
    if rpm <= curve[0].rpm:
        return curve[0].torque * clamp(rpm / curve[0].rpm, 0.3, 1.0)
    if rpm >= curve[-1].rpm:
        return curve[-1].torque
    for a, b in zip(curve, curve[1:]):
        if a.rpm <= rpm <= b.rpm:
            u = (rpm - a.rpm) / (b.rpm - a.rpm)
            return a.torque + (b.torque - a.torque) * u
    return curve[-1].torque


# ---------------------------------------------------------------- multi-cylinder
FIRING_ORDERS = {
    ("inline", 1): [1], ("inline", 2): [1, 2], ("inline", 3): [1, 2, 3],
    ("inline", 4): [1, 3, 4, 2], ("inline", 5): [1, 2, 4, 5, 3],
    ("inline", 6): [1, 5, 3, 6, 2, 4],
    ("v", 2): [1, 2], ("v", 4): [1, 3, 2, 4], ("v", 6): [1, 2, 3, 4, 5, 6],
    ("v", 8): [1, 8, 4, 3, 6, 5, 7, 2], ("v", 10): [1, 6, 5, 10, 2, 7, 3, 8, 4, 9],
    ("v", 12): [1, 7, 5, 11, 3, 9, 6, 12, 2, 8, 4, 10],
    ("boxer", 2): [1, 2], ("boxer", 4): [1, 3, 2, 4], ("boxer", 6): [1, 6, 2, 4, 3, 5],
}


def firing_order(e: Engine) -> list[int]:
    n = int(e.cylinders)
    return FIRING_ORDERS.get((e.layout, n), list(range(1, n + 1)))


def cylinder_phases(e: Engine) -> list[float]:
    """Crank angle (deg, 0..720) by which each cylinder (index 0 = cylinder 1) lags cylinder 1.

    ``crank = "even"``: every cylinder fires at equal intervals (split crankpins on a V6,
    cross-plane V8).  ``crank = "shared_pin"`` on a V engine: the two cylinders of a bank pair
    share one crankpin, so the second fires one bank angle after the first — an odd-fire V6
    (90/150°) or a flat-plane V8."""
    n = int(e.cylinders)
    if e.layout == "v" and e.crank == "shared_pin" and n >= 4 and n % 2 == 0:
        half = n // 2
        order = FIRING_ORDERS.get(("inline", half), list(range(1, half + 1)))
        bank_a = [0.0] * half
        for k, cyl in enumerate(order):
            bank_a[cyl - 1] = k * 720.0 / half
        phases = [0.0] * n
        for j in range(half):
            phases[2 * j] = bank_a[j]
            phases[2 * j + 1] = (bank_a[j] + e.bank_angle) % 720.0
        return phases
    order = firing_order(e)
    phases = [0.0] * n
    for k, cyl in enumerate(order):
        phases[cyl - 1] = k * 720.0 / n
    return phases


def firing_sequence(e: Engine) -> list[int]:
    """Cylinders (1-based) in the order they fire, from the phases."""
    ph = cylinder_phases(e)
    return [i + 1 for i in sorted(range(len(ph)), key=lambda i: ph[i])]


def firing_intervals(e: Engine) -> list[float]:
    ph = sorted(cylinder_phases(e))
    return [((ph[(i + 1) % len(ph)] - ph[i]) % 720.0) or 720.0 for i in range(len(ph))]


def bank_direction(e: Engine, index: int) -> float:
    """Direction of the cylinder axis from vertical, in degrees."""
    if e.layout == "v":
        return -e.bank_angle / 2.0 if index % 2 == 0 else e.bank_angle / 2.0
    if e.layout == "boxer":
        return -90.0 if index % 2 == 0 else 90.0
    return 0.0


def reciprocating_mass(e: Engine) -> float:
    return (e.piston_mass + e.rod_mass / 3.0) / 1000.0


def crank_torque(design: CarDesign, cycle: CycleResult) -> tuple[list[float], list[list[float]], list[float]]:
    """Instantaneous crankshaft torque over 720 deg.

    Returns (theta, per-cylinder gas+inertia torque, total)."""
    e = design.engine
    g = geometry(e)
    omega = cycle.rpm * 2.0 * math.pi / 60.0
    m_rec = reciprocating_mass(e)
    p_case = design.induction.ambient_pressure * 1e5
    phases = cylinder_phases(e)
    step = cycle.theta[1] - cycle.theta[0]
    n = len(cycle.theta) - 1
    per = []
    for ph in phases:
        row = []
        for i in range(n):
            th = cycle.theta[i]
            local = (th - ph) % 720.0
            j = int(round(local / step)) % n
            f_gas = (cycle.pressure[j] - p_case) * g.area
            f_in = -m_rec * piston_accel_factor(g, local) * omega * omega
            row.append((f_gas + f_in) * piston_dxdtheta(g, local))
        per.append(row)
    total = [sum(r[i] for r in per) for i in range(n)]
    return cycle.theta[:n], per, total


@dataclass
class Balance:
    primary_force: float      # N amplitude of the free 1st order force
    secondary_force: float    # N amplitude of the free 2nd order force
    primary_moment: float     # N m rocking couple, 1st order
    secondary_moment: float   # N m rocking couple, 2nd order
    rpm: float


def balance(design: CarDesign, rpm: float | None = None) -> Balance:
    e = design.engine
    g = geometry(e)
    rpm = rpm or e.redline
    omega = rpm * 2.0 * math.pi / 60.0
    m = reciprocating_mass(e)
    a = g.crank_radius
    lam = a / g.rod
    phases = cylinder_phases(e)
    n = len(phases)
    pitch = (e.bore + 12.0) / 1000.0
    pos = []
    for i in range(n):
        if e.layout in ("v", "boxer"):
            pos.append((i // 2) * pitch - (((n + 1) // 2) - 1) * pitch / 2.0)
        else:
            pos.append(i * pitch - (n - 1) * pitch / 2.0)
    best = [0.0, 0.0, 0.0, 0.0]
    for k in range(360):
        th = float(k)
        f1 = [0.0, 0.0]
        f2 = [0.0, 0.0]
        m1 = [0.0, 0.0]
        m2 = [0.0, 0.0]
        for i in range(n):
            local = math.radians(th - phases[i])
            d = math.radians(bank_direction(e, i))
            ux, uy = math.sin(d), math.cos(d)
            # angle of the crank measured from this cylinder's own axis
            ang = local - 0.0
            c1 = m * a * omega * omega * math.cos(ang)
            c2 = m * a * omega * omega * lam * math.cos(2.0 * ang)
            f1[0] += c1 * ux
            f1[1] += c1 * uy
            f2[0] += c2 * ux
            f2[1] += c2 * uy
            m1[0] += c1 * ux * pos[i]
            m1[1] += c1 * uy * pos[i]
            m2[0] += c2 * ux * pos[i]
            m2[1] += c2 * uy * pos[i]
        best[0] = max(best[0], math.hypot(*f1))
        best[1] = max(best[1], math.hypot(*f2))
        best[2] = max(best[2], math.hypot(*m1))
        best[3] = max(best[3], math.hypot(*m2))
    tidy = [0.0 if v < 1e-6 * m * a * omega * omega + 1e-9 else v for v in best]
    return Balance(tidy[0], tidy[1], tidy[2], tidy[3], rpm)


def balance_trace(design: CarDesign, rpm: float | None = None, n: int = 361) -> dict[str, list[float]]:
    """Free reciprocating forces over one crank turn (vertical and lateral components, N)."""
    e = design.engine
    g = geometry(e)
    rpm = rpm or e.redline
    omega = rpm * 2.0 * math.pi / 60.0
    m = reciprocating_mass(e)
    a = g.crank_radius
    lam = a / g.rod
    phases = cylinder_phases(e)
    out: dict[str, list[float]] = {"theta": [], "f1y": [], "f1x": [], "f2y": [], "f2x": []}
    for k in range(n):
        th = 360.0 * k / (n - 1)
        f1x = f1y = f2x = f2y = 0.0
        for i, ph in enumerate(phases):
            ang = math.radians(th - ph)
            d = math.radians(bank_direction(e, i))
            c1 = m * a * omega * omega * math.cos(ang)
            c2 = m * a * omega * omega * lam * math.cos(2.0 * ang)
            f1x += c1 * math.sin(d)
            f1y += c1 * math.cos(d)
            f2x += c2 * math.sin(d)
            f2y += c2 * math.cos(d)
        out["theta"].append(th)
        out["f1y"].append(f1y)
        out["f1x"].append(f1x)
        out["f2y"].append(f2y)
        out["f2x"].append(f2x)
    return out


def stroke_name(theta: float) -> str:
    th = theta % 720.0
    if th < 180.0:
        return "intake"
    if th < 360.0:
        return "compression"
    if th < 540.0:
        return "power"
    return "exhaust"

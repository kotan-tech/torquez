//! torquez engine model — the same steps as `src/torquez/core/engine.py`.
//! Golden tests check that Python, JavaScript and Rust agree.

use serde::Deserialize;
use std::f64::consts::PI;

const R_AIR: f64 = 287.0;
const GAMMA: f64 = 1.32;
const WOSCHNI_SCALE: f64 = 1.5;

#[derive(Debug, Clone, Deserialize)]
#[serde(default)]
pub struct Engine {
    pub layout: String,
    pub cylinders: u32,
    pub bore: f64,
    pub stroke: f64,
    pub rod_length: f64,
    pub compression_ratio: f64,
    pub fuel: String,
    pub octane: f64,
    pub lambda_: f64,
    pub spark_advance: f64,
    pub burn_duration: f64,
    pub valves_per_cylinder: u32,
    pub intake_valve_diameter: f64,
    pub intake_open: f64,
    pub intake_close: f64,
    pub exhaust_open: f64,
    pub exhaust_close: f64,
    pub intake_lift: f64,
    pub exhaust_lift: f64,
    pub intake_runner: f64,
    pub redline: f64,
    pub idle: f64,
    pub vvt_intake: f64,
    pub vvt_exhaust: f64,
    pub exhaust_primary: f64,
    pub heat_model: String,
    pub wall_temp: f64,
}

impl Default for Engine {
    fn default() -> Self {
        Engine {
            layout: "inline".into(), cylinders: 4, bore: 86.0, stroke: 86.0, rod_length: 145.0,
            compression_ratio: 10.5, fuel: "petrol".into(), octane: 95.0, lambda_: 0.88,
            spark_advance: 24.0, burn_duration: 52.0, valves_per_cylinder: 4, intake_valve_diameter: 33.0,
            intake_open: 10.0, intake_close: 50.0, exhaust_open: 50.0, exhaust_close: 10.0,
            intake_lift: 10.5, exhaust_lift: 9.8, intake_runner: 330.0, redline: 7000.0, idle: 800.0,
            vvt_intake: 0.0, vvt_exhaust: 0.0, exhaust_primary: 0.0, heat_model: "woschni".into(), wall_temp: 450.0,
        }
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(default)]
pub struct Induction {
    pub kind: String,
    pub boost: f64,
    pub spool_start: f64,
    pub spool_full: f64,
    pub intercooler: f64,
    pub ambient_temp: f64,
    pub ambient_pressure: f64,
}

impl Default for Induction {
    fn default() -> Self {
        Induction { kind: "na".into(), boost: 0.0, spool_start: 1800.0, spool_full: 3200.0, intercooler: 0.7,
                    ambient_temp: 25.0, ambient_pressure: 1.013 }
    }
}

#[derive(Debug, Clone, Default, Deserialize)]
#[serde(default)]
pub struct Design {
    pub name: String,
    pub engine: Engine,
    pub induction: Induction,
}

impl Design {
    pub fn from_json(text: &str) -> Result<Design, serde_json::Error> {
        let v: serde_json::Value = serde_json::from_str(text)?;
        let inner = v.get("design").cloned().unwrap_or(v);
        serde_json::from_value(inner)
    }
}

fn clamp(x: f64, lo: f64, hi: f64) -> f64 { if x < lo { lo } else if x > hi { hi } else { x } }
fn smoothstep(x: f64) -> f64 { let x = clamp(x, 0.0, 1.0); x * x * (3.0 - 2.0 * x) }
fn rem(a: f64, n: f64) -> f64 { ((a % n) + n) % n }

pub struct Geometry { pub crank_radius: f64, pub rod: f64, pub area: f64, pub vd: f64, pub vc: f64, pub cylinders: f64 }

pub fn geometry(e: &Engine) -> Geometry {
    let b = e.bore / 1000.0;
    let s = e.stroke / 1000.0;
    let a = s / 2.0;
    let area = PI / 4.0 * b * b;
    let vd = area * s;
    Geometry { crank_radius: a, rod: (e.rod_length / 1000.0).max(a * 1.2), area, vd,
               vc: vd / (e.compression_ratio - 1.0), cylinders: e.cylinders as f64 }
}

fn volume(g: &Geometry, th: f64) -> f64 {
    let t = th.to_radians();
    let (a, l) = (g.crank_radius, g.rod);
    let s = t.sin();
    g.vc + g.area * (a + l - (a * t.cos() + (l * l - a * a * s * s).sqrt()))
}

fn window_lift(theta: f64, start: f64, end: f64, peak: f64) -> f64 {
    let span = end - start;
    let u = rem(theta - start, 720.0);
    if u >= span { return 0.0; }
    let v = (PI * u / span).sin();
    peak * v * v
}

pub fn timing(e: &Engine, rpm: Option<f64>) -> (f64, f64, f64, f64) {
    let (adv, ret) = match rpm {
        Some(r) if e.vvt_intake > 0.0 || e.vvt_exhaust > 0.0 => {
            let span = (0.8 * e.redline - e.idle).max(1.0);
            let k = 1.0 - smoothstep(clamp((r - e.idle) / span, 0.0, 1.0));
            (e.vvt_intake * k, e.vvt_exhaust * k)
        }
        _ => (0.0, 0.0),
    };
    (e.intake_open + adv, e.intake_close - adv, e.exhaust_open - ret, e.exhaust_close + ret)
}

pub fn intake_lift(e: &Engine, th: f64, rpm: Option<f64>) -> f64 {
    let (ivo, ivc, _, _) = timing(e, rpm);
    window_lift(th, -ivo, 180.0 + ivc, e.intake_lift)
}
pub fn exhaust_lift(e: &Engine, th: f64, rpm: Option<f64>) -> f64 {
    let (_, _, evo, evc) = timing(e, rpm);
    window_lift(th, 540.0 - evo, 720.0 + evc, e.exhaust_lift)
}

fn boost_bar(ind: &Induction, rpm: f64, redline: f64) -> f64 {
    match ind.kind.as_str() {
        "turbo" => ind.boost * smoothstep((rpm - ind.spool_start) / (ind.spool_full - ind.spool_start).max(1.0)),
        "supercharger" => ind.boost * (0.7 + 0.3 * clamp(rpm / redline.max(1.0), 0.0, 1.0)),
        _ => 0.0,
    }
}

fn mean_piston_speed(e: &Engine, rpm: f64) -> f64 { 2.0 * e.stroke / 1000.0 * rpm / 60.0 }
fn intake_duration(e: &Engine) -> f64 { 180.0 + e.intake_open + e.intake_close }

fn mach_index(e: &Engine, rpm: f64) -> f64 {
    let iv = std::cmp::max(1, (e.valves_per_cylinder + 1) / 2) as f64;
    let d_eff = e.intake_valve_diameter * iv.sqrt();
    let lf = clamp(e.intake_lift / (0.25 * e.intake_valve_diameter), 0.3, 1.0);
    (e.bore / d_eff).powi(2) / lf * mean_piston_speed(e, rpm) / (0.35 * 345.0)
}

pub fn volumetric_efficiency(e: &Engine, rpm: f64) -> f64 {
    let dur = intake_duration(e);
    let (ivo, ivc, _, evc) = timing(e, Some(rpm));
    let peak = clamp(1800.0 + (dur - 200.0) * 35.0 + (450.0 - e.intake_runner) * 8.0 + (ivc - e.intake_close) * 40.0,
                     1500.0, 12000.0);
    let width = 2600.0 + (dur - 200.0) * 12.0;
    let u = (rpm - peak) / width;
    let mut ve = 0.66 + 0.30 * (-u * u).exp();
    let z = mach_index(e, rpm);
    if z > 0.6 { ve /= 1.0 + 1.6 * (z - 0.6) * (z - 0.6) + 0.4 * (z - 0.6); }
    let ov = ivo + evc;
    if ov > 20.0 { ve -= (ov - 20.0) * 0.004 * clamp(1.0 - rpm / peak, 0.0, 1.0); }
    if e.exhaust_primary > 0.0 {
        let rx = 4.4e6 / e.exhaust_primary;
        let a = (rpm - rx) / 1800.0;
        let b = (rpm - rx * 0.62) / 900.0;
        ve += 0.045 * (-a * a).exp() - 0.02 * (-b * b).exp();
    }
    clamp(ve, 0.2, 1.15)
}

fn knock_limit_bar(e: &Engine) -> f64 {
    if e.fuel == "diesel" { return 220.0; }
    let mut l = 62.0 + (e.octane - 91.0) * 5.5;
    if e.fuel == "e85" { l += 24.0; }
    l
}

fn wiebe(th: f64, start: f64, dur: f64, a: f64, m: f64) -> f64 {
    if th <= start { return 0.0; }
    let u = (th - start) / dur;
    if u >= 1.0 { return 1.0 - (-a).exp(); }
    1.0 - (-a * u.powf(m + 1.0)).exp()
}

#[derive(Debug, Clone)]
pub struct Cycle { pub rpm: f64, pub imep: f64, pub bmep: f64, pub torque: f64, pub power: f64, pub p_max: f64,
                   pub theta_pmax: f64, pub ve: f64, pub bsfc: f64, pub knock_index: f64 }

pub fn run_cycle(d: &Design, rpm_in: f64, throttle: f64, step: f64) -> Cycle {
    let e = &d.engine;
    let ind = &d.induction;
    let g = geometry(e);
    let rpm = rpm_in.max(300.0);
    let (afr_s, lhv) = match e.fuel.as_str() { "e85" => (9.8, 29.2e6), "diesel" => (14.5, 42.8e6), _ => (14.7, 43.5e6) };
    let t_amb = ind.ambient_temp + 273.15;
    let p_amb = ind.ambient_pressure * 1e5;
    let boost = boost_bar(ind, rpm, e.redline);
    let p_up = p_amb + boost * 1e5;
    let mut t_up = t_amb;
    if boost > 0.0 {
        let pr = p_up / p_amb;
        let t_comp = t_amb + t_amb * (pr.powf((1.4 - 1.0) / 1.4) - 1.0) / 0.72;
        t_up = t_comp - clamp(ind.intercooler, 0.0, 1.0) * (t_comp - t_amb);
    }
    let p_man = if e.fuel == "diesel" { p_up } else { p_up * (0.12 + 0.88 * clamp(throttle, 0.0, 1.0)) };
    let ve = volumetric_efficiency(e, rpm);
    let m_air = ve * (p_man / (R_AIR * t_up)) * g.vd;
    let t_charge = t_up + 25.0;
    let m_total = m_air * 1.05;
    let lam = if e.fuel == "diesel" { e.lambda_ / throttle.max(0.05) } else { e.lambda_ };
    let m_fuel = m_air / (afr_s * lam);
    let eta_comb = 0.98 * lam.min(1.0);
    let woschni = e.heat_model == "woschni";
    let q_total = if woschni { m_fuel * lhv * eta_comb } else {
        m_fuel * lhv * eta_comb * (1.0 - (0.12 + 0.08 * clamp(3000.0 / rpm, 0.0, 1.5))) };
    let (_, ivc_t, evo_t, _) = timing(e, Some(rpm));
    let ivc = 180.0 + ivc_t;
    let evo = 540.0 - evo_t;
    let (start, wa, wm) = if e.fuel == "diesel" { (360.0 - e.spark_advance + 6.0, 6.0, 1.6) } else { (360.0 - e.spark_advance, 5.0, 2.0) };
    let duration = e.burn_duration.max(10.0);
    let norm = 1.0 - (-wa as f64).exp();
    let p_exh = p_amb * (1.0 + 0.12 * (rpm / 6000.0).powi(2)) + boost * 0.85e5;
    let dp_in = 0.05e5 * (rpm / 6000.0).powi(2) * (0.4 + 0.6 * throttle);
    let n = (720.0 / step).round() as usize;
    let v_ivc = volume(&g, ivc);
    let p_ivc = m_total * R_AIR * t_charge / v_ivc;
    let sp = mean_piston_speed(e, rpm);
    let dt = step / (6.0 * rpm);
    let bore = e.bore / 1000.0;
    let mut p = p_man - dp_in;
    let (mut p_evo, mut work, mut p_prev, mut v_prev, mut q_prev) = (0.0, 0.0, p, volume(&g, 0.0), 0.0);
    let (mut p_max, mut th_max) = (0.0f64, 0.0f64);
    for i in 0..=n {
        let th = i as f64 * step;
        let v = volume(&g, th);
        if th < ivc {
            p = p_man - dp_in;
        } else if th < evo {
            if th - step < ivc {
                p = p_ivc * (volume(&g, ivc) / v).powf(GAMMA);
                q_prev = q_total * wiebe(th, start, duration, wa, wm) / norm;
            } else {
                let q = q_total * wiebe(th, start, duration, wa, wm) / norm;
                let mut dqw = 0.0;
                if woschni {
                    let tg = p * v / (m_total * R_AIR);
                    let p_mot = p_ivc * (v_ivc / v).powf(GAMMA);
                    let mut w = 2.28 * sp;
                    if th >= start { w += 3.24e-3 * g.vd * t_charge / (p_ivc * v_ivc) * (p - p_mot).max(0.0); }
                    let h = 3.26 * bore.powf(-0.2) * (p / 1000.0).powf(0.8) * tg.powf(-0.55) * w.powf(0.8);
                    let area = 2.2 * g.area + PI * bore * (v - g.vc) / g.area;
                    dqw = WOSCHNI_SCALE * h * area * (tg - e.wall_temp) * dt;
                }
                p = p + (GAMMA - 1.0) / v * (q - q_prev - dqw) - GAMMA * p / v * (v - v_prev);
                q_prev = q;
            }
            p_evo = p;
        } else {
            p = p_exh + (p_evo - p_exh) * (-(th - evo) / 22.0).exp();
        }
        if i > 0 { work += 0.5 * (p + p_prev) * (v - v_prev); }
        if p > p_max { p_max = p; th_max = th; }
        p_prev = p;
        v_prev = v;
    }
    let up = mean_piston_speed(e, rpm);
    let mut fmep = 0.30 + 0.005 * (p_max / 1e5) + 0.09 * up + 0.0009 * up * up;
    if e.fuel == "diesel" { fmep += 0.25; }
    fmep += 0.04 * (e.valves_per_cylinder as f64 - 2.0);
    let imep = work / g.vd;
    let bmep = imep - fmep * 1e5;
    let torque = bmep * g.vd * g.cylinders / (4.0 * PI);
    let power = torque * rpm * 2.0 * PI / 60.0;
    let fuel_rate = m_fuel * g.cylinders * rpm / 120.0;
    Cycle { rpm, imep, bmep, torque, power, p_max, theta_pmax: th_max, ve,
            bsfc: if power > 1.0 { fuel_rate / power * 3.6e9 } else { 0.0 },
            knock_index: p_max / 1e5 / knock_limit_bar(e) }
}

pub fn torque_curve(d: &Design, step: f64) -> Vec<Cycle> {
    let lo = 1000f64.max((d.engine.idle / step).floor() * step);
    let mut out = Vec::new();
    let mut r = lo;
    while r <= d.engine.redline + 1e-6 {
        out.push(run_cycle(d, r, 1.0, 1.0));
        r += step;
    }
    out
}

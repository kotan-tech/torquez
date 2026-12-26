'use strict';
// torquez engine model, step for step the same as src/torquez/core/engine.py.
// The golden tests in tests/ check that Python, JavaScript and Rust agree.

const R_AIR = 287.0;
const GAMMA = 1.32;
const WOSCHNI_SCALE = 1.5;
const FUELS = {
  petrol: [14.7, 43.5e6, 0.745],
  e85: [9.8, 29.2e6, 0.781],
  diesel: [14.5, 42.8e6, 0.832],
};

const clamp = (x, lo, hi) => (x < lo ? lo : x > hi ? hi : x);
const smoothstep = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const rad = (d) => (d * Math.PI) / 180;
const mod = (a, n) => ((a % n) + n) % n;

function geometry(e) {
  const b = e.bore / 1000, s = e.stroke / 1000, a = s / 2;
  const area = (Math.PI / 4) * b * b;
  const vd = area * s;
  const vc = vd / (e.compression_ratio - 1);
  const rod = Math.max(e.rod_length / 1000, a * 1.2);
  return { bore: b, stroke: s, crank_radius: a, rod, area, vd, vc, cylinders: e.cylinders,
    displacement_cc: vd * e.cylinders * 1e6 };
}

function pistonX(g, th) {
  const t = rad(th), a = g.crank_radius, l = g.rod, s = Math.sin(t);
  return a + l - (a * Math.cos(t) + Math.sqrt(l * l - a * a * s * s));
}
const volume = (g, th) => g.vc + g.area * pistonX(g, th);

function windowLift(theta, start, end, peak) {
  const span = end - start;
  const u = mod(theta - start, 720);
  if (u >= span) return 0;
  const v = Math.sin((Math.PI * u) / span);
  return peak * v * v;
}
function camPhase(e, rpm) {
  if (rpm == null || ((e.vvt_intake || 0) <= 0 && (e.vvt_exhaust || 0) <= 0)) return [0, 0];
  const span = Math.max(0.8 * e.redline - e.idle, 1);
  const k = 1 - smoothstep(clamp((rpm - e.idle) / span, 0, 1));
  return [(e.vvt_intake || 0) * k, (e.vvt_exhaust || 0) * k];
}
function timing(e, rpm) {
  const [adv, ret] = camPhase(e, rpm);
  return [e.intake_open + adv, e.intake_close - adv, e.exhaust_open - ret, e.exhaust_close + ret];
}
const intakeLift = (e, th, rpm) => { const [ivo, ivc] = timing(e, rpm); return windowLift(th, -ivo, 180 + ivc, e.intake_lift); };
const exhaustLift = (e, th, rpm) => { const t = timing(e, rpm); return windowLift(th, 540 - t[2], 720 + t[3], e.exhaust_lift); };
const intakeDuration = (e) => 180 + e.intake_open + e.intake_close;
const overlap = (e, rpm) => { const t = timing(e, rpm); return t[0] + t[3]; };

function boostBar(ind, rpm, redline) {
  if (ind.kind === 'turbo') {
    const span = Math.max(ind.spool_full - ind.spool_start, 1);
    return ind.boost * smoothstep((rpm - ind.spool_start) / span);
  }
  if (ind.kind === 'supercharger') return ind.boost * (0.7 + 0.3 * clamp(rpm / Math.max(redline, 1), 0, 1));
  return 0;
}

function manifoldState(e, ind, rpm, throttle) {
  const tAmb = ind.ambient_temp + 273.15;
  const pAmb = ind.ambient_pressure * 1e5;
  const boost = boostBar(ind, rpm, e.redline);
  const pUp = pAmb + boost * 1e5;
  let tUp = tAmb;
  if (boost > 0) {
    const pr = pUp / pAmb;
    const tComp = tAmb + (tAmb * (Math.pow(pr, (1.4 - 1) / 1.4) - 1)) / 0.72;
    tUp = tComp - clamp(ind.intercooler, 0, 1) * (tComp - tAmb);
  }
  const pMan = e.fuel === 'diesel' ? pUp : pUp * (0.12 + 0.88 * clamp(throttle, 0, 1));
  return [pMan, tUp, boost];
}

const meanPistonSpeed = (e, rpm) => (2 * e.stroke / 1000 * rpm) / 60;
const intakeValves = (e) => Math.max(1, Math.floor((e.valves_per_cylinder + 1) / 2));

function machIndex(e, rpm) {
  const dEff = e.intake_valve_diameter * Math.sqrt(intakeValves(e));
  const lf = clamp(e.intake_lift / (0.25 * e.intake_valve_diameter), 0.3, 1);
  const ratio = Math.pow(e.bore / dEff, 2) / lf;
  return (ratio * meanPistonSpeed(e, rpm)) / (0.35 * 345);
}

const tunedRpm = (e, rpm) => clamp(1800 + (intakeDuration(e) - 200) * 35 + (450 - e.intake_runner) * 8 +
  (timing(e, rpm)[1] - e.intake_close) * 40, 1500, 12000);

function volumetricEfficiency(e, rpm) {
  const dur = intakeDuration(e);
  const peak = tunedRpm(e, rpm);
  const width = 2600 + (dur - 200) * 12;
  const u = (rpm - peak) / width;
  let ve = 0.66 + 0.3 * Math.exp(-u * u);
  const z = machIndex(e, rpm);
  if (z > 0.6) ve = ve / (1 + 1.6 * (z - 0.6) * (z - 0.6) + 0.4 * (z - 0.6));
  const ov = overlap(e, rpm);
  if (ov > 20) ve -= (ov - 20) * 0.004 * clamp(1 - rpm / peak, 0, 1);
  if ((e.exhaust_primary || 0) > 0) {
    const rx = 4.4e6 / e.exhaust_primary;
    const a = (rpm - rx) / 1800, b = (rpm - rx * 0.62) / 900;
    ve += 0.045 * Math.exp(-a * a) - 0.02 * Math.exp(-b * b);
  }
  return clamp(ve, 0.2, 1.15);
}

function knockLimitBar(e) {
  if (e.fuel === 'diesel') return 220;
  let limit = 62 + (e.octane - 91) * 5.5;
  if (e.fuel === 'e85') limit += 24;
  return limit;
}

function wiebe(theta, start, duration, a = 5, m = 2) {
  if (theta <= start) return 0;
  const u = (theta - start) / duration;
  if (u >= 1) return 1 - Math.exp(-a);
  return 1 - Math.exp(-a * Math.pow(u, m + 1));
}

function runCycle(design, rpmIn, throttle = 1, step = 0.5) {
  const e = design.engine, ind = design.induction;
  const g = geometry(e);
  const rpm = Math.max(rpmIn, 300);
  const [afrS, lhv] = FUELS[e.fuel] || FUELS.petrol;
  const [pMan, tMan, boost] = manifoldState(e, ind, rpm, throttle);
  const ve = volumetricEfficiency(e, rpm);
  const rho = pMan / (R_AIR * tMan);
  const mAir = ve * rho * g.vd;
  const tCharge = tMan + 25;
  const mTotal = mAir * 1.05;
  let lam = e.lambda_;
  if (e.fuel === 'diesel') lam = e.lambda_ / Math.max(throttle, 0.05);
  const mFuel = mAir / (afrS * lam);
  const etaComb = 0.98 * Math.min(1, lam);
  const woschni = (e.heat_model || 'woschni') === 'woschni';
  const wallT = e.wall_temp == null ? 450 : e.wall_temp;
  const qTotal = woschni ? mFuel * lhv * etaComb : mFuel * lhv * etaComb * (1 - (0.12 + 0.08 * clamp(3000 / rpm, 0, 1.5)));
  const tm = timing(e, rpm);
  const ivc = 180 + tm[1];
  const evo = 540 - tm[2];
  let start, wa, wm;
  if (e.fuel === 'diesel') { start = 360 - e.spark_advance + 6; wa = 6; wm = 1.6; }
  else { start = 360 - e.spark_advance; wa = 5; wm = 2; }
  const duration = Math.max(e.burn_duration, 10);
  const norm = 1 - Math.exp(-wa);
  const pAmb = ind.ambient_pressure * 1e5;
  const pExh = pAmb * (1 + 0.12 * Math.pow(rpm / 6000, 2)) + boost * 0.85e5;
  const dpIn = 0.05e5 * Math.pow(rpm / 6000, 2) * (0.4 + 0.6 * throttle);
  const n = Math.round(720 / step);
  const vIvc = volume(g, ivc);
  const pIvc = (mTotal * R_AIR * tCharge) / vIvc;
  const sp = meanPistonSpeed(e, rpm);
  const dt = step / (6 * rpm);
  let p = pMan - dpIn, pEvo = 0, work = 0, workGross = 0, pPrev = p, vPrev = volume(g, 0), qPrev = 0;
  let pMax = 0, thMax = 0, tMax = 0, tEvo = tCharge;
  for (let i = 0; i <= n; i++) {
    const th = i * step;
    const v = volume(g, th);
    let temp;
    if (th < ivc) {
      p = pMan - dpIn;
    } else if (th < evo) {
      if (th - step < ivc) {
        p = pIvc * Math.pow(volume(g, ivc) / v, GAMMA);
        qPrev = (qTotal * wiebe(th, start, duration, wa, wm)) / norm;
      } else {
        const q = (qTotal * wiebe(th, start, duration, wa, wm)) / norm;
        const dq = q - qPrev, dv = v - vPrev;
        let dqw = 0;
        if (woschni) {
          const tg = (p * v) / (mTotal * R_AIR);
          const pMot = pIvc * Math.pow(vIvc / v, GAMMA);
          let w = 2.28 * sp;
          if (th >= start) w += ((3.24e-3 * g.vd * tCharge) / (pIvc * vIvc)) * Math.max(p - pMot, 0);
          const h = 3.26 * Math.pow(g.bore, -0.2) * Math.pow(p / 1000, 0.8) * Math.pow(tg, -0.55) * Math.pow(w, 0.8);
          const area = 2.2 * g.area + (Math.PI * g.bore * (v - g.vc)) / g.area;
          dqw = WOSCHNI_SCALE * h * area * (tg - wallT) * dt;
        }
        p = p + ((GAMMA - 1) / v) * (dq - dqw) - (GAMMA * p / v) * dv;
        qPrev = q;
      }
      pEvo = p;
    } else {
      p = pExh + (pEvo - pExh) * Math.exp(-(th - evo) / 22);
    }
    if (th < ivc) temp = tCharge;
    else if (th < evo) { temp = (p * v) / (mTotal * R_AIR); tEvo = temp; }
    else temp = tEvo * Math.pow(p / pEvo, (GAMMA - 1) / GAMMA);
    if (i > 0) {
      const dw = 0.5 * (p + pPrev) * (v - vPrev);
      work += dw;
      if (th > 180 && th <= 540) workGross += dw;
    }
    if (p > pMax) { pMax = p; thMax = th; }
    if (th >= ivc && th < evo && temp > tMax) tMax = temp;
    pPrev = p; vPrev = v;
  }
  const up = meanPistonSpeed(e, rpm);
  let fmepBar = 0.3 + 0.005 * (pMax / 1e5) + 0.09 * up + 0.0009 * up * up;
  if (e.fuel === 'diesel') fmepBar += 0.25;
  fmepBar += 0.04 * (e.valves_per_cylinder - 2);
  const imep = work / g.vd;
  const bmep = imep - fmepBar * 1e5;
  const torque = (bmep * g.vd * g.cylinders) / (4 * Math.PI);
  const power = torque * (rpm * 2 * Math.PI) / 60;
  const fuelRate = (mFuel * g.cylinders * rpm) / 120;
  return {
    rpm, imep, bmep, torque, power, p_max: pMax, theta_pmax: thMax, t_max: tMax, ve, boost,
    bsfc: power > 1 ? (fuelRate / power) * 3.6e9 : 0,
    efficiency: fuelRate > 0 ? power / (fuelRate * lhv) : 0,
    knock_index: pMax / 1e5 / knockLimitBar(e),
  };
}

function curveRpms(e, step = 250) {
  const lo = Math.max(1000, Math.floor(e.idle / step) * step);
  const out = [];
  for (let r = lo; r <= e.redline + 1e-6; r += step) out.push(r);
  return out;
}

function torqueCurve(design, step = 250, throttle = 1, cycleStep = 1) {
  return curveRpms(design.engine, step).map((rpm) => {
    const r = runCycle(design, rpm, throttle, cycleStep);
    return { rpm, torque: r.torque, power: r.power / 1000, bmep: r.bmep / 1e5, ve: r.ve, boost: r.boost,
      bsfc: r.bsfc, efficiency: r.efficiency, knock: r.knock_index, p_max: r.p_max / 1e5 };
  });
}

module.exports = { geometry, volume, intakeLift, exhaustLift, volumetricEfficiency, runCycle, torqueCurve, curveRpms };

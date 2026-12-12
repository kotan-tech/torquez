"""Command line: ``torquez`` (or ``tq``) without arguments opens the window."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict

from . import __version__

VERSION_FLAGS = {"-v", "-V", "--version", "--Version", "--VERSION", "-version", "version"}


def _design(path: str | None, preset: str | None):
    from .core.design import CarDesign
    from .core.presets import PRESETS, hatch
    if path:
        return CarDesign.load(path)
    if preset:
        if preset not in PRESETS:
            raise SystemExit(f"unknown preset {preset!r}; choose from: {', '.join(PRESETS)}")
        return PRESETS[preset]()
    return hatch()


def cmd_info(a) -> int:
    from .core import vehicle as V
    d = _design(a.file, a.preset)
    r = V.full_report(d)
    e = r.engine
    run = r.run
    rows = [
        ("design", d.name),
        ("engine", f"{d.engine.layout}{d.engine.cylinders} {e.displacement_cc:.0f} cm3 {d.induction.kind} {d.engine.fuel}"),
        ("power", f"{e.peak_power_kw:.1f} kW ({e.peak_power_kw * 1.35962:.0f} PS) @ {e.peak_power_rpm:.0f} rpm"),
        ("torque", f"{e.peak_torque:.0f} Nm @ {e.peak_torque_rpm:.0f} rpm"),
        ("mass", f"{r.mass:.0f} kg  ({r.power_to_weight:.0f} kW/t)"),
        ("0-100 km/h", f"{run.t_0_100:.2f} s"),
        ("0-200 km/h", f"{run.t_0_200:.2f} s" if run.t_0_200 else "-"),
        ("quarter mile", f"{run.quarter_time:.2f} s @ {run.quarter_speed:.0f} km/h"),
        ("top speed", f"{run.top_speed:.0f} km/h ({run.top_limited_by}, gear {run.top_speed_gear})"),
        ("100-0 km/h", f"{r.brakes.stop_100:.1f} m"),
        ("skidpad", f"{r.cornering.skidpad_g:.2f} g ({r.cornering.balance})"),
        ("cruise 90/120", f"{r.cruise_90.l_per_100:.1f} / {r.cruise_120.l_per_100:.1f} L/100 km"),
        ("Cd*A", f"{r.drag_area:.3f} m2"),
    ]
    if a.json:
        out = {"design": d.name, "engine": asdict(e), "cornering": asdict(r.cornering), "brakes": asdict(r.brakes),
               "run": {k: v for k, v in asdict(run).items() if k != "frames"}}
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        w = max(len(k) for k, _ in rows)
        for k, v in rows:
            print(f"{k:<{w}}  {v}")
    return 0


def cmd_engine(a) -> int:
    from .core import engine as E
    d = _design(a.file, a.preset)
    for k in ("bore", "stroke", "rod_length", "compression_ratio", "redline", "spark_advance"):
        v = getattr(a, k)
        if v is not None:
            setattr(d.engine, k, v)
    if a.boost is not None:
        d.induction.kind = "turbo" if a.boost > 0 else "na"
        d.induction.boost = a.boost
    curve = E.torque_curve(d, step=a.step)
    if a.json:
        print(json.dumps([asdict(c) for c in curve], indent=2))
        return 0
    print(f"{'rpm':>6} {'Nm':>7} {'kW':>7} {'BMEP':>6} {'VE%':>6} {'BSFC':>6} {'knock':>6}")
    for c in curve:
        print(f"{c.rpm:6.0f} {c.torque:7.1f} {c.power:7.1f} {c.bmep:6.2f} {c.ve * 100:6.1f} {c.bsfc:6.0f} {c.knock:6.2f}")
    s = E.summary(d, curve)
    print(f"\n{s.displacement_cc:.0f} cm3 · {s.peak_power_kw:.1f} kW @ {s.peak_power_rpm:.0f} · "
          f"{s.peak_torque:.0f} Nm @ {s.peak_torque_rpm:.0f} · {s.specific_output:.1f} kW/l")
    return 0


def cmd_cycle(a) -> int:
    from .core import engine as E
    d = _design(a.file, a.preset)
    r = E.run_cycle(d, a.rpm, a.throttle, 1.0)
    print(f"{'deg':>5} {'bar':>8} {'cm3':>8} {'K':>7} {'burn':>6} {'IN':>6} {'EX':>6}")
    for i in range(0, len(r.theta), a.every):
        print(f"{r.theta[i]:5.0f} {r.pressure[i] / 1e5:8.2f} {r.volume[i] * 1e6:8.1f} {r.temperature[i]:7.0f} "
              f"{r.burned[i]:6.3f} {r.lift_in[i]:6.2f} {r.lift_ex[i]:6.2f}")
    print(f"\nIMEP {r.imep / 1e5:.2f} bar · BMEP {r.bmep / 1e5:.2f} bar · torque {r.torque:.1f} Nm · "
          f"p max {r.p_max / 1e5:.1f} bar @ {r.theta_pmax:.0f}° · knock {r.knock_index:.2f}")
    return 0


def cmd_presets(_a) -> int:
    from .core.presets import PRESETS
    for k, f in PRESETS.items():
        print(f"{k:16s} {f().name}")
    return 0


def cmd_export(a) -> int:
    d = _design(None, a.preset)
    d.save(a.out)
    print(a.out)
    return 0


def cmd_update(_a) -> int:
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "torquez"]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        r = subprocess.run(cmd + ["--break-system-packages"])
    return r.returncode


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in VERSION_FLAGS:
        print(f"torquez {__version__}")
        return 0
    if not argv or (len(argv) == 1 and argv[0].endswith(".torquez")):
        from .ui.app import run
        return run(sys.argv[:1], argv[0] if argv else None)
    ap = argparse.ArgumentParser(prog="torquez", description="see, understand and design every part of a car")
    ap.add_argument("-v", "-V", "--version", action="version", version=f"torquez {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info", help="whole-car summary: power, 0-100, top speed, braking, cornering")
    p.add_argument("file", nargs="?")
    p.add_argument("--preset")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_info)
    p = sub.add_parser("engine", help="full-load torque and power curve")
    p.add_argument("file", nargs="?")
    p.add_argument("--preset")
    p.add_argument("--bore", type=float)
    p.add_argument("--stroke", type=float)
    p.add_argument("--rod-length", dest="rod_length", type=float)
    p.add_argument("--cr", dest="compression_ratio", type=float)
    p.add_argument("--redline", type=float)
    p.add_argument("--advance", dest="spark_advance", type=float)
    p.add_argument("--boost", type=float)
    p.add_argument("--step", type=float, default=500.0)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_engine)
    p = sub.add_parser("cycle", help="one four-stroke cycle, crank angle by crank angle")
    p.add_argument("file", nargs="?")
    p.add_argument("--preset")
    p.add_argument("--rpm", type=float, default=3000.0)
    p.add_argument("--throttle", type=float, default=1.0)
    p.add_argument("--every", type=int, default=20)
    p.set_defaults(fn=cmd_cycle)
    p = sub.add_parser("presets", help="list the built-in cars")
    p.set_defaults(fn=cmd_presets)
    p = sub.add_parser("new", help="write a preset to a .torquez file")
    p.add_argument("out")
    p.add_argument("--preset", default="hatch")
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("gui", help="open the window")
    p.add_argument("file", nargs="?")
    p.set_defaults(fn=lambda a: __import__("torquez.ui.app", fromlist=["run"]).run(sys.argv[:1], a.file))
    p = sub.add_parser("update", help="upgrade torquez with pip")
    p.set_defaults(fn=cmd_update)
    a = ap.parse_args(argv)
    return int(a.fn(a) or 0)


if __name__ == "__main__":
    raise SystemExit(main())

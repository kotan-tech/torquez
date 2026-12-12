"""A self-contained HTML report of the current design."""
from __future__ import annotations

import html

from .. import __version__
from .i18n import t


def html_report(ctx) -> str:
    d = ctx.design
    a = ctx.analysis
    r = a.report
    run = r.run
    pw, pu = ctx.power(r.engine.peak_power_kw)

    def rows(items):
        return "".join(f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>" for k, v in items)

    perf = [(t("r.0_100"), f"{run.t_0_100:.2f} s"), (t("r.0_200"), f"{run.t_0_200:.2f} s"),
            (t("r.quarter"), f"{run.quarter_time:.2f} s @ {run.quarter_speed:.0f} km/h"),
            (t("r.vmax"), f"{run.top_speed:.0f} km/h"), (t("r.stop"), f"{r.brakes.stop_100:.1f} m"),
            (t("r.skid"), f"{r.cornering.skidpad_g:.2f} g"), (t("r.cruise90"), f"{r.cruise_90.l_per_100:.1f} L/100 km"),
            (t("r.cruise120"), f"{r.cruise_120.l_per_100:.1f} L/100 km")]
    eng = [(t("st.displacement"), f"{r.engine.displacement_cc:.0f} cm³"),
           (t("st.power"), f"{pw:.0f} {pu} @ {r.engine.peak_power_rpm:.0f} rpm"),
           (t("st.torque"), f"{r.engine.peak_torque:.0f} Nm @ {r.engine.peak_torque_rpm:.0f} rpm"),
           ("kW/l", f"{r.engine.specific_output:.1f}"), ("BSFC", f"{r.engine.best_bsfc:.0f} g/kWh")]
    curve = "".join(f"<tr><td>{c.rpm:.0f}</td><td>{c.torque:.1f}</td><td>{c.power:.1f}</td><td>{c.ve * 100:.1f}</td>"
                    f"<td>{c.bsfc:.0f}</td></tr>" for c in a.curve)
    gears = "".join(f"<tr><td>{g.gear}</td><td>{g.ratio:.3f}</td><td>{g.overall:.2f}</td><td>{g.top_kmh:.0f}</td></tr>"
                    for g in a.gears)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(d.name)} — torquez</title>
<style>body{{font-family:Inter,system-ui,sans-serif;max-width:880px;margin:40px auto;color:#1c1d1f;background:#f7f5f0}}
h1{{margin-bottom:0}} .k{{color:#62625e;letter-spacing:1px;font-size:12px;text-transform:uppercase}}
table{{border-collapse:collapse;width:100%;margin:12px 0 28px}} td,th{{border-bottom:1px solid #d6cfbf;padding:6px 8px;text-align:left}}
td:last-child{{text-align:right;font-family:'JetBrains Mono',monospace}} th{{color:#62625e;font-weight:600}}</style></head><body>
<div class="k">torquez {__version__}</div><h1>{html.escape(d.name)}</h1>
<h2>{t('g.results')}</h2><table>{rows(perf)}</table>
<h2>{t('mod.engine')}</h2><table>{rows(eng)}</table>
<table><tr><th>rpm</th><th>Nm</th><th>kW</th><th>VE %</th><th>g/kWh</th></tr>{curve}</table>
<h2>{t('c.geartable')}</h2><table><tr><th>#</th><th>i</th><th>i·i_d</th><th>km/h</th></tr>{gears}</table>
</body></html>"""

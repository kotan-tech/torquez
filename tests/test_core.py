import json
import math

import pytest

from torquez.core import chassis as C
from torquez.core import engine as E
from torquez.core import vehicle as V
from torquez.core.design import CarDesign, get_path, set_path
from torquez.core.presets import PRESETS


def test_geometry_displacement():
    d = CarDesign()
    g = E.geometry(d.engine)
    assert g.displacement_cc == pytest.approx(1998.2, abs=0.5)
    assert E.volume(g, 0) == pytest.approx(g.vc)
    assert E.volume(g, 180) == pytest.approx(g.vc + g.vd)


def test_compression_ratio_holds():
    d = CarDesign()
    g = E.geometry(d.engine)
    assert E.volume(g, 180) / E.volume(g, 0) == pytest.approx(d.engine.compression_ratio)


def test_cycle_is_consistent():
    r = E.run_cycle(CarDesign(), 3000)
    assert 300 < r.theta_pmax < 420 or 360 <= r.theta_pmax <= 400
    assert r.imep > r.bmep > 0
    assert 0.2 < r.efficiency < 0.45
    assert len(r.theta) == len(r.pressure) == len(r.temperature)
    assert min(r.temperature) > 250


@pytest.mark.parametrize("key", list(PRESETS))
def test_presets_are_believable(key):
    d = PRESETS[key]()
    rep = V.full_report(d)
    assert 50 < rep.engine.peak_power_kw < 400
    assert 3.0 < rep.run.t_0_100 < 15.0
    assert 150 < rep.run.top_speed < 360
    assert 30 < rep.brakes.stop_100 < 60
    assert rep.engine.knock_peak < 1.05


def test_balance_inline_six_is_free():
    d = PRESETS["inline6_sedan"]()
    b = E.balance(d)
    assert b.primary_force == 0 and b.secondary_force == 0


def test_balance_inline_four_has_second_order():
    b = E.balance(CarDesign())
    assert b.primary_force == 0 and b.secondary_force > 1000


def test_more_boost_more_torque():
    d = CarDesign()
    base = E.summary(d).peak_torque
    d.induction.kind = "turbo"
    d.induction.boost = 0.8
    d.engine.spark_advance = 14
    assert E.summary(d).peak_torque > base * 1.3


def test_tyre_parse():
    t = C.parse_tyre("225/45 R17")
    assert t.width == 225 and t.aspect == 45 and t.rim == 17
    assert t.diameter == pytest.approx(17 * 25.4 + 2 * 101.25)
    with pytest.raises(ValueError):
        C.parse_tyre("nonsense")


def test_gear_teeth():
    z1, z2 = C.gear_teeth(2.0, 60)
    assert z1 + z2 == 60 and abs(z2 / z1 - 2.0) < 0.1


def test_differentials():
    d = CarDesign()
    d.driveline.differential = "open"
    s = C.differential_split(d, 2000, 100, 2000)
    assert s.left == s.right == 100
    d.driveline.differential = "locked"
    s = C.differential_split(d, 2000, 100, 2000)
    assert s.left + s.right > 1500


def test_lighter_is_quicker():
    d = CarDesign()
    a = V.accelerate(d).t_0_100
    d.body.curb_mass -= 300
    assert V.accelerate(d).t_0_100 < a


def test_design_roundtrip(tmp_path):
    d = PRESETS["muscle_v8"]()
    p = tmp_path / "car.torquez"
    d.save(p)
    e = CarDesign.load(p)
    assert e.to_json() == d.to_json()
    data = json.loads(p.read_text())
    assert data["format"] == "torquez-design"


def test_paths():
    d = CarDesign()
    set_path(d, "engine.bore", 90.0)
    assert get_path(d, "engine.bore") == 90.0
    set_path(d, "transmission.gears.0", 3.0)
    assert d.transmission.gears[0] == 3.0


def test_steering_ackermann():
    d = CarDesign()
    g = C.steering_geometry(d)
    assert g.max_wheel_angle > g.outer_angle
    assert 9 < g.turning_circle < 14


def test_quarter_car_settles():
    run = C.quarter_car(CarDesign(), road="step")
    assert abs(run.body[-1] - 0.03) < 0.004
    assert math.isfinite(max(run.body_acc))

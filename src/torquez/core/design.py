"""The whole car as one editable, serialisable design.

Every number the simulator uses lives here, grouped the way a car is built:
engine, induction, transmission, driveline, body, aero, suspension, brakes,
steering and tyres.  Units are the ones an engineer would read off a spec
sheet (mm, bar, kg, N/mm, degrees) and are converted to SI inside the models.

A design is saved as a ``.torquez`` file, which is plain JSON.
"""
from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any

FORMAT = "torquez-design"
FORMAT_VERSION = 1


@dataclass
class Engine:
    layout: str = "inline"          # inline | v | boxer
    cylinders: int = 4
    bank_angle: float = 90.0        # deg, only for v
    bore: float = 86.0              # mm
    stroke: float = 86.0            # mm
    rod_length: float = 145.0       # mm, centre to centre
    compression_ratio: float = 10.5
    fuel: str = "petrol"            # petrol | e85 | diesel
    octane: float = 95.0            # RON (petrol/e85)
    lambda_: float = 0.88           # air/fuel relative to stoichiometric at full load
    spark_advance: float = 24.0     # deg BTDC (injection advance for diesel)
    burn_duration: float = 52.0     # deg crank for 0-100 % mass burned
    valves_per_cylinder: int = 4
    intake_valve_diameter: float = 33.0   # mm
    exhaust_valve_diameter: float = 28.0  # mm
    intake_open: float = 10.0       # IVO, deg BTDC
    intake_close: float = 50.0      # IVC, deg ABDC
    exhaust_open: float = 50.0      # EVO, deg BBDC
    exhaust_close: float = 10.0     # EVC, deg ATDC
    intake_lift: float = 10.5       # mm
    exhaust_lift: float = 9.8       # mm
    intake_runner: float = 330.0    # mm
    piston_mass: float = 420.0      # g (piston + pin + rings)
    rod_mass: float = 560.0         # g
    redline: float = 7000.0         # rpm
    idle: float = 800.0             # rpm
    flywheel_inertia: float = 0.12  # kg m^2 (crank + flywheel)
    crank: str = "even"             # even (split pins / cross-plane) | shared_pin (odd-fire / flat-plane)
    vvt_intake: float = 0.0         # deg of intake cam advance available at low rpm (0 = fixed cam)
    vvt_exhaust: float = 0.0        # deg of exhaust cam retard available at low rpm
    exhaust_primary: float = 0.0    # mm, tuned header primary length (0 = log manifold, no tuning)
    heat_model: str = "woschni"     # woschni | simple
    wall_temp: float = 450.0        # K, combustion chamber wall


@dataclass
class Induction:
    kind: str = "na"                # na | turbo | supercharger
    boost: float = 0.0              # bar gauge at full boost
    spool_start: float = 1800.0     # rpm where boost begins
    spool_full: float = 3200.0      # rpm where boost is complete
    intercooler: float = 0.7        # effectiveness 0..1
    ambient_temp: float = 25.0      # degC
    ambient_pressure: float = 1.013 # bar
    lag: float = 0.8                # s, turbo spool-up time constant in transient (launch run)


@dataclass
class Transmission:
    kind: str = "manual"            # manual | dct | automatic
    gears: list[float] = field(default_factory=lambda: [3.54, 2.05, 1.38, 1.03, 0.82, 0.68])
    reverse: float = 3.25
    final_drive: float = 3.94
    shift_rpm: float = 6800.0
    shift_time: float = 0.35        # s without drive torque
    launch_rpm: float = 3500.0
    clutch_outer: float = 240.0     # mm
    clutch_inner: float = 160.0     # mm
    clutch_mu: float = 0.30
    clutch_clamp: float = 6500.0    # N
    clutch_surfaces: int = 2
    converter_stall: float = 2400.0 # rpm (automatic)
    converter_ratio: float = 2.0    # torque multiplication at stall (automatic)
    mesh_efficiency: float = 0.985  # per gear mesh


@dataclass
class Driveline:
    drive: str = "fwd"              # fwd | rwd | awd
    awd_front_split: float = 0.40   # share of torque to the front axle (awd)
    differential: str = "open"      # open | lsd | locked | torsen
    lsd_preload: float = 60.0       # Nm
    lsd_ramp: float = 0.35          # locking fraction from torque (clutch LSD)
    torsen_bias: float = 3.0        # torque bias ratio


@dataclass
class Body:
    style: str = "hatchback"        # sedan | hatchback | coupe | suv | pickup | roadster
    material: str = "steel"         # steel | aluminium | carbon
    paint: str = "orange"           # orange | red | yellow | green | blue | white | silver | graphite
    length: float = 4260.0          # mm
    width: float = 1800.0           # mm
    height: float = 1450.0          # mm
    wheelbase: float = 2630.0       # mm
    track_front: float = 1550.0     # mm
    track_rear: float = 1520.0      # mm
    ground_clearance: float = 140.0 # mm
    front_overhang: float = 900.0   # mm
    curb_mass: float = 1320.0       # kg (with fluids, no driver)
    driver_mass: float = 75.0       # kg
    front_weight: float = 0.61      # static share on the front axle
    cog_height: float = 520.0       # mm
    # side profile, x from front bumper (0..1 of length), z from ground (0..1 of height)
    profile: list[list[float]] = field(default_factory=lambda: [
        [0.00, 0.30], [0.02, 0.48], [0.20, 0.58], [0.34, 0.66], [0.47, 0.98],
        [0.72, 1.00], [0.90, 0.86], [0.99, 0.62], [1.00, 0.30],
    ])


@dataclass
class Aero:
    cd: float = 0.31
    frontal_area: float = 0.0       # m^2, 0 = estimate from body
    cl_front: float = 0.06          # lift coefficients (negative = downforce)
    cl_rear: float = 0.04
    wing: bool = False
    wing_angle: float = 8.0         # deg
    wing_area: float = 0.35         # m^2
    air_density: float = 1.20       # kg/m^3


@dataclass
class Suspension:
    front_type: str = "macpherson"  # macpherson | double_wishbone | multilink
    rear_type: str = "torsion_beam" # torsion_beam | multilink | double_wishbone | macpherson
    spring_front: float = 30.0      # N/mm at the spring
    spring_rear: float = 24.0
    motion_ratio_front: float = 0.95
    motion_ratio_rear: float = 0.85
    damper_front: float = 2600.0    # N s/m at the wheel (bump)
    damper_rear: float = 2300.0
    arb_front: float = 18.0         # N/mm roll stiffness at the wheel
    arb_rear: float = 6.0
    unsprung_front: float = 42.0    # kg per corner
    unsprung_rear: float = 36.0
    tyre_rate: float = 250.0        # N/mm vertical tyre stiffness
    upper_arm: float = 280.0        # mm (double wishbone)
    lower_arm: float = 380.0        # mm
    upright: float = 300.0          # mm between ball joints
    static_camber: float = -1.0     # deg
    caster: float = 6.0             # deg
    toe_front: float = 0.05         # deg per wheel (toe-in positive)
    tie_rod_offset: float = 4.0     # mm the inner tie-rod pivot sits off the ideal (bump-steer-free) line


@dataclass
class Brakes:
    disc_front: float = 312.0       # mm diameter
    disc_rear: float = 272.0
    disc_thickness_front: float = 25.0  # mm (vented)
    pistons_front: int = 1
    pistons_rear: int = 1
    piston_dia_front: float = 57.0  # mm
    piston_dia_rear: float = 38.0
    pad_mu: float = 0.40
    master_cylinder: float = 23.8   # mm
    pedal_ratio: float = 3.6
    booster: float = 5.5            # servo gain
    bias_front: float = 0.70        # front share of brake torque
    abs: bool = True


@dataclass
class Steering:
    ratio: float = 14.5             # steering wheel deg per road-wheel deg
    lock_to_lock: float = 2.6       # turns
    ackermann: float = 0.75         # 0 = parallel, 1 = full Ackermann
    assist: str = "electric"        # none | hydraulic | electric


@dataclass
class Tyres:
    front: str = "225/45 R17"
    rear: str = "225/45 R17"
    compound: str = "street"        # eco | street | sport | semi_slick | winter
    pressure: float = 2.4           # bar
    rolling_resistance: float = 0.011


@dataclass
class CarDesign:
    name: str = "Torquez GT"
    notes: str = ""
    engine: Engine = field(default_factory=Engine)
    induction: Induction = field(default_factory=Induction)
    transmission: Transmission = field(default_factory=Transmission)
    driveline: Driveline = field(default_factory=Driveline)
    body: Body = field(default_factory=Body)
    aero: Aero = field(default_factory=Aero)
    suspension: Suspension = field(default_factory=Suspension)
    brakes: Brakes = field(default_factory=Brakes)
    steering: Steering = field(default_factory=Steering)
    tyres: Tyres = field(default_factory=Tyres)

    # ---- serialisation -------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {"format": FORMAT, "version": FORMAT_VERSION, "design": asdict(self)}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CarDesign":
        if "design" in data:
            data = data["design"]
        return _fill(cls(), data)

    @classmethod
    def load(cls, path: str | Path) -> "CarDesign":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    def copy(self) -> "CarDesign":
        return copy.deepcopy(self)


def _fill(obj: Any, data: dict[str, Any]) -> Any:
    """Copy known keys from ``data`` into the dataclass ``obj``; unknown keys are ignored
    so that older files open in newer versions and the other way round."""
    for f in fields(obj):
        if f.name not in data:
            continue
        cur = getattr(obj, f.name)
        val = data[f.name]
        if is_dataclass(cur) and isinstance(val, dict):
            _fill(cur, val)
        elif isinstance(cur, bool):
            setattr(obj, f.name, bool(val))
        elif isinstance(cur, int) and not isinstance(cur, bool):
            setattr(obj, f.name, int(val))
        elif isinstance(cur, float):
            setattr(obj, f.name, float(val))
        else:
            setattr(obj, f.name, val)
    return obj


def get_path(design: CarDesign, path: str) -> Any:
    obj: Any = design
    for part in path.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else getattr(obj, part)
    return obj


def set_path(design: CarDesign, path: str, value: Any) -> None:
    parts = path.split(".")
    obj: Any = design
    for part in parts[:-1]:
        obj = obj[int(part)] if isinstance(obj, list) else getattr(obj, part)
    last = parts[-1]
    if isinstance(obj, list):
        obj[int(last)] = value
    else:
        setattr(obj, last, value)

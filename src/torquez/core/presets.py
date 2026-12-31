"""Ready-made starting points.  Each one is a complete, believable car of its kind;
the numbers are typical of the class, not copies of any one model."""
from __future__ import annotations

from .design import CarDesign


def hatch() -> CarDesign:
    d = CarDesign(name="Hatch 2.0")
    return d


def hot_hatch() -> CarDesign:
    d = CarDesign(name="Hot Hatch 2.0T")
    e = d.engine
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 82.5, 92.8, 144.0, 9.6
    e.spark_advance, e.lambda_, e.redline, e.octane = 9.0, 0.82, 6800.0, 98.0
    e.vvt_intake, e.vvt_exhaust = 40.0, 30.0
    e.intake_runner = 300.0
    d.induction.kind, d.induction.boost = "turbo", 1.0
    d.induction.spool_start, d.induction.spool_full, d.induction.intercooler = 1500.0, 2600.0, 0.78
    d.transmission.kind = "dct"
    d.transmission.gears = [3.56, 2.53, 1.68, 1.02, 0.79, 0.64]
    d.transmission.final_drive = 4.06
    d.transmission.shift_rpm = 6600.0
    d.transmission.launch_rpm = 3200.0
    d.transmission.clutch_clamp = 9500.0
    d.driveline.differential = "lsd"
    d.body.curb_mass = 1430.0
    d.body.cog_height = 500.0
    d.body.ground_clearance = 125.0
    d.aero.cd = 0.33
    d.tyres.front = d.tyres.rear = "235/35 R19"
    d.tyres.compound = "sport"
    d.suspension.spring_front, d.suspension.spring_rear = 38.0, 34.0
    d.suspension.damper_front, d.suspension.damper_rear = 3100.0, 2800.0
    d.suspension.arb_front, d.suspension.arb_rear = 20.0, 14.0
    d.suspension.rear_type = "multilink"
    d.brakes.disc_front, d.brakes.disc_rear = 340.0, 310.0
    d.brakes.disc_thickness_front = 30.0
    d.brakes.pistons_front = 2
    d.brakes.piston_dia_front = 44.0
    d.body.paint = "red"
    return d


def muscle_v8() -> CarDesign:
    d = CarDesign(name="V8 Coupe 5.0")
    e = d.engine
    e.layout, e.cylinders, e.bank_angle = "v", 8, 90.0
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 93.0, 92.7, 150.7, 11.0
    e.redline, e.spark_advance, e.burn_duration = 7400.0, 20.0, 50.0
    e.vvt_intake, e.vvt_exhaust, e.exhaust_primary = 50.0, 50.0, 760.0
    e.intake_valve_diameter, e.exhaust_valve_diameter = 37.0, 31.0
    e.intake_lift, e.exhaust_lift = 12.0, 11.0
    e.intake_open, e.intake_close, e.exhaust_open, e.exhaust_close = 16.0, 56.0, 58.0, 14.0
    e.intake_runner = 360.0
    e.piston_mass, e.rod_mass = 480.0, 600.0
    e.flywheel_inertia = 0.20
    d.transmission.gears = [3.24, 2.13, 1.54, 1.20, 1.00, 0.85]
    d.transmission.final_drive = 3.73
    d.transmission.shift_rpm = 7200.0
    d.transmission.launch_rpm = 3000.0
    d.transmission.clutch_outer, d.transmission.clutch_inner = 260.0, 165.0
    d.transmission.clutch_clamp = 11000.0
    d.driveline.drive, d.driveline.differential = "rwd", "lsd"
    d.body.style = "coupe"
    d.body.length, d.body.width, d.body.height, d.body.wheelbase = 4790.0, 1916.0, 1380.0, 2720.0
    d.body.track_front, d.body.track_rear = 1582.0, 1648.0
    d.body.front_overhang = 930.0
    d.body.curb_mass, d.body.front_weight, d.body.cog_height = 1700.0, 0.53, 510.0
    d.body.profile = [[0.0, 0.32], [0.02, 0.50], [0.30, 0.62], [0.44, 0.66], [0.55, 0.98],
                      [0.70, 1.0], [0.86, 0.80], [0.99, 0.66], [1.0, 0.32]]
    d.aero.cd = 0.35
    d.tyres.front, d.tyres.rear = "255/40 R19", "275/40 R19"
    d.tyres.compound = "sport"
    d.suspension.front_type, d.suspension.rear_type = "macpherson", "multilink"
    d.suspension.spring_front, d.suspension.spring_rear = 45.0, 50.0
    d.suspension.damper_front, d.suspension.damper_rear = 3400.0, 3300.0
    d.suspension.arb_front, d.suspension.arb_rear = 26.0, 16.0
    d.brakes.disc_front, d.brakes.disc_rear = 380.0, 350.0
    d.brakes.disc_thickness_front = 34.0
    d.brakes.pistons_front, d.brakes.pistons_rear = 3, 2
    d.brakes.piston_dia_front, d.brakes.piston_dia_rear = 38.0, 34.0
    d.brakes.bias_front = 0.64
    d.steering.ratio = 15.5
    d.body.paint = "yellow"
    return d


def diesel_suv() -> CarDesign:
    d = CarDesign(name="SUV 2.0 TDI")
    e = d.engine
    e.fuel = "diesel"
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 81.0, 95.5, 144.0, 16.2
    e.lambda_, e.spark_advance, e.burn_duration = 1.30, 6.0, 60.0
    e.redline, e.idle = 4800.0, 780.0
    e.intake_runner, e.intake_lift = 380.0, 8.5
    e.intake_open, e.intake_close, e.exhaust_open, e.exhaust_close = 4.0, 30.0, 40.0, 4.0
    d.induction.kind, d.induction.boost = "turbo", 1.5
    d.induction.spool_start, d.induction.spool_full, d.induction.intercooler = 1200.0, 2000.0, 0.8
    d.transmission.kind = "automatic"
    d.transmission.gears = [4.70, 3.13, 2.10, 1.67, 1.29, 1.00, 0.84, 0.67]
    d.transmission.final_drive = 3.2
    d.transmission.shift_rpm = 4300.0
    d.driveline.drive, d.driveline.awd_front_split = "awd", 0.5
    d.driveline.differential = "torsen"
    d.body.style = "suv"
    d.body.length, d.body.width, d.body.height, d.body.wheelbase = 4700.0, 1890.0, 1680.0, 2790.0
    d.body.track_front, d.body.track_rear = 1610.0, 1600.0
    d.body.ground_clearance, d.body.cog_height = 200.0, 640.0
    d.body.curb_mass, d.body.front_weight = 1850.0, 0.56
    d.body.profile = [[0.0, 0.34], [0.02, 0.55], [0.22, 0.66], [0.32, 0.70], [0.44, 0.98],
                      [0.80, 1.0], [0.96, 0.96], [1.0, 0.70], [1.0, 0.34]]
    d.aero.cd = 0.36
    d.tyres.front = d.tyres.rear = "235/55 R19"
    d.suspension.front_type, d.suspension.rear_type = "macpherson", "multilink"
    d.suspension.spring_front, d.suspension.spring_rear = 36.0, 38.0
    d.brakes.disc_front, d.brakes.disc_rear = 345.0, 310.0
    d.body.paint = "green"
    return d


def boxer_awd() -> CarDesign:
    d = CarDesign(name="Boxer AWD 2.5T")
    e = d.engine
    e.layout = "boxer"
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 99.5, 79.0, 130.5, 8.2
    e.spark_advance, e.lambda_, e.octane, e.redline = 14.0, 0.80, 98.0, 6700.0
    e.vvt_intake = 35.0
    e.intake_runner = 320.0
    d.induction.kind, d.induction.boost = "turbo", 0.9
    d.induction.spool_start, d.induction.spool_full = 2400.0, 3600.0
    d.transmission.gears = [3.64, 2.24, 1.52, 1.14, 0.97, 0.76]
    d.transmission.final_drive = 3.90
    d.transmission.clutch_clamp = 10500.0
    d.transmission.launch_rpm = 4000.0
    d.driveline.drive, d.driveline.awd_front_split = "awd", 0.41
    d.driveline.differential = "lsd"
    d.body.style = "sedan"
    d.body.length, d.body.width, d.body.height, d.body.wheelbase = 4595.0, 1795.0, 1475.0, 2650.0
    d.body.curb_mass, d.body.front_weight, d.body.cog_height = 1540.0, 0.59, 490.0
    d.body.profile = [[0.0, 0.32], [0.02, 0.50], [0.26, 0.64], [0.36, 0.67], [0.48, 0.98],
                      [0.70, 1.0], [0.86, 0.72], [0.99, 0.66], [1.0, 0.32]]
    d.aero.cd = 0.35
    d.aero.wing = True
    d.aero.wing_angle = 10.0
    d.tyres.front = d.tyres.rear = "245/40 R18"
    d.tyres.compound = "sport"
    d.suspension.rear_type = "double_wishbone"
    d.brakes.disc_front, d.brakes.disc_rear = 340.0, 316.0
    d.brakes.pistons_front, d.brakes.pistons_rear = 4, 2
    d.brakes.piston_dia_front, d.brakes.piston_dia_rear = 40.0, 36.0
    d.body.paint = "blue"
    return d


def inline6_sedan() -> CarDesign:
    d = CarDesign(name="Sedan 3.0 I6T")
    e = d.engine
    e.cylinders = 6
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 82.0, 94.6, 144.4, 10.2
    e.spark_advance, e.lambda_, e.redline, e.octane = 12.0, 0.84, 7000.0, 98.0
    e.vvt_intake, e.vvt_exhaust = 50.0, 40.0
    e.flywheel_inertia = 0.16
    d.induction.kind, d.induction.boost = "turbo", 0.6
    d.induction.spool_start, d.induction.spool_full = 1400.0, 2400.0
    d.transmission.kind = "automatic"
    d.transmission.gears = [5.00, 3.20, 2.14, 1.72, 1.31, 1.00, 0.82, 0.64]
    d.transmission.final_drive = 2.81
    d.transmission.shift_rpm = 6700.0
    d.driveline.drive, d.driveline.differential = "rwd", "open"
    d.body.style = "sedan"
    d.body.length, d.body.width, d.body.height, d.body.wheelbase = 4710.0, 1827.0, 1435.0, 2850.0
    d.body.track_front, d.body.track_rear = 1573.0, 1586.0
    d.body.front_overhang = 840.0
    d.body.curb_mass, d.body.front_weight, d.body.cog_height = 1650.0, 0.52, 520.0
    d.body.profile = [[0.0, 0.31], [0.02, 0.50], [0.27, 0.62], [0.37, 0.66], [0.47, 0.98],
                      [0.72, 1.0], [0.88, 0.72], [0.99, 0.66], [1.0, 0.31]]
    d.aero.cd = 0.26
    d.tyres.front, d.tyres.rear = "225/45 R18", "255/40 R18"
    d.suspension.front_type, d.suspension.rear_type = "double_wishbone", "multilink"
    d.brakes.disc_front, d.brakes.disc_rear = 348.0, 345.0
    d.brakes.pistons_front = 4
    d.brakes.piston_dia_front = 40.0
    d.brakes.bias_front = 0.66
    d.body.paint = "graphite"
    return d


def roadster() -> CarDesign:
    d = CarDesign(name="Roadster 1.6")
    e = d.engine
    e.bore, e.stroke, e.rod_length, e.compression_ratio = 78.0, 83.6, 133.0, 11.5
    e.redline, e.spark_advance = 7500.0, 20.0
    e.vvt_intake, e.exhaust_primary = 30.0, 680.0
    e.intake_runner = 280.0
    e.intake_open, e.intake_close, e.exhaust_open, e.exhaust_close = 14.0, 54.0, 54.0, 12.0
    e.flywheel_inertia = 0.09
    d.transmission.gears = [3.71, 2.29, 1.59, 1.21, 1.00, 0.84]
    d.transmission.final_drive = 4.10
    d.transmission.shift_rpm = 7300.0
    d.driveline.drive, d.driveline.differential = "rwd", "torsen"
    d.body.style = "roadster"
    d.body.material = "aluminium"
    d.body.length, d.body.width, d.body.height, d.body.wheelbase = 3915.0, 1735.0, 1235.0, 2310.0
    d.body.track_front, d.body.track_rear = 1495.0, 1505.0
    d.body.front_overhang = 760.0
    d.body.curb_mass, d.body.front_weight, d.body.cog_height = 1010.0, 0.51, 430.0
    d.body.profile = [[0.0, 0.33], [0.02, 0.50], [0.38, 0.66], [0.52, 0.70], [0.58, 0.98],
                      [0.66, 1.0], [0.70, 0.74], [0.99, 0.66], [1.0, 0.33]]
    d.aero.cd = 0.34
    d.tyres.front = d.tyres.rear = "205/45 R17"
    d.tyres.compound = "sport"
    d.suspension.front_type, d.suspension.rear_type = "double_wishbone", "multilink"
    d.suspension.unsprung_front, d.suspension.unsprung_rear = 34.0, 32.0
    d.brakes.disc_front, d.brakes.disc_rear = 280.0, 280.0
    d.steering.ratio = 13.8
    d.body.paint = "silver"
    return d


PRESETS = {
    "hatch": hatch,
    "hot_hatch": hot_hatch,
    "inline6_sedan": inline6_sedan,
    "muscle_v8": muscle_v8,
    "boxer_awd": boxer_awd,
    "diesel_suv": diesel_suv,
    "roadster": roadster,
}


def preset(key: str) -> CarDesign:
    return PRESETS[key]()

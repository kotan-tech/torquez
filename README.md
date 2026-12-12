# torquez

**See, understand and design every part of a car.**

torquez is an educational car simulator. It draws the engine, gearbox, differential, body,
suspension, brakes, steering and tyres from the numbers you give it, animates them while they work,
explains every part you click, and recomputes the whole car — power, 0–100 km/h, quarter mile, top
speed, braking distance, cornering grip, fuel use — the moment you change anything.

```
pip install torquez
torquez            # open the window
tq info --preset hot_hatch
```

## What is inside

| Module | You see | You design |
| --- | --- | --- |
| **00 Overview** | the car in side elevation with engine, gearbox, driveline, tank, springs, centre of gravity and axle loads | name, size, mass, weight distribution, CoG height |
| **01 Engine** | a to-scale cutaway of one cylinder running crank degree by crank degree: piston, rings, pin, rod, crank and counterweight, cams turning at half speed, valves lifting against their springs, charge flowing through the ports, the flame front spreading from the plug; all cylinders in firing order; a 3D block with every piston and throw | layout (inline, V, boxer), 1–12 cylinders, bore, stroke, rod, compression ratio, fuel, octane, λ, ignition advance, burn duration, valve sizes, cam timing and lift, runner length, turbo or supercharger, boost, intercooler, moving masses, redline |
| | P–V diagram, cylinder pressure and temperature, valve timing, torque and power, instantaneous crank torque of every cylinder, volumetric efficiency and BSFC, free 1st/2nd-order forces | |
| **02 Clutch & gearbox** | a three-shaft gearbox section with the clutch, constant-mesh pair, every gear pair, synchro sleeves and selector forks; the power flow through the selected gear; the selected pair meshing tooth by tooth | gearbox type (manual, DCT, torque-converter automatic), any number of ratios, final drive, shift rpm and time, launch rpm, clutch size, friction and clamp load |
| **03 Differential & drive** | an open, clutch-LSD, Torsen or locked differential in a turn and with one wheel on ice; FWD, RWD or AWD layout | diff type, preload, ramp, bias ratio, AWD split |
| **04 Body & aerodynamics** | the side profile with draggable points, streamlines, wake, pressure along the outline, front view with frontal area, rotatable 3D | dimensions, profile, material, Cd, frontal area, lift coefficients, rear wing |
| **05 Suspension** | MacPherson or double-wishbone geometry moving through its travel with camber change; a quarter-car model rolling over a bump, pothole, step, washboard or speed hump | springs, motion ratios, dampers, anti-roll bars, unsprung mass, tyre rate, arm lengths, camber, caster, toe |
| **06 Brakes** | pedal, booster, master cylinder, diagonal circuits, ABS unit, calipers, pads and discs heating up | discs, pistons, pad friction, master cylinder, pedal ratio, booster, bias, ABS |
| **07 Steering** | plan view with Ackermann geometry, rack and pinion, tie rods, turning circles | ratio, lock-to-lock, Ackermann percentage |
| **08 Tyres** | the tyre section to scale and its contact patch; Pacejka longitudinal and lateral force curves | sizes (e.g. 225/45 R17), compound, pressure, rolling resistance |
| **09 Test track** | the car launching down a straight with tachometer and speedometer, wheelspin and gear changes | — |
| **10 3D garage** | the whole car in 3D with see-through body, engine, driveline and an exploded view | — |

Click anything — a piston, a synchro ring, a spider gear, a damper — and a card explains what it
is and how it works, in detail or in plain words, with its live values.

Seven complete cars are built in: hatchback 2.0, hot hatch 2.0 turbo DCT, sedan 3.0 inline-6
turbo, coupé 5.0 V8, sedan 2.5 boxer turbo AWD, SUV 2.0 turbo diesel automatic AWD, and a light
1.6 roadster. Designs are saved as `.torquez` files (plain JSON).

## The models

* **Engine**: single-zone first-law cylinder model integrated every crank degree with a Wiebe
  heat-release curve; exact crank-slider kinematics; sin² cam lift profiles; volumetric efficiency
  from runner tuning, cam duration and Taylor's inlet Mach index; compressor temperature rise and
  intercooling; Chen–Flynn friction; knock index against the fuel's limit; crank torque from gas and
  inertia forces; reciprocating balance from the firing phases and bank angles.
* **Driveline**: clutch capacity from friction-face geometry, mesh losses, open / clutch-LSD /
  Torsen / locked torque split.
* **Vehicle**: 10 ms time-stepped launch with clutch slip, traction limit with load transfer and
  aero, rotating inertia per gear, shift times; top speed from tractive force against drag and
  rolling resistance; braking with dynamic load transfer and bias; steady-state cornering with load
  sensitivity; cruise consumption from road load and part-load efficiency.
* **Chassis**: quarter-car ride model, four-bar suspension kinematics, roll gradient, Ackermann
  steering, Pacejka magic-formula tyres.

The numbers are meant to behave like a real car's — change a part and everything that depends on it
moves the right way and by a believable amount — not to replace a manufacturer's test bench.

## Command line

`torquez` and its short name `tq` do the same thing.

```
torquez                         open the window
torquez car.torquez             open a design
torquez info [file] [--preset NAME] [--json]
torquez engine [file] [--preset NAME] [--bore 90 --stroke 88 --cr 11 --boost 0.8] [--step 500] [--json]
torquez cycle [file] [--rpm 3000] [--throttle 1] [--every 20]
torquez presets
torquez new car.torquez --preset muscle_v8
torquez update
torquez -v
```

## npm and crates.io

The engine model is also published for JavaScript and Rust; all three are checked against each
other by the test suite.

```
npm install -g torquez     # torquez engine --preset hatch
cargo install torquez      # torquez engine car.torquez
```

## Portable builds

Every release attaches self-contained Windows, macOS and Linux builds that need no installation.

## Licence

MIT © 2026 Bayram Kotan

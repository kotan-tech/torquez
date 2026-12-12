#!/usr/bin/env node
'use strict';
const tq = require('../lib');

const args = process.argv.slice(2);
const flag = (name, def) => {
  const i = args.indexOf(name);
  return i >= 0 && i + 1 < args.length ? args[i + 1] : def;
};

if (!args.length || ['-h', '--help', 'help'].includes(args[0])) {
  console.log(`torquez ${tq.version} — see, understand and design every part of a car

usage:
  torquez engine [file.torquez] [--preset NAME] [--step 500] [--json]
  torquez cycle  [file.torquez] [--preset NAME] [--rpm 3000] [--every 20]
  torquez presets
  torquez -v

The full desktop application (all modules, 2D cutaways, 3D) is the Python package:
  pip install torquez`);
  process.exit(0);
}
if (['-v', '-V', '--version', '--Version', 'version'].includes(args[0])) {
  console.log(`torquez ${tq.version}`);
  process.exit(0);
}
const cmd = args[0];
const file = args[1] && !args[1].startsWith('--') ? args[1] : null;
const design = file ? tq.loadDesign(file) : tq.preset(flag('--preset', 'hatch'));

if (cmd === 'presets') {
  for (const p of tq.presets()) console.log(p);
} else if (cmd === 'engine') {
  const curve = tq.torqueCurve(design, Number(flag('--step', 500)));
  if (args.includes('--json')) {
    console.log(JSON.stringify(curve, null, 2));
  } else {
    console.log('   rpm      Nm      kW   BMEP    VE%   BSFC  knock');
    for (const c of curve) {
      console.log(`${c.rpm.toFixed(0).padStart(6)} ${c.torque.toFixed(1).padStart(7)} ${c.power.toFixed(1).padStart(7)} ` +
        `${c.bmep.toFixed(2).padStart(6)} ${(c.ve * 100).toFixed(1).padStart(6)} ${c.bsfc.toFixed(0).padStart(6)} ${c.knock.toFixed(2).padStart(6)}`);
    }
  }
} else if (cmd === 'cycle') {
  const r = tq.runCycle(design, Number(flag('--rpm', 3000)), 1, 1);
  console.log(`IMEP ${(r.imep / 1e5).toFixed(2)} bar · BMEP ${(r.bmep / 1e5).toFixed(2)} bar · torque ${r.torque.toFixed(1)} Nm · ` +
    `p max ${(r.p_max / 1e5).toFixed(1)} bar @ ${r.theta_pmax.toFixed(0)}° · knock ${r.knock_index.toFixed(2)}`);
} else {
  console.error(`unknown command: ${cmd}`);
  process.exit(2);
}

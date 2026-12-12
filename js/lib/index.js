'use strict';
const fs = require('fs');
const path = require('path');
const engine = require('./engine');

const PRESET_DIR = path.join(__dirname, '..', 'presets');

function presets() {
  return fs.readdirSync(PRESET_DIR).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).sort();
}

function loadDesign(file) {
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  return data.design || data;
}

function preset(name) {
  return loadDesign(path.join(PRESET_DIR, `${name}.json`));
}

module.exports = { ...engine, presets, preset, loadDesign, version: require('../package.json').version };

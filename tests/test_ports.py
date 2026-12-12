"""Python, JavaScript and Rust must produce the same engine curve."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from torquez.core import engine as E
from torquez.core.presets import PRESETS

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("key", list(PRESETS))
def test_js_matches_python(key):
    out = subprocess.run(["node", str(ROOT / "js/bin/torquez.js"), "engine", "--preset", key, "--step", "500", "--json"],
                         capture_output=True, text=True, check=True).stdout
    js = json.loads(out)
    py = E.torque_curve(PRESETS[key](), step=500)
    assert len(js) == len(py)
    for a, b in zip(js, py):
        assert a["rpm"] == b.rpm
        assert a["torque"] == pytest.approx(b.torque, rel=1e-9, abs=1e-6)
        assert a["power"] == pytest.approx(b.power, rel=1e-9, abs=1e-6)


@pytest.mark.skipif(not (ROOT / "target/release/torquez").exists() and shutil.which("cargo") is None,
                    reason="no Rust toolchain")
@pytest.mark.parametrize("key", list(PRESETS))
def test_rust_matches_python(key):
    exe = ROOT / "target/release/torquez"
    if not exe.exists():
        subprocess.run(["cargo", "build", "--release", "-q"], cwd=ROOT, check=True)
    out = subprocess.run([str(exe), "engine", str(ROOT / f"js/presets/{key}.json"), "--step", "500", "--json"],
                         capture_output=True, text=True, check=True).stdout
    rs = json.loads(out)
    py = E.torque_curve(PRESETS[key](), step=500)
    assert len(rs) == len(py)
    for a, b in zip(rs, py):
        assert a["torque"] == pytest.approx(b.torque, rel=1e-8, abs=1e-6)


def test_js_presets_are_current():
    for key, f in PRESETS.items():
        stored = json.loads((ROOT / f"js/presets/{key}.json").read_text())
        assert stored == f().to_dict(), f"js/presets/{key}.json is stale"

"""Meshes and renderer: every preset builds, solids are closed and face outwards, both renderers draw."""
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from torquez.core.presets import PRESETS  # noqa: E402
from torquez.ui.gfx import body as B  # noqa: E402
from torquez.ui.gfx import car as K  # noqa: E402
from torquez.ui.gfx import chassis as CH  # noqa: E402
from torquez.ui.gfx import drive as DR  # noqa: E402
from torquez.ui.gfx import engine as EN  # noqa: E402
from torquez.ui.gfx import mesh as M  # noqa: E402
from torquez.ui.gfx import parts as PT  # noqa: E402
from torquez.ui.gfx import render as G  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def app():
    from PySide6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


def volume(q) -> float:
    a, b, c = (np.asarray(q[i::3, :3], float) for i in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


@pytest.mark.parametrize("mesh", [
    lambda: M.cyl(10, 40, 1), lambda: M.sphere(12, 20), lambda: M.torus(40, 6, 40, 12), lambda: M.rbox(30, 20, 10, 3, 1),
    lambda: M.gear(24, 4.0, 20), lambda: M.spring(20, 3, 80, 6, 10, 20), lambda: M.bolt(10), lambda: PT.tyre(316, 225, 216),
    lambda: PT.rim(216, 225, "split"), lambda: PT.brake_disc(150, 25), lambda: PT.caliper(150, 25, 4), PT.brake_hub],
    ids=["cylinder", "sphere", "torus", "box", "gear", "spring", "bolt", "tyre", "rim", "disc", "caliper", "hub"])
def test_solids_face_outwards(mesh):
    q = mesh()
    assert q.shape[1] == 6 and len(q) % 3 == 0 and np.isfinite(q).all()
    assert volume(q) > 0


@pytest.mark.parametrize("key", list(PRESETS))
def test_every_preset_builds(key):
    d = PRESETS[key]()
    assert d.body.paint in K.PAINTS
    groups = [K.car_nodes(d, bd=B.get(d, False))[0], CH.running_gear(d), DR.gearbox_nodes(d, 0.3, 1, 0.0, {}, 0, 0)[0],
              DR.dct_nodes(d, 0.3, 1, 2, 1.0, 0.0)[0], DR.diff_nodes(d, 0.2, 0.0, (0.2, 0.2), np.eye(4))]
    groups += [EN.engine_nodes(d, 100.0, 3000.0, m) for m in ("cut", "full")]
    groups += [EN.engine_nodes(d, 100.0, 3000.0, "strip", flat=True), EN.engine_nodes(d, 100.0, 3000.0, "slice", one=True)]
    for nodes in groups:
        assert nodes
        for q in nodes:
            v = q.mesh() if callable(q.mesh) else q.mesh
            assert np.isfinite(v).all(), q.key


def test_render_and_pick():
    nodes = [G.Node(("t", 1), lambda: M.cyl(50, 100, 4), G.STEEL, np.eye(4), "piston")]
    cam = G.Camera(np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), 1.0, (100, 150), 0.0, 400, 150)
    fr = G.render(nodes, cam, 200, 200, G.Look())
    assert fr.pick(100, 100) == "piston"
    assert not fr.pick(5, 5)
    assert fr.image.pixelColor(100, 100).alpha() == 255 and fr.image.pixelColor(5, 5).alpha() == 0

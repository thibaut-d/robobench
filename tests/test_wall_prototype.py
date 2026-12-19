"""Operator-only feasibility study for the proposed vertical puzzle, without a robot."""

from collections import Counter

import mujoco as mj
import numpy as np
import pytest

# Each digit is one rigid body. Digits also give the nominal assembly order.
LAYOUTS = (
    ("788999", "778896", "175666", "155544", "122344", "122333"),
    ("778899", "776889", "166659", "144455", "122435", "122333"),
)
# Same inventory and colors across both layouts, even when the order changes.
PARTS = ("IOLoTJZSt", "IOTLZtoSJ")
COLORS = {
    "I": "0.12 0.53 0.82",
    "O": "0.97 0.51 0.14",
    "o": "0.12 0.68 0.54",
    "L": "0.82 0.16 0.24",
    "J": "0.45 0.29 0.78",
    "T": "0.04 0.64 0.78",
    "t": "0.83 0.27 0.56",
    "S": "0.49 0.73 0.17",
    "Z": "0.95 0.76 0.17",
}
PITCH = 0.05
THICKNESS = 0.044
type Cells = tuple[tuple[int, int], ...]


def cells(layout: int, step: int) -> Cells:
    return tuple(
        (x, z)
        for z, row in enumerate(reversed(LAYOUTS[layout]))
        for x, digit in enumerate(row)
        if int(digit) == step
    )


def canonical(shape: Cells) -> Cells:
    """Compare by translation and in-plane rotation only, without reflections."""
    rotations = []
    for _ in range(4):
        left = min(x for x, _ in shape)
        low = min(z for _, z in shape)
        rotations.append(tuple(sorted((x - left, z - low) for x, z in shape)))
        shape = tuple((-z, x) for x, z in shape)
    return min(rotations)


def test_same_pieces_two_squares() -> None:
    inventories = []
    for layout, order in enumerate(PARTS):
        assert len(order) == len(set(order)) == 9
        inventory = {}
        occupied = set()
        for step, key in enumerate(order, 1):
            shape = cells(layout, step)
            assert len(shape) == 4
            inventory[key] = canonical(shape)
            occupied.update(shape)
            # No voids below this piece, with all higher layers absent.
            assert all((x, h) in occupied for x, z in shape for h in range(z))
        assert occupied == {(x, z) for x in range(6) for z in range(6)}
        inventories.append(inventory)
    assert inventories[0] == inventories[1]
    assert sorted(Counter(inventories[0].values()).values()) == [1, 1, 1, 1, 1, 2, 2]
    assert cells(0, 1) == cells(1, 1) and cells(0, 3) != cells(1, 3)


def wall(layout: int, count: int) -> tuple[mj.MjModel, mj.MjData]:
    """Start an independent free-body trial, with the last piece 2 mm above its seat."""
    bodies = []
    for step, key in enumerate(PARTS[layout][:count], 1):
        shape = cells(layout, step)
        cx = sum(x for x, _ in shape) / 4
        cz = sum(z for _, z in shape) / 4
        x0 = (cx - 2.5) * PITCH
        z0 = (cz + 0.5) * PITCH + (0.002 if step == count else 0)
        blocks = "".join(
            f'<geom pos="{(x - cx) * PITCH} 0 {(z - cz) * PITCH}" rgba="{COLORS[key]} 1"/>'
            for x, z in shape
        )
        bodies.append(f'<body name="{key}" pos="{x0} 0 {z0}"><freejoint/>{blocks}</body>')
    model = mj.MjModel.from_xml_string(f"""
    <mujoco>
      <option timestep="0.002" gravity="0 0 -9.81" cone="elliptic" impratio="10"/>
      <visual><global offwidth="960" offheight="840"/><quality offsamples="4"/></visual>
      <default>
        <geom type="box" size="0.02475 {THICKNESS / 2} 0.02475" mass="0.025"
              friction="0.55 0.001 0.0001" solref="0.006 1"/>
      </default>
      <worldbody>
        <light pos="-0.4 -0.5 0.9" dir="0.4 0.5 -1" diffuse=".62 .62 .62"/>
        <geom name="base" pos="0 0 -0.015" size="0.55 0.55 0.015" rgba=".21 .28 .35 1"/>
        {"".join(bodies)}
      </worldbody>
    </mujoco>""")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    return model, data


@pytest.mark.mujoco
@pytest.mark.parametrize("layout", [0, 1])
def test_free_wall_stages(layout: int) -> None:
    worst = 0.0
    for count in range(1, 10):
        m, d = wall(layout, count)
        assert m.nv == 6 * count and not m.neq
        initial = d.geom_xpos[1:].copy()
        initial[-4:, 2] -= 0.002
        for _ in range(50):
            mj.mj_step(m, d, nstep=50)
            mj.mj_forward(m, d)
            worst = max(worst, float(np.linalg.norm(d.geom_xpos[1:] - initial, axis=1).max()))
            assert worst < 0.005, (layout, count, d.time, worst)
        assert d.time == pytest.approx(5.0)
        assert np.max(np.abs(d.qvel)) < 0.01
    print(f"Disposition {layout + 1}, 9 étapes, écart maximal {worst * 1000:.3f} mm")


@pytest.mark.mujoco
def test_chain_reaction() -> None:
    m, d = wall(0, 9)
    mj.mj_step(m, d, nstep=2500)
    initial = d.xpos[1:, 2].copy()
    # Independent disturbance, not a gripper action or a material failure threshold.
    support = m.body("L").id
    d.xfrc_applied[support, 1] = -8.0
    mj.mj_step(m, d, nstep=25)
    d.xfrc_applied[support, 1] = 0.0
    mj.mj_step(m, d, nstep=1000)
    mj.mj_forward(m, d)
    fallen = np.flatnonzero(initial - d.xpos[1:, 2] > PITCH)
    print("Chutes de plus de 50 mm", [PARTS[0][i] for i in fallen])
    assert len(fallen) >= 2
    assert np.all(np.abs(d.xpos[1:, :2]) < 0.55)

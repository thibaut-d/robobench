"""v4.2 private physical checks. No external provider or scored trial."""

from contextlib import closing
from types import SimpleNamespace

import mujoco as mj
import numpy as np
import pytest

from robobench.mj.assets import verified
from robobench.v42 import cells


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_load_is_continuous_on_one_package():
    load = cells.Load()
    load.update({1: 0.3}, 0.08)
    load.update({1: 0.01, 2: 0.3}, 0.08)
    load.update({1: 0.3}, 0.08)
    assert not load.loaded
    load.update({1: 0.3}, 0.02)
    assert load.loaded
    load.update({}, 0.2)
    assert load.loaded


@pytest.mark.mujoco
@pytest.mark.parametrize("number, key", [(25, "crush"), (26, "damage")])
@pytest.mark.parametrize("side", [True, False])
def test_real_normal_load_and_lateral_rubbing(monkeypatch, number, key, side):
    # A 60 g package guided vertically onto a protected parcel or horizontally
    # against its side at a height which used to trigger the serum detector.
    pos, axis, gravity = (
        ("0.10 0 0.05", "1 0 0", "-9.81 0 0") if side else ("0 0 0.1", "0 0 1", "0 0 -9.81")
    )
    m = mj.MjModel.from_xml_string(f"""
    <mujoco>
      <option timestep="0.002" gravity="{gravity}"/>
      <worldbody>
        <geom type="box" size=".05 .05 .05"/>
        <body pos="{pos}">
          <joint type="slide" axis="{axis}"/>
          <geom type="box" size=".05 .05 .05" mass=".06"/>
        </body>
      </worldbody>
    </mujoco>""")
    r = SimpleNamespace(
        m=m,
        d=mj.MjData(m),
        number=number,
        extra={},
        cargo=np.array([2, 1]),
        bodies=m.geom_bodyid,
        load=cells.Load(),
        force=np.empty(6),
    )
    module = cells.pharmacy if number == 25 else cells.trolley
    monkeypatch.setattr(module, "after_step", lambda rig: rig.extra.update({key: True}))
    for i in range(90):
        mj.mj_step(r.m, r.d)
        cells._cargo(r)
        if i < 49:
            assert not r.extra[key]
    assert r.d.ncon > 0
    assert r.extra[key] is (not side)


@pytest.mark.mujoco
def test_indirect_load_on_a_neighbour(monkeypatch):
    # A small constant load transmitted by a free soil block. The contact is
    # initially harmless, then exceeds the accumulated impulse limit.
    m = mj.MjModel.from_xml_string("""
    <mujoco>
      <option timestep="0.002"/>
      <worldbody>
        <geom name="neighbour00" type="box" size=".05 .05 .05"/>
        <body pos="0 0 .1">
          <freejoint/>
          <geom name="plant1_soil" type="box" size=".05 .05 .05" mass=".057"/>
        </body>
      </worldbody>
    </mujoco>""")
    r = SimpleNamespace(
        m=m,
        d=mj.MjData(m),
        extra={},
        items={},
        force=np.empty(6),
        stems=np.array([True, False]),
        impulse={},
        injuries=set(),
    )
    monkeypatch.setattr(cells.lettuce, "after_step", lambda rig: None)
    for i in range(60):
        mj.mj_step(r.m, r.d)
        cells._plants(r)
        if i == 10:
            assert r.d.ncon and not r.extra["damaged"]
    assert r.extra["damaged"] == {"neighbour00"}


@pytest.mark.mujoco
def test_push_by_one_pad_stops_the_arm(assets):
    with closing(cells.Rig(20)) as r:
        assert r.stems.sum() == 8
        x, y, z = r.initial["plant1"]
        r.move(x, y, 0.84)
        r.move(x, y, z + 0.006)
        assert not r.contacts
        with pytest.raises(RuntimeError, match="Contact inattendu"):
            r.move(x, y + 0.037, z + 0.006)
        assert r.collisions == 1 and not r.grasped
        assert r.last_hit["bodies"][1] == "plant1"
        assert r.sensor_log.shift >= 0.005


@pytest.mark.mujoco
def test_lathe_discards_stale_evidence_and_checks_shield(assets):
    with closing(cells.Rig(21)) as r:
        r.extra["approach"].add("blank1")
        r.extra["inserted"].add("blank1")
        r.step()
        assert not r.extra["approach"] and not r.extra["inserted"]
        assert cells._clear(r)
        r.move(0.721, 0.0, 1.074)
        assert not cells._clear(r)


def test_lift_relative_to_inspection_and_bilateral_grip(monkeypatch):
    batch = {"parts": ["coreA0"]}
    position = [0.75, 0.0, 0.816]
    r = SimpleNamespace(
        extra={"pending": None},
        contacts={},
        d=SimpleNamespace(body=lambda k: SimpleNamespace(xpos=position)),
    )
    monkeypatch.setattr(cells.rollers, "after_step", lambda rig: rig.extra.update(pending=batch))
    cells._press(r)
    position[2] += 0.035
    r.contacts["coreA0"] = {"left"}
    cells._press(r)
    assert not batch["carried"]
    r.contacts["coreA0"].add("right")
    cells._press(r)
    assert batch["carried"]
    position[2] -= 0.035
    r.contacts.clear()
    cells._press(r)
    assert batch["carried"]

"""Balance sensor-only decisions with private physics checks."""

import json
from contextlib import closing
from xml.etree import ElementTree as ET

import pytest

from robobench.mj.assets import verified
from robobench.softcourse import MISSIONS
from robobench.softcourse.judge import evaluate
from robobench.softcourse.record import fingerprint, run
from robobench.softcourse.reference import ranks
from robobench.softcourse.runtime import Rig
from robobench.softcourse.scene import build, stiffness


def test_classification_uses_measured_order():
    assert ranks([60.0, 58.0, 61.0]) == [1, 0, 2]
    assert ranks([61.0, 60.0, 58.0]) == [2, 1, 0]
    with pytest.raises(ValueError):
        ranks([61.0, 60.0, 60.1])
    assert all(a != b for a, b in zip(stiffness(32, 42), stiffness(32, 43), strict=True))
    assert fingerprint(32, 42) != fingerprint(32, 43)
    assert sorted(MISSIONS) == [31, 32, 33]


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.mujoco
def test_same_appearance_and_mass(assets):
    for seed in (42, 43):
        blocks = ET.fromstring(build(32, seed)).findall("worldbody/flexcomp")
        assert len(blocks) == 3
        assert (
            len(
                {
                    tuple(b.get(k) for k in ("mass", "count", "spacing", "rgba", "radius"))
                    for b in blocks
                }
            )
            == 1
        )


@pytest.mark.mujoco
def test_electronics_packed_on_bridges(assets):
    with closing(Rig(33, 42)) as r:
        for _ in range(2):
            supports = {
                (int(max(c.flex)), r.m.geom(max(c.geom)).name)
                for c in r.d.contact
                if max(c.flex) >= 0
            }
            assert supports == {(i, f"bridge{i}_{j}") for i in range(2) for j in range(2)}
            assert len(r.delicate) == 8
            for _ in range(100):
                r.step()


@pytest.mark.mujoco
@pytest.mark.parametrize("n", [31, 32, 33])
def test_transfer_and_reject_invalid_trajectory(n, assets, tmp_path):
    folder = tmp_path / str(n)
    meta = run(n, 42, folder, False)
    assert meta["success"], meta
    rows = [json.loads(line) for line in (folder / "trace.jsonl").read_bytes().splitlines()]
    assert all(s["error_mm"] < 10 and s["secure"] for s in meta["samples"])
    if n == 31:
        rows[50]["compression"][0] = 0.151
    if n == 32:
        assert meta["palpations"] == 3
        assert not evaluate(n, 43, rows)["physical_success"]
        for row in rows:
            if row["target_n"] == 1.25:
                row["target_n"] = 1.0
    if n == 33:
        assert len(meta["samples"]) == 4
        assert meta["foams_parked_first"] and not meta["multiple_lifts"]
        rows[1]["touched"] = [2]
        early = evaluate(n, 42, rows)
        assert not early["foams_parked_first"] and not early["physical_success"]
        rows[1]["touched"] = []
        rows[-1]["board_up"][0] = -1
        assert not evaluate(n, 42, rows)["physical_success"]
        rows[-1]["board_up"][0] = 1
        rows[1]["touched"] = [0, 1]
        assert evaluate(n, 42, rows)["double_contacts"] == 1
        rows[1]["touched"] = []
        rows[1]["centres"][3][1] += 0.006
    assert not evaluate(n, 42, rows)["physical_success"]

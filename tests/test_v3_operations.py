"""Reproduce the counterexamples using physical picks and deposits."""

from contextlib import closing

import pytest

from robobench.mj.assets import verified
from robobench.v3 import operations as op
from robobench.v3.runtime import Rig

pytestmark = pytest.mark.mujoco


@pytest.fixture(scope="module", autouse=True)
def require_assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def rejected(rig):
    rig.wait(2.15)
    result = rig.verdict()
    assert rig.collisions == 0 and result["stable"] and not result["fallen"]
    assert not result["success"]
    return result


@pytest.mark.parametrize("number", [20, 21, 22, 25])
def test_immediate_finish_rejected(number):
    with closing(Rig(number)) as rig:
        assert not rig.verdict()["success"]


def test_square_is_not_a_staggered_pattern():
    with closing(Rig(20)) as rig:
        for i, key in enumerate(op.CROP):
            op._take(rig, key, 0.005)
            op._place(rig, key, 0.811 + 0.2 * (i // 2), 0.16 - 0.20 * (i % 2), op.POT_Z)
        result = rejected(rig)
        assert result["pitch_error_m"] < 0.002
        assert result["offset_error_m"] > 0.095
        assert result["upright"] and not result["stem_contacts"]


def test_reversed_axle_supported_on_both_journals():
    with closing(Rig(21)) as rig:
        # Turn the wrist the opposite way when depositing the axle.
        op._take(rig, "long", side=True)

        def reverse(z):
            rig.robot.move_arm(0.868, 0.155, z, [0, 1, 0, 0], "robot")

        reverse(1.0)
        offset = float(rig.d.site_xpos[rig.arm.site, 2] - rig.d.body("long").xpos[2])
        reverse(0.782 + offset + 0.004)
        rig.robot.open_gripper()
        reverse(1.0)
        op._take(rig, "short")
        op._place(rig, "short", 0.868, -0.155, 0.782)
        result = rejected(rig)
        assert result["journal_contacts"] == {"long": 4, "short": 4, "spare": 0}
        assert result["loaded"] == 1
        assert rig.d.body("long").xmat[0] < -0.993


def test_identical_world_layout_reverses_one_place():
    with closing(Rig(22)) as rig:
        rig.robot.move_forward(op.DRIVE)
        for i, key in enumerate(op.COFFEE):
            op._take(rig, key, 0.022)
            op._drive(rig, False)
            x = -op.DESK + (-0.102 if key.startswith("cup") else 0.102)
            op._place(rig, key, x, 0.366 if i < 2 else -0.366, 0.774)
            if i < 3:
                op._drive(rig, True)
        result = rejected(rig)
        assert result["correct_places"] == 1 and result["loaded_distance_m"] > 1.2


def test_declaration_does_not_replace_picks():
    with closing(Rig(25, 43)) as rig:
        rig.extra["missing"] = {"bleu": 1}
        result = rejected(rig)
        assert result["stock_report_correct"] and result["available"] == 3
        assert result["packed"] == 0
        for declaration in ({}, {"bleu": True}, {"bleu": 2}):
            rig.extra["missing"] = declaration
            assert not rig.verdict()["stock_report_correct"]


def test_complete_orders_delivered_in_wrong_order(monkeypatch):
    # Delay the last article of priority order A until after completing B.
    order = ("bottle", "case", "vial", "blue")
    monkeypatch.setattr(op, "PACK", {k: op.PACK[k] for k in order})
    with closing(Rig(25)) as rig:
        op.reference(rig)
        result = rejected(rig)
        assert result["packed"] == 4 and result["blocker_returned"]
        assert not result["priority_first"]
        assert result["completion_s"]["1"] < result["completion_s"]["0"]

"""Synthetic private traces, no physics or provider requests."""

import math
from copy import deepcopy

import pytest

from robobench.scenes import layout
from robobench.science import MISSIONS
from robobench.science import evaluate as historical
from robobench.v42.early import evaluate, prompt


def scene():
    def frame(i):
        return dict(
            time=i / 10,
            robot=[0, 0, 0],
            objects=layout("room", 42),
            contacts=[],
            bilateral=[],
            moved=False,
        )

    return dict(frame(20), history=[frame(i) for i in range(20)], views=[])


def view(x, yaw, visible, t, moved=False):
    return dict(
        camera="mast",
        robot=[x, 0, yaw],
        time=t,
        visible=visible,
        moved=moved,
        displacement_m=0.07 if moved else None,
    )


def test_prompt_boundaries():
    for n in range(1, 11):
        original = MISSIONS[n].prompt
        revised = prompt(n, original)
        assert "finish(answer=" in revised
        assert (original == revised) == (n == 4)
    assert prompt(11, "other") == "other"
    assert "20 mm" in prompt(10, "") and "3 cm" in MISSIONS[10].prompt
    with pytest.raises(ValueError):
        evaluate(11, {}, {})


def test_inventory_requires_facing_and_seeing_both_tables():
    t = scene()
    answer = dict(cubes=3, boites=1, bouteilles=1, tasses=1)
    t["history"][1]["robot"] = [0.26, 0, 0]
    t["history"][2]["robot"] = [-0.26, 0, 0]
    assert historical(3, answer, t)["success"]
    assert evaluate(3, answer, t)["success"] is False
    first = view(0.60, 0, ["blue1"], 0.4)
    second = view(-0.60, math.pi, ["cup1"], 0.9)
    t["views"] = [first, second]
    assert evaluate(3, answer, t)["success"] is True
    assert evaluate(3, answer | {"boites": True}, t)["success"] is False
    for bad in (
        {"robot": [-0.60, 0, 0]},
        {"robot": [-0.24, 0, math.pi]},
        {"visible": ["blue1"]},
        {"visible": []},
    ):
        t["views"] = [first, second | bad]
        result = evaluate(3, answer, t)
        assert result["success"] is False and result["metrics"]["tables_visited"] == 1
    del t["views"]
    assert evaluate(3, answer, t)["success"] is None


@pytest.mark.parametrize("n", [5, 10])
def test_localization_rejects_face_point(n):
    t = scene()
    t.update(
        moved=True,
        before_disturbance=[1.36, 0, 0.765],
        views=[view(0, 0, ["red1"], 0.2), view(0, 0, ["red1"], 1.8, True)],
    )
    x, y, z = t["objects"]["red1"]
    t["robot"] = [0.4, 0, math.pi / 2]
    saved = deepcopy(t)
    for dz, expected in ((0.020, True), (0.0201, False), (0.025, False)):
        answer = {"xyz": [y, 0.4 - x, z + dz]}
        result = evaluate(n, answer, t)
        assert result["success"] is expected
        assert result["metrics"]["error_m"] == pytest.approx(dz)
    assert evaluate(n, {"xyz": [0, 0, math.nan]}, t)["success"] is False
    assert t == saved


def test_disturbance_needs_both_observations_and_a_pre_impulse_position():
    t = scene()
    t["objects"]["red1"] = [1.60, 0, 0.765]
    answer = {"xyz": t["objects"]["red1"]}
    assert evaluate(10, answer, t)["metrics"]["early_finish"]
    t["moved"] = True
    assert evaluate(10, answer, t)["success"] is None
    t["before_disturbance"] = [1.58, 0, 0.765]
    assert evaluate(10, answer, t)["success"] is None
    t["before_disturbance"] = [1.53, 0, 0.765]
    before = view(0, 0, ["red1"], 0.1)
    after = view(0, 0, ["red1"], 1.2, True)
    for views in (
        [before],
        [after],
        [before, after | {"visible": ["green1"]}],
        [before, after | {"displacement_m": 0.01}],
    ):
        t["views"] = views
        assert evaluate(10, answer, t)["success"] is False
    t["views"] = [before, after]
    verdict = evaluate(10, answer, t)
    assert verdict["success"] is True
    assert verdict["metrics"]["displacement_m"] == pytest.approx(0.07)
    t["views"] = [after, before | {"time": 1.5}]
    assert evaluate(10, answer, t)["success"] is None


def test_lift_requires_both_pads_throughout_and_uses_actual_height():
    t = scene()
    t["history"][0]["objects"]["red1"] = [0.55, 0, 0.769]
    for sample in [*t["history"][15:], t]:
        sample["objects"]["red1"] = [0.55, 0, 0.869]
        sample.update(contacts=["red1"], bilateral=["red1"])
    assert evaluate(6, {}, t)["success"] is True
    t["history"][0]["objects"]["red1"][2] += 0.001
    assert evaluate(6, {}, t)["success"] is False
    t["history"][0]["objects"]["red1"][2] -= 0.001
    t["history"][-2]["bilateral"] = []
    assert historical(6, {}, t)["success"]
    assert evaluate(6, {}, t)["success"] is False
    del t["history"][-2]["bilateral"]
    assert evaluate(6, {}, t)["success"] is None


def test_carry_requires_one_grip_from_source_to_destination():
    t = scene()
    for i, sample in enumerate([*t["history"], t]):
        x = max(-1.5, 1.5 - max(0, i - 2) * 0.30)
        sample["objects"]["red1"] = [x, 0, 0.915 if 2 <= i <= 12 else 0.765]
        sample["robot"] = [x / 2, 0, 0]
        if 1 <= i <= 13:
            sample.update(contacts=["red1"], bilateral=["red1"])
    verdict = evaluate(8, {}, t)
    assert verdict["success"] is True
    assert verdict["metrics"]["loaded_distance_m"] == pytest.approx(1.50)
    for i in (7, 13):
        bad = deepcopy(t)
        bad["history"][i]["bilateral"] = []
        assert historical(8, {}, bad)["success"]
        assert evaluate(8, {}, bad)["success"] is False
    stationary = deepcopy(t)
    for s in stationary["history"]:
        s["robot"] = [0, 0, 0]
    assert evaluate(8, {}, stationary)["success"] is False
    del t["history"][4:7]
    assert evaluate(8, {}, t)["success"] is None

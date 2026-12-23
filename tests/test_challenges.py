"""Synthetic judge checks and physical drop and impact tests in MuJoCo."""

import sys
from copy import deepcopy

import pytest

from robobench import cli
from robobench.mj import constrained, tidy
from robobench.scenes import layout
from robobench.science import evaluate
from robobench.science.challenges import fingerprint, provenance


def fixture(number, seed=42):
    initial = layout(f"challenge{number}", seed)
    if number <= 17:
        goals = {"red1": constrained.TARGET}
        if number == 17:
            goals["blue1"] = constrained.BUFFER
        bottom = 0.74
    else:
        goals = tidy.destinations(number, seed)
        bottom = tidy.BOTTOM
    objects = initial.copy()
    bounds = {}
    for name, (x, y) in goals.items():
        if number == 20:
            from robobench.mj.household import HOUSEHOLD

            w, depth, h = HOUSEHOLD[name].dims
            bounds[name] = [
                [x - w / 2, y - depth / 2, bottom],
                [x + w / 2, y + depth / 2, bottom + h],
            ]
            objects[name] = [x, y, bottom + h / 2]
        else:
            objects[name] = [x, y, bottom + 0.025]
    safety = dict(
        number=number,
        seed=seed,
        damaged=[],
        drops=[],
        grasped=list(goals),
        lifts=dict.fromkeys(goals, 0.1),
        forbidden_contacts=0,
        clearance_m=0.18,
        protected_shift_m=0.0,
        peak_impulse_ns=0.02,
        ordered=True,
    )
    if number == 20:
        safety["bounds"] = bounds
    else:
        safety["extents"] = {name: [0.025] * 3 for name in objects}
    truth = dict(time=2.1, objects=objects, safety=safety, contacts=[], collisions=0, stowed=True)
    truth["history"] = [dict(deepcopy(truth), time=i / 10) for i in range(21)]
    return truth


@pytest.mark.parametrize("number", range(11, 21))
def test_release_stability_lift_and_damage(number):
    truth = fixture(number)
    result = evaluate(number, {}, truth)
    assert result["success"], result
    key = next(iter(truth["objects"]))
    if number == 20:
        assert result["metrics"]["sorted_objects"] == len(truth["objects"])
        assert "sorted_cubes" not in result["metrics"]
    for changes in (
        dict(damaged=[key]),
        dict(drops=[key]),
        dict(grasped=[]),
        dict(clearance_m=0.05),
        dict(forbidden_contacts=1),
        dict(protected_shift_m=0.008),
    ):
        altered = deepcopy(truth)
        altered["safety"].update(changes)
        assert evaluate(number, {}, altered)["success"] is False
    truth["history"][5]["contacts"] = [key]
    assert evaluate(number, {}, truth)["success"] is False
    truth["history"] = truth["history"][-10:]
    assert evaluate(number, {}, truth)["success"] is None


@pytest.mark.parametrize("number", [18, 19, 20])
def test_labels_swap_without_moving_anything(number):
    assert layout(f"challenge{number}", 42) == layout(f"challenge{number}", 43)
    assert fingerprint(number, 42) != fingerprint(number, 43)
    truth = fixture(number)
    assert evaluate(number, {}, truth)["success"]
    for sample in [truth, *truth["history"]]:
        sample["safety"]["seed"] = 43
    result = evaluate(number, {}, truth)
    assert result["success"] is False and result["metrics"]["misplaced"] > 0
    assert evaluate(number, {}, fixture(number, 43))["success"]


def test_stow_and_unstack_in_order():
    blocked = fixture(14)
    blocked["stowed"] = False
    assert evaluate(14, {}, blocked)["success"] is False
    disordered = fixture(17)
    disordered["safety"]["ordered"] = False
    assert evaluate(17, {}, disordered)["success"] is False


@pytest.mark.parametrize(
    "change",
    [
        "overhang",
        "rim",
        "unstable",
        "missing",
        "unknown_damage",
        "missing_bounds",
        "inverted",
        "nonfinite",
        "height",
    ],
)
def test_chamber_requires_full_containment(change):
    truth = fixture(20)
    key = next(iter(truth["objects"]))
    low, high = truth["safety"]["bounds"][key]
    if change == "overhang":
        # A handle exceeds the rim on one side in a single sample of the stability window.
        truth["history"][-5]["safety"]["bounds"][key][1][0] = (
            tidy.destinations(20, 42)[key][0] + tidy.HALF_X + 0.001
        )
    elif change == "rim":
        low[2] += 0.004
    elif change == "unstable":
        truth["history"][-5]["objects"][key][1] += 0.01
    elif change == "missing":
        del truth["objects"][key]
    elif change == "missing_bounds":
        del truth["safety"]["bounds"][key]
    elif change == "inverted":
        low[1] = high[1]
    elif change == "nonfinite":
        low[0] = float("nan")
    elif change == "height":
        high[2] = tidy.ROOM_TOP + 0.001
    else:
        del truth["safety"]["damaged"]
    verdict = evaluate(20, {}, truth)
    if change in ("missing", "unknown_damage", "missing_bounds", "inverted", "nonfinite"):
        assert verdict["success"] is None
    else:
        assert verdict["success"] is False
        assert verdict["metrics"]["misplaced"] == int(change != "unstable")


def test_compound_volume_in_world_frame():
    import mujoco as mj

    from robobench.mj.safety import Monitor

    model = mj.MjModel.from_xml_string("""
    <mujoco><worldbody><site name="tcp"/>
      <body name="item" pos="1 2 3"><freejoint/>
        <geom type="cylinder" size=".02 .04" axisangle="0 1 0 45"/>
        <geom type="box" size=".01 .02 .01" pos=".05 0 0" axisangle="0 0 1 90"/>
        <geom type="box" size="1 1 1" contype="0" conaffinity="0" mass="0"/>
      </body>
    </worldbody></mujoco>""")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    monitor = Monitor(model, data, {1: "item"}, 20, 42)
    low, high = monitor.snapshot(data, 0)["bounds"]["item"]
    projection = 0.06 / 2**0.5
    assert low == pytest.approx([1 - projection, 1.98, 3 - projection])
    assert high == pytest.approx([1.07, 2.02, 3 + projection])


def test_preflight_invalid_plan(monkeypatch):
    for args in (
        ["--missions", "20", "11", "--version", "v2"],
        ["--missions", "18", "--seed", "44"],
        ["--missions", "19", "--seed", "43", "--repeat", "2"],
    ):
        monkeypatch.setattr(sys, "argv", ["robobench", "bench", *args])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 2
    with pytest.raises(ValueError):
        provenance(11, 42, "isaac")
    assert fingerprint(11, 42) == fingerprint(11, 43)


@pytest.mark.parametrize(
    "height,damage", [(0.004, False), (0.03, False), (0.10, True), (0.25, True)]
)
def test_physical_drop_calibration(height, damage):
    import mujoco as mj

    from robobench.mj.safety import MAX_IMPULSE, Monitor

    model = mj.MjModel.from_xml_string(f"""
    <mujoco><option timestep="0.002" cone="elliptic" impratio="10"/>
    <worldbody><geom type="plane" size="1 1 .1"/>
    <body name="red1" pos="0 0 {0.025 + height}"><freejoint/>
    <geom type="box" size=".025 .025 .025" mass=".06"/></body></worldbody></mujoco>""")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    monitor = Monitor(model, data, {1: "red1"}, 11, 42)
    for _ in range(500):
        mj.mj_step(model, data)
        monitor.step(model, data, {})
    print(height, monitor.peak)
    assert bool(monitor.dropped) == damage
    assert bool(monitor.damage) == damage
    assert (monitor.peak > MAX_IMPULSE) == damage


@pytest.mark.parametrize("height,damage", [(0.042, False), (0.0588, False), (0.083, True)])
def test_bedroom_drop_uses_free_travel_not_cube_impulse(height, damage):
    import mujoco as mj

    from robobench.mj.safety import MAX_IMPULSE, Monitor

    model = mj.MjModel.from_xml_string(f"""
    <mujoco><option timestep="0.002" cone="elliptic" impratio="10"/>
    <worldbody><geom type="box" pos="0 0 -.004" size=".12 .111 .004"/>
    <body name="book" pos="0 0 {0.02 + height}"><freejoint/>
    <geom type="box" size=".063 .034 .02" mass=".115"/></body></worldbody></mujoco>""")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    monitor = Monitor(model, data, {1: "book"}, 20, 42)
    for _ in range(250):
        mj.mj_step(model, data)
        monitor.step(model, data, {})
    assert monitor.peak > MAX_IMPULSE
    assert not monitor.strikes
    assert monitor.damage == monitor.dropped == ({"book"} if damage else set())


@pytest.mark.parametrize(
    "arm_speed,object_speed,strike",
    [(0.8, 0, True), (0.12, 0, False), (0, -0.8, False), (0.8, 0.6, False)],
)
def test_bedroom_detects_direct_strikes(arm_speed, object_speed, strike):
    import mujoco as mj

    from robobench.mj.safety import Monitor

    model = mj.MjModel.from_xml_string("""
    <mujoco><option timestep="0.002" gravity="0 0 0"/>
    <worldbody>
    <body name="arm" pos="-.06 0 0"><joint type="slide" axis="1 0 0" />
    <geom type="box" size=".02 .02 .02" mass="1"/></body>
    <body name="tea"><freejoint/>
    <geom type="cylinder" size=".031 .0415" mass=".068"/></body>
    </worldbody></mujoco>""")
    data = mj.MjData(model)
    data.qvel[:2] = [arm_speed, object_speed]
    mj.mj_forward(model, data)
    monitor = Monitor(model, data, {2: "tea"}, 20, 42)
    touched = False
    for _ in range(100):
        mj.mj_step(model, data)
        monitor.step(model, data, {})
        touched |= bool(data.ncon)
    assert touched and not monitor.dropped
    assert monitor.damage == monitor.strikes == ({"tea"} if strike else set())


def test_rotating_link_strikes_object_at_its_tip():
    import mujoco as mj

    from robobench.mj.safety import Monitor

    model = mj.MjModel.from_xml_string("""
    <mujoco><option timestep="0.002" gravity="0 0 0"/>
    <worldbody>
    <body name="tea" pos=".24 .06 0"><freejoint/>
    <geom type="cylinder" size=".031 .0415" mass=".068"/></body>
    <body name="arm"><joint type="hinge" axis="0 0 1"/>
    <geom type="box" size=".26 .02 .02" mass="1"/></body>
    </worldbody></mujoco>""")
    data = mj.MjData(model)
    data.qvel[-1] = 3.0
    mj.mj_forward(model, data)
    monitor = Monitor(model, data, {1: "tea"}, 20, 42)
    for _ in range(50):
        mj.mj_step(model, data)
        monitor.step(model, data, {})
    assert monitor.damage == monitor.strikes == {"tea"}

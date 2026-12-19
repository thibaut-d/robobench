"""An offline script in the generic loop. A real MuJoCo subprocess judges the transfer."""

import json
import math

import pytest

from robobench.benchmark import experiment, score
from robobench.mj.assets import verified
from robobench.providers import Reply
from robobench.science.archive import trial


@pytest.mark.mujoco
def test_script_through_worker(tmp_path):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))

    def go(x, z):
        q = math.sqrt(0.5)
        return ("move_arm", dict(x=x, y=0.2075, z=z, orientation=[0, q, q, 0], frame="robot"))

    commands = iter(
        [
            ("open_gripper", {}),
            go(0.522, 0.98),
            go(0.522, 0.765),
            ("close_gripper", {}),
            go(0.522, 0.98),
            go(0.76, 0.98),
            go(0.76, 0.769),
            ("open_gripper", {}),
            go(0.76, 0.98),
            ("finish", {"answer": {}}),
        ]
    )

    class Script:
        settings = {"model": "scripted", "provider": "none", "local": True}

        def complete(self, messages, tools, *, timeout):
            assert messages[1]["image"]
            assert all(
                "safety" not in m["content"] and "scene_sha256" not in m["content"]
                for m in messages
            )
            assert not {"get_lidar", "get_point_in_robot_frame", "get_depth_at_pixel"} & {
                t["name"] for t in tools
            }
            name, args = next(commands)
            return Reply("", [dict(id=str(len(messages)), name=name, arguments=args)])

    folder = experiment(None, tmp_path, Script(), 11, 42, "A", 16)
    state = json.loads((folder / "result.json").read_bytes())
    assert state["success"] is True, state
    assert state["actions"] == 10
    assert state["metrics"]["damaged"] == 0 and state["metrics"]["held_contact"]
    setup, entry = trial(folder, "robobench-v2")
    assert setup.level == "A" and entry.success
    for status, expected in [("budget", False), ("abandoned", False), ("provider_error", None)]:
        other = score(folder, {**state, "answer": None, "status": status})
        assert other["success"] is expected
        assert other["metrics"]["damaged"] == 0

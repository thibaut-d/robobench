import asyncio
import base64
import io
import json
import os
import sys
from contextlib import closing
from datetime import date

import mujoco as mj
import numpy as np
import pytest
from PIL import Image

from robobench import protocol32
from robobench.cafe import PROMPT, VERSION, scene
from robobench.cafe.brief import PhotoModel
from robobench.cafe.judge import measure
from robobench.cafe.runtime import Cafe
from robobench.mj.assets import verified
from robobench.providers import Reply
from robobench.science import archive, grading32, scorecard
from robobench.v3.catalog import CATALOG


def test_cafe_boundary_and_place_settings():
    assert VERSION != "v3" and CATALOG[22].scene == "v3-22"
    assert PROMPT != CATALOG[22].prompt
    assert len(scene.ITEMS) == 12
    assert [n for n in CATALOG if CATALOG[n] != protocol32.CATALOG[n]] == [22]
    for seed in (42, 43):
        task, meta = protocol32.details(22, seed, "mujoco", "v3.2")
        assert task == protocol32.CATALOG[22]
        assert (
            meta["scene_sha256"] != protocol32.details(22, seed, "mujoco", "v3")[1]["scene_sha256"]
        )
    for seat, right in [("1", -1), ("2", 1)]:
        cup = scene.ITEMS["cup" + seat].target
        assert (cup[0] + 1.04) * right > 0
        assert scene.ITEMS["saucer" + seat].target[:2] == cup[:2]
        assert scene.ITEMS["plate" + seat].target[:2] == scene.ITEMS["pastry" + seat].target[:2]


def test_cafe_partial_credit_requires_evidence():
    measured = dict(
        correct=12, released=True, stowed=True, fallen=False, other_objects_untouched=True
    )
    assert grading32.grade(22, True, "finished", 0, measured)["points"] == 100
    half = dict(measured, correct=6)
    assert grading32.grade(22, False, "finished", 0, half)["points"] == 50
    assert grading32.grade(22, False, "finished", 0, dict(half, released=False))["points"] == 0
    assert grading32.grade(22, False, "finished", 1, half)["points"] is None
    incident = dict(
        half, fallen=True, other_objects_untouched=False, contact_episodes=1, extended_episodes=1
    )
    assert grading32.grade(22, False, "finished", 4, incident)["points"] == 30
    with pytest.raises(ValueError):
        grading32.grade(22, True, "finished", 0, half)


def test_photo_precedes_live_view_without_private_trace():
    class Recorder:
        def complete(self, messages, tools, *, timeout):
            assert len(messages) == 3
            target = messages[1]
            assert set(target) == {"role", "content", "image"}
            assert target["content"] == PROMPT
            with Image.open(io.BytesIO(base64.b64decode(target["image"]))) as image:
                assert image.size == (1080, 528)
                image.verify()
            assert messages[2]["image"] == "mast"
            return Reply("ok")

    messages = [
        {"role": "system", "content": "test"},
        {"role": "user", "content": PROMPT, "image": "mast"},
    ]
    assert PhotoModel(Recorder()).complete(messages, [], timeout=1).text == "ok"
    assert messages[1]["content"] == PROMPT


@pytest.mark.mujoco
def test_cafe_physics_and_rejection_of_incomplete_service():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Cafe()) as rig:
        for b in rig.items:
            assert rig.m.jnt_type[rig.m.body_jntadr[b]] == mj.mjtJoint.mjJNT_FREE
        rig.service(["plate1"])
        q = np.asarray(rig.record)
        with closing(Cafe()) as judge:
            result = measure(judge, q, rig.trace())
            assert not result["success"] and result["correct"] == 1
            assert result["other_objects_untouched"]
            with pytest.raises(ValueError):
                measure(judge, q[:-1], rig.trace())
            assert (
                measure(judge, q, {**rig.trace(), "lifts": dict.fromkeys(rig.lifts, 0.0)})[
                    "correct"
                ]
                == 0
            )


@pytest.mark.mujoco
def test_cafe_native_images_and_versioned_archive(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    from robobench.cafe.brief import briefing

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))

    from robobench.v43.catalog import CATALOG as active

    async def drive():
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "robobench.cli",
                "native",
                "--runs",
                str(tmp_path),
                "--mission",
                "22",
                "--seed",
                "42",
                "--version",
                "v4.3",
                "--agent",
                "integration-test",
                "--provider",
                "none",
                "--model",
                "scripted",
                "--level",
                "C",
                "--record-poses",
            ],
            env={
                k: os.environ[k]
                for k in ("ROBOBENCH_CACHE", "MUJOCO_GL", "DISPLAY", "XAUTHORITY")
                if k in os.environ
            },
        )
        async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
            await session.initialize()
            result = await asyncio.wait_for(session.call_tool("begin", {}), timeout=100)
            assert not result.isError, result.structuredContent
            data = result.structuredContent
            assert data["mission"] == active[22].prompt and data["image_order"] == [
                "reference",
                "mast",
            ]
            assert (
                not {"objects", "contacts", "scene_sha256", "reference_image", "image"}
                & data.keys()
            )
            assert [x.type for x in result.content] == ["text", "image", "image"]
            assert result.content[1].data == briefing()["image"] != result.content[2].data
            Image.open(io.BytesIO(base64.b64decode(result.content[2].data))).verify()
            assert not (await session.call_tool("finish", {"answer": {}})).isError

    asyncio.run(drive())
    path = next(tmp_path.glob("*/result.json"))
    result = json.loads(path.read_bytes())
    assert result["success"] is False and result["grading"]["points"] == 0, result
    bundle = archive.collect([tmp_path], [42], 1, date(2026, 12, 20), "unknown", "robobench-v4.3")
    assert archive.scores(bundle)["missions"]["22"]["points"] == 0
    assert archive.scores(bundle)["score"] is None
    assert "v4.3" in scorecard.render([bundle])["README.md"]
    with pytest.raises(ValueError, match="Versions"):
        archive.trial(path.parent, "robobench-v3")

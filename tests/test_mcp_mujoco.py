"""Native MCP trial with a scripted client, a separate MuJoCo process and real RGB-D."""

import asyncio
import base64
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from PIL import Image

from robobench.mj.assets import verified


@pytest.mark.mujoco
@pytest.mark.parametrize("mission", [4, 20])
def test_native_mujoco_mcp(tmp_path: Path, mission: int) -> None:
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))

    async def drive() -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "robobench.cli",
                "native",
                "--runs",
                str(tmp_path),
                "--mission",
                str(mission),
                "--seed",
                "42",
                "--agent",
                "integration-test",
                "--effort",
                "test",
                "--model",
                "scripted",
                "--provider",
                "none",
                "--engine",
                "mujoco",
                "--level",
                "B",
                *(["--record-poses"] if mission == 20 else []),
            ],
            env={
                k: os.environ[k]
                for k in ("ROBOBENCH_CACHE", "MUJOCO_GL", "DISPLAY", "XAUTHORITY")
                if k in os.environ
            },
        )
        async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
            await session.initialize()
            tools = {t.name for t in (await session.list_tools()).tools}
            assert {"begin", "finish", "move_forward", "get_depth_at_pixel"} <= tools
            assert not {"snapshot", "get_lidar", "get_point_in_robot_frame"} & tools

            async def tool(name: str, **args: Any) -> types.CallToolResult:
                result = await session.call_tool(name, args)
                assert not result.isError, result.structuredContent
                assert result.structuredContent is not None
                assert (
                    not {
                        "objects",
                        "contacts",
                        "collisions",
                        "engine",
                        "colors",
                        "safety",
                        "seed",
                        "scene_sha256",
                    }
                    & result.structuredContent.keys()
                )
                return result

            initial = await tool("begin")
            if mission == 20:
                assert initial.structuredContent["mission"] == "Range la chambre."
            for frame in [initial, await tool("observe", camera="wrist")]:
                block = frame.content[1]
                assert isinstance(block, types.ImageContent) and block.mimeType == "image/png"
                with Image.open(io.BytesIO(base64.b64decode(block.data, validate=True))) as image:
                    assert image.size == (640, 480) and image.mode == "RGB"
                    assert any(hi - lo > 10 for lo, hi in image.getextrema())
            pixel = await tool("get_depth_at_pixel", camera="mast", u=320, v=240)
            assert pixel.structuredContent is not None and 0 < pixel.structuredContent["depth"] < 15
            await tool("move_forward", distance=0.6)
            odom = await tool("get_odometry")
            assert odom.structuredContent is not None
            assert odom.structuredContent["x"] == pytest.approx(0.6, abs=0.05)
            final = await tool("finish", answer={})
            assert final.structuredContent == {"submitted": True}

    asyncio.run(drive())
    (folder,) = tmp_path.iterdir()
    result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    assert result["engine"] == "mujoco" and result["gripper"] == "2F-85"
    assert result["success"] is (mission == 4), result
    if mission == 20:
        from robobench.science.archive import trial

        setup, entry = trial(folder, "robobench-v2")
        assert setup.agent == "native/integration-test"
        assert entry.metrics["misplaced"] == 8 and entry.metrics["damaged"] == 0
    assert result["collisions"] == 0
    assert result["requested_effort"] == "test"
    assert result["input_tokens"] is None
    samples = [
        json.loads(line)
        for line in (folder / "truth.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert any(0.1 < s["robot"][0] < 0.5 for s in samples)
    assert samples[-1]["robot"][0] == pytest.approx(0.6, abs=0.08)
    if mission == 20:
        import numpy as np

        schema = json.loads((folder / "poses.json").read_bytes())
        poses = np.fromfile(folder / "poses.bin", dtype=schema["format"]).reshape(
            -1, 1 + schema["nq"]
        )
        assert np.allclose(np.diff(poses[:, 0]), 0.01)
        assert poses[-1, 0] == pytest.approx(samples[-1]["time"])
        assert poses[-1, 1] == pytest.approx(samples[-1]["robot"][0], abs=0.001)
        starts = list(map(json.loads, (folder / "starts.jsonl").read_bytes().splitlines()))
        tools = list(map(json.loads, (folder / "tools.jsonl").read_bytes().splitlines()))
        for start, tool in zip(starts, tools, strict=True):
            assert start["index"] == tool["index"]
            assert start["sim_time"] <= tool["sim_time"]
            if tool["name"] == "move_forward":
                assert start["sim_time"] < tool["sim_time"]
    else:
        assert not (folder / "poses.bin").exists()

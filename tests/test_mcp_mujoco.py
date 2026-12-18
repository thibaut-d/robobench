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
def test_native_mujoco_mcp(tmp_path: Path) -> None:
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
                "4",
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
                    not {"objects", "contacts", "collisions", "engine", "colors"}
                    & result.structuredContent.keys()
                )
                return result

            for frame in [await tool("begin"), await tool("observe", camera="wrist")]:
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
    assert result["success"] is True, result
    assert result["collisions"] == 0
    assert result["requested_effort"] == "test"
    assert result["input_tokens"] is None
    samples = [
        json.loads(line)
        for line in (folder / "truth.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert any(0.1 < s["robot"][0] < 0.5 for s in samples)
    assert samples[-1]["robot"][0] == pytest.approx(0.6, abs=0.08)

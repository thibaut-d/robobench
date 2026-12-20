"""Official SDK, stdio transport. No scene, model or evaluator imports."""

import asyncio
import json
from typing import Any, Protocol

import mcp.types as t
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .api import Data, Level, catalog
from .ipc import RobotError


class Endpoint(Protocol):
    level: Level

    def call(self, name: str, args: Data) -> Data: ...
    def stop(self) -> Data: ...


def create(robot: Endpoint) -> Server[Any]:
    server: Server[Any] = Server("robobench")

    @server.list_tools()
    async def tools() -> list[t.Tool]:
        return [
            t.Tool(name=s["name"], description=s["description"], inputSchema=s["parameters"])
            for s in getattr(robot, "tools", catalog(robot.level))
        ]

    @server.call_tool(validate_input=False)
    async def call(name: str, arguments: dict[str, Any]) -> t.CallToolResult:
        try:
            data = await asyncio.to_thread(robot.call, name, arguments)
        except asyncio.CancelledError:
            await asyncio.to_thread(robot.stop)
            raise
        except (ValueError, RobotError) as exc:
            return t.CallToolResult(
                isError=True,
                content=[t.TextContent(type="text", text=str(exc))],
                structuredContent={"error": str(exc)},
            )
        image = data.pop("image", None)
        reference = data.pop("reference_image", None)
        result = t.CallToolResult(
            content=[t.TextContent(type="text", text=json.dumps(data))], structuredContent=data
        )
        if reference:
            result.content.append(
                t.ImageContent(type="image", data=reference, mimeType="image/png")
            )
        if image:
            result.content.append(t.ImageContent(type="image", data=image, mimeType="image/png"))
        return result

    return server


async def run(robot: Endpoint) -> None:
    server = create(robot)
    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())

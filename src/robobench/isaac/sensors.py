"""RGB-D readout and physical scene queries. No object labels are returned."""

import base64
import struct
import zlib
from math import cos, sin
from typing import Any

import numpy as np
from pxr import Gf, Usd, UsdGeom

from .platform import ROOT

W, H = 640, 480
F = 320.0


def transform(stage: Any, path: str) -> np.ndarray:
    m = UsdGeom.Xformable(stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(
        Usd.TimeCode.Default()
    )
    return np.array(m).T


def png(rgb: np.ndarray) -> str:
    if rgb.shape[:2] != (H, W) or rgb.dtype != np.uint8:
        raise ValueError("Format RGB inattendu")

    def chunk(name: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
        )

    raw = b"".join(b"\0" + row[:, :3].tobytes() for row in rgb)
    payload = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(payload).decode("ascii")


def deproject(u: int, v: int, z: float, cam_to_robot: np.ndarray) -> list[float]:
    # USD camera axes are +X right, +Y up, -Z forward.
    p = [(u + 0.5 - W / 2) * z / F, (H / 2 - v - 0.5) * z / F, -z, 1.0]
    return (cam_to_robot @ p)[:3].tolist()


class Camera:
    def __init__(
        self,
        stage: Any,
        parent: str,
        eye: tuple[float, float, float],
        aim: tuple[float, float, float],
        up: tuple[float, float, float],
    ) -> None:
        from isaacsim.sensors.experimental.rtx import CameraSensor, RtxCamera

        self.path = parent + "/Camera"
        cam = RtxCamera(self.path, tick_rate=60.0)
        prim = UsdGeom.Camera(stage.GetPrimAtPath(self.path))
        local = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*aim), Gf.Vec3d(*up)).GetInverse()
        prim.MakeMatrixXform().Set(local)
        prim.CreateHorizontalApertureAttr(24.0)
        prim.CreateVerticalApertureAttr(18.0)
        prim.CreateFocalLengthAttr(12.0)
        prim.CreateClippingRangeAttr(Gf.Vec2f(0.015, 15.0))
        self.sensor = CameraSensor(
            cam, resolution=(H, W), annotators=["rgb", "distance_to_image_plane"]
        )
        self.frame: tuple[np.ndarray, np.ndarray] | None = None

    def observe(self, stage: Any, robot: np.ndarray) -> dict[str, Any]:
        rgb, _ = self.sensor.get_data("rgb")
        depth, _ = self.sensor.get_data("distance_to_image_plane")
        if rgb is None or depth is None:
            raise RuntimeError("Caméra en préchauffage")
        self.frame = (
            depth.numpy().reshape(H, W).copy(),
            np.linalg.inv(robot) @ transform(stage, self.path),
        )
        return {"image": png(rgb.numpy()), "width": W, "height": H}

    def read(self, u: int, v: int, point: bool) -> dict[str, Any]:
        if not (0 <= u < W and 0 <= v < H):
            raise ValueError("Pixel hors image")
        if self.frame is None:
            raise ValueError("Observer cette caméra avant de lire la profondeur")
        depth, extrinsic = self.frame
        z = float(depth[v, u])
        if not np.isfinite(z) or not 0.015 <= z <= 15.0:
            raise ValueError("Pas de mesure à ce pixel")
        if point:
            return {"point": deproject(u, v, z, extrinsic)}
        return {"depth": z}


def lidar(robot: np.ndarray) -> dict[str, Any]:
    import carb
    from omni.physx import get_physx_scene_query_interface

    query = get_physx_scene_query_interface()
    origin = carb.Float3(*(robot @ [0.0, 0.0, 0.32, 1.0])[:3].tolist())
    ranges: list[float] = []
    limit = 8.0
    increment = np.pi / 90.0

    def report(hit: Any) -> bool:
        if not str(hit.rigid_body).startswith(ROOT + "/"):
            ranges[-1] = min(ranges[-1], float(hit.distance))
        return True

    for i in range(180):
        ranges.append(limit)
        a = i * increment
        direction = robot[:3, :3] @ [cos(a), sin(a), 0.0]
        query.raycast_all(origin, carb.Float3(*direction.tolist()), limit, report)
    return dict(ranges=ranges, angle_increment=increment, max_range=limit)

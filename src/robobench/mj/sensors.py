"""On-demand OpenGL RGB and metric depth from one MuJoCo camera pose."""

import base64
import io
import math
from dataclasses import dataclass

import mujoco as mj
import numpy as np
from PIL import Image

from robobench.api import Data

W, H = 640, 480


@dataclass(frozen=True)
class Frame:
    depth: np.ndarray
    eye: np.ndarray
    rotation: np.ndarray
    focal: float

    def point(self, u: int, v: int, z: float) -> list[float]:
        # OpenGL looks along -Z. Pixel coordinates start at the upper left.
        ray = np.array([(u + 0.5 - W / 2) / self.focal, (H / 2 - v - 0.5) / self.focal, -1.0])
        return (self.eye + self.rotation @ (ray * z)).tolist()


class Sensors:
    """One renderer shared by all cameras. Construct on the simulation thread."""

    def __init__(self, m: mj.MjModel, d: mj.MjData):
        self.m = m
        self.d = d
        self.frames: dict[str, Frame] = {}
        self.chassis = mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, "chassis")
        self.options = mj.MjvOption()
        self.options.geomgroup[3] = 0
        self.options.sitegroup[:] = 0
        self.renderer: mj.Renderer | None = None

    def observe(self, camera: str) -> Data:
        cam = self.m.camera(camera)
        if self.renderer is None:
            self.renderer = mj.Renderer(self.m, height=H, width=W)
        renderer = self.renderer
        renderer.update_scene(self.d, camera=camera, scene_option=self.options)
        rgb = renderer.render()
        renderer.enable_depth_rendering()
        try:
            depth = renderer.render()
        finally:
            renderer.disable_depth_rendering()

        # Fixed rigs have no chassis. Body 0 is the world frame.
        base = max(self.chassis, 0)
        inv_rot = self.d.xmat[base].reshape(3, 3).T
        position = inv_rot @ (self.d.cam_xpos[cam.id] - self.d.xpos[base])
        rotation = inv_rot @ self.d.cam_xmat[cam.id].reshape(3, 3)
        focal = H / (2 * math.tan(math.radians(float(self.m.cam_fovy[cam.id])) * 0.5))
        self.frames[camera] = Frame(depth, position, rotation, focal)
        buffer = io.BytesIO()
        Image.fromarray(rgb).save(buffer, "PNG", compress_level=2)
        return {
            "image": base64.b64encode(buffer.getvalue()).decode("ascii"),
            "width": W,
            "height": H,
        }

    def read(self, camera: str, u: int, v: int, point: bool) -> Data:
        if not (0 <= u < W and 0 <= v < H):
            raise ValueError("Pixel hors image")
        frame = self.frames.get(camera)
        if frame is None:
            raise ValueError("Observer cette caméra avant de lire la profondeur")
        z = float(frame.depth[v, u])
        far = self.m.stat.extent * self.m.vis.map.zfar
        if not 0.015 <= z <= 15.0 or z >= far * 0.9999:
            raise ValueError("Pas de mesure à ce pixel")
        if point:
            return {"point": frame.point(u, v, z)}
        return {"depth": z}

    def close(self) -> None:
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None
        self.frames.clear()

"""Render the actual M07 recorded pose in a transparent studio for the local viewer."""

from contextlib import closing
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from robobench.mj import Simulator
from robobench.v3.catalog import CATALOG


def turntable(source: Path, dest: Path, count: int = 24) -> None:
    with closing(Simulator(CATALOG[7].scene, 42, True)) as rig, np.load(source) as track:
        m, d = rig.m, rig.d
        d.qpos[:] = track["q"][510]
        mj.mj_fwdPosition(m, d)
        hidden = [m.body(name).id for name in ("world", "blue1", "green1")]
        m.geom_group[np.isin(m.geom_bodyid, hidden)] = 5
        rig.sensors.options.geomgroup[5] = 0
        m.vis.global_.offwidth = 1440
        m.vis.global_.offheight = 1280
        m.vis.global_.fovy = 31
        m.vis.headlight.ambient[:] = [0.46, 0.51, 0.58]
        m.vis.headlight.diffuse[:] = [0.4, 0.42, 0.46]
        m.light(0).diffuse[:] = [0.53, 0.54, 0.58]
        cam = mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        cam.distance = 3.12
        cam.lookat[:] = [0.045, 0, 0.72]
        cam.elevation = -17
        with mj.Renderer(m, height=1280, width=1440) as renderer:
            for i in range(count):
                cam.azimuth = 108 - i * 15
                renderer.update_scene(d, camera=cam, scene_option=rig.sensors.options)
                renderer.scene.flags[mj.mjtRndFlag.mjRND_SKYBOX] = 0
                renderer.scene.flags[mj.mjtRndFlag.mjRND_FOG] = 0
                frame = Image.fromarray(renderer.render())
                renderer.enable_segmentation_rendering()
                visible = renderer.render()[:, :, 0] >= 0
                renderer.disable_segmentation_rendering()
                frame.putalpha(Image.fromarray(visible.astype("uint8") * 255))
                frame.thumbnail((1152, 1024), Image.Resampling.LANCZOS)
                frame.save(dest / f"robot-{i}.webp", quality=92)

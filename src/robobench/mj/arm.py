"""Plan on a scratch configuration, drive the live joints with bounded servos."""

from collections.abc import Callable
from math import ceil, cos, sin

import mujoco as mj
import numpy as np

from robobench.api import Data

from .model import ARM_JOINTS, HOME, STOW


def quaternion(matrix: np.ndarray) -> np.ndarray:
    result = np.empty(4)
    mj.mju_mat2Quat(result, matrix.ravel())
    return result


def rotation(q: np.ndarray) -> np.ndarray:
    result = np.empty(9)
    mj.mju_quat2Mat(result, q / np.linalg.norm(q))
    return result.reshape(3, 3)


def residual(target: np.ndarray, current: np.ndarray) -> np.ndarray:
    diff = np.empty(3)
    mj.mju_subQuat(diff, target, quaternion(current))
    return current.reshape(3, 3) @ diff


class Arm:
    def __init__(self, m: mj.MjModel, d: mj.MjData):
        self.m, self.d = m, d
        self.scratch = mj.MjData(m)
        joints = [m.joint(n + "_joint") for n in ARM_JOINTS]
        self.q = [j.qposadr[0] for j in joints]
        self.v = [j.dofadr[0] for j in joints]
        self.ctrl = [m.actuator(n).id for n in ARM_JOINTS]
        self.limits = np.array([j.range for j in joints]).T
        self.grip = m.actuator("fingers_actuator").id
        self.site = m.site("pinch").id
        self.d.qpos[self.q] = STOW  # Initial condition before physics starts.
        mj.mj_forward(m, d)
        self.target(STOW)
        self.gravity()

    def target(self, q: np.ndarray) -> None:
        low, high = self.limits
        if not np.all(np.isfinite(q) & (q >= low) & (q <= high)):
            raise ValueError("Limite articulaire")
        self.reference = q.copy()

    def gravity(self) -> None:
        # The Menagerie position actuators have a spring gain of 5000 Nm/rad.
        bias = self.d.qfrc_bias[self.v] / self.m.actuator_gainprm[self.ctrl, 0]
        self.d.ctrl[self.ctrl] = np.clip(
            self.reference + bias, *self.m.actuator_ctrlrange[self.ctrl].T
        )

    def stowed(self) -> bool:
        return bool(np.max(np.abs(self.d.qpos[self.q] - STOW)) < 0.035)

    def stop(self, holding: bool) -> None:
        self.target(np.clip(self.d.qpos[self.q], *self.limits))
        if not holding:
            self.d.ctrl[self.grip] = np.clip(
                self.d.joint("right_driver_joint").qpos[0] * 255 / 0.8, 0, 255
            )
        self.gravity()

    def solve(self, goal: np.ndarray, orientation: np.ndarray) -> np.ndarray:
        s = self.scratch
        jac = np.empty((6, self.m.nv))
        for _ in range(100):
            mj.mj_fwdPosition(self.m, s)
            error = np.r_[
                goal - s.site_xpos[self.site], residual(orientation, s.site_xmat[self.site])
            ]
            if np.linalg.norm(error) < 0.00015:
                return s.qpos[self.q].copy()
            mj.mj_jacSite(self.m, s, jac[:3], jac[3:], self.site)
            j = jac[:, self.v]
            delta = j.T @ np.linalg.solve(j @ j.T + 1e-5 * np.eye(6), error)
            s.qpos[self.q] = np.clip(s.qpos[self.q] + np.clip(delta, -0.1, 0.1), *self.limits)
        raise ValueError("Cible hors portée")

    def plan(self, args: Data, base: int, odom: np.ndarray) -> list[np.ndarray]:
        p = np.array([args["x"], args["y"], args["z"]])
        r = rotation(np.array(args["orientation"]))
        if args["frame"] == "world":
            x, y, yaw = odom
            inv = rotation(np.array([cos(yaw / 2), 0, 0, -sin(yaw / 2)]))
            p = inv @ (p - [x, y, 0])
            r = inv @ r
        b = self.d.xmat[base].reshape(3, 3)
        goal = self.d.xpos[base] + b @ p
        orientation = quaternion(b @ r)
        start = self.d.site_xpos[self.site].copy()
        initial = self.d.site_xmat[self.site].copy()
        delta = residual(orientation, initial)
        n = max(1, ceil(np.linalg.norm(goal - start) / 0.012), ceil(np.linalg.norm(delta) / 0.04))
        self.scratch.qpos[:] = self.d.qpos
        path = [self.d.qpos[self.q]]
        for i in range(1, n + 1):
            t = i / n
            q = quaternion(initial)
            mj.mju_quatIntegrate(q, initial.reshape(3, 3).T @ delta, t)
            path.append(self.solve((1 - t) * start + t * goal, q))
        return path

    def execute(
        self, name: str, args: Data, base: int, odom: np.ndarray, advance: Callable[[], None]
    ) -> None:
        if name in ("open_gripper", "close_gripper"):
            start = self.d.ctrl[self.grip]
            value = 0 if name == "open_gripper" else 255
            for i in range(90):
                self.d.ctrl[self.grip] = start + (value - start) * min(1, (i + 1) / 50)
                advance()
            return
        if name == "move_arm_to_pose":
            path = [self.d.qpos[self.q], STOW if args["name"] == "stow" else HOME]
        else:
            path = self.plan(args, base, odom)
        # Bound both peak joint speed and per-segment tracking error.
        speed = max(np.max(np.abs(b - a)) for a, b in zip(path[:-1], path[1:], strict=True))
        frames = max(2, ceil(1.5 * (len(path) - 1) * float(speed) / 0.008))
        for i in range(1, frames + 1):
            f = i / frames
            pos = (len(path) - 1) * f * f * (3 - 2 * f)
            k = min(int(pos), len(path) - 2)
            self.target(path[k] + (pos - k) * (path[k + 1] - path[k]))
            advance()
            if np.max(np.abs(self.d.qpos[self.q] - self.reference)) > 0.16:
                raise RuntimeError("Écart de suivi excessif")
        for _ in range(100):
            advance()
            if (
                np.max(np.abs(self.d.qpos[self.q] - path[-1])) < 0.0005
                and np.max(np.abs(self.d.qvel[self.v])) < 0.005
            ):
                return
        raise TimeoutError("Cible non atteinte")

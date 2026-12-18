"""Imported only after SimulationApp has loaded Kit's Python extensions."""

from collections.abc import Callable
from math import atan2, cos, sin
from typing import Any

import numpy as np
import omni.usd
from isaacsim.core.experimental.objects import GroundPlane
from isaacsim.core.experimental.prims import Articulation
from isaacsim.core.experimental.utils import app as app_utils
from isaacsim.core.simulation_manager import SimulationManager
from isaacsim.storage.native import get_assets_root_path
from omni.physx import get_physx_simulation_interface
from omni.physx.bindings._physx import ContactEventType
from pxr import PhysicsSchemaTools, PhysxSchema, UsdGeom, UsdPhysics

from robobench.api import Data
from robobench.scenes import build

from .control import JOINTS, POSES, TCP, check_mass, ik_step, integrate, rotation, rotation_error
from .platform import ARM, ASSET, AXLE, BODY, HEIGHT, RADIUS, ROOT, TRACK, WHEELS, assemble
from .sensors import Camera, lidar, transform

DT = 1.0 / 60
GRIP = "robotiq_arg2f_base_link"
type Step = Callable[[], None]


class Rig:
    def __init__(self, app: Any, scene: str, seed: int) -> None:
        self.app = app
        self.mobile = scene != "fixed"
        self.collisions = 0
        self.contacts: dict[tuple[int, int], str] = {}
        self.odom = np.zeros(3)
        self.time = 0.0
        SimulationManager.setup_simulation(dt=DT, device="cpu")
        SimulationManager.enable_fabric(False)
        stage = self.stage = omni.usd.get_context().get_stage()
        UsdGeom.SetStageMetersPerUnit(stage, 1.0)
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
        GroundPlane("/World/Ground")
        self.paths = build(stage, scene, seed)
        assets = get_assets_root_path()
        if not assets:
            raise RuntimeError("Assets Isaac Sim absents")
        root = assemble(stage, assets + ASSET, self.mobile)
        if self.mobile:
            stage.GetPrimAtPath(ARM + "/root_joint").RemoveAPI(PhysxSchema.PhysxArticulationAPI)
            api = PhysxSchema.PhysxArticulationAPI.Apply(stage.GetPrimAtPath(root))
            api.CreateSolverPositionIterationCountAttr(64)
            api.CreateSolverVelocityIterationCountAttr(4)
            api.CreateEnabledSelfCollisionsAttr(False)
        # Initial conditions before the first physics tick. Never write joint state in play.
        for joint, angle in zip(JOINTS, np.degrees(POSES["stow"]), strict=True):
            prim = stage.GetPrimAtPath(f"{ARM}/joints/{joint}")
            prim.GetAttribute("state:angular:physics:position").Set(float(angle))
            UsdPhysics.DriveAPI.Get(prim, "angular").CreateTargetPositionAttr(float(angle))
        for prim in stage.Traverse():
            if str(prim.GetPath()).startswith(ROOT + "/") and prim.HasAPI(UsdPhysics.RigidBodyAPI):
                report = PhysxSchema.PhysxContactReportAPI.Apply(prim)
                report.CreatePhysxContactReportThresholdAttr(0.0)
        self.subscription = get_physx_simulation_interface().subscribe_contact_report_events(
            self._contacts
        )
        self.tool_path = ARM + "/ee_link/" + GRIP
        self.cams = {
            "mast": Camera(
                stage,
                BODY if self.mobile else ROOT,
                (-0.31, -0.20, 1.4 - (HEIGHT if self.mobile else 0.0)),
                (0.86, 0.0, 0.39 if self.mobile else 0.08),
                (0.0, 0.0, 1.0),
            ),
            "wrist": Camera(
                stage, self.tool_path, (0.085, 0.0, 0.025), (0.0, 0.0, 0.205), (0.0, 1.0, 0.0)
            ),
        }
        app.update()
        art = self.art = Articulation(root)
        app_utils.play()
        app.update()
        self.arm = [art.dof_names.index(j) for j in JOINTS]
        self.finger = art.dof_names.index("finger_joint")
        self.wheels = [art.dof_names.index("drive_" + j) for j in WHEELS] if self.mobile else []
        self.flange = art.link_names.index(GRIP)
        if self.mobile and art.link_names[0] != "Chassis":
            raise RuntimeError("Racine flottante du robot non reconnue")
        self.limits = np.array([v.numpy()[0] for v in art.get_dof_limits()])
        self.masses = art.get_link_masses().numpy()[0].flatten()
        self.centers = art.get_link_coms()[0].numpy()[0]
        self.inertias = art.get_link_inertias().numpy()[0]
        self._target(POSES["stow"], self.arm)
        self._speed(0.0, 0.0)
        self._last = SimulationManager.get_simulation_time()

    def _contacts(self, headers: Any, data: Any) -> None:
        for h in headers:
            key = min(h.collider0, h.collider1), max(h.collider0, h.collider1)
            if h.type == ContactEventType.CONTACT_LOST:
                self.contacts.pop(key, None)
                continue
            if h.type != ContactEventType.CONTACT_FOUND:
                continue
            pair = [str(PhysicsSchemaTools.intToSdfPath(x)) for x in (h.actor0, h.actor1)]
            if any(path.startswith("/World/Ground") for path in pair) and any(
                path == ROOT + "/" + wheel for path in pair for wheel in WHEELS
            ):
                continue
            item = next((k for k, p in self.paths.items() if p in pair), None)
            if item and any(path.startswith(ARM + "/ee_link/") for path in pair):
                self.contacts[key] = item
                continue
            if any(path.startswith(ROOT + "/") for path in pair):
                self.collisions += 1

    def _pose(self) -> np.ndarray:
        if not self.mobile:
            return np.eye(4)
        m = transform(self.stage, BODY)
        m[:3, 3] -= HEIGHT * m[:3, 2]
        return m

    def verify(self) -> dict[str, Any]:
        # Express every individual link COM in the footprint frame.
        inv = np.linalg.inv(self._pose())
        centers = np.array(
            [
                (inv @ transform(self.stage, p) @ np.append(c, 1))[:3]
                for p, c in zip(self.art.link_paths[0], self.centers, strict=True)
            ]
        )
        com = check_mass(self.masses, self.inertias, centers)
        if self.mobile and (abs(com[0]) >= AXLE - 0.03 or abs(com[1]) >= TRACK / 2 - 0.03):
            raise RuntimeError("Marge de stabilité statique insuffisante")
        return {"mass_kg": float(self.masses.sum()), "center_m": com.tolist()}

    def snapshot(self) -> Data:
        m = self._pose()
        return dict(
            time=self.time,
            robot=[float(m[0, 3]), float(m[1, 3]), atan2(m[1, 0], m[0, 0])],
            objects={k: transform(self.stage, p)[:3, 3].tolist() for k, p in self.paths.items()},
            collisions=self.collisions,
            contacts=sorted(set(self.contacts.values())),
        )

    def tick(self) -> None:
        if not self.app.is_running():
            raise RuntimeError("Kit fermé")
        self.app.update()
        now = SimulationManager.get_simulation_time()
        dt = now - self._last
        if dt < 0 or not app_utils.is_playing():
            raise RuntimeError("Horloge physique interrompue")
        self._last = now
        self.time += dt
        if self.mobile:
            left, right = self._wheel_rates() * RADIUS * dt
            self.odom = integrate(self.odom, left, right, TRACK)
            if self._pose()[2, 2] < cos(0.15):
                self.stop()
                raise RuntimeError("Inclinaison excessive")

    def _wheel_rates(self) -> np.ndarray:
        v = self.art.get_dof_velocities().numpy()[0, self.wheels]
        return v.reshape(2, 2).mean(axis=1)

    def _q(self) -> np.ndarray:
        return self.art.get_dof_positions().numpy()[0]

    def _target(self, angles: np.ndarray, joints: list[int]) -> None:
        lo, hi = self.limits[:, joints]
        if not np.all(np.isfinite(angles) & (lo <= angles) & (angles <= hi)):
            raise ValueError("Limite articulaire")
        self.art.set_dof_position_targets(angles.tolist(), dof_indices=joints)

    def _speed(self, left: float, right: float) -> None:
        if self.mobile:
            self.art.set_dof_velocity_targets([left, left, right, right], dof_indices=self.wheels)

    def stop(self) -> None:
        self._speed(0.0, 0.0)
        joints = self.arm + [self.finger]
        q = self._q()[joints]
        self._target(np.clip(q, *self.limits[:, joints]), joints)

    def read(self, name: str, args: Data) -> Data:
        match name:
            case "observe":
                return self.cams[args["camera"]].observe(self.stage, self._pose())
            case "get_depth_at_pixel" | "get_point_in_robot_frame":
                return self.cams[args["camera"]].read(
                    args["u"], args["v"], name == "get_point_in_robot_frame"
                )
            case "get_lidar":
                return lidar(self._pose())
            case "get_odometry":
                return {
                    "x": float(self.odom[0]),
                    "y": float(self.odom[1]),
                    "yaw": float(self.odom[2]),
                }
            case "get_robot_state":
                q = self._q()
                return {
                    "mobile": self.mobile,
                    "arm": q[self.arm].tolist(),
                    "finger": float(q[self.finger]),
                    "wheel_rates": self._wheel_rates().tolist() if self.mobile else [],
                }
        raise ValueError(name)

    def drive(self, name: str, args: Data, advance: Step) -> None:
        if not self.mobile:
            raise ValueError("Base fixe")
        turn = name == "rotate"
        goal = args["angle"] if turn else args["distance"] * (1 if name == "move_forward" else -1)
        initial = self.odom.copy()
        self.verify()
        try:
            for _ in range(1200):
                if np.max(np.abs(self._q()[self.arm] - POSES["stow"])) > 0.06:
                    raise RuntimeError("Replier le bras avant déplacement")
                delta = self.odom - initial
                progress = (
                    delta[2] if turn else delta[0] * cos(initial[2]) + delta[1] * sin(initial[2])
                )
                err = goal - progress
                if abs(err) < (0.01 if turn else 0.004):
                    break
                speed = (
                    np.clip(err * 2, -0.55, 0.55) * TRACK / 2
                    if turn
                    else np.clip(err * 2, -0.22, 0.22)
                )
                self._speed((-speed if turn else speed) / RADIUS, speed / RADIUS)
                advance()
            else:
                raise TimeoutError("Déplacement incomplet")
        finally:
            self._speed(0.0, 0.0)
        for _ in range(20):
            advance()

    def manipulate(self, name: str, args: Data, advance: Step) -> None:
        def guard() -> None:
            if not self.mobile:
                return
            linear, angular = self.art.get_velocities()
            if (
                np.max(np.abs(self._wheel_rates())) > 0.12
                or np.linalg.norm(linear.numpy()[0]) > 0.05
                or np.linalg.norm(angular.numpy()[0]) > 0.15
            ):
                raise RuntimeError("Base en mouvement")

        guard()
        if name in {"open_gripper", "close_gripper"}:
            target = 0.5 if name == "close_gripper" else 0.0
            self._target(np.array([target]), [self.finger])
            for _ in range(90):
                advance()
                guard()
            return
        if name == "move_arm_to_pose":
            start = self._q()[self.arm]
            final = POSES[args["name"]]
            steps = int(np.ceil(np.max(np.abs(start - final)) * 2 / DT)) + 1
            for i in range(steps):
                f = (i + 1) / steps
                self._target(start + (final - start) * f * f * (3 - 2 * f), self.arm)
                advance()
                guard()
            for _ in range(90):
                advance()
                guard()
                if np.max(np.abs(self._q()[self.arm] - final)) < 0.035:
                    return
            raise TimeoutError("Posture non atteinte")

        goal = np.array([args[k] for k in ("x", "y", "z")], dtype=float)
        ori = rotation(args["orientation"])
        # 'world' is the starting odometry frame, not privileged world state.
        if args["frame"] == "world":
            x, y, yaw = self.odom
            to_robot = rotation([cos(yaw / 2), 0.0, 0.0, -sin(yaw / 2)])
            goal = to_robot @ (goal - [x, y, 0.0])
            ori = to_robot @ ori
        if np.linalg.norm(goal - [0, 0, 0.5 if self.mobile else 0]) > 1.5:
            raise ValueError("Cible hors portée")
        base = self._pose()
        xyz = (base @ np.append(goal - ori @ TCP, 1))[:3]
        orient = base[:3, :3] @ ori
        row = self.flange - (0 if self.mobile else 1)
        cols = np.array(self.arm) + (6 if self.mobile else 0)
        reference = self._q()[self.arm].astype(float)
        for i in range(900):
            guard()
            current = transform(self.stage, self.tool_path)
            residual = np.r_[xyz - current[:3, 3], rotation_error(orient, current[:3, :3])]
            if np.linalg.norm(residual[:3]) < 0.006 and np.linalg.norm(residual[3:]) < 0.025:
                return
            jac = self.art.get_jacobian_matrices().numpy()[0, row][:, cols]
            reference += ik_step(jac, residual, DT)
            if np.max(np.abs(reference - self._q()[self.arm])) > 0.18:
                raise RuntimeError("Écart de suivi excessif")
            self._target(reference, self.arm)
            advance()
            if i % 15 == 0:
                self.verify()
        raise TimeoutError("Cible non atteinte")

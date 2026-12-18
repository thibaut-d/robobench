import base64
import os
import subprocess
from pathlib import Path

import numpy as np
import pytest
from pxr import Usd, UsdGeom, UsdPhysics

from robobench.isaac.control import check_mass, ik_step, integrate, rotation, rotation_error
from robobench.isaac.platform import ARM, BODY, RADIUS, ROOT, TRACK, WHEELS, assemble, chassis
from robobench.isaac.sensors import H, W, deproject, png, transform
from robobench.isaac.tutorial import run


def test_platform_usd_without_physics() -> None:
    stage = Usd.Stage.CreateInMemory()
    chassis(stage)
    assert stage.GetPrimAtPath(BODY).HasAPI(UsdPhysics.ArticulationRootAPI)
    for name in WHEELS:
        path = ROOT + "/" + name
        prim = stage.GetPrimAtPath(path)
        assert prim.HasAPI(UsdPhysics.CollisionAPI)
        assert prim.HasAPI(UsdPhysics.RigidBodyAPI)
        assert UsdGeom.Cylinder(prim).GetRadiusAttr().Get() == RADIUS
        assert transform(stage, path)[2, 3] == pytest.approx(RADIUS)
        joint = UsdPhysics.RevoluteJoint.Get(stage, ROOT + "/drive_" + name)
        assert joint.GetAxisAttr().Get() == "Y"
        assert list(map(str, joint.GetBody1Rel().GetTargets())) == [path]
        assert list(map(str, joint.GetBody0Rel().GetTargets())) == [BODY]
        assert UsdPhysics.DriveAPI.Get(joint.GetPrim(), "angular").GetMaxForceAttr().Get() > 0


@pytest.mark.parametrize("mobile", [False, True])
def test_usd_anchor_only_with_synthetic_asset(mobile: bool) -> None:
    # Tiny in-memory fixture for USD composition, no NVIDIA content or simulated motion.
    template = Usd.Stage.CreateInMemory()
    root = UsdGeom.Xform.Define(template, "/Arm")
    root.AddTranslateOp().Set((0, 0, 0))
    template.SetDefaultPrim(root.GetPrim())
    base = UsdGeom.Xform.Define(template, "/Arm/world")
    UsdPhysics.RigidBodyAPI.Apply(base.GetPrim())
    anchor = UsdPhysics.FixedJoint.Define(template, "/Arm/root_joint")
    anchor.CreateBody1Rel().SetTargets(["/Arm/world"])
    UsdPhysics.ArticulationRootAPI.Apply(anchor.GetPrim())
    stage = Usd.Stage.CreateInMemory()
    path = assemble(stage, template.GetRootLayer().identifier, mobile)
    assert path == (BODY if mobile else ARM)
    roots = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
    assert roots == ([BODY] if mobile else [ARM + "/root_joint"])
    mount = UsdPhysics.FixedJoint.Get(stage, ARM + "/root_joint")
    assert list(map(str, mount.GetBody0Rel().GetTargets())) == ([BODY] if mobile else [])
    assert list(map(str, mount.GetBody1Rel().GetTargets())) == [ARM + "/world"]
    assert transform(stage, ARM + "/world")[2, 3] == pytest.approx(0.5 if mobile else 0)


def test_kinematics_and_mass() -> None:
    np.testing.assert_allclose(integrate(np.zeros(3), 1, 1, TRACK), [1, 0, 0])
    np.testing.assert_allclose(integrate(np.zeros(3), -TRACK / 2, TRACK / 2, TRACK), [0, 0, 1])
    residual = rotation_error(rotation([0.0, 0.0, 1.0, 0.0]), np.eye(3))
    assert np.linalg.norm(residual) == pytest.approx(np.pi)
    assert np.max(np.abs(ik_step(np.eye(6), np.ones(6), 1 / 60))) == pytest.approx(0.8 / 60)
    assert np.isfinite(ik_step(np.zeros((6, 6)), np.ones(6), 1 / 60)).all()
    masses = np.array([1.0, 3.0])
    centers = np.array([[0, 0, 0], [1, 1, 1]])
    inertias = np.stack([np.eye(3)] * 2)
    np.testing.assert_allclose(check_mass(masses, inertias, centers), [0.75] * 3)
    with pytest.raises(RuntimeError):
        check_mass(masses, -inertias, centers)


def test_camera_math() -> None:
    t = np.eye(4)
    t[:3, 3] = [1, 2, 3]
    assert deproject(320, 240, 2, t) == pytest.approx([1 + 1 / 320, 2 - 1 / 320, 1])
    encoded = png(np.zeros((H, W, 3), dtype=np.uint8))
    assert base64.b64decode(encoded).startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.physics
@pytest.mark.parametrize("scene", ["tutorial", "fixed", "navigation"])
def test_physics(scene: str) -> None:
    if "ISAAC_ROOT" not in os.environ:
        pytest.skip("Définir ISAAC_ROOT vers la distribution standalone NVIDIA pour tester PhysX")
    root = Path(os.environ["ISAAC_ROOT"]).resolve(strict=True)
    if scene == "tutorial":
        run(root)
        return
    interpreter = root / ("python.bat" if os.name == "nt" else "python.sh")
    source = Path(__file__).resolve().parents[1] / "src"
    env = {
        k: v for k, v in os.environ.items() if k not in {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"}
    }
    result = subprocess.run(
        [str(interpreter), "-m", "robobench.isaac.physical", scene],
        cwd=source,
        env={**env, "PYTHONPATH": str(source)},
        timeout=1200,
        check=True,
        stdout=subprocess.PIPE,
    )
    assert f"ROBObench physics PASS {scene}".encode() in result.stdout

"""OpenUSD authoring. Metres, kilograms, seconds. No writes during physics."""

from typing import Any

from pxr import Gf, UsdGeom, UsdPhysics

ROOT = "/World/Robot"
ARM = ROOT + "/Arm"
BODY = ROOT + "/Chassis"
ASSET = "/Isaac/Samples/Rigging/Manipulator/configure_manipulator/ur10e/ur/ur_gripper.usd"
RADIUS = 0.12
TRACK = 0.53
AXLE = 0.24
HEIGHT = 0.30
WHEELS = {"fl": (1, 1), "rl": (-1, 1), "fr": (1, -1), "rr": (-1, -1)}


def chassis(stage: Any) -> None:
    body = UsdGeom.Xform.Define(stage, BODY)
    body.AddTranslateOp().Set((0, 0, HEIGHT))
    UsdPhysics.RigidBodyAPI.Apply(body.GetPrim())
    UsdPhysics.ArticulationRootAPI.Apply(body.GetPrim())
    # PhysX derives composite COM and inertia from the two colliders.
    UsdPhysics.MassAPI.Apply(body.GetPrim()).CreateMassAttr(115.0)
    for name, position, size in (
        ("Deck", (0, 0, 0), (0.8, 0.45, 0.4)),
        ("Mast", (-0.35, -0.2, 0.65), (0.035, 0.035, 0.9)),
    ):
        cube = UsdGeom.Cube.Define(stage, BODY + "/" + name)
        cube.CreateSizeAttr(1)
        cube.AddTranslateOp().Set(position)
        cube.AddScaleOp().Set(size)
        cube.CreateDisplayColorAttr([(0.06, 0.18, 0.28)])
        UsdPhysics.CollisionAPI.Apply(cube.GetPrim())

    for name, (sx, sy) in WHEELS.items():
        path = ROOT + "/" + name
        wheel = UsdGeom.Cylinder.Define(stage, path)
        wheel.CreateAxisAttr("Y")
        wheel.CreateRadiusAttr(RADIUS)
        wheel.CreateHeightAttr(0.06)
        x, y = AXLE * sx, TRACK * sy / 2
        wheel.AddTranslateOp().Set((x, y, RADIUS))
        wheel.CreateDisplayColorAttr([(0.03, 0.03, 0.03)])
        UsdPhysics.RigidBodyAPI.Apply(wheel.GetPrim())
        UsdPhysics.CollisionAPI.Apply(wheel.GetPrim())
        UsdPhysics.MassAPI.Apply(wheel.GetPrim()).CreateMassAttr(3.0)
        joint = UsdPhysics.RevoluteJoint.Define(stage, ROOT + "/drive_" + name)
        joint.CreateAxisAttr("Y")
        joint.CreateBody0Rel().SetTargets([BODY])
        joint.CreateBody1Rel().SetTargets([path])
        joint.CreateLocalPos0Attr(Gf.Vec3f(x, y, RADIUS - HEIGHT))
        drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        drive.CreateTargetVelocityAttr(0)
        drive.CreateDampingAttr(20)
        drive.CreateStiffnessAttr(0)
        drive.CreateMaxForceAttr(30)


def assemble(stage: Any, source: str, mobile: bool) -> str:
    """Load the tutorial USD, replacing only the world anchor for the mobile variant."""
    UsdGeom.Xform.Define(stage, ROOT)
    arm = stage.DefinePrim(ARM, "Xform")
    if not arm.GetReferences().AddReference(source):
        raise RuntimeError("Référence USD invalide")
    anchor = stage.GetPrimAtPath(ARM + "/root_joint")
    if not anchor or not anchor.IsA(UsdPhysics.FixedJoint):
        raise RuntimeError("Ancrage UR10e introuvable. Vérifier les assets NVIDIA 6.2.")
    if not mobile:
        return ARM
    chassis(stage)
    arm.GetAttribute("xformOp:translate").Set(Gf.Vec3d(0, 0, 0.5))
    # Preserve the asset's body1 and local orientation. One floating articulation.
    anchor.RemoveAPI(UsdPhysics.ArticulationRootAPI)
    mount = UsdPhysics.FixedJoint(anchor)
    mount.CreateBody0Rel().SetTargets([BODY])
    mount.CreateLocalPos0Attr(Gf.Vec3f(0, 0, 0.5 - HEIGHT))
    return BODY

import pytest
from pxr import Usd, UsdGeom, UsdPhysics

from robobench.scenes import SCENES, build, export_usd, layout


def test_export(tmp_path):
    dest = tmp_path / "scene.usda"
    export_usd(dest, "room", 42)
    stage = Usd.Stage.Open(str(dest))
    assert UsdGeom.GetStageMetersPerUnit(stage) == 1
    assert UsdGeom.GetStageUpAxis(stage) == "Z"
    assert sum(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse()) == 6
    with pytest.raises(ValueError):
        export_usd(dest, "room", 10)


@pytest.mark.parametrize("scene", SCENES)
def test_stage(scene):
    stage = Usd.Stage.CreateInMemory()
    paths = build(stage, scene, 2)
    assert set(paths) == set(layout(scene, 2))
    for k, path in paths.items():
        prim = stage.GetPrimAtPath(path)
        assert prim.HasAPI(UsdPhysics.RigidBodyAPI)
        assert UsdPhysics.MassAPI(prim).GetMassAttr().Get() > 0
        assert any(p.HasAPI(UsdPhysics.CollisionAPI) for p in prim.GetChildren())
        assert (
            tuple(UsdGeom.Xformable(prim).GetLocalTransformation().ExtractTranslation())
            == layout(scene, 2)[k]
        )
    assert not any(p.IsA(UsdPhysics.Joint) for p in stage.Traverse())
    other = Usd.Stage.CreateInMemory()
    build(other, scene, 2)
    assert stage.GetRootLayer().ExportToString() == other.GetRootLayer().ExportToString()


def test_variation():
    for scene in ("bench", "room"):
        assert layout(scene, 1) != layout(scene, 2)
    for seed in range(50):
        assert len({round(v[1], 1) for v in layout("bench", seed).values()}) == 3

"""Regression checks for the field rows, shipping aisle and machine cells."""

from contextlib import closing

import pytest

from robobench.mj.assets import verified
from robobench.v3.catalog import CATALOG
from robobench.v3.field import BED
from robobench.v3.harvest import FRUITS, TRAY_Z
from robobench.v3.runtime import Rig


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_ripeness_rule_is_in_the_task():
    assert "rouges" in CATALOG[27].prompt and "verts" in CATALOG[27].prompt


def test_work_orders_are_self_contained():
    nursery = CATALOG[20].prompt
    assembly = CATALOG[28].prompt
    assert "fiche" not in (nursery + assembly).lower()
    assert all(t in nursery for t in ("butte", "quinconce", "20 cm", "10 cm vers la droite"))
    assert all(t in assembly for t in ("3 supports", "A (turquoise)", "2 B (violets)"))
    assert "dossier bleu clair" in assembly and "butée orange" in assembly
    assert "voyant de commande" in assembly and "voyant de contrôle" in assembly


@pytest.mark.mujoco
def test_pots_rest_directly_on_the_soil(assets):
    with closing(Rig(20)) as r:
        assert not any(r.m.geom(i).name == "field_post" for i in range(r.m.ngeom))
        assert not any(
            1.09 < x < 1.12 and -0.5 < y < 0 and 0.73 < z < 1.10 for x, y, z in r.d.geom_xpos
        )
        bed = r.m.geom("bed_1_0").id
        assert r.d.geom_xpos[bed, 2] + r.m.geom_size[bed, 2] == pytest.approx(BED)
        supported = {r.bodies[b if a == bed else a] for a, b in r.d.contact.geom if bed in (a, b)}
        assert set(r.items) <= supported
        assert all(BED < z < BED + 0.03 for _, _, z in r.initial.values())
        assert not r.collisions


@pytest.mark.mujoco
def test_workshop_has_live_signals_without_order_boards(assets):
    with closing(Rig(28)) as r:
        assert not any(
            1.12 < x < 1.14 and 0.06 < abs(y) < 0.35 and 0.76 < z < 0.94
            for x, y, z in r.d.geom_xpos
        )
        for signal in ("quality", "order"):
            assert r.m.geom(signal).rgba[3] > 0


@pytest.mark.mujoco
def test_harvest_over_a_low_field_crate(assets):
    with closing(Rig(27)) as r:
        assert TRAY_Z < 0.4
        tray = r.m.geom("tray_floor").id
        assert r.d.geom_xpos[tray, 2] + r.m.geom_size[tray, 2] == pytest.approx(TRAY_Z)
        for key in FRUITS:
            stem = r.m.geom("vine_" + key).id
            assert r.d.geom_xpos[stem, 2] - r.m.geom_size[stem, 1] == pytest.approx(BED)
            assert r.m.geom_contype[stem]
        # No sample fruit or instructions at the former sign location.
        assert not any(
            0.78 < x < 0.85 and 0.25 < y < 0.56 and 0.75 < z < 0.97 for x, y, z in r.d.geom_xpos
        )
        assert not r.collisions


@pytest.mark.mujoco
@pytest.mark.parametrize(
    ("mission", "surfaces"),
    [
        (21, ("machine_back", "station_deck", "machine_side_1")),
        (25, ("rack_shelf1", "packing_belt", "upright_0.732_1")),
        (26, ("belt_0", "belt_1", "belt_2", "slide_bed")),
        (28, ("station_deck",)),
    ],
)
def test_machine_surfaces_are_solid(assets, mission, surfaces):
    with closing(Rig(mission)) as r:
        for name in surfaces:
            assert r.m.geom_contype[r.m.geom(name).id] != 0
        assert not any(r.m.geom(i).name.startswith("table") for i in range(r.m.ngeom))
        assert not r.collisions

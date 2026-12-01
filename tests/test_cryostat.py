from __future__ import annotations

import logging

import pytest
from dbetto import AttrsDict
from pyg4ometry import geant4

from pygeomhades.cryostat import (
    make_cryostat,
    make_foil,
    make_holder,
    make_vacuum_cavity,
    make_wrap,
)
from pygeomhades.materials import HadesMaterialRegistry
from pygeomhades.solids import SAFETY_GAP_IN_MM


def registries():
    reg = geant4.Registry()
    return reg, HadesMaterialRegistry(reg)


def test_make_cavity():
    cryostat = AttrsDict(
        {
            "width_in_mm": 200,
            "side_thickness_in_mm": 1,
            "height_in_mm": 200,
            "top_thickness_in_mm": 1,
            "bottom_thickness_in_mm": 1,
        }
    )

    reg, mats = registries()
    lv = make_vacuum_cavity(cryostat, reg)
    assert isinstance(lv.solid, geant4.solid.Tubs)
    assert lv.solid.pRMax == 99
    assert lv.solid.pDz == 198

    lv = make_cryostat(cryostat, reg, mats)
    assert isinstance(lv.solid, geant4.solid.Tubs)
    assert lv.solid.pRMax == 100
    assert lv.solid.pDz == 200


def test_make_wrap(caplog):
    wrap = AttrsDict(
        {
            "outer": {
                "height_in_mm": 100,
                "radius_in_mm": 50,
            },
            "inner": {
                "height_in_mm": 99,
                "radius_in_mm": 49,
            },
        }
    )

    wrap_lv = make_wrap(wrap, 45, 120, *registries())

    assert isinstance(wrap_lv, geant4.LogicalVolume)
    assert max(wrap_lv.solid.pRMin) == 49
    assert max(wrap_lv.solid.pZpl) == 100

    assert "widening" not in caplog.text

    # a cup narrower than the crystal is widened to a safety gap around it
    with caplog.at_level(logging.WARNING):
        wrap_lv = make_wrap(wrap, 49.5, 120, *registries())
    assert max(wrap_lv.solid.pRMin) == pytest.approx(49.5 + SAFETY_GAP_IN_MM)
    assert "widening" in caplog.text

    # a cup longer than the space in the holder is cut at its open end
    wrap_lv = make_wrap(wrap, 45, 98.5, *registries())
    assert max(wrap_lv.solid.pZpl) == 98.5

    # without a closed end, the wrap is an open sleeve
    wrap.inner.height_in_mm = 100
    wrap_lv = make_wrap(wrap, 45, 98.5, *registries())
    assert isinstance(wrap_lv.solid, geant4.solid.Tubs)
    assert wrap_lv.solid.pRMin == 49
    assert wrap_lv.solid.pRMax == 50
    assert wrap_lv.solid.pDz == 98.5


@pytest.mark.parametrize(
    ("name", "material"),
    [("hpge_foil_mylar", "G4_MYLAR"), ("hpge_window_aluminium", "G4_Al")],
)
def test_make_foil(name: str, material: str):
    reg, _ = registries()
    foil_lv = make_foil(name, material, 0.025, 37.0, reg)

    assert foil_lv.name == name
    assert foil_lv.material.name == material
    assert foil_lv.solid.pRMax == 37.0
    assert foil_lv.solid.pDz == 0.025


def test_make_holder():
    holder = AttrsDict(
        {
            "cylinder": {
                "inner": {
                    "height_in_mm": 100,
                    "radius_in_mm": 100,
                },
                "outer": {
                    "height_in_mm": 104,
                    "radius_in_mm": 104,
                },
            },
            "bottom_cyl": {
                "inner": {
                    "height_in_mm": 110,
                    "radius_in_mm": 100,
                },
                "outer": {
                    "height_in_mm": 120,
                    "radius_in_mm": 104,
                },
            },
            "rings": {
                "position_top_ring_in_mm": 20,
                "position_bottom_ring_in_mm": 30,
                "radius_in_mm": 150,
                "height_in_mm": 10,
            },
            "edge": {
                "height_in_mm": 1000,
            },
        }
    )

    # test with bege
    lv = make_holder(holder, "bege", *registries())
    assert isinstance(lv, geant4.LogicalVolume)

    lv = make_holder(holder, "icpc", *registries())
    assert isinstance(lv, geant4.LogicalVolume)

    with pytest.raises(NotImplementedError):
        make_holder(holder, "coax", *registries())

    holder.pop("rings")  # remove rings for batch 6
    lv = make_holder(holder, "icpc", *registries())
    assert isinstance(lv, geant4.LogicalVolume)

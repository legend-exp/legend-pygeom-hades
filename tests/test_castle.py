from __future__ import annotations

import pytest
from pyg4ometry import geant4

from pygeomhades.castle import place_lead_castle
from pygeomhades.materials import HadesMaterialRegistry
from pygeomhades.metadata import PublicHadesMetadataProxy


def _build(design: str):
    castle = PublicHadesMetadataProxy().hardware.setup.lead_castle[design]
    reg = geant4.Registry()
    world = geant4.LogicalVolume(
        geant4.solid.Box("world", 5000, 5000, 5000, reg), "G4_AIR", "world", reg
    )
    place_lead_castle(castle, 0, world, reg, HadesMaterialRegistry(reg))
    return castle, reg.solidDict


@pytest.mark.parametrize("design", ["legend", "gerda"])
def test_inner_cavity_through_base(design: str):
    castle, solids = _build(design)
    assert float(solids["castle_lead_inner_cavity"].pZ) > castle.base.height_in_mm


def test_legend_castle():
    castle, solids = _build("legend")
    base = castle.base

    # the top block overlaps the base, so that the union is one piece
    top_z = float(solids["castle_lead_step2"].tra2[1][2])
    assert -top_z < (base.height_in_mm + castle.top.height_in_mm) / 2

    # the port box reaches into the inner cavity, in front of the base and
    # below it, while its top face is at the drawn port height
    port = solids["castle_lead_port"]
    _, port_y, port_z = (
        float(x) for x in solids["castle_lead_cavity_with_port"].tra2[1]
    )
    assert port_y - float(port.pY) / 2 < castle.inner_cavity.depth_in_mm / 2
    assert port_y + float(port.pY) / 2 > base.depth_in_mm / 2
    assert port_z + float(port.pZ) / 2 > base.height_in_mm / 2
    assert port_z - float(port.pZ) / 2 == pytest.approx(
        base.height_in_mm / 2 - castle.cavity.height_in_mm
    )

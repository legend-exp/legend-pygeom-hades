from __future__ import annotations

import logging

import numpy as np
import pytest
from dbetto import AttrsDict
from pyg4ometry import geant4, transformation

from pygeomhades.materials import HadesMaterialRegistry
from pygeomhades.metadata import (
    PublicHadesMetadataProxy,
    parse_measurement,
)
from pygeomhades.solids import SAFETY_GAP_IN_MM
from pygeomhades.sources import (
    make_lateral_holder,
    make_th_plates,
    make_top_holder,
    place_source,
    scanning_axis_in_mm,
    source_xyz,
    top_holder_height,
    top_stack,
)

HARDWARE = PublicHadesMetadataProxy().hardware


def test_make_th_plates():
    plates = AttrsDict(
        {"height_in_mm": 10.0, "width_in_mm": 50.0, "cavity_width_in_mm": 5.0}
    )

    reg = geant4.Registry()
    th_plates_lv = make_th_plates(plates, reg, HadesMaterialRegistry(reg))

    assert isinstance(th_plates_lv, geant4.LogicalVolume)


def test_source_xyz():
    pos = AttrsDict({"phi_in_deg": 0.0, "r_in_mm": 0.0, "z_in_mm": 38.0})
    assert source_xyz(pos) == (0.0, 0.0, 38.0)

    # arm position before the cryostat axis: opposite side
    pos = AttrsDict({"phi_in_deg": 0.0, "r_in_mm": 46.0, "z_in_mm": 5.0})
    x, y, z = source_xyz(pos, axis_in_mm=66.0)
    assert x == pytest.approx(-20)
    assert y == pytest.approx(0)
    assert z == 5.0

    pos = AttrsDict({"phi_in_deg": 90.0, "r_in_mm": 86.0, "z_in_mm": 5.0})
    x, y, _ = source_xyz(pos, axis_in_mm=66.0)
    assert x == pytest.approx(0)
    assert y == pytest.approx(-20)


def _hardware(runs: dict) -> AttrsDict:
    """Hardware metadata of detector V07302A with the given am_HS1_top_dlt runs."""
    return AttrsDict(
        {
            "setup": {"table_exceptions": {}},
            "configuration": {
                "V07302A": {
                    "c1": {
                        "am_HS1_top_dlt": {
                            f"run{i:04d}": {
                                "detector": "V07302A",
                                "measurement": "am_HS1_top_dlt",
                                "daq_settings": {"flashcam": {"card_interface": card}},
                                "source_position": {"r_in_mm": r},
                            }
                            for i, (card, r) in enumerate(runs)
                        }
                    }
                }
            },
        }
    )


@pytest.mark.parametrize(
    ("runs", "axis"),
    [
        ([("efb3", 46.0), ("efb3", 86.0), ("efb3", 66.0)], 66.0),
        ([("efb3", 40.0), ("efb3", 62.5), ("efb3", 84.0), ("efb3", 62.5)], 62.5),
        ([("efb3", 57.5), ("efb3", 77.0)], 57.5),
        # static table runs: r is the distance from the axis
        ([("efb1", 0.0), ("efb1", 0.0), ("efb3", 44.0)], 44.0),
        ([("efb1", 0.0), ("efb1", 20.0)], 66.0),
        ([], 66.0),
    ],
)
def test_scanning_axis_in_mm(runs, axis):
    assert scanning_axis_in_mm(_hardware(runs), "V07302A", "c1") == axis


def test_scanning_axis_in_mm_missing():
    hardware = _hardware([("efb3", 50.0), ("efb3", 70.0), ("efb3", 90.0)])
    assert scanning_axis_in_mm(hardware, "V07302A", "c2") == 66.0
    assert scanning_axis_in_mm(hardware, "V07302A", None) == 66.0
    assert scanning_axis_in_mm(hardware, "V99999A", "c1") == 66.0
    assert scanning_axis_in_mm(AttrsDict({"setup": {}}), "V07302A", "c1") == 66.0


def _active_position(lv, rotation, position):
    for pv in lv.daughterVolumes:
        pv_position = rotation @ np.array(pv.position.eval()) + position
        if pv.name == "source_active":
            return pv_position
        # GDML rotations rotate the frame: the daughter is turned by the inverse
        pv_rotation = rotation @ np.linalg.inv(
            transformation.tbxyz2matrix(pv.rotation.eval())
        )
        found = _active_position(pv.logicalVolume, pv_rotation, pv_position)
        if found is not None:
            return found
    return None


def _place_source(
    source_type: str,
    z: float,
    stack: AttrsDict | None = None,
    position: str = "top",
    r: float = 0.0,
    phi: float = 0.0,
    **kwargs,
) -> np.ndarray:
    reg = geant4.Registry()
    world = geant4.LogicalVolume(
        geant4.solid.Box("world", 2000, 2000, 2000, reg), "G4_AIR", "world", reg
    )
    pos = AttrsDict({"phi_in_deg": phi, "r_in_mm": r, "z_in_mm": z})
    place_source(
        HARDWARE,
        source_type,
        position,
        pos,
        world,
        reg,
        HadesMaterialRegistry(reg),
        stack=stack,
        **kwargs,
    )
    return _active_position(world, np.eye(3), np.zeros(3))


@pytest.mark.parametrize(
    ("measurement", "z", "pieces"),
    [
        ("ba_HS4_top_dlt", 81.0, ["top_pl0", "top_pl1"]),
        ("ba_HS4_top_dlt", 198.0, ["top_pl0", "top_pl4"]),
        ("co_HS5_top_dlt", 38.0, ["top_pl0"]),
        ("co_HS5_top_dlt", 198.0, ["top_pl0", "top_pl4"]),
        ("co_HS5_top_hvs", 81.0, ["top_pl0", "top_pl1"]),
        ("am_HS6_top_dlt", 19.8, ["top_pl0", "top_pl4"]),
    ],
)
def test_top_stack(measurement: str, z: float, pieces: list[str]):
    source_type = parse_measurement(measurement).source
    stack = top_stack(HARDWARE.source_holders, measurement, source_type, z)
    assert list(stack["pieces"]) == pieces


def test_top_stack_not_listed(caplog):
    stack = top_stack(HARDWARE.source_holders, "th_HS2_top_new", "th_HS2", 41.0)
    assert list(stack["pieces"]) == ["top_pl0"]
    assert "no source holder stack" in caplog.text
    assert top_stack(HARDWARE.source_holders, "am_HS1_top_dlt", "am_HS1", 10.0) is None


# expected heights from the drawn pieces: PL0 top at 38 mm, PL1 adds 40.1 mm,
# PL4 160 mm, the plate lip 2 mm, the pocket is 3 mm deep; Co/Ba centred in
# their 3 mm ring, Th 3.5 mm above the copper base on the plate top, Am-HS6 in
# a 2.02 mm pocket of a plate without lip
@pytest.mark.parametrize(
    ("measurement", "z", "height"),
    [
        ("co_HS5_top_hvs", 38.0, 38.5),
        ("th_HS2_top_psa", 38.0, 43.5),
        ("th_HS2_top_psa", 78.0, 83.6),
        ("ba_HS4_top_dlt", 81.0, 78.6),
        ("ba_HS4_top_dlt", 198.0, 198.5),
        ("am_HS6_top_dlt", 198.0, 197.0),
    ],
)
def test_top_source_height(measurement: str, z: float, height: float):
    source_type = parse_measurement(measurement).source
    stack = top_stack(HARDWARE.source_holders, measurement, source_type, z)
    # the active part, placed through its capsule, holder or envelope, is on the
    # cryostat axis at that height (z points down from the cryostat top)
    active = _place_source(source_type, z, stack)
    assert active == pytest.approx([0, 0, -height], abs=0.02)


def test_top_source_height_warning(caplog):
    stack = top_stack(HARDWARE.source_holders, "co_HS5_top_hvs", "co_HS5", 38.0)
    with caplog.at_level(logging.WARNING):
        _place_source("co_HS5", 46.0, stack)
    assert "z_in_mm is 46.0 mm" in caplog.text


def test_top_source_off_axis(caplog):
    stack = top_stack(HARDWARE.source_holders, "th_HS2_top_psa", "th_HS2", 38.0)
    with caplog.at_level(logging.WARNING):
        active = _place_source("th_HS2", 38.0, stack, r=45.0, phi=30.0)
    assert active == pytest.approx([0, 0, -43.5], abs=0.02)
    assert "r_in_mm is 45.0 mm" in caplog.text


def test_lateral_th_source_position():
    # the ring fixes the distance from the axis: r and phi do not move the source
    on_axis = _place_source("th_HS2", 60.0, position="lat")
    assert on_axis[0] == pytest.approx(0)
    assert on_axis[2] == pytest.approx(60.0)
    assert on_axis[1] > HARDWARE.source_holders.lat.inner_width_in_mm / 2
    off_axis = _place_source("th_HS2", 60.0, position="lat", r=29.0, phi=45.0)
    assert off_axis == pytest.approx(on_axis)


R_LARGE = 114.3 / 2


def test_top_stack_on_endcap():
    # the "4-1" extension, built as PL1, stands on the endcap top in place of PL0
    holders = HARDWARE.source_holders
    stack = top_stack(holders, "th_HS2_top_psa", "th_HS2", 53.0, base="top_pl1")
    assert list(stack["pieces"]) == ["top_pl1"]
    height = top_holder_height(holders, stack)
    assert height == pytest.approx(holders.top_pl1.height_in_mm + 2, abs=0.01)
    # Th 3.5 mm above the copper base, which rests on the plate top
    active = _place_source("th_HS2", 53.0, stack, endcap_radius_in_mm=R_LARGE)
    assert active == pytest.approx([0, 0, -(height + 3.5)], abs=0.02)


@pytest.mark.parametrize(
    ("base", "radius"),
    [("top_pl0", 101.6 / 2), ("top_pl0", R_LARGE), ("top_pl1", R_LARGE)],
)
def test_top_holder_clears_endcap(base: str, radius: float):
    holders = HARDWARE.source_holders
    stack = top_stack(holders, "co_HS5_top_hvs", "co_HS5", 38.0, base=base)
    reg = geant4.Registry()
    solid = make_top_holder(
        holders, stack, reg, HadesMaterialRegistry(reg), endcap_radius=radius
    ).solid
    # z points down from the plate top; the endcap top is at the stack height
    endcap_top = top_holder_height(holders, stack)
    assert max(solid.pZpl) > endcap_top - 2 * SAFETY_GAP_IN_MM
    for z, r_min in zip(solid.pZpl, solid.pRMin, strict=True):
        if z > endcap_top:
            assert r_min > radius


def test_lateral_ring_large_endcap():
    lat = HARDWARE.source_holders.lat
    reg = geant4.Registry()
    ring = make_lateral_holder(lat, reg, HadesMaterialRegistry(reg), R_LARGE).solid
    assert ring.obj1.pRMin == pytest.approx(R_LARGE + SAFETY_GAP_IN_MM)
    assert ring.obj1.pRMax == lat.outer_width_in_mm / 2


def test_lateral_th_makeshift(caplog):
    reg = geant4.Registry()
    world = geant4.LogicalVolume(
        geant4.solid.Box("world", 2000, 2000, 2000, reg), "G4_AIR", "world", reg
    )
    pos = AttrsDict({"phi_in_deg": 0.0, "r_in_mm": 4.0, "z_in_mm": 52.0})
    with caplog.at_level(logging.WARNING):
        place_source(
            HARDWARE,
            "th_HS2",
            "lat",
            pos,
            world,
            reg,
            HadesMaterialRegistry(reg),
            endcap_radius_in_mm=R_LARGE,
            lateral_holder="makeshift",
        )
    assert "makeshift" in caplog.text
    assert "source_holder_pmma" not in reg.physicalVolumeDict
    # the wide end of the copper holder is 4 mm from the endcap
    th = HARDWARE.sources.th_HS2
    active = _active_position(world, np.eye(3), np.zeros(3))
    distance = 4.0 + th.capsule.height_in_mm / 2 + th.offset_height_in_mm.lat
    assert active == pytest.approx([0, R_LARGE + distance, 52.0], abs=0.01)

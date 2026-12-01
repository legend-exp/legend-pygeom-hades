from __future__ import annotations

import os

import numpy as np
import pygeomtools
import pytest
from dbetto import AttrsDict
from legendmeta import HadesMetadata
from pyg4ometry import geant4, transformation

from pygeomhades.core import construct
from pygeomhades.metadata import PublicHadesMetadataProxy
from pygeomhades.solids import SAFETY_GAP_IN_MM

public_geom = os.getenv("LEGEND_METADATA", "") == ""


def test_import():
    import pygeomhades  # noqa: F401


@pytest.mark.parametrize(
    ("config", "assert_copper_plate"),
    [
        (
            AttrsDict(
                {
                    "detector": "B00000B",
                    "campaign": "c1",
                    "measurement": "am_HS6_top_dlt",
                    "daq_settings": {"flashcam": {"card_interface": "efb1"}},
                }
            ),
            False,
        ),
        (
            AttrsDict(
                {
                    "detector": "V02160B",
                    "campaign": "c1",
                    "measurement": "am_HS6_top_dlt",
                    "run_start_time": "191023T154500",
                    "daq_settings": {"flashcam": {"card_interface": "efb2"}},
                }
            ),
            True,
        ),
        (
            AttrsDict(
                {
                    "detector": "V02160B",
                    "campaign": "c1",
                    "measurement": "am_HS6_top_dlt",
                    "run_start_time": "200826T092000",
                    "daq_settings": {"flashcam": {"card_interface": "efb2"}},
                }
            ),
            False,
        ),
        *[
            (
                AttrsDict(
                    {
                        "detector": "V07302A",
                        "campaign": "c1",
                        "measurement": meas,
                        "daq_settings": {
                            "flashcam": {
                                "card_interface": "efb3"
                                if meas.startswith("am_HS1")
                                else "efb2"
                            }
                        },
                        "source_position": AttrsDict(
                            {"phi_in_deg": 0.0, "r_in_mm": 0.0, "z_in_mm": 38.0}
                        ),
                    }
                ),
                False,
            )
            for meas in [
                "am_HS1_top_dlt",
                "th_HS2_top_dlt",
                "ba_HS4_top_dlt",
                "co_HS5_top_dlt",
                "am_HS6_top_dlt",
            ]
        ],
        *[
            (
                AttrsDict(
                    {
                        "detector": "V07302A",
                        "campaign": "c1",
                        "measurement": meas,
                        "daq_settings": {
                            "flashcam": {
                                "card_interface": "efb3"
                                if meas.startswith("am_HS1")
                                else "efb2"
                            }
                        },
                        "source_position": AttrsDict(
                            {"phi_in_deg": 0.0, "r_in_mm": 30, "z_in_mm": 60.0}
                        ),
                    }
                ),
                False,
            )
            for meas in ["am_HS1_lat_dlt", "th_HS2_lat_psa"]
        ],
        *[
            (
                AttrsDict(
                    {
                        "detector": "V02160A",
                        "run": run,
                        "run_start_time": start,
                        "measurement": "th_HS2_lat_psa",
                        "daq_settings": {"flashcam": {"card_interface": card}},
                        "source_position": AttrsDict(
                            {"phi_in_deg": 0.0, "r_in_mm": 30, "z_in_mm": 60.0}
                        ),
                    }
                ),
                table2,
            )
            for run, start, card, table2 in [
                ("run0001", "191023T091515", "efb1", False),
                ("run0003", "191105T103952", "efb2", True),
            ]
        ],
    ],
    ids=[
        "bege_efb1_am_HS6_top_dlt",
        "table2_2019_gerda_castle",
        "table2_2020_legend_castle",
        "source_am_HS1_top_dlt",
        "source_th_HS2_top_dlt",
        "source_ba_HS4_top_dlt",
        "source_co_HS5_top_dlt",
        "source_am_HS6_top_dlt",
        "lateral_am_HS1_lat_dlt",
        "lateral_th_HS2_lat_psa",
        "table1_run",
        "table2_run",
    ],
)
def test_construct(config: AttrsDict, assert_copper_plate: bool):
    reg = construct(config, public_geometry=public_geom)

    assert isinstance(reg, geant4.Registry)
    pygeomtools.geometry.check_registry_sanity(reg, reg)

    pvs = reg.physicalVolumeDict
    assert pvs["cryostat_vacuum"].motherVolume.name == "cryostat_wall_aluminium"

    if assert_copper_plate:
        assert pvs["castle_plate_copper"].motherVolume.name == "lab_air"


@pytest.mark.parametrize(
    "det",
    (
        PublicHadesMetadataProxy() if public_geom else HadesMetadata()
    ).hardware.cryostat.keys(),
)
def test_construct_am_hs6_top_dlt(det: str):
    # skip the special detectors
    if det in ["V02162B", "V02160A", "V07646A", "V06649A"] and public_geom:
        pytest.skip("public geometry: special detector not available")

    pos = AttrsDict({"phi_in_deg": 0.0, "r_in_mm": 0.0, "z_in_mm": 38.0})
    reg = construct(
        AttrsDict(
            {
                "detector": det,
                "campaign": "c1",
                "measurement": "am_HS6_top_dlt",
                "daq_settings": {"flashcam": {"card_interface": "efb2"}},
                "source_position": pos,
            }
        ),
        public_geometry=public_geom,
    )
    assert isinstance(reg, geant4.Registry)
    pygeomtools.geometry.check_registry_sanity(reg, reg)


@pytest.mark.parametrize(
    ("detector", "card", "castle"),
    [
        ("V07302A", "efb1", True),  # am_HS1 on a static table (as in 2021)
        ("V07302A", "efb3", False),  # scanning table
        ("V02160B", "efb1", False),  # listed in hardware/setup/table_exceptions
    ],
)
def test_table_from_card(detector: str, card: str, castle: bool):
    config = AttrsDict(
        {
            "detector": detector,
            "measurement": "am_HS1_top_ssh",
            "daq_settings": {"flashcam": {"card_interface": card}},
        }
    )
    reg = construct(config, public_geometry=public_geom)
    assert ("castle_lead" in reg.physicalVolumeDict) == castle


@pytest.mark.parametrize(
    ("card", "castle"),
    [("efb1", True), ("efb3", False)],
)
def test_bkg(card: str, castle: bool):
    config = AttrsDict(
        {
            "detector": "V07302A",
            "measurement": "bkg",
            "daq_settings": {"flashcam": {"card_interface": card}},
        }
    )
    reg = construct(config, public_geometry=public_geom)
    assert "source_active" not in reg.physicalVolumeDict
    assert ("castle_lead" in reg.physicalVolumeDict) == castle


@pytest.mark.parametrize("measurement", ["k_HS7_top_bnn", "pulser_HS8_top_pz"])
def test_undescribed_source(measurement: str, caplog):
    config = AttrsDict(
        {
            "detector": "V07302A",
            "measurement": measurement,
            "daq_settings": {"flashcam": {"card_interface": "efb1"}},
            "source_position": {"phi_in_deg": 0.0, "r_in_mm": 0.0, "z_in_mm": 0.0},
        }
    )
    reg = construct(config, public_geometry=public_geom)
    assert "not described" in caplog.text
    assert "source_active" not in reg.physicalVolumeDict
    assert "castle_lead" in reg.physicalVolumeDict


@pytest.mark.parametrize(
    ("extra", "castle"),
    [
        ({}, True),
        ({"daq_settings": {"flashcam": {"card_interface": "efb3"}}}, False),
    ],
)
def test_run_key(private_meta, extra: dict, castle: bool):
    config = AttrsDict({"run_key": "V13049A-c1-th_HS2_top_psa-run0002", **extra})
    reg = construct(config)
    assert "source_active" in reg.physicalVolumeDict
    assert ("castle_lead" in reg.physicalVolumeDict) == castle


@pytest.mark.parametrize(
    ("run_key", "error"),
    [
        ("V13049A-c1-th_HS2_top_psa", "<detector>-<campaign>-<measurement>-<run>"),
        ("V13049A-c1-th_HS2_top_psa-run0003", "run run0003 not found"),
        ("V0-c1-th_HS2_top_psa-run0001", "detector V0 not found"),
    ],
)
def test_run_key_errors(private_meta, run_key: str, error: str):
    with pytest.raises(ValueError, match=error):
        construct(AttrsDict({"run_key": run_key}))


def test_run_key_public_geometry():
    with pytest.raises(ValueError, match="private hades-metadata"):
        construct(
            AttrsDict({"run_key": "V13049A-c1-th_HS2_top_psa-run0001"}),
            public_geometry=True,
        )


@pytest.mark.parametrize(
    ("card", "x"),
    [
        ("efb1", 20.0),  # static table: r is the distance from the cryostat axis
        ("efb3", -46.0),  # scanning table: r is the arm position, axis at 66 mm
    ],
)
def test_am_hs1_top_source_x(card: str, x: float):
    config = AttrsDict(
        {
            "detector": "V07302A",
            "campaign": "c1",
            "measurement": "am_HS1_top_dlt",
            "daq_settings": {"flashcam": {"card_interface": card}},
            "source_position": {"phi_in_deg": 0.0, "r_in_mm": 20.0, "z_in_mm": 5.0},
        }
    )
    reg = construct(config, public_geometry=public_geom)
    pos = reg.physicalVolumeDict["source_collimator_copper"].position.eval()
    assert pos[0] == pytest.approx(x)
    assert pos[1] == pytest.approx(0)


def test_am_hs1_lateral_scan():
    config = AttrsDict(
        {
            "detector": "V02160B",
            "campaign": "c1",
            "measurement": "am_HS1_lat_dlt",
            "daq_settings": {"flashcam": {"card_interface": "efb3"}},
            "source_position": {"phi_in_deg": 0.0, "r_in_mm": 4.0, "z_in_mm": 225.0},
        }
    )
    reg = construct(config, public_geometry=public_geom)
    pvs = reg.physicalVolumeDict
    collimator = pvs["source_collimator_copper"]
    x, y, z = collimator.position.eval()

    meta = (PublicHadesMetadataProxy() if public_geom else HadesMetadata()).hardware
    cryostat = meta.cryostat["V02160B"]
    height = collimator.logicalVolume.solid.pZ

    # the beam of the collimator points to the cryostat axis (-y)
    assert collimator.rotation.eval()[0] == pytest.approx(np.pi / 2)
    assert x == pytest.approx(0)
    face = y - height / 2
    assert face == pytest.approx(cryostat.cryostat.width_in_mm / 2 + 4, abs=1e-3)

    # 2 mm above the crystal front face of V02160B (HADES elog 26)
    assert z == pytest.approx(5.0)
    if not public_geom:
        assert cryostat.detector.position_in_mm - z == pytest.approx(2.0)

    # larger z moves the source down
    config.source_position.z_in_mm = 235.0
    reg = construct(config, public_geometry=public_geom)
    z_down = reg.physicalVolumeDict["source_collimator_copper"].position.eval()[2]
    assert z_down == pytest.approx(z + 10)


@pytest.mark.parametrize(
    ("detector", "layers"),
    [
        ("B00000B", ["hpge_foil_mylar"]),
        ("V02160B", []),
        ("V06643A", ["hpge_window_mylar", "hpge_window_aluminium"]),
    ],
)
def test_front_layers(detector: str, layers: list[str]):
    if detector == "V06643A" and public_geom:
        pytest.skip("public geometry: no Ortec capsule in the dummy metadata")

    reg = construct(
        AttrsDict(
            {
                "detector": detector,
                "campaign": "c1",
                "measurement": "am_HS6_top_dlt",
                "daq_settings": {"flashcam": {"card_interface": "efb2"}},
            }
        ),
        public_geometry=public_geom,
    )
    pvs = reg.physicalVolumeDict
    found = [n for n in pvs if n.startswith(("hpge_foil", "hpge_window"))]
    assert sorted(found) == sorted(layers)

    meta = (PublicHadesMetadataProxy() if public_geom else HadesMetadata()).hardware
    cryostat = meta.cryostat[detector].cryostat
    cavity = reg.logicalVolumeDict["cryostat_vacuum"].solid
    cavity_centre = cryostat.top_thickness_in_mm + cavity.pDz / 2

    # from the crystal front face towards the cryostat top: the foils, then the
    # end of the wrap, each 1 um above the previous surface (z grows downwards)
    surface = meta.cryostat[detector].detector.position_in_mm - cavity_centre
    for name in layers:
        half = pvs[name].logicalVolume.solid.pDz / 2
        z = pvs[name].position.eval()[2]
        assert z + half == pytest.approx(surface - SAFETY_GAP_IN_MM)
        surface = z - half

    wrap = pvs["hpge_wrap_hdpe"]
    wrap_solid = wrap.logicalVolume.solid
    if isinstance(wrap_solid, geant4.solid.Tubs):
        wrap_end = wrap.position.eval()[2] - wrap_solid.pDz / 2
    else:
        wrap_end = wrap.position.eval()[2] + wrap_solid.pZpl[1]
    assert wrap_end == pytest.approx(surface - SAFETY_GAP_IN_MM)


@pytest.mark.skipif(public_geom, reason="needs the private hades-metadata")
@pytest.mark.parametrize(
    ("run_key", "plate_top"),
    [
        # Aug 2021: the pieces stand on the endcap top, "4-1" (built as PL1) as base
        ("V08682A-c1-th_HS2_top_psa-run0001", 50.1),
        # exception: the only new PL0 was on another detector (HADES elog 248)
        ("V09724A-c1-co_HS5_top_hvs-run0001", 50.1),
        # from Dec 2021: the new wide PL0, at the standard height
        ("V09374A-c1-th_HS2_top_psa-run0001", 40.0),
        ("V14673A-c1-th_HS2_top_psa-run0001", 40.0),
    ],
)
def test_large_endcap_top_holder(run_key: str, plate_top: float, caplog):
    reg = construct(AttrsDict({"run_key": run_key}))
    assert "building approximate ones" in caplog.text
    holder = reg.physicalVolumeDict["source_holder_pmma"]
    assert -holder.position.eval()[2] == pytest.approx(plate_top, abs=0.01)


@pytest.mark.skipif(public_geom, reason="needs the private hades-metadata")
@pytest.mark.parametrize(
    ("run_key", "ring"),
    [
        ("V08682A-c1-th_HS2_lat_psa-run0001", False),
        ("V14673A-c1-th_HS2_lat_psa-run0001", True),
    ],
)
def test_large_endcap_lateral_holder(run_key: str, ring: bool):
    reg = construct(AttrsDict({"run_key": run_key}))
    assert ("source_holder_pmma" in reg.physicalVolumeDict) == ring
    assert "source_active" in reg.physicalVolumeDict


@pytest.mark.parametrize("detector", ["B00000B", "V02160B"])
def test_origin_at_p_plus(detector: str):
    reg = construct(
        AttrsDict(
            {
                "detector": detector,
                "campaign": "c1",
                "measurement": "am_HS6_top_dlt",
                "daq_settings": {"flashcam": {"card_interface": "efb2"}},
            }
        ),
        public_geometry=public_geom,
    )
    pvs = reg.physicalVolumeDict

    # compose the placements from the world down to the crystal. GDML rotations
    # rotate the frame: the daughter is turned by the inverse
    rotation, position = np.eye(3), np.zeros(3)
    for name in ["lab_air", "cryostat_wall_aluminium", "cryostat_vacuum", detector]:
        position = rotation @ np.array(pvs[name].position.eval()) + position
        rotation = rotation @ np.linalg.inv(
            transformation.tbxyz2matrix(pvs[name].rotation.eval())
        )

    assert position == pytest.approx(np.zeros(3), abs=1e-9)
    assert rotation == pytest.approx(np.eye(3), abs=1e-9)

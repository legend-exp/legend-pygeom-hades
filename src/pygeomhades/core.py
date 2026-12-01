from __future__ import annotations

import contextlib
import logging
from datetime import UTC, datetime

import numpy as np
import pygeomtools
from dbetto import AttrsDict
from git import GitCommandError
from legendmeta import HadesMetadata, LegendMetadata
from pyg4ometry import geant4
from pygeomhpges import make_hpge

from . import colors, plot
from .castle import make_bottom_plate, place_lead_castle
from .cryostat import (
    make_cryostat,
    make_foil,
    make_holder,
    make_vacuum_cavity,
    make_wrap,
)
from .materials import HadesMaterialRegistry
from .metadata import (
    PublicHadesMetadataProxy,
    PublicLegendMetadataProxy,
    measurement_table,
    merge_configs,
    parse_measurement,
    select_run,
)
from .plot import get_profile
from .solids import SAFETY_GAP_IN_MM, place
from .sources import place_source, scanning_axis_in_mm, top_stack

log = logging.getLogger(__name__)


def construct(
    config: AttrsDict,
    public_geometry: bool = False,
    plot_profiles: bool = False,
) -> geant4.Registry:
    """Construct the HADES geometry of one run.

    Returns the registry containing the world volume. The format of `config` is
    described in :doc:`/configuration`.

    Parameters
    ----------
    config
        configuration of the run: the fields of a run configuration of
        hades-metadata (``hardware/configuration``), or a ``run_key``
        (``<detector>-<campaign>-<measurement>-<run>``) whose fields are replaced
        by the other keys of `config`.
    public_geometry
        if true, build the dummy geometry from the metadata shipped with this
        package. Not possible with ``run_key``.
    plot_profiles
        if true, plot the r-z profiles of the volumes in the cryostat with
        matplotlib.
    """

    lmeta = None
    hmeta = None
    if not public_geometry:
        with contextlib.suppress(GitCommandError):
            lmeta = LegendMetadata(lazy=True)
            hmeta = HadesMetadata(lazy=True)

    # require user action to construct a testdata-only geometry (i.e. to avoid
    # accidental creation of "wrong" geometries by LEGEND members).
    if lmeta is None and not public_geometry:
        msg = "cannot construct geometry from public testdata only, if not explicitly instructed"
        raise RuntimeError(msg)

    if lmeta is None:
        log.warning("CONSTRUCTING GEOMETRY FROM PUBLIC DATA ONLY")
        lmeta = PublicLegendMetadataProxy()
        hmeta = PublicHadesMetadataProxy()

    if "run_key" in config:
        if public_geometry:
            msg = "run_key needs the private hades-metadata, it does not work with the public geometry"
            raise ValueError(msg)
        keys = config.run_key.split("-")
        if len(keys) != 4:
            msg = f"run_key {config.run_key!r} is not in the format <detector>-<campaign>-<measurement>-<run>"
            raise ValueError(msg)
        overrides = {k: v for k, v in config.items() if k != "run_key"}
        config = AttrsDict(select_run(hmeta.__path__, *keys) | overrides)

    profiles = {}
    hpge_name = config.detector
    source_position = config.get("source_position")
    # the setup at the start of the run, or the current one
    date = (
        f"20{config.run_start_time}Z"
        if "run_start_time" in config
        else datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    )

    measurement = parse_measurement(config.measurement)
    position = measurement.position
    source_type = measurement.source

    hpge = merge_configs(
        lmeta.hardware.detectors.germanium.diodes[hpge_name],
        hmeta.hardware.cryostat[hpge_name],
    )
    cryostat = hpge.hades.cryostat

    reg = geant4.Registry()
    mats = HadesMaterialRegistry(reg)

    # Create the world volume
    world = geant4.solid.Box("world", 20, 20, 20, reg, "m")
    world_lv = geant4.LogicalVolume(world, "G4_Galactic", "world", reg)
    reg.setWorld(world_lv)

    # in the lab, z is the depth below the cryostat top
    lab = geant4.solid.Box("lab_air", 18, 18, 18, reg, "m")
    lab_lv = geant4.LogicalVolume(lab, "G4_AIR", "lab_air", reg)

    # the cryostat is a full aluminium cylinder, its walls are the part around
    # the vacuum cavity. Its top is at z = 0 in the lab.
    cryostat_lv = make_cryostat(cryostat, reg, mats)
    cryostat_centre = cryostat.height_in_mm / 2
    place(cryostat_lv, lab_lv, reg, z=cryostat_centre)
    profiles["cryo"] = get_profile(cryostat_lv.solid) | {"offset": cryostat_centre}

    # the vacuum cavity starts below the top wall of the cryostat. A depth
    # below the cryostat top minus cavity_centre is a z in the cavity.
    cavity_lv = make_vacuum_cavity(cryostat, reg)
    cavity_centre = cryostat.top_thickness_in_mm + cavity_lv.solid.pDz / 2
    place(cavity_lv, cryostat_lv, reg, z=cavity_centre - cryostat_centre)
    profiles["cavity"] = get_profile(cavity_lv.solid) | {"offset": cavity_centre}

    # the foils on the crystal front face, from the crystal outwards: the Mylar
    # foil of the BEGe cryostats and the window of the Ortec capsules (Mylar,
    # then aluminium towards the cryostat top, as listed in the datasheets).
    # They have the radius of the crystal. front is the depth of the surface
    # that the wrap rests on.
    layers = []
    if "foil" in hpge.hades:
        layers.append(("hpge_foil_mylar", "G4_MYLAR", hpge.hades.foil.thickness_in_mm))
    if "window" in hpge.hades:
        window = hpge.hades.window
        layers += [
            ("hpge_window_mylar", "G4_MYLAR", window.mylar_thickness_in_mm),
            ("hpge_window_aluminium", "G4_Al", window.aluminium_thickness_in_mm),
        ]

    front = hpge.hades.detector.position_in_mm
    for name, material, thickness in layers:
        front -= thickness + SAFETY_GAP_IN_MM
        foil_lv = make_foil(name, material, thickness, hpge.geometry.radius_in_mm, reg)
        place(foil_lv, cavity_lv, reg, z=front + thickness / 2 - cavity_centre)

    # construct the wrap. As in the vendor assembly drawings, its closed end
    # rests on the crystal front face, or on the foils (up to a safety gap). An
    # open sleeve starts at the same depth. A wrap longer than the space down
    # to the inner bottom of the holder is cut at its open end.
    wrap = hpge.hades.wrap.geometry
    holder = hpge.hades.holder
    wrap_top = (
        front - (wrap.outer.height_in_mm - wrap.inner.height_in_mm) - SAFETY_GAP_IN_MM
    )
    holder_bottom = holder.position_in_mm + holder.geometry.cylinder.inner.height_in_mm
    wrap_lv = make_wrap(
        wrap,
        hpge.geometry.radius_in_mm,
        holder_bottom - wrap_top - SAFETY_GAP_IN_MM,
        reg,
        mats,
    )

    # the sleeve (a tube) is centred on its origin, the cup starts at it
    z = wrap_top - cavity_centre
    if isinstance(wrap_lv.solid, geant4.solid.Tubs):
        z += wrap_lv.solid.pDz / 2
    place(wrap_lv, cavity_lv, reg, z=z)

    profiles["wrap"] = get_profile(wrap_lv.solid) | {"offset": z + cavity_centre}

    # construct the holder
    holder_lv = make_holder(holder.geometry, hpge.type, reg, mats)

    z = holder.position_in_mm - cavity_centre
    place(holder_lv, cavity_lv, reg, z=z)

    profiles["holder"] = get_profile(holder_lv.solid) | {"offset": z + cavity_centre}

    # construct the hpge, for now do not allow cylindrical asymmetry
    detector_lv = make_hpge(hpge, registry=reg, allow_cylindrical_asymmetry=False)

    # an extra offset is needed to account for the different reference point
    # this is the top of the crystal for the holder and wrap, but it's the p+
    # contact for the detector
    extra_offset = max(detector_lv.get_profile()[1])
    z = hpge.hades.detector.position_in_mm - cavity_centre + extra_offset

    # we need to flip the detector axes when placing it in the cryostat
    pv = place(detector_lv, cavity_lv, reg, z=z, rotation=(0, np.pi, 0))

    profiles["detector"] = get_profile(detector_lv.solid, flip=True) | {
        "offset": z + cavity_centre
    }

    # the world origin is the centre of the bottom (p+ side) face. The 180 deg
    # rotations of the lab and of the detector cancel
    place(lab_lv, world_lv, reg, z=z + cavity_centre, rotation=(0, np.pi, 0))

    # register the detector info for remage
    pv.set_pygeom_active_detector(
        pygeomtools.RemageDetectorInfo(
            "germanium",
            1,  # detector id in remage.
            hpge,
        )
    )

    setup = hmeta.hardware.setup
    table = measurement_table(setup, config)

    source_described = True
    if source_position is not None:
        try:
            hmeta.hardware.sources[source_type]
        except (FileNotFoundError, KeyError):
            source_described = False
            log.warning(
                "source %s is not described in hardware/sources, building the geometry without it",
                source_type,
            )

    if source_position is not None and source_described:
        # on the scanning table, r of top scans is the position of the arm
        axis_in_mm = 0.0
        lateral_scan = None
        if table == "scanning" and position == "top":
            axis_in_mm = scanning_axis_in_mm(
                hmeta.hardware, hpge_name, config.get("campaign")
            )
        elif table == "scanning":
            # z of lateral scans is the arm position. HADES elog 26 (V02160B):
            # z = 225 mm puts the source 2 mm above the crystal, which is 7 mm
            # below the cryostat top, so the source is 5 mm below the top. The
            # same arm offset is assumed for all detectors (not validated)
            lateral_scan = AttrsDict(
                {
                    "endcap_radius_in_mm": cryostat.width_in_mm / 2,
                    "arm_offset_in_mm": 220.0,
                }
            )
            msg = (
                "placement of lateral scans on the scanning table: the depth of "
                "the source below the cryostat top is z - 220 mm, calibrated "
                "only on V02160B (HADES elog 26) and not validated for other "
                "detectors"
            )
            log.warning(msg)

        # the holders used on the cryostats wider than the standard holders
        # depend on the date, their dimensions are not documented
        holders = hmeta.hardware.source_holders
        large = AttrsDict({"top_base": "wide_pl0", "lateral": "ring"})
        if cryostat.width_in_mm > holders.top_pl0.recess_width_in_mm:
            large = AttrsDict(
                holders.large_endcap.on(date)
                | holders.large_endcap_exceptions.get(hpge_name, {}).get(
                    config.measurement, {}
                )
            )
            log.warning(
                "the source holders of the %s mm cryostat are not documented "
                "(hades-metadata#10), building approximate ones: top base %s, "
                "lateral holder %s",
                cryostat.width_in_mm,
                large.top_base,
                large.lateral,
            )

        # the top sources other than am_HS1 sit on a stack of holder pieces. The
        # "4-1" extension is built as PL1, whose dimensions are documented
        stack = None
        if position == "top":
            stack = top_stack(
                holders,
                config.measurement,
                source_type,
                source_position.z_in_mm,
                base="top_pl1" if large.top_base == "4-1" else "top_pl0",
            )

        place_source(
            hmeta.hardware,
            source_type,
            position,
            source_position,
            lab_lv,
            reg,
            mats,
            axis_in_mm=axis_in_mm,
            lateral_scan=lateral_scan,
            stack=stack,
            endcap_radius_in_mm=cryostat.width_in_mm / 2,
            lateral_holder=large.lateral,
        )

    # the static tables have a lead castle standing on the bottom plate
    if table != "scanning":
        # depth of the top of the bottom plate, on which the castle stands, below
        # the cryostat top. Not measured: assumed for all detectors and tables
        plate_depth_in_mm = 250.0

        plate = setup.bottom_plate
        plate_lv = make_bottom_plate(plate, reg, mats)

        z = plate_depth_in_mm + plate.height_in_mm / 2
        place(plate_lv, lab_lv, reg, z=z)

        # the castle of each table depends on the date of the run (validity in
        # hardware/setup/table_castles); without a date, the current setup
        castles = setup.table_castles.on(date)
        castle = setup.lead_castle[castles[table]]
        z = plate_depth_in_mm - castle.base.height_in_mm / 2 - SAFETY_GAP_IN_MM
        place_lead_castle(castle, z, lab_lv, reg, mats)

    colors.set_colors(reg)

    if plot_profiles:
        plot.plot_profiles(profiles, title=hpge_name, show=True)

    return reg

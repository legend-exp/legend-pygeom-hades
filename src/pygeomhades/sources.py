"""Radioactive sources and source holders (``hardware/sources`` and
``hardware/source_holders`` in hades-metadata)."""

from __future__ import annotations

import logging
import math

import numpy as np
from dbetto import AttrsDict
from pyg4ometry import geant4

from .materials import HadesMaterialRegistry
from .metadata import measurement_table, parse_measurement
from .solids import SAFETY_GAP_IN_MM, box, place, polycone, tube

log = logging.getLogger(__name__)


def make_source(
    source_type: str,
    source: AttrsDict,
    position: str,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
) -> geant4.LogicalVolume:
    """Create the source with its capsule, collimator or holder.

    Parameters
    ----------
    source_type
        The source name, e.g. ``th_HS2``.
    source
        ``hardware/sources/<source_type>``.
    position
        The measurement position (``top`` or ``lat``).
    registry, materials
        The registries of the volumes and of their materials.
    """

    def lv(solid, material):
        return geant4.LogicalVolume(solid, material, solid.name, registry)

    def active(material):
        return lv(
            tube(
                "source_active", source.width_in_mm / 2, source.height_in_mm, registry
            ),
            material,
        )

    # g separates surfaces that touch in reality (see SAFETY_GAP_IN_MM)
    g = SAFETY_GAP_IN_MM

    if source_type == "am_HS1":
        # encapsulated source inside a collimator with a cylindrical beam
        # channel above it. The channel ends a safety gap below the collimator
        # top.
        col = source.collimator
        cap_height = source.capsule.height_in_mm
        src = active(materials.silica)
        capsule = lv(
            tube(
                "source_capsule_steel",
                source.capsule.width_in_mm / 2,
                cap_height,
                registry,
            ),
            materials.metal_steel,
        )
        place(
            src,
            capsule,
            registry,
            z=(cap_height - source.height_in_mm) / 2 - col.window_in_mm,
        )
        beam = lv(
            tube(
                "source_collimator_channel_air",
                col.beam_width_in_mm / 2,
                col.beam_height_in_mm - g,
                registry,
            ),
            materials.air,
        )
        outer = lv(
            box("source_collimator_copper", col, registry),
            materials.metal_copper,
        )
        place(
            beam,
            outer,
            registry,
            z=(col.height_in_mm - col.beam_height_in_mm - g) / 2,
        )
        place(
            capsule,
            outer,
            registry,
            z=-cap_height / 2 - col.beam_height_in_mm + col.height_in_mm / 2 - g,
        )

    elif source_type == "am_HS6":
        src = active(materials.pmma)
        outer = lv(
            box("source_capsule_pmma", source.capsule, registry),
            materials.pmma,
        )
        place(src, outer, registry)

    elif source_type in ["ba_HS4", "co_HS5"]:
        # source on a foil, surrounded by an aluminium ring. The ring and the
        # envelope are a safety gap wider than the foil and the ring.
        ring = source.al_ring
        src = active(materials.hdpe)
        foil = lv(
            tube(
                "source_foil_hdpe",
                source.foil.width_in_mm / 2,
                source.foil.height_in_mm,
                registry,
            ),
            materials.hdpe,
        )
        place(src, foil, registry)
        al_ring = lv(
            tube(
                "source_ring_aluminium",
                ring.width_max_in_mm / 2,
                ring.height_in_mm,
                registry,
                r_min=ring.width_min_in_mm / 2 + g,
            ),
            materials.metal_aluminium,
        )
        outer = lv(
            tube(
                "source_envelope_air",
                ring.width_max_in_mm / 2 + g,
                ring.height_in_mm + 2 * g,
                registry,
            ),
            materials.air,
        )
        place(foil, outer, registry)
        place(al_ring, outer, registry)

    elif source_type == "th_HS2":
        # encapsulated source with epoxy, in the air cavity of a copper
        # holder. The copper holder is a cylinder with a wider bottom. The
        # cavity is closed by a safety gap of copper at both ends.
        cu = source.copper
        cu_all_height = cu.height_in_mm + cu.bottom_height_in_mm
        cap_height = source.capsule.height_in_mm
        src = active(materials.silica)
        epoxy = lv(
            tube(
                "source_epoxy",
                source.epoxy.width_in_mm / 2,
                source.epoxy.height_in_mm,
                registry,
            ),
            materials.th_source_epoxy,
        )
        capsule = lv(
            tube(
                "source_capsule_steel",
                source.capsule.width_in_mm / 2,
                cap_height,
                registry,
            ),
            materials.metal_steel,
        )
        place(src, capsule, registry)
        place(
            epoxy,
            capsule,
            registry,
            z=(cap_height - source.epoxy.height_in_mm) / 2 - g,
        )
        cavity = lv(
            polycone(
                "source_holder_bore_air",
                [
                    (g, 0, cu.cavity_width_in_mm / 2),
                    (cu_all_height - g, 0, cu.cavity_width_in_mm / 2),
                ],
                registry,
            ),
            materials.air,
        )
        place(
            capsule,
            cavity,
            registry,
            z=cu_all_height
            - cap_height / 2
            - source.offset_height_in_mm[position]
            - 2 * g,
        )
        outer = lv(
            polycone(
                "source_holder_copper",
                [
                    (0, 0, cu.width_in_mm / 2),
                    (cu.height_in_mm, 0, cu.width_in_mm / 2),
                    (cu.height_in_mm, 0, cu.bottom_width_in_mm / 2),
                    (cu_all_height, 0, cu.bottom_width_in_mm / 2),
                ],
                registry,
            ),
            materials.metal_copper,
        )
        place(cavity, outer, registry)

    else:
        msg = f"source type {source_type} is not implemented"
        raise NotImplementedError(msg)

    return outer


def make_th_plates(
    plates: AttrsDict, registry: geant4.Registry, materials: HadesMaterialRegistry
) -> geant4.LogicalVolume:
    """Create the Pb plates (an annulus) of the Th source.

    `plates` is the ``plates`` block of ``hardware/sources/th_HS2``.
    """
    solid = tube(
        "source_holder_plate_lead",
        plates.width_in_mm / 2,
        plates.height_in_mm,
        registry,
        r_min=plates.cavity_width_in_mm / 2,
    )
    return geant4.LogicalVolume(solid, materials.metal_lead, solid.name, registry)


def make_lateral_holder(
    source_holder: AttrsDict,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
    endcap_radius: float = 0.0,
) -> geant4.LogicalVolume:
    """Create the acrylic ring around the cryostat side with a radial hole.

    `source_holder` is ``hardware/source_holders/lat``. The bore of the ring is
    larger by a safety gap (see :data:`.solids.SAFETY_GAP_IN_MM`) than its drawn
    inner diameter or, if wider, than the endcap of radius `endcap_radius` (mm).
    The outer diameter does not change, so the source keeps its distance from
    the cryostat axis.
    """
    g = SAFETY_GAP_IN_MM
    r_out = source_holder.outer_width_in_mm / 2
    r_in = max(source_holder.inner_width_in_mm / 2, endcap_radius)

    # the hole, centred in the ring wall, goes from the ring axis through the
    # whole wall
    solid = geant4.solid.Subtraction(
        "source_holder_pmma",
        tube(
            "source_holder_pmma_ring",
            r_out,
            source_holder.height_in_mm,
            registry,
            r_min=r_in + g,
        ),
        tube(
            "source_holder_pmma_hole",
            source_holder.cavity_width_in_mm / 2 + g,
            r_in + r_out,
            registry,
        ),
        [[np.pi / 2, 0, 0], [0, (r_in + r_out) / 2, 0]],
        registry,
    )
    return geant4.LogicalVolume(solid, materials.pmma, solid.name, registry)


def top_holder_height(source_holders: AttrsDict, stack: AttrsDict) -> float:
    """Return the height (mm) of the plate top of a top holder stack above the cryostat top."""
    # PL0 fits over the endcap; another base piece stands on its spigot on the
    # endcap top
    base = source_holders[stack["pieces"][0]]
    height = SAFETY_GAP_IN_MM + (
        base.height_above_endcap_in_mm
        if "height_above_endcap_in_mm" in base
        else base.height_in_mm
    )
    # the extensions add their height without the spigot, the plate its lip
    for name in stack["pieces"][1:]:
        piece = source_holders[name]
        height += piece.height_in_mm - piece.get("spigot_height_in_mm", 0.0)
    return height + source_holders[stack["plate"]].get("lip_height_in_mm", 0.0)


def top_stack(
    source_holders: AttrsDict,
    measurement: str,
    source_type: str,
    z: float,
    base: str = "top_pl0",
) -> AttrsDict | None:
    """Return the source holder stack of a top run on a static table.

    The stack is the one of `measurement` in ``hardware/source_holders/top_stacks``,
    with its first piece (PL0) replaced by `base` if that differs. If the
    measurement has several stacks, the one whose height (see
    :func:`top_holder_height`) is closest to `z` (``z_in_mm``, in mm) is taken. A
    measurement that is not listed takes the closest stack of the same source,
    with a warning. Returns ``None`` if the source has no stack (``am_HS1``).
    """
    stacks = source_holders.top_stacks
    candidates = stacks.get(measurement)
    if candidates is None:
        candidates = [
            stack
            for name, entries in stacks.items()
            if parse_measurement(name).source == source_type
            for stack in entries
        ]
        if not candidates:
            return None
        log.warning(
            "measurement %s has no source holder stack in top_stacks, taking the "
            "stack of %s closest to z = %s mm",
            measurement,
            source_type,
            z,
        )
    candidates = [
        AttrsDict({**s, "pieces": [base, *s["pieces"][1:]]}) for s in candidates
    ]
    return min(candidates, key=lambda s: abs(top_holder_height(source_holders, s) - z))


def make_top_holder(
    source_holders: AttrsDict,
    stack: AttrsDict,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
    endcap_radius: float = 0.0,
    foot_height: float = 3.0,
) -> geant4.LogicalVolume:
    """Create a top holder stack as one acrylic volume, with z = 0 at the plate top, pointing down.

    The steps and spigots between the pieces are not built: the walls have the
    diameters of PL0, which all pieces share. The holder ends a safety gap above
    the top of the endcap of radius `endcap_radius` (mm), and its pocket is
    larger by safety gaps than the source. At the bottom:

    - PL0 on an endcap that fits its recess: the recess goes over the endcap;
    - PL0 on a wider endcap (the new PL0 of the larger cryostats, dimensions not
      documented): the wall stands on a foot `foot_height` mm thick, which goes
      around the endcap with a wall as thick and as deep as the standard recess;
    - another base piece (e.g. "4-1", built as PL1): it stands on its spigot.
    """
    g = SAFETY_GAP_IN_MM
    pl0 = source_holders.top_pl0
    r_out = pl0.outer_width_in_mm / 2
    r_in = pl0.inner_width_in_mm / 2
    r_recess = pl0.recess_width_in_mm / 2
    base = source_holders[stack["pieces"][0]]

    plate = source_holders[stack["plate"]]
    plate_height = plate.get("lip_height_in_mm", 0.0) + plate.get(
        "body_height_in_mm", plate.get("height_in_mm")
    )
    pocket = plate.pocket_height_in_mm
    bottom = top_holder_height(source_holders, stack) - g

    # profile from the plate top down to the bottom of the holder
    walls = [(plate_height, r_in, r_out)]
    if "spigot_width_in_mm" in base:
        r_spigot = base.spigot_width_in_mm / 2
        walls += [
            (bottom - base.spigot_height_in_mm, r_in, r_out),
            (bottom - base.spigot_height_in_mm, r_in, r_spigot),
            (bottom, r_in, r_spigot),
        ]
    elif endcap_radius + g < r_recess:
        walls += [
            (bottom, r_in, r_out),
            (bottom, r_recess, r_out),
            (bottom + pl0.recess_height_in_mm, r_recess, r_out),
        ]
    else:
        r_bore = endcap_radius + g
        r_skirt = r_bore + r_out - r_recess
        walls += [
            (bottom - foot_height, r_in, r_out),
            (bottom - foot_height, r_in, r_skirt),
            (bottom, r_in, r_skirt),
            (bottom, r_bore, r_skirt),
            (bottom + pl0.recess_height_in_mm, r_bore, r_skirt),
        ]

    if "pocket_depth_in_mm" not in plate:
        # round pocket and hole
        r_pocket = plate.pocket_width_in_mm / 2 + 2 * g
        r_hole = plate.hole_width_in_mm / 2
        solid = polycone(
            "source_holder_pmma",
            [
                (0, r_pocket, r_out),
                (pocket, r_pocket, r_out),
                (pocket, r_hole, r_out),
                (plate_height, r_hole, r_out),
                *walls,
            ],
            registry,
        )
    else:
        # rectangular pocket and hole, cut out of the plate. The boxes extend
        # past the faces they cut, so that no coincident surface is left
        solid = geant4.solid.Subtraction(
            "source_holder_pmma_step1",
            polycone(
                "source_holder_pmma_stack",
                [(0, 0, r_out), (plate_height, 0, r_out), *walls],
                registry,
            ),
            geant4.solid.Box(
                "source_holder_pmma_pocket",
                plate.pocket_width_in_mm + 4 * g,
                plate.pocket_depth_in_mm + 4 * g,
                2 * pocket,
                registry,
            ),
            [[0, 0, 0], [0, 0, 0]],
            registry,
        )
        solid = geant4.solid.Subtraction(
            "source_holder_pmma",
            solid,
            geant4.solid.Box(
                "source_holder_pmma_hole",
                plate.hole_width_in_mm,
                plate.hole_depth_in_mm,
                plate_height,
                registry,
            ),
            [[0, 0, 0], [0, 0, plate_height / 2 + pocket]],
            registry,
        )
    return geant4.LogicalVolume(solid, materials.pmma, solid.name, registry)


def place_source(
    hardware: AttrsDict,
    source_type: str,
    position: str,
    source_position: AttrsDict,
    mother_lv: geant4.LogicalVolume,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
    axis_in_mm: float = 0.0,
    lateral_scan: AttrsDict | None = None,
    stack: AttrsDict | None = None,
    endcap_radius_in_mm: float = 0.0,
    lateral_holder: str = "ring",
) -> None:
    """Build the source of a run with its source holder and place them in `mother_lv`.

    `hardware` is the ``hardware`` folder of hades-metadata. The origin of
    `mother_lv` is at the cryostat top, with z pointing down. `axis_in_mm` is the
    value of r on the cryostat axis (see :func:`source_xyz`).

    For an ``am_HS1`` lateral scan on the scanning table, `lateral_scan` has the
    keys ``endcap_radius_in_mm`` and ``arm_offset_in_mm``. r is then the gap
    between the collimator and the side of the endcap. The beam axis of the
    collimator is horizontal, at the depth z - ``arm_offset_in_mm`` below the
    cryostat top, and points to the cryostat axis from the +y side.

    For a top run on a static table, `stack` is the source holder stack (see
    :func:`top_stack`). The source sits in the pocket of its plate, on the
    cryostat axis. A warning is logged if ``r_in_mm`` is not 0, or if
    ``z_in_mm`` differs by more than 5 mm from the height of the active part of
    the source.

    For a lateral ``th_HS2`` run on a static table, the source sits on the +y
    side with the centre of its active part at the depth z below the cryostat
    top. With `lateral_holder` ``ring`` it is in the hole of the lateral ring,
    which fixes the distance from the cryostat axis, so r and phi are not used.
    With ``makeshift`` (the first runs on the larger cryostats) no holder is
    built, and the copper holder of the source is r away from the side of the
    endcap of radius `endcap_radius_in_mm`.

    `endcap_radius_in_mm` also sets the shape of the top holder and the bore of
    the lateral ring (see :func:`make_top_holder`, :func:`make_lateral_holder`).
    """
    if source_type not in ["am_HS1", "th_HS2"] and position == "lat":
        msg = f"lateral position not implemented for source type {source_type}"
        raise NotImplementedError(msg)

    g = SAFETY_GAP_IN_MM
    source = hardware.sources[source_type]
    source_lv = make_source(source_type, source, position, registry, materials)

    # source position in the detector frame
    x, y, z = source_xyz(source_position, axis_in_mm)

    if stack is not None:
        if source_position.r_in_mm != 0:
            log.warning(
                "r_in_mm is %s mm, but the %s source sits on the cryostat axis in "
                "the pocket of its top holder",
                source_position.r_in_mm,
                source_type,
            )
        x = y = 0.0
        holders = hardware.source_holders
        plate_top = top_holder_height(holders, stack)
        place(
            make_top_holder(holders, stack, registry, materials, endcap_radius_in_mm),
            mother_lv,
            registry,
            z=-plate_top,
        )
        # the source stands on the floor of the pocket
        floor = plate_top - holders[stack["plate"]].pocket_height_in_mm

        if source_type == "th_HS2":
            # the lead plates lie in the pocket, below the copper base, with the
            # capsule tip on them. The base is wider than the pocket: it stands
            # on the plates if they stick out of the pocket, else on the plate top
            plates = source.plates
            base_face = max(floor + plates.height_in_mm + g, plate_top) + g
            place(
                make_th_plates(plates, registry, materials),
                mother_lv,
                registry,
                z=-(base_face - g - plates.height_in_mm / 2),
            )
            copper = source.copper
            copper_top = base_face + copper.height_in_mm + copper.bottom_height_in_mm
            place(source_lv, mother_lv, registry, x=x, y=y, z=-copper_top)
            height = (
                base_face
                + source.capsule.height_in_mm / 2
                + source.offset_height_in_mm.top
                + 2 * g
            )
        elif source_type == "am_HS6":
            height = floor + g + source.capsule.height_in_mm / 2
            place(source_lv, mother_lv, registry, x=x, y=y, z=-height)
        else:
            # Co/Ba envelope around the ring, centred on the foil
            height = floor + 2 * g + source.al_ring.height_in_mm / 2
            place(source_lv, mother_lv, registry, x=x, y=y, z=-height)

        if abs(height - z) > 5:
            log.warning(
                "the active part of the %s source is %.1f mm above the cryostat "
                "top on its holder stack, but z_in_mm is %s mm",
                source_type,
                height,
                z,
            )
        return

    source_y = y
    lateral_th = source_type == "th_HS2" and position == "lat"

    if lateral_scan is not None:
        x = 0.0
        source_y = (
            lateral_scan.endcap_radius_in_mm
            + source_position.r_in_mm
            + g
            + source.collimator.height_in_mm / 2
        )
        source_z = z - lateral_scan.arm_offset_in_mm
    elif source_type == "am_HS1":
        source_z = -(z + source.collimator.height_in_mm / 2)
    elif lateral_th and lateral_holder == "makeshift":
        # the origin of the source is the outer end of its copper holder; the
        # wider end faces the endcap, as in the ring
        x = 0.0
        copper = source.copper
        source_y = (
            endcap_radius_in_mm
            + source_position.r_in_mm
            + g
            + copper.height_in_mm
            + copper.bottom_height_in_mm
        )
        source_z = z
        log.warning(
            "lateral %s source on a makeshift holder, not built: the source is "
            "placed %s mm from the side of the endcap, as in r_in_mm",
            source_type,
            source_position.r_in_mm,
        )
    elif lateral_th:
        x = 0.0
        holder = hardware.source_holders[source.source_holder.lat]
        source_y = holder.outer_width_in_mm / 2 + source.copper.bottom_height_in_mm
        source_z = z
        place(
            make_lateral_holder(holder, registry, materials, endcap_radius_in_mm),
            mother_lv,
            registry,
            z=z,
        )
    else:
        msg = f"no source holder for {source_type} in the {position} position"
        raise NotImplementedError(msg)

    place(
        source_lv,
        mother_lv,
        registry,
        x=x,
        y=source_y,
        z=source_z,
        rotation=(-np.pi / 2 if lateral_th else np.pi / 2, 0, 0)
        if lateral_th or lateral_scan is not None
        else (0, 0, 0),
    )


def scanning_axis_in_mm(
    hardware: AttrsDict, detector: str, campaign: str | None
) -> float:
    """Return the arm position r (in mm) of the cryostat axis on the scanning table.

    The ``am_HS1_top_dlt`` runs of the detector campaign on the scanning table
    are assumed to include one with the source above the detector centre: the
    middle one of three arm positions, or else the one closest to 66 mm. Without
    such runs, the axis is assumed at 66 mm.
    """
    nominal = 66.0
    try:
        runs = hardware.configuration[detector][campaign].am_HS1_top_dlt
    except (AttributeError, KeyError, TypeError, FileNotFoundError):
        runs = {}

    positions = sorted(
        {
            run.source_position.r_in_mm
            for run in runs.values()
            if measurement_table(hardware.setup, run) == "scanning"
        }
    )

    if len(positions) == 3:
        return positions[1]

    if not positions:
        axis = nominal
        msg = (
            f"no am_HS1_top_dlt runs of {detector} (campaign {campaign}) on the "
            f"scanning table, assuming the cryostat axis at r = {axis} mm"
        )
    else:
        axis = min(positions, key=lambda r: abs(r - nominal))
        msg = (
            f"am_HS1_top_dlt runs of {detector} (campaign {campaign}) at "
            f"{len(positions)} arm positions instead of 3, assuming the cryostat "
            f"axis at the one closest to {nominal} mm: r = {axis} mm"
        )
    log.warning(msg)
    return axis


def source_xyz(
    source_position: AttrsDict, axis_in_mm: float = 0.0
) -> tuple[float, float, float]:
    """Convert the ``source_position`` (r, phi, z) of a run to x, y, z in mm.

    `axis_in_mm` is the value of r on the cryostat axis. A negative r measured
    from the axis puts the source on the opposite side (phi + 180 deg).
    """
    r = source_position.r_in_mm - axis_in_mm
    phi = math.radians(source_position.phi_in_deg)

    if r < 0:
        r = -r
        phi += math.pi

    return r * math.cos(phi), -r * math.sin(phi), source_position.z_in_mm

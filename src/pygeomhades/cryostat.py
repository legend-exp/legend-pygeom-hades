"""Vacuum cryostat, detector holder and wrap (``hardware/cryostat`` in hades-metadata)."""

from __future__ import annotations

import logging

from dbetto import AttrsDict
from pyg4ometry import geant4

from .materials import HadesMaterialRegistry
from .solids import SAFETY_GAP_IN_MM, polycone, tube

log = logging.getLogger(__name__)


def make_vacuum_cavity(
    cryostat: AttrsDict, registry: geant4.Registry
) -> geant4.LogicalVolume:
    """Construct the vacuum cavity of the cryostat, a cylinder centred at z = 0.

    `cryostat` is the ``cryostat`` block of ``hardware/cryostat/<detector>``.
    """
    radius = cryostat.width_in_mm / 2 - cryostat.side_thickness_in_mm
    height = (
        cryostat.height_in_mm
        - cryostat.top_thickness_in_mm
        - cryostat.bottom_thickness_in_mm
    )
    solid = tube("cryostat_vacuum", radius, height, registry)
    return geant4.LogicalVolume(solid, "G4_Galactic", "cryostat_vacuum", registry)


def make_cryostat(
    cryostat: AttrsDict, registry: geant4.Registry, materials: HadesMaterialRegistry
) -> geant4.LogicalVolume:
    """Create the cryostat as a full cylinder centred at z = 0.

    The vacuum cavity (see :func:`make_vacuum_cavity`) is placed inside it, so
    the walls are the aluminium around the cavity. `cryostat` is the
    ``cryostat`` block of ``hardware/cryostat/<detector>``.
    """
    solid = tube(
        "cryostat_wall_aluminium",
        cryostat.width_in_mm / 2,
        cryostat.height_in_mm,
        registry,
    )
    return geant4.LogicalVolume(
        solid, materials.metal_aluminium_2011T8, "cryostat_wall_aluminium", registry
    )


def make_wrap(
    wrap: AttrsDict,
    crystal_radius: float,
    max_height: float,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
) -> geant4.LogicalVolume:
    """Create the detector wrap (HD1000 polyethylene).

    The wrap is a cup closed at z = 0, or an open sleeve centred at z = 0 when
    its inner height equals its outer height. `wrap` is the ``wrap.geometry``
    block of ``hardware/cryostat/<detector>``. The inner radius is larger than
    `crystal_radius` (mm), so the wrap does not touch the crystal. A wrap
    taller than `max_height` (mm) is cut at its open end.
    """
    r_out = wrap.outer.radius_in_mm
    r_in = wrap.inner.radius_in_mm
    if r_in < crystal_radius + SAFETY_GAP_IN_MM:
        r_in = crystal_radius + SAFETY_GAP_IN_MM
        log.warning(
            "wrap inner radius (%g mm) is not larger than the crystal radius "
            "(%g mm), widening it to %g mm",
            wrap.inner.radius_in_mm,
            crystal_radius,
            r_in,
        )
    top = wrap.outer.height_in_mm - wrap.inner.height_in_mm
    height = min(wrap.outer.height_in_mm, max_height)

    if top == 0:
        solid = tube("hpge_wrap_hdpe", r_out, height, registry, r_min=r_in)
    else:
        solid = polycone(
            "hpge_wrap_hdpe",
            [(0, 0, r_out), (top, 0, r_out), (top, r_in, r_out), (height, r_in, r_out)],
            registry,
        )
    return geant4.LogicalVolume(solid, materials.hdpe, "hpge_wrap_hdpe", registry)


def make_foil(
    name: str,
    material: str,
    thickness: float,
    radius: float,
    registry: geant4.Registry,
) -> geant4.LogicalVolume:
    """Create a foil on the crystal front face, a disc centred at z = 0.

    `thickness` and `radius` are in mm, `material` is a Geant4 material name.
    """
    solid = tube(name, radius, thickness, registry)
    return geant4.LogicalVolume(solid, material, name, registry)


def make_holder(
    holder: AttrsDict,
    det_type: str,
    registry: geant4.Registry,
    materials: HadesMaterialRegistry,
) -> geant4.LogicalVolume:
    """Create the detector holder.

    Parameters
    ----------
    holder
        The ``holder.geometry`` block of ``hardware/cryostat/<detector>``.
    det_type
        Detector type (``icpc`` or ``bege``). ICPC holders without ``rings`` (e.g.
        production order 6) are built without rings and lip.
    registry, materials
        The registries of the volumes and of their materials.
    """
    cyl = holder.cylinder
    r_in = cyl.inner.radius_in_mm
    r_out = cyl.outer.radius_in_mm
    h_in = cyl.inner.height_in_mm
    h_out = cyl.outer.height_in_mm

    if det_type == "icpc":
        # cylinder open at z = 0, with an annular bottom continued by a
        # smaller closed cylinder (the "bottom cylinder"), whose heights are
        # measured from the holder top
        bot = holder.bottom_cyl
        b_in = bot.inner.radius_in_mm
        b_out = bot.outer.radius_in_mm
        bottom_planes = [
            (h_in, r_in, r_out),
            (h_in, b_in, r_out),
            (h_out, b_in, r_out),
            (h_out, b_in, b_out),
            (bot.inner.height_in_mm, b_in, b_out),
            (bot.inner.height_in_mm, 0, b_out),
            (bot.outer.height_in_mm, 0, b_out),
        ]

        if "rings" not in holder:
            planes = [(0, r_in, r_out), *bottom_planes]
        else:
            # a lip at z = 0 and two rings, all with the maximum radius
            rings = holder.rings
            r_max = rings.radius_in_mm
            edge = holder.edge.height_in_mm
            planes = [(0, r_in, r_max), (edge, r_in, r_max), (edge, r_in, r_out)]
            for start in (
                rings.position_top_ring_in_mm,
                rings.position_bottom_ring_in_mm,
            ):
                end = start + rings.height_in_mm
                planes += [
                    (start, r_in, r_out),
                    (start, r_in, r_max),
                    (end, r_in, r_max),
                    (end, r_in, r_out),
                ]
            planes += bottom_planes

    elif det_type == "bege":
        # cup open at z = 0 (towards the cryostat top), closed at its
        # bottom, with one ring
        rings = holder.rings
        r_max = rings.radius_in_mm
        start = rings.position_top_ring_in_mm
        end = start + rings.height_in_mm
        planes = [
            (0, r_in, r_out),
            (start, r_in, r_out),
            (start, r_in, r_max),
            (end, r_in, r_max),
            (end, r_in, r_out),
            (h_in, r_in, r_out),
            (h_in, 0, r_out),
            (h_out, 0, r_out),
        ]
    else:
        msg = "cannot construct geometry for coax or ppc"
        raise NotImplementedError(msg)

    solid = polycone("hpge_holder_aluminium", planes, registry)
    return geant4.LogicalVolume(
        solid, materials.metal_aluminium_2011T8, "hpge_holder_aluminium", registry
    )

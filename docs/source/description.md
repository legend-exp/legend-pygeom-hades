# Description of the geometry

The geometry describes one measurement of an HPGe detector at the HADES test
stand. It contains:

- the detector in its vacuum cryostat: the aluminium endcap, the detector
  holder, the HDPE wrap around the detector and, for some cryostats, thin foils
  on the detector front face.
- the radioactive source of the measurement, with its capsule, its collimator or
  copper holder, and the acrylic source holder that fixes it to the cryostat.
- on the two static tables, the lead castle around the cryostat and the
  aluminium plate it stands on. The scanning table has no lead castle.

Which parts are built, and where, follows from the configuration of the run:
detector, measurement, measurement table and date (see {doc}`configuration`).
The dimensions of all parts are read from the metadata (see {doc}`metadata`).
The parts, the meaning of each dimension and the documents the values come from
are described in the README files of
[hades-metadata](https://github.com/legend-exp/hades-metadata) (private). The
test stand itself is described in L-Note 21-001, and the simulated geometry in
Sec. III.A of L-Note 26-001 (see the references in hades-metadata).

## Coordinates

All lengths are in mm. The origin is the centre of the outer surface of the
cryostat top, on the cryostat axis. In the `lab_air` volume the z axis points
down, so that z is the depth below the cryostat top, as in hades-metadata. The
`lab_air` volume is rotated by 180 deg around the y axis in the `world` volume,
so in world coordinates the z axis points up and the cryostat lies at negative
z. The +y axis points to the front of the lead castle (port and sliding door),
and the lateral sources are on the +y side of the cryostat.

## Physical volumes

- The HPGe detector physical volume is the name of the detector.
- The part of the source that holds the radioactive isotope is named
  `source_active`.

::: {tip}

In _remage_ the physical volume `source_active` should usually be set as the
volume for vertex confinement to simulate the calibration source.

:::

All volume names are listed in {doc}`naming`.

## Volume hierarchy

A volume that is entirely inside another one is placed in it (as a daughter
volume). Volumes that sit next to each other are placed in the same mother
volume:

```
world
└── lab_air
    ├── cryostat_wall_aluminium        full cylinder
    │   └── cryostat_vacuum            the cryostat walls are the aluminium around it
    │       ├── hpge_holder_aluminium
    │       ├── hpge_wrap_hdpe
    │       ├── hpge_foil_mylar            BEGe cryostats only
    │       ├── hpge_window_mylar          Ortec capsules only
    │       ├── hpge_window_aluminium      Ortec capsules only
    │       └── <detector name>
    ├── source_holder_pmma, source parts (each source with its own daughters)
    ├── castle_bottom_plate_aluminium
    ├── castle_lead
    └── castle_plate_copper            GERDA-era castle only
```

Parts that touch in the real setup (e.g. the lead castle standing on the bottom
plate, or the wrap resting on the crystal) are separated by a gap of 1 µm, and a
daughter volume is kept 1 µm away from the surface of its mother. Geant4 cannot
tell on which side of a shared surface a point is, and the gap is far too small
to change the simulated physics.

## Assumptions

Where the metadata does not fix a position, the geometry assumes:

- the closed end of the wrap rests on the detector front face, or on the
  outermost foil. An open wrap (a sleeve) starts at the same depth. A wrap that
  is longer than the space down to the inner bottom of the holder is cut at its
  open end.
- the foils on the detector front face are discs with the radius of the crystal.
- the top of the bottom plate is 250 mm below the cryostat top, for all
  detectors and tables.

:::{important}

Where the geometry of a run is uncertain (e.g. undocumented source holder
dimensions, or a source position in the run configuration that does not match
the setup), the program builds it with assumed values and logs a warning.
Consider these warnings when using the geometry.

:::

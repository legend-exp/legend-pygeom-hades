# Configuration

It is necessary to provide a configuration YAML file.

This should have a format similar to:

```yaml
detector: V13049A # the detector name
measurement: th_HS2_top_psa # the measurement name
daq_settings:
  flashcam:
    card_interface: efb1 # selects the table: efb1, efb2 (static) or efb3 (scanning)
source_position: # the source position, no source is built without it
  phi_in_deg: 0.0
  r_in_mm: 0.0
  z_in_mm: 38.0
```

For background runs (`measurement: bkg`), no source is built. A source that is
not described in `hardware/sources` of `hades-metadata` (e.g. `k_HS7`,
`pulser_HS8`) is also left out, with a warning. The other volumes are built.

The run configurations in `hardware/configuration` of `hades-metadata` have this
format (with additional fields) and can be used directly. They are stored as
`<detector>/<campaign>/<measurement>.yaml`, and each file holds all runs of one
measurement, keyed by run name. On the command line, select a run by these keys:

```console
$ legend-pygeom-hades --detector V07302A --campaign c1 \
    --measurement am_HS1_top_dlt --run run0001 hades.gdml
```

A key can be left out if it has only one choice. Otherwise the program stops and
lists the available choices, so leaving out keys also shows what is in the
metadata. This lookup reads the private `hades-metadata` and does not work with
`--public-geom`.

A run configuration file can also be given directly with `--config`. For a file
with several runs, select one with `--run`:

```console
$ legend-pygeom-hades --run run0001 \
    --config hades-metadata/hardware/configuration/V07302A/c1/am_HS1_top_dlt.yaml \
    hades.gdml
```

:::{note}

The different measurements are described on
[[confluence]](https://legend-exp.atlassian.net/wiki/spaces/LEGEND/pages/1826750480/Analysis+of+characterization+data+WIP)
(note this is a private page).

:::

This metadata is stored on github
[[hades-metadata]](https://github.com/legend-exp/hades-metadata).

This metadata can then be passed directly to `pygeomhades` either on the command
line, on in python.

For example:

```python
db = dbetto.TextDB("hades-metadata")  # load the metadata

# construct the geometry
reg = pygeomhades.core.construct(
    db.hardware.configuration.V07302A.c1.am_HS1_top_dlt.run0001
)

# visualise
pygeomtools.viewer.visualize(reg)
```

## Selecting a run with `run_key`

A configuration can name a run of `hades-metadata` with the `run_key` field,
instead of giving the run fields. The format is
`<detector>-<campaign>-<measurement>-<run>`:

```yaml
run_key: V07302A-c1-am_HS1_top_dlt-run0001
```

The geometry is then built from the configuration of that run. The other
top-level fields of the configuration replace the fields of the run, e.g. to
move the source in a systematic study:

```yaml
run_key: V07302A-c1-am_HS1_top_dlt-run0001
source_position: # replaces the whole source_position of the run
  phi_in_deg: 0.0
  r_in_mm: 46.0
  z_in_mm: 5.0
```

Such a file is given with `--config`, or its fields are passed to
`pygeomhades.core.construct` in Python. Like the lookup on the command line,
`run_key` reads the private `hades-metadata` and does not work with the public
geometry.

## Source position on the static tables (top)

The Th-228, Ba-133, Co-60 and Am-241 (HS6) sources sit on a stack of acrylic
pieces on the cryostat top: a base (PL0) that fits over the endcap, an optional
extension (PL1, about 4 cm, or PL4, 16 cm) and a plate with a pocket for the
source. The stack of each measurement is given by
`hardware/source_holders/top_stacks` in `hades-metadata`, and the source height
follows from the pieces, not from `z_in_mm`. If a measurement has several stacks
(e.g. `ba_HS4_top_dlt`, at about 80 and 200 mm), `z_in_mm` selects the one whose
top is closest to it. The program logs a warning if the height of the active
part of the source, above the top of the aluminium endcap, differs from
`z_in_mm` by more than 5 mm.

The pocket of the plate centres the source on the cryostat axis, so `r_in_mm`
and `phi_in_deg` are not used. The program logs a warning if `r_in_mm` is not 0.

All pieces are acrylic, so the stack is built as one volume,
`source_holder_pmma`. The steps and spigots that join the pieces are not built:
all pieces have the diameters of PL0.

## Source position on the static tables (lateral)

The `th_HS2` source sits in its copper holder in the radial hole of an acrylic
ring around the cryostat side, on the +y side. The centre of the active part of
the source and the ring are at the depth `z_in_mm` below the top of the
aluminium endcap. The ring fixes the distance of the source from the cryostat
axis, so `r_in_mm` and `phi_in_deg` are not used.

## Source holders of the larger cryostats

The holders above fit the standard endcap (101.6 mm diameter). On a wider endcap
(114.3 mm), the setup at `run_start_time` is taken from
`hardware/source_holders/large_endcap` in `hades-metadata`, with the runs of
`large_endcap_exceptions.yaml`. The dimensions of these holders are not
documented, so the program builds them with assumed values and logs a warning:

- top base `4-1`: the stack stands directly on the endcap top, with the "4-1"
  extension in place of PL0. It is built with the dimensions of PL1 and stands
  on its spigot.
- top base `wide_pl0`: PL0 with the standard upper wall, at the standard height,
  on a foot that goes around the endcap. The foot is 3 mm thick above the endcap
  top, and around the endcap it is as thick and as deep as the standard recess
  wall.
- lateral holder `ring`: the standard ring with its bore widened to the endcap.
  The outer diameter does not change, so the source stays at the same distance
  from the cryostat axis.
- lateral holder `makeshift`: no holder is built. The copper holder of the
  source is placed `r_in_mm` away from the side of the endcap, with its wide end
  towards the endcap.

## Source position on the scanning table

The `am_HS1` source sits in a collimator on the arm of the scanning table. The
meaning of `source_position` depends on the scan:

- `top` scans: `r_in_mm` is the position of the arm, not the distance from the
  cryostat axis. The axis is taken from the `am_HS1_top_dlt` runs of the
  detector campaign, or assumed at 66 mm if there are none. `z_in_mm` is the gap
  between the collimator and the top of the cryostat.
- `lat` scans: the collimator stands beside the cryostat on the +y side, with
  the beam pointing to the cryostat axis. `r_in_mm` is the gap between the
  collimator and the side of the aluminium endcap. `z_in_mm` is the position of
  the arm along the cryostat, and larger values move the source down. The beam
  axis is at the depth `z_in_mm - 220 mm` below the cryostat top. `phi_in_deg`
  has no effect.

The offset of 220 mm comes from one measurement only: for V02160B, `z_in_mm` =
225 mm puts the source 2 mm above the top of the crystal (HADES elog 26), which
is 5 mm below the cryostat top. The same offset is assumed for all detectors and
campaigns. The placement of lateral scans of other detectors is not validated,
and the program logs a warning.

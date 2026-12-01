# Configuration

The geometry is built for one run, described by the run configurations in
`hardware/configuration` of hades-metadata.

## Selecting a run

The run configurations are stored as `<detector>/<campaign>/<measurement>.yaml`,
and each file holds all runs of one measurement, keyed by run name. On the
command line, select a run by these keys:

```console
$ legend-pygeom-hades --detector V07302A --campaign c1 \
    --measurement am_HS1_top_dlt --run run0001 hades.gdml
```

A key can be left out if it has only one choice. Otherwise the program stops and
lists the available choices, so leaving out keys also shows what is in the
metadata. This lookup reads the private hades-metadata and does not work with
`--public-geom`.

## Selecting a run with `run_key`

A configuration file can name a run of hades-metadata with the `run_key` field.
The format is `<detector>-<campaign>-<measurement>-<run>`:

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
{func}`pygeomhades.core.construct` in Python. Like the lookup on the command
line, `run_key` reads the private hades-metadata and does not work with the
public geometry.

## Giving all run fields

A configuration can also give all fields of a run, with the format of the run
configurations of hades-metadata. Their meaning is described in the
[README](https://github.com/legend-exp/hades-metadata/tree/main/hardware/configuration)
of `hardware/configuration`. The geometry uses these fields:

```yaml
detector: V13049A # the detector name
campaign: c1 # used only for top scans on the scanning table
measurement: th_HS2_top_psa # the measurement name
run_start_time: 220518T143000 # YYMMDDTHHMMSS, selects the setup of that date
daq_settings:
  flashcam:
    card_interface: efb1 # selects the table: efb1, efb2 (static) or efb3 (scanning)
source_position: # the source position, no source is built without it
  phi_in_deg: 0.0
  r_in_mm: 0.0
  z_in_mm: 38.0
```

Without `run_start_time`, the current setup is built. For background runs
(`measurement: bkg`), no source is built. A source that is not described in
`hardware/sources` of hades-metadata (e.g. `pulser_HS8`) is also left out, with
a warning. The other volumes are built.

A file of hades-metadata can be given directly with `--config`. For a file with
several runs, select one with `--run`:

```console
$ legend-pygeom-hades --run run0001 \
    --config hades-metadata/hardware/configuration/V07302A/c1/am_HS1_top_dlt.yaml \
    hades.gdml
```

In Python, pass the configuration of one run to
{func}`pygeomhades.core.construct`:

```python
import dbetto
import pygeomhades
import pygeomtools

db = dbetto.TextDB("hades-metadata")

# construct the geometry
reg = pygeomhades.core.construct(
    db.hardware.configuration.V07302A.c1.am_HS1_top_dlt.run0001
)

# visualise
pygeomtools.viewer.visualize(reg)
```

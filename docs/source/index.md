# Welcome to pygeomhades's documentation!

Python package containing the Monte Carlo geometry implementation of the LEGEND
HPGe characterization test stand in HADES.

This geometry can be used as an input to the
[remage](https://remage.readthedocs.io/en/stable/) simulation software.

This package is based on {doc}`pyg4ometry <pyg4ometry:index>`,
{doc}`legend-pygeom-hpges <legendhpges:index>` (implementation of HPGe
detectors) and {doc}`legend-pygeom-tools <pygeomtools:index>`.

## Installation

The latest tagged version and all its dependencies can be installed from PyPI:

```
pip install legend-pygeom-hades
```

Alternatively, the packages's development version can be installed from a git
checkout (in the directory of the git checkout):

```
pip install -e .
```

## Usage as CLI tool

After installation, the CLI utility `legend-pygeom-hades` is provided on your
`$PATH`. This CLI utility is the primary way to interact with this package. The
full list of options is printed by:

```console
$ legend-pygeom-hades -h
```

The geometry of a run is built from the private LEGEND metadata (see
{doc}`metadata`). To write the geometry of one run to a GDML file:

```console
$ legend-pygeom-hades --detector V07302A --campaign c1 \
    --measurement am_HS1_top_dlt --run run0001 hades.gdml
```

How to select a run, or to describe a measurement in a configuration file, is
explained in {doc}`configuration`.

## Next steps

```{toctree}
:maxdepth: 1
:caption: User Manual

Geometry description <description>
Metadata <metadata>
Configuration <configuration>
Naming conventions <naming>
Visualisation <vis>
Package API reference <api/modules>
```

## Related projects

- [hades-metadata](https://github.com/legend-exp/hades-metadata) (private):
  dimensions of the test stand and configuration of each run.
- [legend-pygeom-hpges](https://github.com/legend-exp/legend-pygeom-hpges):
  high-purity germanium detector geometries for radiation transport simulations.
- [legend-pygeom-tools](https://github.com/legend-exp/legend-pygeom-tools):
  general-purpose tools for implementing and visualizing geometries.
- [legend-pygeom-l200](https://github.com/legend-exp/legend-pygeom-l200) and
  [legend-pygeom-l1000](https://github.com/legend-exp/legend-pygeom-l1000): the
  LEGEND-200 and LEGEND-1000 geometries for radiation transport simulations,
  useful examples of complex experimental setup implementations.
- [reboost](https://github.com/legend-exp/reboost): post-processing and analysis
  of remage output.

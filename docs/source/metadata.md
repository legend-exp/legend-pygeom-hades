# Metadata

The geometry is built from two private metadata repositories:

- [legend-metadata](https://github.com/legend-exp/legend-metadata): the detector
  geometries (`hardware/detectors/germanium/diodes`), which are built with
  {doc}`legend-pygeom-hpges <legendhpges:index>`.
- [hades-metadata](https://github.com/legend-exp/hades-metadata): the dimensions
  of all other parts of the test stand (cryostats, detector holders and wraps,
  lead castles, sources, source holders) and the configuration of each run.

The content of hades-metadata is documented in its README files: the
[top-level README](https://github.com/legend-exp/hades-metadata#readme) gives
the structure of the repository and the references, and each folder of
[`hardware/`](https://github.com/legend-exp/hades-metadata/tree/main/hardware)
has a README with the meaning of every field.

## Access

Both repositories are read with {doc}`pylegendmeta <legendmeta:index>`. Set the
environment variables `LEGEND_METADATA` and `HADES_METADATA` to the paths of
local checkouts. Without them, pylegendmeta clones the repositories into the
temporary directory of the system and checks out the latest stable tag, which
requires access to the private repositories on GitHub.

## Public dummy geometry

A limited geometry can be built without access to the private metadata, with the
CLI option `--public-geom` (or `public_geometry=True` in
{func}`pygeomhades.core.construct`). This package then uses its own copies of
the metadata:

- detector geometries based on the
  [public testdata](https://github.com/legend-exp/legend-testdata/tree/main/data/legend/metadata/hardware/detectors/germanium/diodes),
  adjusted to fit the dummy cryostats. Every detector name is mapped to the
  dummy detector of its type: `V99000A` for ICPC and `B99000A` for BEGe
  detectors.
- dummy cryostat, holder and wrap dimensions.
- copies of the `setup`, `sources` and `source_holders` folders of
  hades-metadata.

The run configuration must then be given in a file with `--config` (see
{doc}`configuration`).

:::{warning}

The dummy geometry does not describe a real detector. Its holder and wrap may
overlap with the detector. Use it only for tests and examples.

:::

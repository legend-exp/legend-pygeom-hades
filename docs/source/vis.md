# Visualisation

To visualise the geometry, run:

```console
$ legend-pygeom-hades -V --config <FILE>
```

This opens the interactive {mod}`pygeomtools.viewer`. The visualisation can be
customised with a scene file, given as an argument to `-V` (see the
[pygeomtools documentation](https://legend-pygeom-tools.readthedocs.io/en/stable/vis.html)).

Many parts inside the cryostat are hidden by the cryostat walls. The option
`--clip-geometry` cuts the geometry along the y-z plane through the cryostat
axis, to show the inside. This can also be set in the scene file.

The option `--plot-profile` plots the r-z profiles of cryostat, vacuum cavity,
holder, wrap and detector with matplotlib, to check their relative positions.

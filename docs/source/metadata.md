# Additional metadata

:::{important}

For using all its features, this package requires a working setup of
[`legend-metadata`](https://github.com/legend-exp/legend-metadata) and
[`hades-metadata`](https://github.com/legend-exp/hades-metadata) (_private
repositories_) before usage. A limited public geometry is also implemented.

:::

## HADES metadata

All dimensions of the test stand components are read from the `hardware/` folder
of `hades-metadata`. Lengths are in mm, and the `width` of round parts is their
diameter.

- `cryostat/<detector>`: for each detector, the dimensions of its vacuum
  cryostat (`cryostat`), of the detector holder (`holder`) and of the HDPE wrap
  (`wrap`), and the positions of holder and detector in the cryostat. Thin
  layers on the crystal front face are optional: the Mylar foil of the BEGe
  cryostats (`foil`) and the aluminium and Mylar window of the Ortec capsules
  (`window`). They are discs with the crystal radius, stacked from the crystal
  front face towards the cryostat top. The wrap is not positioned in the
  metadata: as in the vendor assembly drawings, its closed end rests on the
  crystal front face or on the outermost layer. A wrap whose inner height equals
  its outer height is an open sleeve, which starts at the same depth. The wrap
  does not enter the crystal (its inner radius is at least the crystal radius)
  nor the holder (a wrap longer than the space down to the inner bottom of the
  holder is cut at its open end). See the
  [vendor documents](https://legend-exp.atlassian.net/wiki/spaces/LEGEND/pages/397049975/Vendors+documents),
  `dimensions_holder_wrap.pdf` describes the names used for holder and wrap. The
  holder and wrap entries of a new detector can be created with
  [this tool](https://github.com/legend-exp/legend-g4simple-simulation/blob/master/tools/createICPCFiles.py).
- `setup/bottom_plate`: the aluminium plate between cryostat and lead castle.
- `setup/lead_castle/legend`, `setup/lead_castle/gerda`: the two lead castle
  designs, the current one and the one of the GERDA era.
- `setup/table_castles`: the castle design on each static table as a function of
  time (validity file); the castle of a run is the one valid at its
  `run_start_time`. The table of a run is given by its FlashCam card interface
  (`daq_settings.flashcam.card_interface`): `efb1` for table 1, `efb2` for table
  2, `efb3` for the scanning table, which has no lead castle.
- `setup/table_exceptions`: runs whose table is not the one given by their card
  interface.
- `sources/<source>`: the radioactive sources (e.g. `th_HS2`) with their
  capsules and collimators. `source_holder` names the lateral source holder.
- `source_holders/<name>`: the acrylic source holders: the lateral ring, and the
  pieces of the top holder stacks (`top_pl0`, `top_pl1`, `top_pl4`, the plates).
  `source_holders/top_stacks` gives the stacks used for each top measurement,
  `source_holders/large_endcap` (with `large_endcap_exceptions`) the holders
  used on the 114.3 mm cryostats at each date.

## Public dummy geometry

In the case the public geometry is used, this package contains **detector
metadata** files. These are based on our
[public testdata](https://github.com/legend-exp/legend-testdata/tree/main/data/legend/metadata/hardware/detectors/germanium/diodes),
slightly adjusted to fit our detector units. The package also ships copies of
the `setup`, `sources` and `source_holders` folders of `hades-metadata`, and
dummy cryostat, holder and wrap dimensions.

:::{warning}

In the case that the public geometry option is used, there may be overlaps
present with the wrap/holder. Use with caution...

:::

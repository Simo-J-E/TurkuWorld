# Credits and data rights

## Geographic data

**© OpenStreetMap contributors — ODbL 1.0.** The source map was retrieved through
the public OSM map API on 14 September 2026, with additional clipped records on
1 October 2026. The transformed, clipped database is included in
`Assets/Turku/Data`. OSM-derived data and geographic database modifications
retain their attribution and ODbL terms.

- https://www.openstreetmap.org/copyright
- https://opendatacommons.org/licenses/odbl/1-0/
- https://api.openstreetmap.org/api/0.6/

## Elevation

**EU-DEM v1.1 / Copernicus, produced with funding by the European Union.**
Samples were queried through Open Topo Data on 14 September 2026, with 88
western-strip samples added on 19 September 2026. Elevation is modified through
sampling, smoothing, interpolation, local-coordinate conversion and river
adjustments. Original samples and query locations remain in `elevation.json`.

- https://www.opentopodata.org/datasets/eudem/
- https://api.opentopodata.org/v1/eudem25m
- https://land.copernicus.eu/

This project does not imply endorsement by the EU, Copernicus, OSM or Turku.

## Textures, font and astronomy

Eight ambientCG colour maps are included under **CC0 1.0**: Plaster001, Bricks052,
WoodSiding002, Asphalt012, PavingStones036, Grass001, RoofingTiles001 and Bark001.
The files are unchanged official tiling-preview downloads; Unity applies size
limits, tiling and tint. Exact URLs and SHA-256 hashes are retained in
`Sources/texture-sources.json`. These are generic surface images, not photographs
of the city. Licence: https://docs.ambientcg.com/license/

DejaVu Sans Bold is included with its complete Bitstream/DejaVu notice in
`Tools/Resources/Fonts/LICENSE.txt`. Outline lettering is editable original
geometry, not a reproduction of every brand's logo. Business names do not imply
sponsorship or grant trademark rights.

Astronomy Engine, copyright Don Cross, is used under MIT. The complete licence
is retained in `Assets/Turku/ThirdParty/AstronomyEngine`. The pinned upstream
commit and URL are in `Sources/astronomy-source.json`.

## Visual references

User-supplied map screenshots establish the crop and alignment. Selected
street photographs, Google exterior imagery, Turku market diagrams and official
architecture/business pages informed the simplified geometry. This includes
JKMM library, VR station, Sokos Hotels, Arco pavilions, City of Turku, St1,
cathedral, AMK and CivilCity references. Links are retained in
`Sources/REFERENCES.md`; modelling limitations are in `WORLD.md` and `ACCURACY.md`.

Reference photographs, Google imagery, maps, tiles and 3D assets are not
redistributed. Municipal detailed datasets could not be obtained, and the
Kunta3D viewer provided no usable geometry. Historic advertisements are not
treated as current tenant information.

## Project code and dependencies

Original C#, Python, shader code and authored procedural assets use the MIT
licence in `LICENSE-CODE.txt`. It does not replace OSM, elevation, font, texture
or dependency licences. Unity and its packages are installed separately under
their own terms; editor binaries and Asset Store assets are not bundled.

## Appro-Peli environment import

Updated map geometry and authored classroom/Mirage interior geometry from SIMER-LABS/Appro-Peli, commit 8308e652e6a80965e9ba912fc4f40338e7ce0353. No gameplay, characters or audio imported.

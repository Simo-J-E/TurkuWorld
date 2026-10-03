> Historical update record. Current delivery: version 0.4.0; see `CITY_UPDATE_040.md` and `VALIDATION.md`.

# Turku World 0.3.1 targeted repairs

This update finishes the specific visual problems reported in the latest map review without regenerating the entire city.

- Replaced six Aura `building=ship` objects with low boat hulls, cabins, rails and masts at water level.
- Added 98 grounded Föli-style bus-stop signs/shelters.
- Corrected zebra crossing orientation and covered the old reversed markings at 413 mapped crossings.
- Added visible ground under eight bridge approach cut-outs so approaches do not open into empty space.
- Kupittaanpuisto: explicitly asphalt mapped asphalt paths, added the Traffic Town road network with 19 mapped crossings and 14 miniature buildings, and added the approximately 494 m skating loop.
- Added a simpler dark/glazed Marilyn/Vegas frontage at the Eerikinkatu/Kristiinankatu Centrum block.
- Disabled two fully nested generated building volumes that produced building-inside-building artifacts.
- Replaced missing Git LFS texture pointers with valid lightweight procedural textures.

## Source basis

Layout remains based on the bundled OpenStreetMap data. Current public Turku and venue references were used for the reviewed landmarks. Google Street View itself was not available to the repair environment, so no Street View imagery or Google assets are included.

## Testing limit

Static geometry/reference validators are run outside Unity. Unity editor import, shader compilation and Play Mode still need to be checked on a machine with Unity 6000.3.10f1.

# Credits and data rights

## Version 0.4.1 visual references

Turku city's 2025 Kauppatori trading diagram and Arco's pavilion exterior
photographs were used to understand the market arrangement and architecture.
Google Street View at Eerikinkatu / Kristiinankatu, July 2026 imagery, was inspected
for the Centrum colonnade and glazing. Reference URLs, observation dates and
estimation limits are recorded in `UPDATE_041.md`. These source images and Google
imagery are not redistributed. Original simplified geometry and fictional signs
use the project MIT licence; OSM-derived geometry/data remains subject to the
ODbL attribution and database terms below.

## Geographic data

**© OpenStreetMap contributors.** Data retrieved on 14 September 2026 through the public OSM map API. Licensed under the **Open Data Commons Open Database License 1.0 (ODbL)**.

- Attribution and contributor details: https://www.openstreetmap.org/copyright
- Licence: https://opendatacommons.org/licenses/odbl/1-0/
- Public API: https://api.openstreetmap.org/api/0.6/

The clipped, transformed source database is included as `Assets/Turku/Data/map.geojson`. OSM-derived source data and the derived geographic database remain under ODbL 1.0. Retain attribution when distributing the world, and provide the corresponding database under ODbL when required. The runtime displays an attribution link.

## Elevation

**EU-DEM v1.1 / Copernicus, produced with funding by the European Union.** Queried through Open Topo Data's `eudem25m` endpoint on 14 September 2026, with 88 additional western-strip samples on 19 September 2026.

This project contains **modified** EU-DEM data: sampled, smoothed, interpolated, converted into local mesh coordinates and adjusted near the river. The source elevations and query locations are preserved in `elevation.json`.

- Dataset, datum, access and attribution conditions: https://www.opentopodata.org/datasets/eudem/
- API: https://api.opentopodata.org/v1/eudem25m
- Copernicus: https://land.copernicus.eu/

The Copernicus open-data conditions require source acknowledgement, identification of modifications and no suggestion of official endorsement. This project is not endorsed by the European Union, Copernicus, OpenStreetMap or the City of Turku.

## Screenshot and other sources

The user's supplied Google Maps screenshot was a visual reference for project extent and alignment. The image is not redistributed as a game texture or bundled asset. Retain your original screenshot for side-by-side comparison with the overhead view. No Google map tiles or 3D assets are included.

Turku's catalogue and documentation were consulted, but detailed city datasets were not successfully downloaded:

- https://www.turku.fi/en/about-turku/maps-and-geographic-information
- https://turku.asiointi.fi/TrimbleOGCApi/collections

Unity version and URP compatibility were checked against primary sources:

- https://unity.com/releases/editor/whats-new/6000.3.10f1
- https://github.com/Unity-Technologies/Graphics/tree/6000.3/staging/Packages/com.unity.render-pipelines.universal

Unity and URP are installed separately and retain their own terms. No Unity editor binaries or Asset Store assets are redistributed.

## Original project files

The original C#, Python and shader code and generic procedural assets created for this project are provided under the MIT licence in `LICENSE-CODE.txt`. This does not replace the licences of OSM data, EU-DEM data, Unity packages or other dependencies.


## Surface textures added in 0.1.3

Created using Plaster001, Bricks052, WoodSiding002, Asphalt012, PavingStones036, Grass001, RoofingTiles001 and Bark001 from ambientCG.com. These assets are licensed under [Creative Commons CC0 1.0 Universal](https://docs.ambientcg.com/license/). Original tiling-preview colour maps are included without byte changes; Unity applies size limits, tint and tiling. See `texture-sources.json` for exact URLs and hashes. They are generic materials, not location-specific facade photographs.

## Version 0.2.0 visual references

The original and wider Google Maps screenshots supplied by the user were used to establish the area. Exterior photographs on https://turunseurakunnat.fi/turun-tuomiokirkko/ were inspected for simplified cathedral detailing. These photographs are reference-only and are not redistributed. Live Google Maps and Street View inspection was unavailable. No photograph-derived city texture is included.


## Version 0.3.0 additions

Astronomy Engine, Copyright Don Cross, MIT licence, is included at `Assets/Turku/ThirdParty/AstronomyEngine`. Its complete licence is included there. Pinned upstream commit and URL are in `astronomy-source.json`. New detail meshes and shaders are authored for this project.

`street-details-source.json` derives from OpenStreetMap and retains ODbL 1.0 attribution. Architectural photographs from Schauman & Nordgren, Turku AMK and Turun Teknologiakiinteistöt were visual references only; no photographs, Google tiles or Street View textures are redistributed. The eight previously credited ambientCG CC0 textures are reused. See `CITY_DETAILS_UPDATE.md` for reference links and approximation limits.

## Version 0.4.0 evidence and materials

Additional clipped OSM records were retrieved from the public map API on 1 October 2026. `Assets/Turku/Data/city-enrichment-source.json` and the derived road/placement records retain ODbL 1.0 attribution. The source includes more POIs than are instantiated: it is evidence, not a promise that every POI is modeled.

The eight ambientCG maps were restored from their official tiling-preview color downloads in October 2026. These are CC0, including preview renders, under https://docs.ambientcg.com/license/. Exact download URLs and SHA-256 hashes are in `texture-sources.json`. They are genuine image bytes, not Git LFS placeholders.

Google Maps / Street View was used for visual comparison of selected exteriors and street details. No Street View photographs, Google tiles, logos or Google 3D models are included. See `CITY_UPDATE_040.md` for the inspected views. New sign artwork, fictional shop lettering, boats, bicycles and hall geometry are original procedural models under the project's MIT code/asset licence. Similarity of invented shop names to unrelated real businesses elsewhere has not been trademark-cleared.

## Current landmarks and business lettering

The saved scene now disables the historical fictional shop batches. Real mapped
business names are rendered with original outline lettering using DejaVu Sans
Bold. `Tools/Fonts/DejaVuSans-Bold.ttf` and its complete notice in
`Tools/Fonts/LICENSE.txt` are included under the Bitstream/DejaVu font terms.
The typography is not an exact reproduction of each brand's logo. Business
names and brand references do not imply sponsorship or transfer trademark
rights. The original project licence does not grant rights in those marks.

Library (JKMM), station (VR), Wiklund (Sokos Hotels), market (City of Turku) and
St1 pages informed original exterior geometry. The photographs and market
diagrams are not bundled. URLs and approximation limits are listed in
LANDMARKS.md. No usable data was obtained from the municipal Kunta3D viewer.
The same eight ambientCG files remain byte-identical to their credited sources.

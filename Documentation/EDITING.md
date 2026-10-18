# Editing Version 1

[All guides](README.md) · [Contributing](../.github/CONTRIBUTING.md)

## Edit the saved scene

Open the delivered world and use **Turku → Save editable copy**. Work in that
copy and place authored additions under `ManualEdits` or `Assets/Game`.
Buildings are individually selectable beneath the main world root. Dedicated
geometry is grouped by purpose: city details, market and arcades, landmarks,
Tori facades, entrances and bus stops, Marilyn nightlife, and building details.

Move, rotate, scale or replace building groups in Unity. Keep their colliders
and LOD renderers consistent. Most city meshes contain world-space coordinates;
use parent groups for placement rather than assuming centred mesh pivots.
Terrain is chunked mesh terrain, not a paintable Unity TerrainData asset.

Keep `.meta` files with their assets to preserve GUID references. Native mesh
names retain stable internal IDs used by generation and validation. Disabled
superseded geometry remains as generation/reference data, not another release
to install. Do not enable it alongside its replacement.

## Sources and records

| File in `Assets/Turku/Data` | Purpose |
|---|---|
| `map.geojson`, `registration.json` | Local metre geometry, map boundary and alignment |
| `elevation.json` | Original elevation samples and grid description |
| `facade-overrides.json` | Authored window/door placement overrides |
| `facade-placements.json`, `building-estimates.json` | Generated openings and height estimates |
| `trees.csv`, `streetlights.csv` | Tree and luminous-head placements |
| `city-details.json`, `city-road-surfaces.geojson` | City detail and road geometry records |
| `market-and-arcades.json` | Stand layout, pavilions, Centrum and supports |
| `landmarks.json` | Landmarks, shop coverage, planting and river-recovery evidence |
| `tori-facades.json` | Dedicated Tori building geometry and references |
| `street-details.json` | Wiklund grounding, library entrance and bus-stop audit |
| `nightlife.json` | Marilyn entrance, guest placements, lights and Turku-time schedule |
| `building-details.json` | Saved-glass-aligned reveals, four foundations, theatre attic closure and entrance details |
| `structures.json`, `roadside-objects.json`, `roofs-and-bridges.json` | Supporting geometry records |

Tree CSV edits alone do not update trunk collision. Update the generation rule
and the corresponding collision data together. `Collision_Terrain_*` meshes
store the continuous supporting surface; visible terrain has paving cut-outs.

## Generation tools

Python is optional for players. For source development, install:

```sh
python -m pip install -r Tools/requirements.txt
```

All generators are in `Tools/Generation` and use the bundled data offline.
They are feature builders, not separate downloadable project versions.

| Script | Scope |
|---|---|
| `build_world.py` | Base terrain, buildings, roads and initial scene |
| `apply_materials.py` | Shared surface styling and tree meshes |
| `build_structures.py`, `build_roadside.py`, `build_roofs_and_bridges.py` | Base structural, roadside and roof/bridge geometry |
| `build_city.py` | Road surfaces, signs, recreation, boats and city details |
| `build_market.py` | Market, Centrum and arcade supports |
| `build_landmarks.py` | Library, Wiklund, station, fuel station, shops and planting |
| `build_tori.py` | Dedicated Tori facades and shop-overlay cleanup |
| `add_student_character.py` | Student meshes, prefab, scene rig and camera setup |
| `build_street_details.py` | Grounded Wiklund frontage, entrance stairs and road-facing stops |
| `build_nightlife.py` | Marilyn frontage, eight guests sharing three posed meshes and evening lights |
| `build_building_details.py` | Additive facade depth and ground/attic gap repairs; run after the existing landmark and street builders |

Run a script with its full path, for example:

```sh
python Tools/Generation/build_street_details.py
python Tools/check.py
```

Use a disposable project copy for generation. The existing scene is the complete
Version 1 source of truth. `build_world.py` alone produces only the base world;
it is not a one-command reconstruction of the complete delivered scene. Later
builders depend on earlier geometry and records in the order shown above.
Rebuilding an earlier component can require reapplying later components and
reviewing their preservation guards. A fresh end-to-end regeneration was not
part of this release update.

Generators check recorded scene fragments and asset hashes. Changed outputs are
preserved or rejected; file-based writers may create a `.regenerated` proposal.
Review proposals rather than overwriting manual work. The hash registry is
`Tools/Resources/generated-files.json`; it is not an alternate world version.
Generator operations do not automatically merge hand-edited Unity objects.

The building-detail layer has 11 decorative mesh batches culled beyond roughly
220 m and five permanent structural repair meshes with collision. Its 1,820
window frames use the original saved glass outlines. Move an original facade
and its matching detail group together. A source-glazing hash and independent
scene-document hash detect stale registrations after an earlier builder runs.
Keep the structural repairs enabled when hiding decorative details.

The student is editable in `Assets/Game/Characters/Student`; see
[CHARACTER.md](CHARACTER.md). Source photographs are not bundled. Preserve the
data, texture and font licences when redistributing modified work.

## Check and package

```sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
python Tools/package.py
```

The checker works in an extracted ZIP or a Git checkout. In Git, stage intended
files first so the repository check can inspect the index. The package command
creates one complete versioned project ZIP, excluding caches, temporary results
and local Git history. It does not build a game executable.

## Evening activity and file size

`MarilynNightlife` follows `TurkuLighting.CurrentUtc`. `TurkuClock` converts it
to Turku local time independently of the computer time zone, with the Finnish
summer/winter transitions. The entrance glows from 21:00 inclusive to 05:00
exclusive. Its eight guests update at 20 Hz only within 72 m; the three
shadowless lights activate within 95 m. There is no crowd physics or audio.
The original player character and its animation are separate.

`Tools/optimize.py` preserves every vertex attribute bit and triangle order.
It reorders vertex storage by first use and uses 16-bit indices only below
65,536 vertices. All readers and the native generator support both index sizes.
It updates current mesh hashes while retaining historic `before_sha256` values.
Run the complete checks after optimization and before `Tools/package.py`.

## Editing version 0.4.0

The scene is already populated. The latest market, Centrum and arcade meshes are grouped under `TURKU_CITY_UPDATE_041`; earlier city details are under `TURKU_CITY_UPDATE_040`. Superseded objects are disabled and retained for review. Ordinary base-map objects and other scene roots are preserved.

For only the latest update, install `Tools/requirements.txt`, then run `python Tools/update_city_041.py`. The source record `Assets/Turku/Data/city-update-041.json` contains market registration controls, stand footprints, facade outlines, support positions and estimation labels. Each stand has its own solid/display object pair. Pavilion cores and shells, timber ribs, the Centrum shell, shopfront and each supported building part are separately selectable. Fine timber and Centrum facade detail use distance LOD culling; solid shells and collision remain.

To regenerate the earlier 0.4.0 update, install `Tools/requirements.txt`, then run `python Tools/update_city_040.py` from the project folder. It reads the bundled OSM data, so no network download is required. The update removes its own previous scene objects and recreates them; it refuses to proceed if its saved scene subtree was manually changed. Modified mesh assets use the existing `.regenerated` protection. Resolve any proposals before committing. Copy a generated object to `ManualEdits` and disable its generated counterpart if you want to author it by hand; that change intentionally stops automatic regeneration until you choose how to preserve it.

The hall and six boats have dedicated meshes. Signs, markings, bikes and shopfronts are combined into 128 m batches to limit renderers. To change an individual item, edit its source/generator placement and rebuild; these combined batches are not individually editable prefabs. New storefront names are in `Tools/shopfront_geometry_040.py`. The map and scene data stay in metres.

The skating-tree adjustment preserves the original tree CSV in `Tools/sources/trees-before-040.csv`; it removes matching saved trunk collision triangles as well. Do not restore that CSV without checking the track for obstructions.

# Editing and regeneration

## Tori facade layer (0.4.3)

The latest Tori work is saved under **Turku - Tori reference facades**. Each of
the seven building groups has a solid mesh with collision and a separate facade
mesh with distance culling. Original building parents remain disabled for review.
`Tools/tori_geometry.py` contains the editable facade designs; the geographic
footprints still come from `Assets/Turku/Data/map.geojson`.

Run `python Tools/update_city_043.py` after the earlier city updates to regenerate
this layer, then `python Tools/validate_tori.py`. Its scene-fragment and mesh
guards preserve manually modified files. Twelve superseded generic shopfronts
are removed from their shared batches while other shops are retained; the 042
coverage and mesh records are updated explicitly. Do not delete either update's
record when regenerating. No regeneration is needed to play the delivered scene.

The source photographs establish architectural appearance, including a July
2012 corner view. Their historical advertisements are not current tenant data.
See `TORI_UPDATE_043.md` for the limits and diagnostic previews.

## In Unity

1. Open the delivered world scene.
2. Choose **Turku → Save editable copy** and use that copy for your work.
3. Buildings are individually selectable under `TURKU / Buildings / Chunk_*`. Each shell contains LOD0 and LOD1 objects. Geometry and collision are already stored as native readable Mesh assets.
4. Move, rotate, scale or replace the building group. For bespoke replacement meshes, also update its collider and LOD renderers. The delivered meshes use world-space vertex coordinates; use a parent group for placement rather than assuming each mesh has a centred pivot.
5. Keep new objects under `ManualEdits`. Saving a working copy protects the delivered baseline scene.

Meshes are editable through the included source generator and any suitable mesh-editing tool. This project does not include ProBuilder or a custom vertex-editing GUI. Terrain is chunked mesh terrain, not a Unity `TerrainData` asset with paint brushes.

## Regenerate offline

Python is needed only for regeneration, not for playing:

```sh
python -m pip install -r Tools/requirements.txt
python Tools/build_world.py
python Tools/validate_project.py
```

Run these commands from the project root, preferably with Unity closed. The generator reads the bundled clipped source database and elevation samples; it makes no network requests.

- `Assets/Turku/Data/map.geojson`: local metre footprints, paths, parks, walls and tags. Edit coordinates or a building's height/levels/roof tags here.
- `Assets/Turku/Data/elevation.json`: original queried elevation samples and grid description.
- `Assets/Turku/Data/registration.json`: coordinate registration and boundary.
- `Assets/Turku/Data/trees.csv`: instanced tree placements. Columns are x, y, z, scale and rotation in degrees. Direct CSV edits change visual instances. To update the associated trunk colliders consistently, change the source map/tree generation and regenerate.
- `Tools/build_world.py`: terrain, dimensions, palette, roof and simplification rules.

The generator records SHA-256 hashes in `Tools/generated-files.json`. When an output has changed since generation, it leaves that file intact and writes a `.regenerated` proposal beside it. **It preserves the whole file; it does not merge individual Unity objects.** Review proposed changes in a copied project. Changes to an asset's `.meta` file are also preserved.

The generator does not delete obsolete assets automatically. This avoids deleting manual work; unused meshes can be removed after you verify a new scene.

Source feature IDs are retained in object and mesh names, so a building can be traced back to its data entry. OSM-derived database modifications must retain the ODbL licence.

## Performance settings

- Buildings: simple LOD0 shell and a simplified LOD1 shell. Distant LODs omit the separate facade mesh.
- World: 128 m grouping, separate terrain/streets/buildings/bridges/water/vegetation/props.
- Trees: shared near/far mesh, GPU instancing, 128 m batches, 220 m LOD switch, 900 m perspective cull. The overhead view shows all trees using the simpler mesh.
- One shared material using surface IDs; individual window panels are combined per building, with no per-window GameObjects or textures.
- Static batching flags on static objects, plus URP SRP batching.
- 110 m shadow distance, 2× MSAA, no realtime light per streetlight.

Chunks support culling and editing. They are not additive streaming scenes: the complete world and collision are loaded. Occlusion has not been baked and no target-PC performance guarantee is made.

## Individual windows

`Data/facade-placements.json` records each opening centre (the bottom centre in world metres), horizontal right vector (X,Z), width, height, kind and evidence basis. To change a layout, copy that building ID and its array to `Data/facade-overrides.json` under `buildings`, then adjust the records and rebuild. Overrides are source inputs and are never overwritten by the generator. A record outside the authorised map boundary is omitted. Most generated records are estimates, not a manual photographic survey.

Roads and visible terrain are rebuilt together. `Collision_Terrain_*` stores the continuous supporting surface; `Terrain_*` stores the visible ground with road/paving cut-outs. This prevents competing surfaces from flickering.


## City details and lighting (0.3.0)

`Tools/city_details.py` holds the market, parking and road-detail generation rules. `Assets/Turku/Data/street-details-source.json` contains their clipped OSM records. `city-detail-placements.json` is the generated placement record. Landmark finish/height estimates are explicit in `BUILDING_TAGS`; facade profiles live in `Tools/facade_geometry.py`. Individual authored opening overrides continue to take priority.

All detail meshes are saved under `Assets/Turku/Meshes/Detail_*` and placed in the scene. Edit their objects directly or add replacements under `ManualEdits`. Source building OSM IDs remain in object names.

The `Turku date time and streetlights` scene object exposes UTC date, actual-clock mode, time speed and a 1–48 active-light limit (new component default 24). `streetlights.csv` lists luminous head positions. No city meshes are created at runtime. The light pool alone is transient and cleans itself up on disable. Sun/moon calculations run offline; no API key or live network request is required.

## Current landmark layer

Library, Wiklund, Kupittaa station, St1, real shop lettering and shrubs live under
`Turku - landmarks and streetscape`. `Tools/update_city_042.py` regenerates this
layer after the previous generators. It protects its scene fragment and mesh
hashes; it also refuses to overwrite changed tree data or trunk colliders.
See LANDMARKS.md for source evidence and exact modelling limits. The record in
`city-update-042.json` includes every placed/omitted mapped business and all
landmark dimensions. Rebuilds do not automatically merge hand-edited geometry.

## Student player

The visible student is stored in `Assets/Game/Characters/Student` and attached
to the existing player in the saved scene. The editable prefab, source model,
camera controls and regeneration order are described in
[STUDENT_CHARACTER.md](STUDENT_CHARACTER.md). Run the character generator last
when rebuilding world layers.

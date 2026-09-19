> Historical 0.1.3 update notes. For the current expanded 0.2.0 project, read [WEST200_UPDATE.md](WEST200_UPDATE.md). The complete ZIP includes the expanded scene.

# Trees and textures update · 0.1.3

## Import into your working project

1. Back up any mesh or material assets you have manually edited.
2. In Unity, choose **Assets → Import Package → Custom Package**.
3. Select **Turku_Trees_Textures.unitypackage** and click **Import** with its assets selected.
4. Wait for the asset/shader import, then use your existing scene and press Play.

The package contains `Assets/Turku/Meshes`, `Assets/Turku/Materials` and `Assets/Turku/Textures`, with their metadata and credits. It includes no `.unity` scene, C# scripts, Packages or ProjectSettings. Existing asset GUIDs are retained, so the placed objects keep their references. Importing replaces the included mesh/material assets, including any personal edits to those assets. Scene object positions and hierarchy are unaffected.

The full `TurkuWorld.zip` contains the same updates plus the complete project and tools. To update using that ZIP, merge the three folders above and their `.meta` files into your existing project. Copy `Tools` and `Documentation` too if you use the offline generator. Preserve your own scene files.

## Appearance

- Rounded broadleaf crowns with branches and bark texture, using two shared tree meshes (392 triangles nearby; 74 far away).
- 4,137 original tree positions, trunk collision, instancing and distance culling retained. No tree GameObjects added.
- Eight tiling colour textures: plaster, brick, wood siding, asphalt, paving, grass, roof tiles and bark. The original downloadable preview maps are included; Unity imports them at a maximum of 1024 pixels, with mipmaps, compression and anisotropic filtering.
- Plaster, brick, wood, concrete, glass and metal facade styles. Windows, frames, sills/plinths and doors remain lightweight shader details.
- Metal roof seams, tile/felt roof surfaces, textured paths and embankments, and restrained water highlights.
- One shared material; no per-window meshes, unique texture per building or added terrain geometry.

## What is known and what is estimated

Among the 1,472 rendered building shells/parts, the existing OSM data supplies 471 wall material tags, 446 roof material tags, 322 wall colour tags and 192 roof colour tags. These are source tags, not survey verification. The source may be incomplete or older/newer than the screenshot.

Explicit hexadecimal colours are used where present. Named labels such as yellow, red and white use estimated architectural paint tones. Missing wall materials default to plaster; roof defaults and surface scale are estimates. Textures are generic materials, not photographs of those exact Turku buildings. No Google Street View facade survey was performed. Exact window/door layouts and tree species remain estimates.

The river, street layout, terrain elevations, building footprints and original positions are unchanged by this update.

## Editing and regeneration

The shader reads the surface class from vertex colour alpha (ID / 32). IDs and material rules are in `Tools/surface_style.py`; colour RGB remains the surface tint. Do not use colour alpha as transparency on these opaque meshes.

`Tools/tree_geometry.py` defines both tree LODs. `build_world.py` now uses these styles automatically. The separate `apply_visual_update.py` updates an original baseline; you do not need to run it to use the delivered assets. The normal generated-file hash guard continues to preserve edited files as `.regenerated` proposals.

## Verification

The full saved scene is byte-identical to 0.1.2. All 3,530 non-tree mesh geometry/UV buffers, all existing asset GUID metadata, and the tree-position file were compared with the previous ZIP. The 134 asset-name mismatches are corrected. Texture hashes, assignment references and import settings were checked. Tree normals, winding and bounds passed checks. The map geometry, spawn-ground and bridge-surface checks passed.

`trees-materials-preview.png` and `facades-materials-preview.png` were rendered using a separate OpenGL renderer with the delivered meshes and textures. Its lighting and shader approximation differ from Unity.

**Not run here:** Unity import, URP shader compilation, package import, Play Mode, or target-PC performance. The user reported that the previous scene works; this update still needs its own Unity check.

## Sources

All eight texture maps are from [ambientCG](https://ambientcg.com), under [CC0 1.0](https://docs.ambientcg.com/license/). Individual URLs and SHA-256 hashes are in `texture-sources.json`. The credited source bytes are unchanged; tint and tiling are applied in the shader.

Unity reference: [sharing texture sampler states](https://docs.unity3d.com/6000.3/Documentation/Manual/SL-SamplerStates.html).

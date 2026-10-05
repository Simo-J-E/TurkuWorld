# Version 0.4.1 checks actually run

3 October 2026. **All five commands in the GitHub workflow passed locally** with
Python 3.12, NumPy 2.3.5, Shapely 2.1.2 and Pillow 11.3.0. GitHub Actions has not
been run remotely for this ZIP. The 0.4.0 record is preserved in VALIDATION_040.md.

## Passed on this saved project

- Repository metadata pairs, unique GUIDs, package JSON, required files, real
  image bytes and GitHub's per-file size limit.
- **6,466 native meshes**, indices, normals, map bounds, main-object filenames,
  **8,699 transforms**, and **14,767 external references**. Counts include LODs,
  collision meshes and disabled earlier versions.
- All eight credited texture JPEGs decode and match source SHA-256 hashes.
  The texture check that failed on GitHub remains enforced.
- **1,613 base building LOD groups** plus **4 detail LOD groups**. The checker now
  distinguishes building groups from the added facade-detail culling groups,
  while checking renderer references and thresholds for both.
- **12,356 base road/ground samples**, **5,594 resurfaced-road samples**,
  **2,303 crossing stripe samples**, eight bridge axes and **1,615 bridge approach
  samples**. Existing road, bridge, sign, boat and skating-route checks still pass.
- **31 market stands** inside the outline and clear of the diagonal circulation
  routes, **33 cafe tables**, no overlapping stall footprints. The smallest
  measured stand gap is **1.103 m**; the central diagonal corridors are 4 m wide.
  This is a representative trading arrangement, not surveyed stall occupancy.
- Actual saved pavilion roof coverage and closure, **176 Centrum roof samples**,
  **48 clear covered-walkway samples**, **519 column cap pairs**, and **1,896
  downward-facing soffit samples**. **497 inferred columns** avoid mapped path
  centre lines by at least 0.95 m. The 22 Centrum columns are separately recorded.
- Source and serialized scene agree on **35 m/s Shift speed**; both Shift keys
  are handled. Movement-step bounds were checked mathematically, including long
  frame cases. This is not a player collision or input-device test.
- Regeneration protection tested on temporary copies: an edited 0.4.1 scene
  subtree is rejected; a modified asset is preserved and receives a separate
  .regenerated proposal. The delivered scene was unchanged by the test.
- Five current independent OpenGL views reviewed: whole-map overhead, market
  overhead, market street level, Centrum corner and covered walkway. These show
  the actual saved active meshes but approximate materials and lighting.

Reports: validation.json, city-update-validation.json, detail-validation.json,
market-arcade-validation.json, repository-check.txt and
edit-preservation-041-validation.json. Earlier preview and astronomy reports are
historical and do not constitute new Unity tests.

## Not run

**Unity Editor import/scene opening, C# compilation against Unity assemblies,
URP shader compilation, PhysX walking/jumping/bridge traversal, executable builds
and target-hardware profiling were not run.** No Unity Editor/licence is available
here. Optional tree-sitter C# syntax parsing was also unavailable. Previous user
confirmation of an older map does not validate this release's Play Mode.

No exhaustive Street View survey of every facade, column, window or sign was
performed. The 497 generic arcade supports are estimates. The market diagram is
schematic; facade heights and many decorative details remain estimated.

## Run in Unity after import

Use Unity **6000.3.10f1**, open Assets/Turku/Scenes/TurkuWorld.unity, then choose
**Turku → Run loaded-scene checks**. This checks the actual player/camera/capsule
configuration, saved Shift speed, a PhysX ray below spawn, loaded bridge colliders
and reported shader import errors. It writes Documentation/unity-local-checks.txt.

Press Play and click the Game view. Walk with WASD, hold either Shift key for
super speed, jump with Space, and check both bridge ends, the market diagonals,
Centrum's covered walkway and courtyard passages. F enables free flight, M shows
the overhead map, N previews night lighting, and F2 restores real time. These
interactive checks and target-device FPS remain for the local Editor.

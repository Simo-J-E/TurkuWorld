# Version 0.4.0 checks actually run

2 October 2026. All four commands in the GitHub workflow passed locally with **Python 3.12**, NumPy 2.3.5, Shapely 2.1.2 and Pillow 11.3.0. The workflow has **not** been run remotely on GitHub. The packaged reports are `validation.json`, `detail-validation.json`, `city-update-validation.json` and `repository-check.txt`.

## Passed

- Repository index: required files, Unity metadata pairs, unique GUIDs, package JSON, file sizes below GitHub's 100 MiB limit and no unresolved Git LFS image pointers.
- Decoded **6,289 saved native meshes**, including LODs, disabled originals and colliders. Checked bounds, indices, normals, names and reference integrity. All main-object names match their filenames, including tree trunk collision assets.
- Eight texture JPEGs decode successfully and match their credited source SHA-256 values. Material references, mipmaps and 1024-pixel Unity import limits pass. The original failure was reproduced before restoring the missing JPEG bytes; the hash check remains enforced.
- Saved scene: **8,515 transforms**, **14,273 external references**, hierarchy, collider references, building LODs and Input System configuration.
- Base roads: **12,356 triangle samples** against saved ground. New roads: **5,594 samples**, with approximately **0.081 m** clearance above collision terrain. **19 tiny collision seams** (total 0.191 m²) were repaired at the original elevation with 3 cm overlap.
- Eight bridge axes and **1,615 approach samples**; **65** points outside the authorized boundary skipped. Maximum tested endpoint discrepancy **0.00000345 m**. This is geometric agreement at sampled points, not a PhysX traversal result.
- **9,055 roof cap triangles**, vertical closures on **941 sloping roofs**, and **1,256 coverage samples** on the new hall roof. Courtyard holes remain intentional.
- **375 crossings / 2,303 stripe samples** checked against saved paint meshes and carriageway masks. **1,009 sign placements** checked outside driving surfaces. This does not verify every real-world sign or road regulation.
- **750 skating surface samples**, approximately **499.1 m** closed route, and removal of the one obstructing generated tree together with its collision trunk. **4,347 trees** remain.
- Six distinct boat meshes with saved walkable collision; **164 fictionally named shopfronts**, **9 pavement terraces** and **626 parked bicycles**.
- Preserved earlier market/lighting checks: **24 stalls**, minimum 3 m stall aisles, **689 lamp positions**, maximum **48 active point lights**.
- Manual-edit protection tested using temporary copies: an edited update subtree stops regeneration; a hand-edited mesh remains intact and receives a separate `.regenerated` proposal. The delivered scene was unchanged by this test. See `edit-preservation-validation.json`.
- Reviewed six independent OpenGL previews of the actual saved geometry: whole-map overhead, bridge, boats, skating route, hall and shopfront. These are included in `Previews` with their rendering limitations.

The complete ZIP was checked for CRC integrity and byte-for-byte agreement with the indexed source files. Unity caches and local test artifacts are excluded; `.gitignore`, `.gitattributes` and `.github` are included.

## Not run

**Unity Editor import/scene opening, C# compilation against Unity assemblies, URP shader compilation, PhysX walking/jumping/bridge traversal, executable builds and target-device profiling were not run.** No Unity Editor/licence is available here. Prior user confirmation of an older scene does not test this release.

Optional tree-sitter C# syntax parsing was unavailable in this run. The existing C# astronomy implementation is unchanged; `astronomy-reference-checks.json` is a historical report, not a new run of the Unity component. No exhaustive photographic survey of every facade, window or sign was performed.

## Check after opening in Unity

Open `Assets/Turku/Scenes/TurkuWorld.unity` with **Unity 6000.3.10f1**. After import, choose **Turku → Run loaded-scene checks**. It checks a real PhysX ray at the spawn, loaded collider references and currently reported shader errors, then writes `Documentation/unity-local-checks.txt`.

Enter Play Mode, walk onto both ends of Auransilta and Kirjastosilta, check the corrected skating route, courtyard passages and market aisles. Press **N** to inspect night lighting, **F2** to restore the real clock, and **M** for the map overhead view. Use **Turku → Inspect** for landmark bookmarks. Local Unity verification remains required before treating this as a tested game build.

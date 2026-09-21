# Version 0.3.0 checks actually run

20 September 2026. Static asset and saved-geometry checks: **PASS**. Detail regression checks: **PASS**. Machine-readable results are in `validation.json` and `detail-validation.json`.

- Decoded **5,503 native meshes**. Checked vertex/index data, normals, asset names, clipping and bounds.
- Resolved saved scene references, transform roots, normalized rotations, colliders, building LODs and Input System configuration.
- Checked **12,356 road triangles** against supporting collision terrain. Raised road skins remain approximately 0.045 m above their support.
- Sampled all eight mapped bridge axes and **1,615 approach points** across three lanes of each entrance. **65** prospective points beyond the map boundary were excluded. Maximum tested endpoint height error: **0.000003 m**.
- Checked two-sided eaves closure on every saved building shell and counted closing faces on **941** sloping roofs. Real courtyard holes remain open.
- Checked 24 stall placements with at least 3 m between stall footprints, three pavilion records, parking/crossing data and all 479 lamp-head coordinates. URP additional-light mode and the 24-light pool are configured.
- Parsed **6 C# files** with a syntax parser, including the pinned Astronomy Engine source. Syntax parsing is not compilation against Unity assemblies.
- Ran six solar/lunar reference calculations with the pinned upstream Python implementation, including summer, winter, noon and night. These check the intended astronomical inputs; they do not run the Unity C# component. See `astronomy-reference-checks.json`.
- Checked the eight credited CC0 texture files and their material references/import limits.
- Reviewed independent OpenGL renders of the market, night lamp pools, bridge approaches, campus, CivilCity and overhead layout. These use separate rendering code and do not validate the Unity shaders.

## Not run

**Unity Editor import/scene opening, C# compilation against Unity, URP shader compilation, PhysX walking/jumping/bridge traversal, executable builds and target-device profiling were not run.** No Unity Editor/licence is available in the build environment. Prior user confirmation of an older scene does not test this release.

## Check after opening in Unity

Open `Assets/Turku/Scenes/TurkuWorld.unity` with **Unity 6000.3.10f1**. After import, choose **Turku → Run loaded-scene checks**. It checks a real PhysX ray at the spawn, loaded collider references and currently reported shader errors, and writes `Documentation/unity-local-checks.txt`.

Then enter Play Mode: walk onto both ends of Auransilta and Kirjastosilta, check courtyard passages and the market aisles, press **N** to inspect streetlight illumination, and **F2** to resume the real clock. Inspect the sun/moon over an accelerated day with **]**. Use **Turku → Inspect** for landmark Scene-view bookmarks.

`repository-check.txt` records the packaged GitHub file checks. ZIP CRC and every packaged file's SHA-256 are checked when the ZIP is written.

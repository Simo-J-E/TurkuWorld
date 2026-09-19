# Version 0.2.0 checks actually run

19 September 2026. Result: **PASS** for static asset and saved-geometry checks. See `validation.json` for the machine-readable results.

- Decoded **5,413 native Mesh assets**, including building LODs, facade panels and dedicated colliders. Checked finite positions, unit normals, triangle indices and main-object/filename agreement.
- Resolved all saved scene references and checked transform hierarchy, roots, normalized rotations, player proportions, LOD groups, collision and the new Input System configuration.
- Checked all source geometry and saved mesh bounds against X = −200 to 1996.1649 m, Z = 0 to 1048.7180 m. The eastern, northern and southern limits retain their original coordinates.
- Sampled **12,067 saved street triangles** against the actual saved supporting terrain collision. Clearance ranged from **0.04496 to 0.04501 m**, matching the intended 0.045 m lift. Vertical edge closures seal the road sides.
- Checked disjoint road/paving surface classes, ground below the spawn, collision surfaces along all eight mapped bridge axes and generated approach slopes.
- Checked saved building tops against recorded roof-inclusive total heights and counted **91,790 baked facade openings**. Their positions are mostly estimates; this is not a photo-by-photo verification.
- Verified eight texture file hashes, shared-material references, mipmaps and 1024 px import limits.
- Visually inspected independent renders of the saved roads, facades, cathedral, observatory and expanded overhead layout. Removed overlapping window layers, inward roof faces and exposed thin road edges identified in those reviews. These renders use separate OpenGL lighting, not the Unity shader.

The LookAtDirect compile error was corrected using the published Unity 6000.3 API signature. This is an API-source check, not a Unity compile test.

## Not run

There is no installed Unity editor or licence in this environment. **Unity import/scene opening, C# and URP shader compilation, PhysX/CharacterController traversal, executable builds, FPS and memory profiling were not run.** Static bridge ray tests do not prove interactive traversal. The earlier working scene was confirmed by the user; that does not constitute testing this new version.

## Quick check in Unity

Open the project in Unity **6000.3.10f1**, wait for import, then open `Assets/Turku/Scenes/TurkuWorld.unity`. Choose **Turku → Validate scene references and collision**. Enter Play Mode and walk the waterfront, cross Auransilta and Kirjastosilta, and inspect the bridge approaches and courtyard passages. F toggles inspection flight; M opens the clear overhead map.

Optional editor reference check, not run here:

```sh
Unity -batchmode -projectPath /absolute/path/to/TurkuWorld -executeMethod TurkuWorld.Editor.ProjectSetup.BatchValidate -quit -logFile unity-validation.log
```

Git/package validation is recorded in `repository-check.txt`. The ZIP contains the source project, not Unity caches or editor binaries.

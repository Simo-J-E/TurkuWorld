# Checks actually run

## Wiklund, library and bus-stop fixes — 12 October 2026

The new saved-mesh checks passed: 274 ground-contact rays around Wiklund,
36 samples across four library stair treads, the landing and stair collider,
all 98 stop-sign directions, 45 road-facing freestanding shelters and 278
grounded stop/bench supports. The covered Käsityöläiskatu stop has a saved
arcade ceiling with headroom. Shelter roofs stay clear of their stop signs.
All earlier student and Tori scene objects are preserved.

All nine current workflow checks passed locally, including repository metadata
and the earlier road, collision, arcade, landmark, Tori and student checks.
Python and C# syntax parsing passed. No remote Actions run was triggered.

Independent renders show the grounded Wiklund frontage, library entrance and
bus stops; six views were visually reviewed. These do not validate Unity's URP
rendering or PhysX traversal.
See STREET_FIXES_045.md and street-fixes-validation.json.

## Student addition — 11 October 2026

The student checks passed for 11 saved mesh parts, 3,580 triangles, a 1.781 m
body, complete prefab/scene joints, non-static visible renderers and the saved
third-person camera. The complete body fits 4:3, 16:9 and 21:9 frames; it occupies
34.4% of screen height at the default distance. The scene preservation comparison
found 34,922 unchanged documents, three player/camera changes and 47 new character
documents. Tori building geometry remains unchanged.

C# syntax parsing passed for ExplorerController, StudentAvatar and SceneChecks.
The independent front/back/walking-pose preview and default camera framing were
visually reviewed. This is not Unity compilation or runtime testing. Unity
import, animation, camera collision and URP rendering remain to be checked in
Play Mode. See STUDENT_CHARACTER.md and student-validation.json.

## Earlier landmark baseline — 4 October 2026

4 October 2026. **All six commands in the GitHub workflow passed locally** with
Python 3.12, NumPy 2.3.5, Shapely 2.1.2 and Pillow 11.3.0. No remote GitHub
Actions run was triggered. These are static saved-scene checks, not a Unity build.

## Passed on this saved project

- Repository metadata pairs, unique GUIDs, package JSON, tracked project roots,
  real image bytes and GitHub's per-file size limit. Largest file: the 18.51 MiB
  world scene; no Git LFS is required for the delivered files.
- 6,677 native meshes, 8,916 transforms
  and 15,190 external references. Mesh names match
  filenames, including tree-trunk collision assets. Bounds, indices and normals
  are valid. Counts include LODs, collisions and disabled historical objects.
- All eight credited texture JPEGs decode and match the credited SHA-256 hashes.
  The check that failed in the supplied GitHub log remains enforced.
- 1,613 base building LOD groups plus
  200 detail groups, with valid renderer references
  and thresholds. Trees remain instanced. The scene is chunked, not streamed.
- 12,356 original road/ground
  samples, 5,594 resurfaced-road samples and
  2,303 crossing stripe samples. Existing bridge,
  boat, skating-route and collision-seam regression checks also passed.
- 31 market stands remain inside the outline, separated by
  at least 1.103 m and clear of diagonal walking aisles.
  There are 33 cafe tables and 8 planted
  market beds. Trading occupancy remains representative, not surveyed.
- 459 column cap pairs,
  1,849 downward-facing soffit samples and
  48 clear Centrum arcade samples passed.
- 210 active new landmark/streetscape meshes with saved
  collision where specified. 1,715 landmark roof samples,
  both small historic library wings, 132 rail retaining
  wall rays, 440 saved stair-tread samples and two open
  platform entrances passed. Four ground chunks are clipped around the cutting.
- 443 real-name shopfronts match their OSM records.
  All 594 source businesses have a coverage record. The old fictional batches
  are inactive. Omitted shops and custom landmark directories are explicit.
- 5,898 shrubs including the market beds, with chunked detail culling.
  No current tree crown/trunk was found overlapping the new station/fuel masks;
  the clearing guard therefore removed zero additional trees in this pass.
- All 3,347 recovery samples are inland, clear of mapped
  buildings and supported by the saved ground mesh. Maximum recorded height
  discrepancy is 0.000050 m. Runtime obstacle checks
  and nearest-sample selection are wired into the controller, but not executed
  in Unity here.
- Both Shift keys, saved 35 m/s walking speed, <=0.25 m collision substeps,
  Input System-only input and hold-Space jump configuration were checked.
- Manual-edit protection passed on isolated temporary copies: a changed landmark
  scene fragment is rejected; an edited mesh is preserved with a separate
  regeneration proposal. The delivered scene was unchanged by that test.
- All Python tools passed syntax parsing. Eight final independent OpenGL views
  were rendered from active saved meshes and visually reviewed: library exterior,
  modern-library street view, Wiklund, market, station overview/platform, St1 and
  the whole authorized area. These approximate lighting/materials and do not
  validate URP. Previews and source/estimate records are included.

## Reproduce static checks

Install Tools/requirements-ci.txt, run git add, then run:

```text
python Tools/check_repository.py
python Tools/validate_project.py
python Tools/validate_city_update.py
python Tools/validate_details.py
python Tools/validate_market_arcades.py
python Tools/validate_landmarks.py
python Tools/validate_tori.py
python Tools/validate_student_character.py
python Tools/validate_street_fixes.py
```

Reports: validation.json, city-update-validation.json, detail-validation.json,
market-arcade-validation.json, landmark-validation.json, repository-check.txt,
and edit-preservation-validation.json. Historical validation files are clearly
separate and are not substitutes for new Unity testing.

## Not run

**Unity Editor import/scene opening, C# compilation against Unity assemblies,
URP shader compilation, PhysX/Play Mode walking, stairs, jumping, water recovery,
bridge traversal, application builds and target-hardware FPS were not run.**
No Unity Editor is installed in the production environment. No full facade/logo
or exhaustive Street View survey was performed. See LANDMARKS.md for remaining
estimates, omitted stores and unavailable municipal 3D data.

## Run in Unity after import

Open Assets/Turku/Scenes/TurkuWorld.unity in Unity 6000.3.10f1 and choose
**Turku → Run loaded-scene checks**. It checks loaded references, a PhysX ray below
spawn, bridge colliders and reported shader errors, writing
Documentation/unity-local-checks.txt.

Press Play. Walk through the market diagonals and Centrum arcade, climb both
station staircases and enter the concourse, cross both ends of each river bridge,
hold Space through several landings, and enter the river from both banks. Use
Shift for super speed, F for flight, M for overhead, N for night inspection and
F2 for the actual clock. Check frame rate on the target PC. These are pending
local runtime checks, not results already claimed here.

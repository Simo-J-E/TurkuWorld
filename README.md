# Turku World — Version 1

One complete Unity project, with the city and student already saved in the scene.
This is the Turku world module for **Greater Good**. No earlier download, patch,
Python generation or manual building placement is needed to play.

**Project version:** 1.0.0 · **Unity:** 6000.3.10f1 · **URP:** 17.3.0

## Open and play

1. Extract `TurkuWorld-v1.0.zip` into a new folder.
2. On Windows, run `OPEN_TURKU.cmd`; on macOS, run `OPEN_TURKU.command`.
   Alternatively, add the extracted `TurkuWorld` folder in Unity Hub.
3. Use Unity **6000.3.10f1** and let packages and assets finish importing.
4. Open `Assets/Turku/Scenes/TurkuWorld.unity`, press **Play**, and click the Game view.

If Unity asks to restart for the Input System, accept. **Turku → Open playable
world** opens the saved scene; **Turku → Frame whole map** frames the city.
If import fails or the Turku menu is missing, check the first red Console error.

## Included in Version 1

- The complete registered city area, including the 200 m western extension.
- Dedicated Tori facades, market pavilions, Centrum arcade, library, Wiklund,
  Kupittaa station, bridges, roads, trees and street lighting.
- Wiklund walls grounded along the sloping street, library entrance stairs
  and landing with collision, and all **98 mapped bus stops** oriented toward roads.
- A visible student in **purple haalarit and a black T-shirt**, with walking and
  jumping poses, third-person and first-person cameras.
- Marilyn / Vegas entrance with pink and blue lights, warm doors and eight
  student guests from **21:00 to 05:00 Turku time**, including summer time.
- A clear Game view by default; controls, clock and credits are under **F1**.
- Editable scene, native mesh assets, source data, generation tools and checks.

Building exteriors and landscape details are simplified; interiors and working
lifts are not included. This is a geographic prototype, not a surveyed city model.

## Controls

| Control | Action |
|---|---|
| WASD + mouse | Walk and look |
| Shift | Super speed: 35 m/s walking, 105 m/s flying |
| Hold Space | Jump again when you land |
| V | Switch third person / first person |
| Alt + mouse | Orbit the student in third person |
| Mouse wheel | Change camera distance; zoom in overhead view |
| F | Fly / return to the last walking position |
| Q / E | Fly down / up |
| M | Overhead view |
| R | Return to the starting point |
| Esc / click | Release / capture the mouse |
| F1 | Show/hide help, Turku clock and credits |
| N | Inspect day/night |
| F2 | Resume real time |
| [ / ] | Slower / faster simulated time |

Entering the river returns the player to a usable sampled bank after ground and
capsule-clearance checks. The student is visible in third person by default.
For the nightclub preview, choose **Turku → Inspect → Marilyn at 22.00**.
F2 returns to the real clock. The evening schedule follows the world clock;
changing the simulation time also changes the nightclub activity.

## Folder guide

| Folder | Contents |
|---|---|
| `Assets/Turku` | Map scene, world meshes, materials, data and world scripts |
| `Assets/Game` | Student character and space for game-specific work |
| `Packages`, `ProjectSettings` | Unity dependencies and project settings |
| `Documentation` | Current world, editing, accuracy, credits and validation guides |
| `Documentation/Previews` | Selected saved-geometry inspection images |
| `Documentation/Reports` | Current static check results |
| `Documentation/Sources` | Source references, attribution and generation inventories |
| `Tools/Generation` | Editable world and character generators, named by purpose |
| `Tools/Checks` | Individual saved-project checks |
| `Tools/Previews`, `Tools/Resources` | Preview renderers, licensed font and generator records |

There is one project release and one playable world scene. `VERSION` is the
release number; the Unity bundle version matches it. Internal mesh IDs remain
stable so asset links and generation records continue to work.

## Working on the project

Use **Turku → Save editable copy** before editing the scene. Put additions under
`ManualEdits` or in `Assets/Game`. Keep every asset's `.meta` file with it.

- [World and landmarks](Documentation/WORLD.md)
- [Student character](Documentation/CHARACTER.md)
- [Editing and generation](Documentation/EDITING.md)
- [Accuracy and limitations](Documentation/ACCURACY.md)
- [Checks and Unity testing](Documentation/VALIDATION.md)
- [GitHub setup](Documentation/GITHUB.md)
- [Credits and licences](Documentation/CREDITS.md)

For the complete static check suite:

```sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
```

To create a single distributable source project ZIP, run `python Tools/package.py`.
Meshes use lossless vertex ordering and compact indices. Diagnostic previews
are reduced for sharing; the city geometry and original texture quality remain
intact. `Tools/optimize.py` can repack meshes after source generation.
For a Windows application, install Windows Build Support in Unity and use
**File → Build Profiles**. The saved world is already in the build scene list.

Static checks are included. **Unity import, C# and shader compilation, Play Mode
and an application build have not been run here.** Preview images were rendered
outside Unity and do not verify URP or physics.

Map © OpenStreetMap contributors, ODbL 1.0. Modified EU-DEM / Copernicus elevation.

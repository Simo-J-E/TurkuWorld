# Turku World

A simple, playable Unity world for the area in your screenshot. The scene and meshes are already generated. You do not need Python to open or play it.

This is the first world module for **Greater Good**. The map module stays in `Assets/Turku`; your own gameplay systems and scenes belong in `Assets/Game`.

**Editor:** Unity **6000.3.10f1**, Unity 6.3 LTS. **Rendering:** URP **17.3.0**.

**Street fixes (0.4.5):** Wiklund's walls now reach the sloping ground. The
modern library entrance has solid stairs and a landing. All 98 mapped bus
stops are aligned to motor roads, with shelter openings facing the carriageway.
The earlier student character and Tori repairs are included.
[Changes and inspection views](Documentation/STREET_FIXES_045.md).

**Visible student player (0.4.4):** The scene starts in third person with a full
student character: purple patch-covered haalarit tied at the waist, a black
T-shirt and sneakers. Walking and jumping move the limbs. Press **V** to switch
camera views, hold **Alt + mouse** to look around the character, and use the
wheel to change camera distance. [Character details and preview](Documentation/STUDENT_CHARACTER.md).

**Tori facade repair (0.4.3):** Kultatalo, Teräksenkulma, Åbo Svenska Teater,
the historic Hansa frontage and entrance, KOP-kolmio and the Affärscentrum/Forum
corner now have dedicated exterior meshes based on the supplied street views.
They are already saved in the world scene. Use **Turku → Inspect → Tori** entries
to find them. See [changes, previews and validation](Documentation/TORI_UPDATE_043.md).

The library, Wiklund, Kauppatori, Centrum arcade, Kupittaa station and mapped St1 canopy have dedicated exterior models. Real mapped business names replace the earlier fictional signs. Hold **Shift** for 35 m/s exploration and **Space** for repeated jumping. Everything is already placed in `Assets/Turku/Scenes/TurkuWorld.unity`. See [landmarks and remaining limits](Documentation/LANDMARKS.md). Earlier road, bridge, boat and texture repairs are included.

## Start on GitHub

Extract the ZIP and publish the **contents of `TurkuWorld`** as the repository root using GitHub Desktop or Git. The `.gitignore`, `.gitattributes`, `.editorconfig` and GitHub Actions workflow are included. No Git LFS setup or CI secrets are needed for this baseline.

[GitHub setup instructions](Documentation/GITHUB.md) · [Working on the game](CONTRIBUTING.md)

CI checks repository files, real image decoding and saved map geometry on pushes and pull requests. It does not build or play-test Unity. Keep `.meta` files tracked, and commit `Packages/packages-lock.json` after Unity creates it on the first successful import.

## Open and play

1. Close Unity and extract this ZIP to a new folder for a clean start.
2. On Windows, double-click **`OPEN_TURKU.cmd`** inside the extracted `TurkuWorld` folder. It starts Unity with the actual map scene explicitly selected. On macOS, use `OPEN_TURKU.command`.
3. Use Unity **6000.3.10f1** and allow the first package download and asset import to finish. You can also add the project folder in Unity Hub; the updated startup script opens the saved city on first import.
4. The Scene view frames the city. The Hierarchy contains **TURKU - original map + 200m west - metres**, with Terrain, Buildings, Streets, Bridges, Water and other groups beneath it. If needed, choose **Turku → Open playable world**, then **Turku → Frame whole map**.
5. Press **Play**, then click the Game view.

If Unity requests a restart after installing the Input System package, accept it. All map geometry is saved in `Assets/Turku/Scenes/TurkuWorld.unity`; there is no generation step before playing or editing.

If Unity still shows an empty scene, open that `.unity` file from the Project window. If the Turku menu is missing or meshes do not appear, check **Window → General → Console** and share the first red error together with the Hierarchy. An import/compilation failure needs that error to diagnose; it is not a request to place buildings manually.

| Control | Action |
|---|---|
| WASD + mouse | Walk and look |
| Either Shift | Super speed: 35 m/s walking; 105 m/s flying |
| Hold Space | Jump again each time you land |
| V | Switch between third person (default) and first person |
| Hold Alt + mouse | Orbit around the character in third person |
| Mouse wheel in third person | Change camera distance |
| F | Free flight; press again to return to the last walking position |
| Q / E | Fly down / up |
| M | Overhead view aligned with the screenshot |
| Mouse wheel in overhead view | Zoom |
| R | Return to the starting point |
| Esc / click | Release / capture the mouse |
| F1 | Show or hide control help |
| N | Day/night inspection on the same date |
| F2 | Resume actual UTC time |
| [ / ] | Slower/faster simulated time |

Entering the river returns you to the nearest usable sampled bank. The player checks ground and capsule clearance before moving; if no bank is usable, the below-world fallback returns to the start. **R** always returns to the start. Buildings and lifts have exterior models; full interiors and working lift rides are outside this project.

## Included

- Approximately **2,196 × 1,049 metres**, covering the original rectangle plus the authorised 200 m western strip.
- **1,613 building shells/parts**, with individual selectable objects and two geometry LODs. This is not a count of separate real-world buildings.
- **4,314 street, path and stair segments**, plus mapped courtyards and passages.
- **8 bridge structures or visible bridge portions**, including road/rail crossings as well as river bridges.
- Instanced trees, mapped bushes and hedges, market planters, walls, embankments and **689 streetlamp positions**, with a pool of at most **48** working point lights. Trees obstructing the corrected skating route are removed along with their collision trunks.
- **431 generic real-name exterior shopfronts** from 594 mapped named businesses, plus the dedicated landmark facades. Twelve generic storefront overlays on the corrected Tori buildings were removed. The coverage record lists replaced, interior, upper-floor and uncertain locations. Exact logos and every current store are not verified.
- Terrain, collision, materials, C# player controls, a visible animated student, third-person, first-person, flight and overhead cameras.
- Editable source geometry and offline regeneration tools.
- Use **Turku → Inspect** to jump the Editor view to the updated landmarks. **N** previews the lamps at night; **F2** resumes the real clock.

## Accuracy and testing

**This is a geographic prototype, not an exact 1:1 reconstruction.** One Unity unit equals one metre. Six mapped road intersections establish the screenshot alignment, with a **6.44 m RMS fitting residual**. That residual is not an overall accuracy guarantee.

Layout comes from OpenStreetMap coordinates. Terrain uses 990 real EU-DEM elevation samples, with interpolation and documented adjustments. Heights, façades, bridge profiles and many small details are simplified or estimated. Read `Documentation/ACCURACY.md` for the differences and missing data.

**Unity was not installed in the production environment.** The scene has not been opened or play-tested in Unity here. File references, mesh buffers, clipping, spawn ground and bridge surfaces were checked outside Unity. The preview images were also rendered outside Unity and do not validate the URP shader. See `Documentation/VALIDATION.md` and `validation.json`.

## Performance and editing

Geometry is divided into 128 m chunks. Buildings have LODs, windows are baked as lightweight panels in a combined detail mesh per building, and trees share two meshes with instancing and distance culling. New shop signs and shrub chunks disappear beyond their detail distance; their geometry uses the shared material. Shadows are limited to 110 m. Frame rates have not been measured on your PC.

Use **Turku → Save editable copy** before making scene changes. Buildings can be moved, rotated, scaled or replaced individually. Keep additions under `ManualEdits`. Changing a source footprint or height is described in `Documentation/EDITING.md`.

The generator preserves modified files and writes proposed replacements with a `.regenerated` suffix. It does not automatically merge your edits.

## Build a Windows application

Install Windows Build Support for this editor version. Open **File → Build Profiles**, select Windows, and build. The world scene is already included in the build scene list. No executable has been built here.

Map © OpenStreetMap contributors, ODbL 1.0. Elevation: EU-DEM / Copernicus, modified. See `Documentation/CREDITS.md`.

# Street fixes — 0.4.5

Open `Assets/Turku/Scenes/TurkuWorld.unity`; the changes are already saved.
No regeneration is needed. The visible student and Tori facade repairs remain
in the scene.

- **Sokos/Wiklund:** the lower walls follow the terrain and extend 25 cm into
  it, closing the gap beneath the sloping street frontage. Shop glazing and
  the lift threshold start at street level. Roof heights stay unchanged.
- **Library:** the recessed modern entrance has four solid 16 cm risers,
  38 cm treads, a landing, handrails and doors. The stairs have collision and
  fit outside the building and road. The reversed entrance sign is corrected.
- **Bus stops:** all 98 mapped stops are checked against motor/bus roads.
  Footpaths, cycleways and private driveways no longer determine their
  orientation. The 45 freestanding shelters have their open side toward the
  road and back glazing away from it. The covered Käsityöläiskatu stop uses its
  existing building arcade. Supports follow the local ground. The former
  combined stop meshes are disabled to avoid duplicate stops.

Use **Turku → Inspect** for Wiklund street-level frontage, Library entrance
steps, and Bus stops – Kauppatori C3.

## Inspection views

These are independent renders of the saved geometry, not Unity screenshots.

![Wiklund street frontage](Previews/wiklund-market045.png)

![Library entrance stairs](Previews/library-steps045.png)

![Road-facing bus shelter](Previews/bus-stop045.png)

## Source and estimates

The supplied in-game screenshots identify the floating Wiklund frontage and
missing library steps. Mapped footprints and road coordinates come from the
project's bundled OpenStreetMap data.

The [library architect's project](https://jkmm.fi/work/turku-library/) and
[Penn State's exterior entrance-steps reference](https://www.flickr.com/photos/psulibscollections/45472992815/)
guide the library entrance. Stair dimensions and facade details are estimated;
this is not a surveyed reconstruction. Reference photos are not redistributed.
The bus-stop audit checks the bundled map's geometry, not current routes or
service schedules.

## Validation and editing

`Tools/validate_street_fixes.py` independently reads the saved native meshes.
It checks Wiklund ground contact, every stair tread, collision references,
all 98 stop fronts, shelter backs, ground supports, and scene preservation.
The check is included in GitHub Actions alongside the earlier project checks.
Results are in `street-fixes-validation.json`.

`Tools/update_city_045.py` regenerates this repair after updates 043/044.
It updates the existing Wiklund meshes in place and records their new hashes
in `city-update-042.json`. Make a project copy before regenerating edited
geometry. The entrance is a closed exterior model, as are the other buildings.

Unity is unavailable here. Unity import, C# compilation, URP appearance and
Play Mode stair traversal still need checking in the Editor. In Play Mode,
walk along Wiklund, climb the library steps and inspect shelter openings from
the adjacent street.

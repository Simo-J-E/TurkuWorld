# Turku World 0.4.1 — Kauppatori, Centrum and playable controls

The complete world is already saved in `Assets/Turku/Scenes/TurkuWorld.unity`.
Open with **Unity 6000.3.10f1**, URP 17.3.0, Input System 1.17.0. No generation
step is required. Press Play, click the Game view, use WASD and mouse. Hold
**either Shift key for 35 m/s super speed**. Space jumps; F toggles inspection
flight; M opens the overhead camera. The map boundary has not been expanded.

## Market changes

- Retained the mapped Kauppatori outline and three pavilion locations, in metres.
- Registered the city's **2025 trading diagram** to three pavilion centroids.
  Two diagonal routes meet at the centre; produce, flower and grower rows occupy
  the southern part, with café and daily-trader plots farther north.
- Placed **31 stands and 33 café tables**. This represents a possible market day,
  not a claim that every stall is permanently occupied or always in this position.
- Replaced the previous solid pavilion masses with thin continuous canopies,
  separate service cores, curved timber ribs, glazed ends and supporting posts.
  The long Eerikinkatu pavilion has an open passage between the cores.
- Added granite trading-grid bands and contrasting diagonal circulation paving.
  The square's perimeter planters, trees, bus stops and surrounding buildings
  remain from the previous map.

## Centrum corner

The screenshot corner was identified as the Centrum block at **Kristiinankatu
and Eerikinkatu**, containing K-Supermarket Centrum. The in-game shop is named
**RANTA MARKET**, and the upper sign **KESKUS**; real logos are not copied.

Five mapped parts are replaced in the active scene. The new exterior has a flat
roof, light panel cladding, a broad upper glass corner, horizontal glazing,
recessed retail windows, doors and display panels. The modeled frontage follows
approximately **85.9 m of exposed wall**, replacing the earlier 25 m generic
storefront. **22 square columns** support the covered walkway. The retail core
is a solid collision shell. The walkway is outside it and below the ceiling.

## Other overhangs and performance

The bundled building data was audited for low elevated parts. **497 estimated
columns** and **105 closed underside slabs** were added to qualifying parts.
High stacked floors, roof parts, balconies, glass parts, tiny strips, road/path/water
surfaces and already supported footprints are excluded by the placement rules.
These additions are not an exhaustive Street View survey and are not verified
real structural column locations. Their record distinguishes them from the
photographed Centrum colonnade.

All new pillars and shells have collision. Decorative display items use shared
materials without mesh colliders. Fine pavilion timber and Centrum facade detail
use LOD culling; the structural shells remain. Existing 128 m chunks, base
building LODs and instanced trees are retained. No target-device FPS is claimed.

Super-speed walking uses capsule movement steps of at most 0.25 m and limits
catch-up after long frames. This reduces large movement jumps; only an actual
Unity Play Mode test can confirm PhysX behavior on the user's installation.

## Reference observations and uncertainty

| Item | Source / observation | Remaining estimates |
|---|---|---|
| Market perimeter and pavilion centres | Included OSM coordinates | Original map alignment still has 6.44 m RMS registration residual |
| Trading pattern | Turku city's 2025 diagram: diagonal corridors, southern produce/flower rows, café blocks | Diagram is schematic; affine registration, stall sizes, occupancy and furniture spacing are approximate |
| Pavilion architecture | Arco exterior photograph: low canopy, timber ribs, separate cores, glass ends and passage | Heights, rib curvature, glazing segmentation and roof construction simplified |
| Centrum corner | Google Street View, 18 Eerikinkatu, panorama camera approximately 60.4496467 N, 22.2637552 E, **July 2026** | Window dimensions, vertical heights, pier sections and spacing estimated from the view |
| Supermarket identification | Official K-Ruoka store page, Kristiinankatu 8 | In-game identity and graphic design are fictional |
| Other arcade supports | OSM min-height / min-level tags and existing saved ground | No individual photographic confirmation of these 497 positions |

Visual reference pages inspected on 3 October 2026:

- https://www.turku.fi/turun-kauppatori/kauppiaana-kauppatorilla
- https://www.arco.fi/projektit/turun-kauppatorin-paviljongit/
- https://www.k-ruoka.fi/kauppa/k-supermarket-centrum
- https://www.google.com/maps — live Street View at the camera coordinates above.

The reference photographs, city diagram and Google imagery are **not bundled**
as project assets or textures. The new meshes are original simplified models.
No exact 1:1 facade or structural survey is claimed.

## Editing and checks

Look under `TURKU_CITY_UPDATE_041` in the scene hierarchy. Use **Turku → Inspect →
Kauppatori** or **Centrum covered corner** to find the changed areas. See
`EDITING.md` for protected regeneration. Old superseded objects are disabled,
not deleted. Do not enable both versions together.

The new `validate_market_arcades.py` workflow step checks saved asset references,
disabled originals, actual roof/column/soffit mesh caps, market aisle clearance,
retail size, clear arcade samples and serialized super-speed settings. The other
repository, texture, road, bridge and roof checks are retained. See
`VALIDATION.md` for the checks actually run and the Unity checks still required.

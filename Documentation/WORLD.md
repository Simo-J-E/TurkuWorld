# World and landmarks

Everything described here is included in the Version 1 scene:
`Assets/Turku/Scenes/TurkuWorld.unity`. Use **Turku → Inspect** to visit landmarks.

## City area

One Unity unit is one metre. The area is approximately **2,196 × 1,049 metres**,
including the original registered rectangle and the 200 m western strip.
The saved world contains 1,613 base building shells/parts, 4,314 mapped street,
path and stair segments, and eight bridge structures or visible bridge portions.
These are geometry counts, not a count of separate real-world buildings.

Trees are instanced. There are 689 streetlamp positions and a pool of up to 48
working point lights. Terrain, roads, buildings and collision are already saved.
Geometry is divided into 128 m chunks with building LODs and detail culling;
the complete world is loaded, without additive scene streaming.

## Tori buildings

| Building | Saved exterior |
|---|---|
| Kultatalo | Bronze mullions, blue glazing, dark spandrels and a setback glazed top floor |
| Teräksenkulma | Light metal grid, square windows, glazed retail level and flat roof |
| Åbo Svenska Teater | Ochre walls, tall windows, white pilasters, cornices and attic details |
| Historic Hansa frontage | Pale walls, trimmed windows, floor bands and hipped roof |
| Hansa entrance | Dark glazed entrance between the historic buildings |
| KOP-kolmio | Triangular mapped parts, stepped floors, horizontal glazing and lettering |
| Affärscentrum / Forum | Joined corner facade, cornices, mansard roof and dormers |

Seven solid shells have collision; seven separate facades have distance culling.
Superseded generic building objects and storefront batches are inactive. Twelve
generic shop overlays were removed from the dedicated Tori facades. The source
footprints, roads and market layout remain intact.

The updated exterior layer adds stone window reveals and projecting sills to
the theatre, historic Hansa and Forum; metal frames follow the existing glass
on the other frontages. Ground-following stone plinths close the gaps below
historic Hansa, Kultatalo, Teräksenkulma and Forum. The theatre now has a solid
attic backing below its parapet rather than exposed triangular sky gaps.

![Theatre facade and closed attic](Previews/theatre-detail.webp)

![Tori facades](Previews/tori-west-frontages.webp)

## Wiklund, library and bus stops

**Wiklund** has a department-store podium, hotel tower, horizontal cladding,
glazing, Walo rooftop details, business lettering, directory and exterior lift
doors. Its lower walls follow the terrain and extend 25 cm into the ground;
street-level glazing and the lift threshold meet the pavement.
The hotel and podium glazing now have shallow metal reveals, with canopy edge
returns, underside ribs and coping at the tower roof.

**The library** includes the historic red-masonry exterior, modern white volumes,
glazing, fins, connecting wing and courtyard. The recessed modern entrance has
four solid 16 cm risers, 38 cm treads, a landing, handrails, doors and corrected
lettering. Both the stairs and landing have saved collision.
Historic windows have projecting stone reveals and sills; modern glazing has
slim metal frames. The existing modern entrance gains a drip cap and two small
decorative wall fixtures above the clear stair and landing route.

**All 98 mapped bus stops** face their adjacent motor/bus road. There are 45
freestanding shelters with open fronts toward the road and rear glazing away
from it. The covered Käsityöläiskatu stop uses the existing building arcade.
The check suite verifies stop directions and 278 grounded supports. This covers
the bundled map data, not a live timetable or service audit.

![Wiklund frontage](Previews/wiklund-frontage.webp)
![Library entrance](Previews/library-entrance.webp)
![Road-facing bus shelter](Previews/bus-stop.webp)

## Other places and details

- **Kauppatori:** mapped outline, three pavilions, 31 representative stands,
  clear diagonal routes, cafe tables, planted beds and an approximate
  Saaristohyppely fountain with 11 nozzles.
- **Centrum and arcades:** recessed retail frontage, glazing, supporting columns
  and passable ground-level routes.
- **Kupittaa:** lowered railway corridor, retaining walls, raised concourse,
  open platform entrances, covered stairs, canopies, sleepers and tactile strips.
  The concourse now has glazing depth, roof-edge coping and standing seams,
  with metal jambs outside both existing 2.8 m platform openings.
- **St1 Kupittaankatu 20:** open canopy, columns, four pumps, islands, bollards
  and hoses; the only mapped fuel station inside the project boundary.
- **Shops and planting:** 431 generic real-name exterior shopfronts plus dedicated
  landmark facades. All 594 source businesses have an explicit coverage record
  in `Assets/Turku/Data/landmarks.json`. Mapped scrub and hedges receive shrubs.
- **Player and time:** visible student, camera modes, super speed, repeated jumps,
  sampled-bank river recovery and astronomical sun/moon lighting.

![Kupittaa concourse and platform stairs](Previews/station-platform.webp)

These building additions total 53,169 triangles in 16 mesh batches: five
structural repairs remain visible with collision, while 11 facade batches have
distance culling. All use the existing shared material and 16-bit index buffers;
no textures or runtime lights were added. Window and construction dimensions
are estimates registered to the existing model.

## Evidence and limits

OpenStreetMap geometry and EU-DEM elevation provide the geographic basis. The
image-registration RMS residual is 6.439 m; it is not a guarantee of overall
accuracy. Selected reference photos guide landmark appearance. Facade dimensions,
stair sizes, roof details and the station cutting are estimates. The station
cutting lowers the interpolated ground by up to 5.8 m.

Interiors, working lifts, exact logos and an inventory of every current shop are
not included. Business names reflect archived sources. The Tori corner reference
includes July 2012 imagery; its advertisements are not treated as current tenants.
No usable municipal 3D data was obtained from Kunta3D, and no Google imagery or
3D assets are distributed.

Images here are independent renders of saved meshes, not Unity screenshots.
See [accuracy](ACCURACY.md), [sources](Sources/REFERENCES.md),
[credits](CREDITS.md) and [validation](VALIDATION.md).

## Marilyn after 21:00

The Centrum corner has grounded dark cladding, a readable Marilyn / Vegas sign,
a warm double entrance and pink/blue light accents. Eight low-poly students
chat, greet and sway near the inner wall after 21:00, disappearing at 05:00
Turku local time. The bus shelter and the arcade route remain in place.
This is an estimated decorative layout, not a surveyed nightclub interior.

![Marilyn in the evening — independent geometry preview](Previews/marilyn-night.webp)

[The same corner during daytime](Previews/marilyn-day.webp).

The permanent footer and clock overlay are removed. F1 opens help and credits.
Use **Turku → Inspect → Marilyn at 22.00** to inspect the evening, then F2
in Play Mode to restore the real clock.

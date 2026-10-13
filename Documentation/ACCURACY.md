> See WORLD.md for the source evidence and estimates. The original map boundary plus the authorised 200 m west extension is unchanged. Road sign pole positions, shopfront layouts and boat fittings are estimates. This is not a surveyed inventory of every sign or store in Turku.

# Accuracy, estimates and missing data

## Boundary and scale

The supplied 1774 × 932 Google Maps screenshot defines the original area. The project includes the user-authorised 200 m western strip, checked against the supplied wider Google Maps screenshot. The other three boundaries and original coordinate origin stay fixed. The visible landmarks and street intersections identify central Turku, including the Aura River, Vartiovuori, Samppalinna and the visible portion of Kupittaa.

OpenStreetMap coordinates were projected into ETRS-TM35FIN (EPSG:3067). A uniform similarity transformation aligns the coordinate system to six road-centre intersections picked in the image. Geometry remains metre-based and is clipped to the resulting rectangle. The fit uses approximately 1.1252 metres per screenshot pixel, with a 6.439 m RMS control residual. The selected Hämeenkatu/Uudenmaankatu and Sirkkalankatu/Kaskenkatu coordinate anchors are approximately 621.87 m apart geodesically. These figures are derived from mapped coordinates, not field measurements.

`Assets/Turku/Data/registration.json` records every control point, coordinate, residual, transform and corner. Coordinates in `map.geojson` are local metres: its x becomes Unity X and its y becomes Unity Z. They are not longitude/latitude despite the GeoJSON container format.

The screenshot contains perspective-displaced roofs, foliage and labels. It is not an orthorectified survey image. Buildings and tree tops can therefore differ from a strict overhead view even where ground positions align. The control residual is not a bound on every feature's error. Image-edge placement remains approximate.

## What is sourced, estimated or incomplete

| Item | Basis and limitation |
|---|---|
| Geographic location and spacing | Retrieved OpenStreetMap geometry. Community mapping, not independently surveyed or verified for every object. |
| River outline and bridges | Mapped polygon boundaries, clipped to the image extent. River bathymetry and bridge engineering dimensions were not available. |
| Building footprints and courtyard holes | Mapped polygons and building parts. Parent footprints are removed where mapped parts overlap to avoid duplicate volumes. |
| Through-block passages | Mapped `building_passage` routes open the lower 3.2 m of intersected shells. Additional unmapped doors, gates and covered passages may be missing. |
| Building heights | Explicit height tags where available; otherwise mapped storeys × 3.05 m plus a small plinth, or a size/use-based estimate. Every delivered shell has a record in `building-estimates.json`. Floor counts do not establish exact metre heights. |
| Roofs | Uses roof tags where present, with low-poly simplification. Several complex, hipped, mansard and asymmetric types become simpler ridge roofs. Domes and spires use simple tent/conical forms. Untagged roofs are estimated. |
| Façades | Mapped material/colour tags where present; otherwise estimated. Individually baked window/door records use footprint and storey estimates, with reference-informed cathedral detailing and an estimated observatory profile. Most windows are not individually matched to photographs. No building interiors. |
| Terrain | EU-DEM v1.1, nominal 25 m data, queried on a roughly 50 m grid: 990 actual samples (902 original + 88 west). Smoothed and resampled to a shared 8 m mesh triangulation. The denser mesh does not increase source elevation accuracy. This is coarse surface data, not a city bare-earth survey. |
| Terrain adjustments | Land is kept at least 2.8 m high; riverbed is −3.2 m and water is +0.35 m in the local scene. These are gameplay estimates. They are not surveyed river levels or depths. |
| Local ground height | Coarse elevation may include vegetation/building influence and may underestimate hill peaks or miss abrupt slopes. Fine retaining-wall and stair elevations remain approximate. |
| Foundations | Solid plinths span sampled ground heights so shells meet the terrain. Base elevations use a local percentile, not surveyed building datum. |
| Roads | Mapped centrelines and separate sidewalks where present. Width tags are used where available; most widths are estimated by road type. Roads and supporting ground collision share the same piecewise-planar surface, with a 4.5 cm visual lift. Visible ground is cut away underneath. Widths, inferred 1.25 m sidewalk bands and small junction details remain estimated. |
| Steps | Source step routes have continuous sloping walking collision. Dedicated library and station stairs have saved treads and landings with estimated dimensions; these are not surveyed measurements. |
| Bridges | Mapped footprints, raised solid decks, continuous railing collision and 12 m approach slabs. Deck curvature, clearances, railing dimensions and approach grades are estimated. |
| Trees | Mapped positions, filtered out of building interiors, road corridors, the river and image-edge overhangs. Tree height uses a tag where available, otherwise an estimate. Shared low-poly canopy shapes; unmapped trees and shrubs can be missing. |
| Walls and fences | Mapped lines with estimated heights and simple solid geometry. Crossings with mapped paths/roads are opened for exploration. No gate mechanics. |
| Streetlights and other props | Mapped lamp positions with an estimated shared design. At night the nearest lamps use a pool of up to 48 real point lights; distant heads use emissive material. Waterfront and park detail is simplified. |
| Date differences | Current retrieved map data may differ from the screenshot's unknown imagery date. Individual buildings, removed objects, construction and altered paths were not exhaustively reconciled. |

## Source access

The original build used your screenshot for visual identification, alignment
and the boundary. Later work inspected selected Google Maps/Street View and
official exterior photographs, as recorded in WORLD.md and Sources/REFERENCES.md. No Google 3D models, tiles, aerial textures or Street View imagery
are distributed in the project.

Turku's open-data catalogue was reachable, but requests for its detailed feature layers were blocked. No city LiDAR, CityGML buildings or high-resolution terrain could be retrieved. OpenStreetMap and EU-DEM were used instead. The delivered model therefore does not claim the accuracy of Turku's official 3D city model.

The output is limited to the original registered rectangle plus exactly 200 m along its western edge. No further area from the larger screenshot is generated. Partly visible structures are cut at the boundary.

## Most useful future refinement

Replace the terrain with a local high-resolution bare-earth DTM, refine screenshot alignment using unobscured ground points, and inspect the bridge approaches and small passages in Unity. Those changes would improve accuracy more than additional decoration.

Roof heights are included in tagged total height. Roof directions use the mapped downhill compass direction. Related parts share one sampled base. The cathedral belfry’s missing lower datum is estimated at 55 m above that base to align it with the mapped supporting tower. Complex roof shapes and conflicting part tags are still simplified; this is not a measured heritage model.


## Street details and lighting

Additional source records and authored details are documented in `WORLD.md`. Street paint, bay positions, stall positions and pavilion heights are estimates. AMK and CivilCity facades are reference-informed simplifications, not individually measured windows. The date-based sun and moon use an astronomical ephemeris and a true-north angle of 0.3369295 degrees from Unity +Z, derived from the existing EPSG:3067 map registration. Atmospheric brightness and lamp photometry are artistic approximations. Boundary fascia/parapets are gameplay additions confined to the same crop.
## Market and arcade estimates

The market trading diagram is schematic and has been registered to the three
mapped pavilion centres. Stand positions, attendance, sizes and cafe furniture
are representative estimates. The Centrum corner uses observed July 2026 Street
View form but estimated vertical dimensions and pier spacing. Other new arcade
pillars are inferred from mapped low elevated building parts and have not been
individually checked against street photographs. See `WORLD.md` and
`Assets/Turku/Data/market-and-arcades.json` for the precise source/estimate split.

## Current landmark and shop estimates

WORLD.md describes the library, Wiklund, Kupittaa, market, fuel station and
planting pass. The archived OSM data supplies real shop names and associated
locations, but exact logos, elevations, window positions and storefront widths
have not been surveyed. Omitted businesses are recorded explicitly. The
estimated station cutting lowers ground by up to 5.8 m; this is a local
modelling adjustment, not new elevation data. The municipal Kunta3D page
remained blank during inspection, so no geometry was extracted from it.

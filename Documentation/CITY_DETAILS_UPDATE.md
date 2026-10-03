> Historical update record. Current delivery: version 0.4.0; see `CITY_UPDATE_040.md` and `VALIDATION.md`.

# 0.3.0: city details and geometry repairs

Open `Assets/Turku/Scenes/TurkuWorld.unity`. The city, new market objects and all repairs are saved in that scene. There is no generation button to press.

## What changed

- Kauppatori uses its mapped market-square polygon for continuous granite paving. Three low pavilions replace the incorrectly tall roof-only objects. They have metal canopies, timber sections, glazing and solid collision. Stalls, produce counters, benches, planters and the mapped open stage give the square a market layout.
- Gable end walls split at the ridge. Every building shell also has a two-sided eaves closure following its footprint, including courtyard holes. This addresses missing triangular end faces and see-through roofs.
- Bridge decks and both 18 m approaches share one unioned footprint, one height function and one collision mesh. Subdivisions inside the deck follow the arch. Railings continue along long edges and leave both entrances open.
- Asphalt is darker than granite paving. Mapped parking polygons get asphalt, painted bays and a sparse set of simple parked cars. Mapped crossing nodes get zebra stripes. Lane markings follow selected road axes. Marking dimensions and bay arrangements are estimates.
- Removed the triangle-edge skirts that created dark diagonal paving lines. Visible terrain overlaps the raised surface by 7 cm at edges to cover raster cracks; the collision terrain remains continuous.
- ICT-City, EduCity and CivilCity receive separate facade profiles informed by the university's and property owner's photographs. ICT-City has horizontal glazing and metal ribs, EduCity has dark masonry and staggered square glazing, and CivilCity has copper-coloured vertical panels and narrow glazing. These remain simplified exterior models.
- The map cut has a solid downward fascia and a visible low parapet. Existing invisible collision boundaries remain in place. Distance haze softens the cut. These boundary treatments are gameplay devices, not surveyed Turku structures. No additional city area is added.

## Sun, moon and working lamps

`Turku date time and streetlights` in the scene owns the lighting controls. It uses Astronomy Engine (MIT), the machine's UTC clock, Turku's latitude/longitude and the map's measured true-north rotation. The moon position and illuminated fraction vary with the date. A sky shader draws the sun and the changing moon phase. Lighting updates five times per second.

- **N:** switch between day and night on the same date for inspection.
- **F2:** resume the real UTC clock.
- **[ / ]:** slower/faster simulation (1x, 60x, 600x).
- For a different date, disable **Use System Utc** and enter an ISO UTC date such as `2026-12-21T12:00:00Z` in the component. Summer nights retain Turku's actual twilight.

Streetlamp heads glow and nearby lamps illuminate the ground. At most **24 shadowless point lights** are active, selected near the player. Other heads can remain emissive without allocating a light. Per-object URP light count is limited to eight. Point lights are an inexpensive approximation and may illuminate through a thin wall; no photometric survey or FPS measurement was made.

## Inspect the updated areas

Use **Turku → Inspect → Kauppatori**, **AMK ICT-City and EduCity**, or **Wartsila CivilCity** in the Editor. Walking, flight and overhead controls remain available. The saved player spawn stays on the riverside.

## References and remaining estimates

The market boundary, parking boundaries, crossings and building footprints are from the same OpenStreetMap extract as the existing world. `street-details-source.json` preserves the additional source records. `city-detail-placements.json` records the authored objects. Stall positions represent a plausible market day, not a verified current vendor plan.

Visual references were inspected, not bundled as textures:

- [Kauppatori, City of Turku](https://www.turku.fi/turun-kauppatori)
- [Pavilion architect photographs and description](https://www.schauman-nordgren.com/project/turku-market-square-pavillions/)
- [Turku AMK Kupittaa campus](https://www.turkuamk.fi/turun-amk/kampukset/kupittaan-kampus/)
- [ICT-City exterior](https://www.teknologiakiinteistot.fi/premises/ict-city-2/)
- [EduCity](https://www.teknologiakiinteistot.fi/premises/educity/)
- [CivilCity exterior and Wärtsilä tenancy](https://www.teknologiakiinteistot.fi/premises/civilcity/)
- [Wärtsilä's CivilCity and IndustryCity premises](https://www.teknologiakiinteistot.fi/wartsilassa-tyontekijat-houkuttelevat-porukkaa-toimistolle/)
- [Astronomy Engine source and documentation](https://github.com/cosinekitty/astronomy)

Google Maps returned its JavaScript placeholder in this environment; live Street View imagery was not inspected. The accessible primary photographs above supplied the visual references. This update reconstructs the mapped CivilCity office; IndustryCity has not been reconstructed. All individual window dimensions and locations, pavilion heights, detailed roof profiles, parking bay counts and furniture designs remain estimates. Landmark heights explicitly overridden in `city_details.py` are estimates, not new measured OSM heights. The existing 6.44 m screenshot-registration residual and coarse terrain-data limitations still apply. EduCity's complete terraced massing and each facade's exact panel schedule still require better survey/reference data; this version improves its finish and scale but is not a precise architectural replica.

## Verification

See `detail-validation.json`, `validation.json` and `VALIDATION.md` for the checks actually run. Independent preview images are geometry reviews outside Unity. They are not Unity screenshots or proof of runtime lighting/physics. Unity Editor, C# compilation against Unity, shader compilation, Play Mode and device performance still need to be checked in Unity 6000.3.10f1.

Extract into a new folder. Keep your previous folder if it contains personal scene edits; this ZIP cannot merge edits held only on your computer. Offline rebuilding continues to preserve modified outputs using `.regenerated` proposals.

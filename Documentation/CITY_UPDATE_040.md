# Turku World 0.4.0 — city detail and texture repair

The complete world is saved in `Assets/Turku/Scenes/TurkuWorld.unity`. Open the project in Unity **6000.3.10f1** (URP 17.3.0, Input System 1.17.0); no Python or generation is needed to view the map.

## Changed

- Restored all eight ambientCG JPEGs that had become Git LFS pointer files. Material brightness normalization is recalculated from the restored images. Texture hashes, decoding, mipmaps and material references are checked.
- Continuous road resurfacing, separated from paving and paths, follows the exact saved terrain planes. Tagged road widths take priority; missing widths use lane counts or documented class estimates. Existing bridge deck heights are used for paint over bridges. Tiny pre-existing terrain collision seams beneath the new roads are filled at the original ground elevation.
- Rebuilt zebra markings from mapped crossing nodes and crossing-footway direction. Lane dashes avoid junction centers and zebra strips; turn arrows use mapped lane tags. Added Finnish-style crossing, speed, one-way, give-way, stop and parking signs. Placement counts are in `city-update-validation.json`.
- Six separate tapered riverboat hulls with cabins, railings, open terraces, tables, fenders, masts and gangways replace the generic earlier boats. Walkable deck/cabin/gangway collision is saved separately from decorative rail and furniture detail.
- Street-facing glazing, doors, canopies and fictional lettering for mapped retail premises. Large stores include WIKHOLM, RANTA MARKET, LIDO, KESKUS and AGORA. Names are changed; interiors are omitted. Added pavement terraces and parked bicycles where available mapped paving leaves space.
- Kupittaa's winding skating route uses OSM way **49802890**: **499.1 m centerline, 5.5 m tagged width**. It is summer asphalt, with grass retained inside the loop. It is not a permanent white ice rink or hockey arena. A generated tree whose canopy overlapped this route is removed together with its collision trunk.
- Fifteen mapped traffic-town lanes replace the guessed network. The sports/bowling hall uses the actual mapped building-part footprint and a curved metal roof, glazed elevations, mullions, entrance canopy and ventilation cylinders.
- Superseded geometry is disabled in the saved scene. Building LODs, instanced trees, collision, walking/free-flight/overhead controls and the existing astronomical day/night lighting remain available.

## Evidence versus estimates

| Detail | Evidence | Estimate / limitation |
|---|---|---|
| Horizontal layout | Bundled clipped OSM coordinates, original registration in EPSG:3067 | Original screenshot fit has 6.44 m RMS residual; no exact 1:1 claim |
| Terrain | Existing 990 EU-DEM samples, saved 8 m ground triangulation | Smoothed/coarse terrain and river adjustments; no new survey |
| Road widths | Explicit OSM width or lane count | 3.05 m per lane + margin, or road-class default when missing |
| Crossings | Mapped nodes and crossing footways | Standardized stripe dimensions, alignment at nearest mapped carriageway |
| Signs | Road speed/one-way tags, crossings, mapped stop/give-way nodes and parking areas | Pole offsets and sign dimensions inferred. Only one explicit traffic-sign node exists in the added source. This is not every real sign or a complete road-regulation survey |
| Boats | Mapped ship footprints; selected Google exterior photographs | Hull taper, vertical dimensions, furniture, gangways and some cabin layouts simplified |
| Shops | OSM shop locations and available outside walls | Fictional signs, estimated entrances and display bays; indoor tenants omitted when no credible street frontage exists |
| Skating route | Closed OSM centerline and width; city description says approximately 500 m | Surface height follows existing DEM; small physical details estimated |
| Bowling hall | OSM footprint and 18 m height; Google Street View September 2020 | Roof curve, glazing divisions and entrance details simplified; date of imagery is older than source data |

## Visual references inspected

- Google Street View: Kupittaan Keilahalli / sports hall, camera near **60.4464531, 22.2919371**, September 2020. Broad arched glazed frontage, metal roof, entry glazing and cylindrical ventilation structures.
- Google Maps exterior photos: **Donna**, August 2022 (open deck, red chairs, blue hull and aft cabin); **Cindy**, July 2025 (blue lower hull/canopy, white upper hull and aft superstructure); **Svarte Rudolf**, November 2024 (white upper hull, long dark glazing, open forward deck and aft deckhouse). Additional references: **Papa Joe**, July 2017 exterior and June 2023 deck (dark hull, white superstructure, red deck, supported canopy); **Jenny**, July 2023 deck (white walls, dark open roof frame, gray decking and tables); **Katarina**, July 2017 exterior and August 2021 deck (white stern structure, dark lower hull, blue canvas and railings). These are sampled views with differing dates, not a complete photographic survey.
- Google Street View: pedestrian lane at **60.4500022, 22.2660009**, June 2019: stone paving, cobble edge bands, shop glazing and brick frontage. This does not verify all road-junction markings.
- https://www.turku.fi/toimipaikat/kupittaan-luistelumato — city description of the approximately 500 m asphalt skating route.
- https://vayla.fi/vaylista/liikennemerkit — Finnish sign appearance reference.
- https://www.google.com/maps — visual reference only; no Google imagery is redistributed.

## Performance and review

New roadside details are combined by category in 128 m chunks and share the city's existing material. Boats and the hall are separate selectable objects. Existing buildings retain two LODs and trees remain instanced. Decorative tables, railings, sign lettering and bicycles do not receive expensive mesh colliders; boat walkable surfaces and the hall do. Actual FPS and GPU/CPU timings have not been measured.

`Documentation/Previews` contains independent OpenGL views decoded from the actual saved meshes and active scene hierarchy. They show geometry placement, not Unity or URP rendering. The renderer approximates materials and has no Unity shadows. `VALIDATION.md` records exactly which checks ran. Unity import, Play Mode, C# compilation against Unity and bridge traversal still require a local Unity check.

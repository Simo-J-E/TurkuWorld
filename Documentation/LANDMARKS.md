# Landmarks and streetscape

The delivered scene contains all saved geometry. Open it and press Play; no
Python generation is required. Unity 6000.3.10f1, URP 17.3.0 and Input System
1.17.0 are recorded in the project.

## What changed

- The old library has red masonry, tall windows, pale pilasters and cornices,
  a corner entrance/pediment and a closed roof. The modern library has white
  volumes, broad glazing and fins, plus its low connecting wing and courtyard.
- Wiklund has a low department-store podium, a taller hotel part, horizontal
  cladding/window bands, rooftop Walo details, real business names, a directory,
  an information display and exterior lift doors.
- Kauppatori retains its mapped outline and three pavilions, with the city's
  trading diagram used for stand groups and clear diagonal routes. Pavilion
  names are Tori'o, Torigrilli / Bageri Å, and Agnes. The mapped planters are
  filled with shrubs. The church end includes an approximate Saaristohyppely
  ground-level fountain with 11 nozzles.
- Kupittaa has a lowered railway corridor, solid retaining walls, an elevated
  concourse on legs, open platform entrances, covered stairs, thin platform
  canopies, rail sleepers and tactile edge strips. The original station and
  platform roof blocks are disabled in the saved scene.
- St1 Kupittaankatu 20 has an open canopy, support columns, islands, four pumps,
  bollards, hoses and its real name. This is the only fuel station present in
  the mapped data inside the project boundary.
- 443 supported exterior storefronts use their real mapped names. The older
  fictional storefront batches are disabled. All 594 source businesses have
  a placed/omitted record, so omissions are visible rather than silently filled
  with invented brands.
- Mapped scrub/hedge areas receive low shrubs in culled chunks. Existing CC0
  materials gain restrained surface relief and larger grass/asphalt variation.
- Holding Space repeats jumps on landing. River recovery picks the nearest
  usable point among 3,347 bank samples, then verifies ground and capsule
  clearance at runtime. Either Shift key retains 35 m/s walking super speed.

## Accuracy and missing information

One unit is one metre. The original image registration and authorised 200 m
western extension remain unchanged. All detailed geometry stops at that
rectangle. OSM footprints/coordinates and existing EU-DEM samples remain the
geographic basis; image alignment has a 6.439 m RMS residual.

**This is still a simplified geographic reconstruction.** Photographs inform
the selected landmark exteriors. They do not provide surveyed facade, window,
sign, doorway, stair or roof dimensions. Those details are estimates. The
station cutting is estimated at up to 5.8 m below the interpolated ground;
EU-DEM cannot resolve the railway cutting. Do not treat this as measured
engineering geometry.

Store names/locations come from the archived OSM source and selected official
pages. Business turnover is possible. Store frontage dimensions, colours,
window divisions and most signs are inferred. Exact brand artwork has not been
licensed or reproduced. This does **not** include every current store or an
exhaustive Street View survey. Uncertain/indoor/upper-floor shops are recorded
in `Assets/Turku/Data/city-update-042.json` under `shops.coverage`.

Info displays are static. Lift doors are exterior details, with no working
lift or invented interior. The fountain's inlay and nozzle positions are an
original approximate interpretation, not a surveyed copy; its jets do not
simulate seasonal operation. Fuel-station pump dimensions and fittings are
estimated. Shrub species, exact locations within plots and sizes are estimated.

The municipal 3D viewer at https://turku.kunta3d.fi/Map.html?locale=en loaded
as a blank page in the research browser on 4 October 2026. No municipal 3D
mesh or elevation data was obtained from it. Google library exterior imagery
was inspected; one panorama was user-contributed aerial imagery, not a street
survey. No Google imagery, tiles or 3D assets are distributed.

## Visual references

Inspected on 4 October 2026; photographs and diagrams are reference-only.

- JKMM library exterior photographs and site plan:
  https://jkmm.fi/work/turku-library/
- Google Maps library place/exterior views:
  https://www.google.com/maps/search/?api=1&query=Turun+p%C3%A4%C3%A4kirjasto
- VR Kupittaa page and its 2024 station photograph:
  https://www.vr.fi/en/railway-stations-and-routes/kupittaa
- Wiklund exterior photograph and 2026 tenant changes:
  https://www.sokoshotels.fi/en/hotels/turku/original-sokos-hotel-wiklund
  https://www.sokoshotels.fi/en/hotels/turku/original-sokos-hotel-wiklund/wiklund-will-be-renovated-in-2026
- Pavilion business assignments:
  https://www.turku.fi/turun-kauppatori/kauppatorin-palvelut
- Market event layout, fountain and rear plaza location:
  https://www.turku.fi/sites/default/files/document/kauppatori-tapahtumapaikkana.pdf
- City fountain announcement, including 11 nozzles:
  https://www.epressi.com/tiedotteet/kaupungit-ja-kunnat/turun-kauppatorin-suihkulahde-saadaan-vilvoittamaan-heinakuun-helteita.html
- St1 location and brand:
  https://st1.fi/asemat/turku-kupittaa

## Editing and rebuilding

All new mesh objects are under **Turku - landmarks and streetscape**. Use
**Turku → Inspect** for the library, Wiklund, station, fuel station and market.
`Tools/update_city_042.py` builds this layer after the earlier generators.
`Tools/requirements.txt` lists build dependencies; `Tools/Fonts` includes the
licensed font used to create editable sign meshes. Ordinary players need
neither Python nor these packages.

The generator verifies its saved scene fragment before rebuilding. Modified
assets are preserved with a separate regeneration proposal. Save personal
scene edits under `ManualEdits` or in an editable scene copy, as described in
EDITING.md. Do not rebuild an earlier layer over a manually modified scene.

See VALIDATION.md for checks actually run and outstanding Unity tests.

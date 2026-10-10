# Kauppatori facade repair — 0.4.3

The delivered `Assets/Turku/Scenes/TurkuWorld.unity` already contains the changes.
Open the project in Unity 6000.3.10f1. The two **Turku → Inspect → Tori** menu
entries frame the west frontage and the southern corner.

| Building | Change |
|---|---|
| Kultatalo | Bronze mullions, broad blue glazing, darker spandrels, flat roof and a setback glazed top floor. |
| Teräksenkulma | Light metal grid, large square windows, glazed retail level and flat roof. |
| Åbo Svenska Teater | Ochre walls, tall principal windows, white pilasters, capitals, cornices and attic details. |
| Historic Hansa frontage | Pale facade, tall trimmed windows, floor bands and a lower hipped roof. |
| Hansa entrance | Dark glazed entrance between the historic buildings. |
| KOP-kolmio | Mapped triangular parts and stepped upper floors, continuous horizontal glazing, pale bands and rooftop lettering. The lower facade follows the recessed retail core. |
| Affärscentrum / Forum corner | Joined corner facade, larger vertical windows, projecting cornices, mansard roof and dormers. |

The original mapped footprints remain. Seventeen generic building parents and
one fully replaced storefront batch are inactive. Twelve generic shopfront
overlays were removed; other shopfronts in mixed batches remain. Roads, crossings,
trees, market stalls, pavilions, player settings and other landmarks were kept.
The generator compared all 34,839 earlier scene documents and found no unrelated
changes. Historical photographs were used as references, not as textures.

The new geometry uses 14 mesh renderers: seven solid shells with collision and
seven facade meshes with distance culling. Window frames and panes occupy separate
cells, avoiding the overlapping cards that flickered at longer viewing distances.
There are no per-window GameObjects or new runtime generation scripts.

## Previews

These are independent OpenGL renders of the saved meshes, **not Unity screenshots**.
URP lighting and reflections will differ.

![Tori west frontage](Previews/tori-west-frontages.png)
![KOP and Forum corner](Previews/tori-south-corner.png)
![Overview](Previews/tori-overview.png)

## Validation

All existing repository and map checks passed, alongside `Tools/validate_tori.py`.
The Tori check examines saved vertices and triangles, geographic footprint
containment, 1,588 roof samples, collision references, facade culling, material
surface IDs, retired originals and storefront cleanup. Its report is included as
`tori-validation.json`. The full-map check remains in `validation.json`.

Unity Editor, C# compilation against Unity assemblies, URP shader compilation,
Play Mode and target-PC performance were not tested in this environment.

## Reference limits

The supplied game screenshots identify the incorrect buildings. The two supplied
street photographs guide their architectural appearance; the corner photograph
shows July 2012. Old advertisements and tenant names in those photographs are not
treated as current business data. Footprints and KOP's stepped parts come from
the bundled OpenStreetMap dataset. Heights, colours, window divisions and facade
ornament are estimates, not surveyed dimensions or an exact photogrammetric model.

Building identity was cross-checked against:

- [KOP-kolmio history](https://kop-kolmio.fi/historia/)
- [Åbo Svenska Teater / Hansakortteli](https://hansakortteli.fi/liike/abo-svenska-teater/)
- [Kultatalo, Aurakatu 12A](https://rhg.fi/toimitilat/turku/aurakatu-12a)
- [Affärscentrum, Aurakatu 5](https://rhg.fi/toimitilat/turku/aurakatu-5-2)

Map attribution and existing surface/font licences remain in `CREDITS.md` and
their original asset folders.

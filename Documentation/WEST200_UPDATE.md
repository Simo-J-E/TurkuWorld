> Historical update record. Current delivery: version 0.4.0; see `CITY_UPDATE_040.md` and `VALIDATION.md`.

# Turku World 0.2.0: streets, facades and 200 m west

Open the complete project ZIP in a **new folder** with Unity **6000.3.10f1**. The expanded city is already saved in `Assets/Turku/Scenes/TurkuWorld.unity`. No generation command is needed.

Use **Turku → Open playable world** if another scene is open. Press Play, click the Game view, and use WASD / mouse. F enables flight; M shows the overhead comparison view.

## Changes

- Fixed `ProjectSetup.cs`: the Unity 6000.3 `SceneView.LookAtDirect` API accepts three arguments. Orthographic mode is now set separately.
- Normalized all saved rotations, including the sun. The old sun quaternion was not unit length and could cause the reported direction assertion.
- Rebuilt roads and paving against the same 8 m triangulation as their supporting collision surface. Overlapping road segments are unioned; surface classes have disjoint footprints.
- Cut visible ground out below roads, paved squares and approaches. This also avoids distant depth-buffer flickering. A separate continuous ground collider supports the streets.
- Made roof heights part of the total building height, respected mapped slope directions, used a common base for related building parts, and corrected inward-facing pyramidal roofs.
- Replaced repeated wall-wide windows with individually placed, baked window/door panels. Regular panels use two triangles plus a small sill, combined into one detail mesh per building. The shader adds frames within that individual panel only. Distant LODs omit them.
- Added distinct cathedral arches, belfry openings and clocks, plus an estimated observatory rotunda window arrangement. These are simplified visual approximations.
- Retained rounded instanced trees, trunk collision and eight shared ambientCG surface textures. Metal roofs use a dark charcoal minimum rather than pure black.
- Added the authorised 200 m western strip, retaining the original coordinate origin and the other three boundaries. Additional buildings, roads, riverbank, paths, trees and walls are already placed.

## Reference limits

Your original and wider Google Maps screenshots establish the visual area. Live Google Maps / Street View could not be inspected here. No claim of a Street View survey or manually verified window placement is made.

The expanded source coordinates come from the existing OpenStreetMap source tiles. An additional 88 EU-DEM samples were retrieved for the western strip, giving 990 samples overall. The extended ground uses the same documented smoothing and gameplay adjustments as the original. The original screenshot registration residual remains 6.44 m RMS; it is not a bound on local feature errors.

Windows are now individual editable placement records, but aerial imagery does not show all facade openings. Most placements are **estimates** from footprints and storeys. Cathedral detailing is informed by the parish's exterior photographs; obscured faces and exact dimensions remain estimated. The observatory profile uses mapped geometry and an estimated curved facade arrangement.

- [Cathedral exterior reference, Turku parish](https://turunseurakunnat.fi/turun-tuomiokirkko/)
- [Mapped roof slope convention](https://wiki.openstreetmap.org/wiki/Key:roof:direction)
- [Unity LookAtDirect API](https://docs.unity3d.com/6000.3/Documentation/ScriptReference/SceneView.LookAtDirect.html)

Reference photographs and Google images are not embedded in the project. Included textures retain their source and licence record in `texture-sources.json`.

## Editing and existing work

This complete ZIP replaces the generated baseline. Keep your existing working project until you have copied over any personal gameplay or scene edits. The earlier `Turku_Trees_Textures.unitypackage` does not contain this expansion.

All placement records are in `Assets/Turku/Data/facade-placements.json`. Copy a building's list to the `buildings` object in `facade-overrides.json` and edit its centres, directions, widths, heights or opening kinds. Regeneration reads those overrides without rewriting them. Openings remain combined meshes; there are no 90,000 individual GameObjects.

Use **Turku → Save editable copy** for scene work. Keep your added objects under `ManualEdits`. The generator preserves changed output files with `.regenerated` proposals; it does not merge individual scene edits.

## Testing

See `VALIDATION.md` and `validation.json` for the checks actually run. Geometry and file checks are performed outside Unity. Unity editor import, shader/C# compilation, Play Mode traversal and target-PC profiling were not available here.

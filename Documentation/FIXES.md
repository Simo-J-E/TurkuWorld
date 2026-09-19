# Version 0.1.3 · Trees and surface textures

The user confirmed the existing scene opens and works. This update keeps the scene and startup code unchanged.

- Corrected 134 mesh main-object names, including TreeTrunks_11_5. Names now match filenames; GUIDs are retained.
- Replaced two pointed tree meshes with rounded, smooth broadleaf crowns and branches. Near/far LODs use 392/74 triangles, shared by 4,137 instances.
- Added eight CC0 tiling textures and a single shared shader/material, with mipmaps and a 1024px import cap.
- Applied mapped exterior material tags to 471 building shells and roof material tags to 446. Missing materials remain estimates.
- Added named colour support, using muted architectural tones for broad colour labels; explicit hexadecimal source colours take priority.
- Kept all non-tree positions, normals, triangle indices, UVs, collision surfaces and the saved scene unchanged. Surface classification is stored in vertex colour alpha.

Use the update package to keep your working scene. Details: [VISUAL_UPDATE.md](VISUAL_UPDATE.md).

The updated Unity shader and package import have not been run in Unity here. File/geometry checks and independent visual renders passed; see [VALIDATION.md](VALIDATION.md).

---

# Version 0.1.2 · Empty scene fix

17 September 2026

## Open the saved city

1. Close Unity and extract the updated ZIP into a new folder.
2. On Windows, double-click **OPEN_TURKU.cmd** in the project folder. It opens the actual map scene using Unity's `-openfile` argument. Install **6000.3.10f1** through Unity Hub first. The launcher uses the standard Hub installation path or asks for the editor path if you installed elsewhere.
3. Let package import and compilation finish. The Scene view should frame the city. Press Play to explore.

Alternatively, add the project in Unity Hub, or open `Assets/Turku/Scenes/TurkuWorld.unity` directly. The world is saved in that scene: buildings, roofs, streets, river, bridges, parks, terrain and colliders. Nothing needs to be generated or placed manually.

## What was wrong

The earlier startup code only opened the map when Unity's current scene was clean and **untitled**. A saved empty scene could therefore block opening. It also stopped trying if the scene was not registered at the first callback, and configured the render pipeline before opening the scene. This is a confirmed code defect, but without your Console output or a Unity run here it is not proof of the exact cause on your computer.

## Changes

- Opens the saved city on first import even if a different clean scene is open. Clean scenes are closed without deleting their saved files. If there are unsaved edits, the map opens alongside them.
- Retries while the scene is still importing. Writes the completion marker only after at least 100 nonempty mesh instances have loaded.
- Frames the actual renderer bounds, so the editor camera looks at the city instead of the origin.
- Includes and assigns saved URP renderer/pipeline assets in GraphicsSettings. An exception during optional rendering setup no longer prevents opening the scene.
- Adds direct Windows/macOS scene launchers and reports mesh import failures in the Console.
- Keeps the Input System 1.17.0 fix, all saved geometry, existing scene/mesh GUIDs, collision and GitHub configuration.

The scene contains 1,472 building shells/parts with exterior walls and roofs, not interiors. The city layout and simplified exterior details remain the same in this update.

## If it is still empty

Choose **Turku → Open playable world**, then **Turku → Frame whole map**. The Hierarchy should contain **TURKU - Screenshot extent - metres**. If the menu is missing or the map will not load, send the first red message from **Window → General → Console**, plus a screenshot of the Hierarchy. That identifies package, compilation or mesh-import failures that cannot be diagnosed from an empty viewport alone.

## Reference and testing limits

Google Maps' public pages were reachable, but interactive Street View was not available in this environment. No Street View inspection or street-by-street façade match is claimed. Façades and many heights remain estimated, as recorded in `ACCURACY.md`. No new geographic area or interiors were added.

Unity is not installed here. File/geometry and syntax checks are recorded in `VALIDATION.md`; Unity import, shader compilation, the launchers and Play Mode have not been run here.

## Existing repositories

Merge the changed editor setup, saved settings assets and their `.meta` files, GraphicsSettings, launchers, validation tool and documentation into your repository. Keep your own scene edits. The Input System settings from version 0.1.1 remain required. Commit Unity's package lockfile after a successful import.

Implementation references:

- https://docs.unity3d.com/6000.3/Documentation/Manual/EditorCommandLineArguments.html
- https://docs.unity3d.com/Packages/com.unity.inputsystem@1.17/manual/Installation.html
- https://github.com/Unity-Technologies/Graphics/blob/6000.3/staging/Packages/com.unity.render-pipelines.universal/Runtime/Data/UniversalRenderPipelineAsset.cs
- https://github.com/Unity-Technologies/Graphics/blob/6000.3/staging/Packages/com.unity.render-pipelines.universal/Runtime/UniversalRendererData.cs

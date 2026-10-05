# Saved geometry previews

These are independent OpenGL renders decoded from the delivered native meshes
and active scene hierarchy. They are **not Unity or URP screenshots**. Materials
and lighting are approximated. They do not verify shaders, physics, shadows,
LOD transitions or frame rate. Distant blank patches in cropped inspection
views can be the preview renderer's radius culling, not holes in the full map.

Current views: library.png, library-street.png, wiklund.png, market.png,
station.png, station-platform.png, fuel-station.png and city-overhead.png.

Files ending in 040 or 041 are historical views. Install
Tools/requirements-preview.txt and run `python Tools/render_preview.py --only city`
to reproduce current views in .artifacts/previews. An EGL-capable OpenGL environment
is required. No Python is needed to open the Unity project.

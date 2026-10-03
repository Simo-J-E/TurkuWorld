# Saved geometry previews

These are independent OpenGL renders decoded from the delivered native meshes
and active scene hierarchy. They are **not Unity or URP screenshots**. Materials
and lighting are approximated. They do not verify shaders, physics, shadows,
LOD transitions or frame rate.

## Current 0.4.1 views

- market041.png: market outline, pavilion positions and trading arrangement.
- market-street041.png: stands, furniture and timber pavilion facade.
- centrum041.png: rebuilt Centrum exterior and supported corner.
- arcade041.png: recessed shopfront and covered walkway.
- overhead041.png: full authorized area with the existing 200 m west extension.

The six files ending in 040 are historical views of the previous release.

Install Tools/requirements-preview.txt and run
`python Tools/render_preview.py --only 041` to reproduce the current views.
Output goes to .artifacts/previews. An EGL-capable OpenGL environment is required.
No Python is needed to open the Unity project.

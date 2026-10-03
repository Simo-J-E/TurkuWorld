# Saved geometry previews — version 0.4.0

These views were decoded from the delivered native meshes and active scene hierarchy, then rendered with independent OpenGL code. They are **not Unity or URP screenshots**. Materials and lighting are approximations; these images do not verify Unity shaders, shadows, physics, LOD transitions or FPS.

- `overhead040.png`: complete authorized map rectangle and 200 m west extension.
- `bridge040.png`: Auransilta and connected road surfaces.
- `boats040.png`: updated Donna and Svarte Rudolf geometry.
- `hall040.png`: rebuilt Kupittaa sports/bowling hall.
- `rink040.png`: mapped skating loop and surrounding park.
- `shops040.png`: example fictional department-store frontage.

Optional reproduction: install `Tools/requirements-preview.txt`, then run `python Tools/render_preview.py`; for the bridge view add `--only bridges`. An EGL-capable OpenGL environment is required. Output goes to `.artifacts/previews`. No Python is needed to open the Unity project.

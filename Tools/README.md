# Project tools

[Project home](../README.md) · [Folder guide](../Documentation/STRUCTURE.md)

The scene is already built. Python is optional unless you edit source generators
or run static checks.

- `check.py`: run the full static suite; results default to `.artifacts`.
- `package.py`: produce one complete versioned project ZIP with DEFLATE level 9.
- `optimize.py`: lossless native mesh ordering and 16-bit indices where safe;
  verifies triangle attributes and updates the affected generation hashes.
- `Generation/`: feature builders and geometry helpers, named by purpose.
- `Checks/`: the individual checks used by the common runner.
- `Previews/`: independent renderers for world and student inspection.
- `Resources/`: generator hashes, source tree placements and the licensed font.

The check runner writes a readable `checks.md` table alongside `checks.json`
and the individual reports. GitHub Actions shows the same table in its run summary.

Install `requirements-ci.txt` for checks, `requirements.txt` for generation, or
`requirements-preview.txt` for independent OpenGL rendering. Preview rendering
requires EGL support and does not validate Unity shaders or physics.

Example preview commands:

```sh
python Tools/Previews/render_preview.py --only streets
python Tools/Previews/render_preview.py --only tori
python Tools/Previews/render_student_preview.py
python Tools/Previews/render_preview.py --only nightlife
python Tools/Previews/render_preview.py --only buildings
```

See `Documentation/EDITING.md` before running generation tools on edited work.

# Working on the game

- Use Unity **6000.3.10f1** for this baseline. Make editor/package upgrades in a separate change.
- Keep the repository root at the folder containing `Assets`, `Packages` and `ProjectSettings`.
- Put game-specific systems in `Assets/Game`. Keep generated map assets in `Assets/Turku`.
- Move and rename assets through Unity and commit their `.meta` files with them. Never regenerate GUIDs to resolve a merge conflict.
- Commit `Packages/packages-lock.json` after the first successful Unity import. It is intentionally not ignored or fabricated in this package.
- Use text serialization for scenes/prefabs. Coordinate edits to the large map scene to reduce merge conflicts.
- Use the generator's existing file-preservation workflow. Do not blindly accept `.regenerated` proposals over manual edits.
- Retain the map/data credits. The code licence does not replace geographic-data licences.

Before pushing:

```sh
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check_repository.py
python Tools/validate_project.py --output .artifacts/validation.json
python Tools/validate_city_update.py --output .artifacts/city-update-validation.json
python Tools/validate_details.py --output .artifacts/detail-validation.json
```

Run a Unity Play Mode check after gameplay or scene changes. CI validates the
repository and map geometry; it does not compile C# against Unity, run the
CharacterController or build an executable.

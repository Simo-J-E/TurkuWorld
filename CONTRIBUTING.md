# Working on Turku World Version 1

Use Unity 6000.3.10f1 and the included package versions. Put gameplay systems in
`Assets/Game`; map assets and their saved scene are in `Assets/Turku`.
Keep `.meta` files with assets, use text scene/prefab serialization, and retain
source-data licences. Preserve manual work when reviewing `.regenerated` proposals.

Before pushing, stage your intended files and run the complete static suite:

```sh
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
```

Use Unity Play Mode for gameplay, scene or shader changes. Static checks do not
compile Unity assemblies or run physics. Commit the package lock after the first
successful Unity import. See `Documentation/EDITING.md` for generation rules.

The release number lives in `VERSION` and matches Unity's bundle version.
`python Tools/package.py` produces one complete source-project ZIP.

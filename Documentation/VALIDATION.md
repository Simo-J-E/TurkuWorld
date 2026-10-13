# Version 1 validation

**13 October 2026: all nine static checks passed**, including the complete
world, Tori, student, Wiklund grounding, entrance stairs and bus-stop audit.
The independent consolidation comparison also passed.

The complete static suite is run through one command:

```sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
```

It checks repository metadata, saved map geometry, city details, roofs and
bridges, market/arcades, landmarks, Tori facades, the student and street details.
Reports from the delivered project are in `Reports`. New local runs write to
`.artifacts` by default; `--output-dir Documentation/Reports` refreshes the
included results. GitHub Actions uses this same entry point.

## Folder consolidation checks

The Version 1 cleanup preserves all native mesh bytes, asset GUIDs, runtime
scripts, textures, player configuration and geometry. The only scene changes
are descriptive group names. Source-record filenames and generation paths were
updated together; their fragment hashes reflect the renamed scene groups.
`Reports/consolidation-validation.json` records the independent comparison with
the last complete project. Python tools are parsed for syntax by `Tools/check.py`.

## Geometry and behaviour represented by the static checks

- Mesh bounds, normals, indices, scene references, LOD links, source boundaries,
  texture decoding and credited image hashes.
- Saved terrain/road support, bridge surfaces, boat roofs, structural details
  and collision regressions.
- Market spacing, diagonal routes, arcade columns and clear ground-level paths.
- Landmark roofs, station cutting, stairs and retaining walls; shop coverage
  and sampled river-recovery positions.
- Dedicated Tori roofs, glazing, collision and retired generic objects.
- Eleven student mesh parts, full rig, body scale, default third-person framing,
  camera configuration and preserved unrelated scene objects.
- Wiklund ground contact, all four library entrance treads and landing,
  all 98 stop fronts, 45 freestanding shelter orientations, one covered arcade
  stop and 278 grounded supports.

The individual JSON reports provide the exact counts and results. Independent
preview renders were reviewed during the preceding geometry work; they are not
Unity screenshots. The folder cleanup does not change the rendered geometry.

## Unity checks still required

Unity is not installed in this environment. Editor import, C# compilation
against Unity assemblies, shader compilation, URP appearance, PhysX movement,
Play Mode animation, application builds and target-hardware FPS have not been
tested here. No remote GitHub Actions run was triggered.

After importing in Unity 6000.3.10f1:

1. Open the saved scene and choose **Turku → Run loaded-scene checks**.
2. In Play Mode, inspect Wiklund at pavement level, climb the library entrance
   and both station staircases, and walk through the market and Centrum arcade.
3. Check bridge approaches, river recovery, repeated jumps and super speed.
4. Check the visible student, walking/jumping poses, V, Alt orbit, zoom,
   backing against walls, flight return and respawn.
5. Inspect lighting with N/F2 and measure frame rate on the intended PC.

The Editor's own report is written to `Documentation/Reports/unity-local-checks.txt`.

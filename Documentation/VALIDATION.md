# Version 1 validation

[All guides](README.md) · [Report guide](Reports/README.md)

**17 October 2026: all eleven static checks passed**, including the complete world,
Tori, student, Wiklund grounding, library stairs, bus-stop audit, Marilyn and
the new building-detail layer.
The independent comparison with the previous complete v1 ZIP also passed.

Run the suite with:

```sh
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
```

Delivered results are in `Reports`. New runs write to `.artifacts` by default;
`--output-dir Documentation/Reports` refreshes the included reports.
GitHub Actions uses the same runner. All 47 Python tools passed syntax parsing.
The ten unchanged C# files retain their 16 October syntax-parse report;
this is not Unity compilation.

## Geometry preservation and sharing optimization

The GitHub documentation and repository cleanup leaves every file under
`Assets`, `Packages` and `ProjectSettings` byte-for-byte identical to the
complete building-detail release. Its comparison, Markdown link checks and
GitHub configuration checks are recorded in `Reports/github-preparation.json`.
The current static results are summarized in [Reports/checks.md](Reports/checks.md);
GitHub Actions displays the same readable summary for each new run.

`Reports/preservation.json` compares all **6,808 original meshes** against the
previous complete ZIP: the files are byte-for-byte identical. All **6,883
original metadata files** and all **eight licensed JPEG textures** are unchanged.
The only modified original scene document registers the new building-detail
root; all existing objects, scripts, the player and guest rigs, bus stops and
collision meshes are preserved. The addition contains 104 new scene documents.

`Reports/optimization.json` records the previous lossless packing of 6,808 meshes,
including the entrance and guests. **6,794 of those meshes** use 16-bit indices;
larger meshes retain 32-bit indices. That step removed **26,894,508 bytes (25.65 MiB)** from
index buffers, with no quantization, geometry removal or texture downsampling.
It does not establish a measured FPS improvement. ZIP uses ordinary DEFLATE
level 9. Only compact, referenced diagnostic previews are bundled.

All 16 new building meshes use the same first-use ordering and 16-bit indices.
They add 53,169 triangles (about 1.04% of the baseline triangle count), 11 culled
facade renderers and five permanent structural repairs. The complete saved mesh
collection now contains 6,824 meshes, of which 6,810 use 16-bit indices. There
are no new textures, materials, runtime scripts or runtime lights.

## Saved-project checks

- Mesh bounds, normals, indices, scene references, LOD links, source boundaries,
  texture decoding and credited texture hashes.
- Terrain/road support, bridge surfaces, structural details and collision data.
- Market routes, arcade columns, clear ground-level paths and landmark roofs.
- Tori roofs, glazing and collision; disabled generic overlays.
- Eleven student mesh parts, full rig, body scale and third-person configuration.
- Wiklund ground contact, all four library entrance treads and landing,
  all 98 stop fronts, 45 freestanding shelters, one covered arcade stop and
  278 grounded supports.
- Marilyn facade below the existing overhang, eight grounded guests using three
  shared meshes, bus-shelter/column clearances, three-light budget and assigned
  scene references. Its superseded dark sign is disabled.
- 1,820 frame registrations and 7,280 frame-side rays against saved geometry;
  221 foundation rays close 69 former gaps across four Tori buildings.
  120 rays verify the theatre attic backing and 71 check that library stairs
  and the two station platform openings retain clear headroom and width.
  The original scene-document hash is unchanged apart from SceneRoots.

The Marilyn day/night images were reviewed from the saved scene geometry with
an independent OpenGL renderer. They are not Unity screenshots and approximate
lighting. The evening activity is scheduled for 21:00–05:00 Turku local time.
The new theatre, Tori, Wiklund, library, historic-library, Forum and station
views were also inspected with that renderer; the five documented building
previews are reproducible with `--only buildings`.

## Unity checks still required

Unity is not installed in this environment. Editor import, C# compilation
against Unity assemblies, shader compilation, URP appearance, PhysX movement,
Play Mode animation, application builds and target-hardware FPS have not been
run here. No remote GitHub Actions run was triggered.

After importing in Unity 6000.3.10f1:

1. Open the saved scene and choose **Turku → Run loaded-scene checks**. This now
   includes 12 C# clock fixtures at opening/closing and both DST transitions.
2. Use **Turku → Inspect → Marilyn at 22.00**. Check the sign, warm entrance,
   eight guests and pink/blue lights. In Play Mode, F2 restores real time.
3. Check 20:59/21:00 and 04:59/05:00 using `TurkuLighting.utcDate` (UTC) with
   `useSystemUtc` disabled. The F1 help displays Turku local time.
4. Walk through the arcade and past the bus shelter; inspect Wiklund, library
   entrance steps, station stairs, bridge approaches and river recovery.
   Also inspect the new facade reveals at grazing angles, the theatre attic,
   foundation contacts and decorative LOD transitions around 220 m.
5. Check student movement, V/Alt/wheel camera controls, wall avoidance, flight,
   respawn, F1 help/credits, N/F2 and performance on the intended PC.

The Editor's report is written to `Documentation/Reports/unity-local-checks.txt`.

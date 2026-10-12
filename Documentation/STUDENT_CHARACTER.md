# Visible student character — 0.4.4

The saved world scene now starts with a visible student in third person. Open
`Assets/Turku/Scenes/TurkuWorld.unity` and press Play. No character download or
generation step is needed. The Tori building repairs from 0.4.3 are included.

The original low-poly model wears purple haalarit with colourful patches, tied
at the waist, a plain black T-shirt and dark sneakers. It has a face, short
brown hair, hands and a complete body. The reference photo guided the clothing;
the character does not reproduce a person from the photo.

![Student front, back and walking pose](Previews/student-character.png)

This is an independent render of the saved meshes, not a Unity screenshot.

## Controls

| Control | Action |
|---|---|
| WASD + mouse | Walk and turn |
| V | Switch third person / first person |
| Hold Alt + mouse | Orbit the character; release to return behind it |
| Mouse wheel | Move the third-person camera closer or farther |
| Shift | Existing super speed |
| Hold Space | Existing repeated jump |
| F / M / R | Existing flight / overhead map / respawn |

The camera starts 3.4 metres behind the player. Sphere casts shorten its distance
at walls and other solid obstacles, then ease it back out. The head is hidden
from first-person view while retaining its shadow. You can look down at the
body. If an obstacle pushes the third-person camera very close, obstructing
body parts become shadow-only. The character is hidden during free flight.

## Editing

- Reusable prefab: `Assets/Game/Characters/Student/Student.prefab`.
- The playable scene contains its complete editable rig under the existing
  `Player - WASD Space Shift F M` object.
- Eleven mesh parts, 3,580 triangles, approximately 1.78 metres tall.
- `StudentAvatar.cs` moves the limb joints from actual player displacement,
  with idle breathing and a jumping pose. It requires no Animator controller.
- The existing CharacterController capsule handles movement and collision.
  Visual body parts have no separate colliders.
- The model uses the existing vertex-colour material; it needs no photo textures
  or external character packages.

`Tools/add_student_character.py` regenerates the prefab and inserts the rig.
Run it **after** the world/city generators. It preserves unrelated scene objects
and refuses to overwrite manually changed character meshes, the rig, or its
camera configuration. Make a project copy before regenerating an edited scene.
If rebuilding the whole world from source, archive/remove the previous
`student-character.json` record only after preserving your character edits,
then run the character generator on the rebuilt scene.

## Validation

Run `python Tools/validate_student_character.py` for saved geometry, normals,
joint references, visibility, scale and camera configuration checks. It is also
included in GitHub Actions. `Turku → Run loaded-scene checks` checks imported
character meshes and joint references in the actual Unity Editor.

The model and default framing were visually reviewed with an independent
OpenGL renderer. C# source passed a syntax parser. Unity is unavailable in this
environment, so Unity compilation and Play Mode have not been run.

In Unity, check walking, strafing, sprinting, jumping, V, Alt orbit, camera zoom,
backing against a wall, flight return and respawn. These checks are still needed
to confirm runtime animation, PhysX camera collision and URP appearance.

# Game code

Put the larger game's own scripts, scenes, prefabs, UI and audio in this folder.
Create subfolders through Unity so their `.meta` files are created automatically.

The map module lives in `Assets/Turku`. Its generator only owns its own generated
assets and baseline scene. It does not rebuild this folder.

To start a game scene, open `Assets/Turku/Scenes/TurkuWorld.unity`, then use
**File → Save As** to save your working scene in `Assets/Game`. Add gameplay
objects to that scene. Keep the original as the map baseline.

Do not move or rename `Assets/Turku` yet: the generator and editor setup currently
reference that path. Retain its data credits when publishing the game.

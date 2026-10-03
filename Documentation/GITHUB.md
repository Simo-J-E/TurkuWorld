# Put this project on GitHub

Extract the ZIP first. The **contents of `TurkuWorld`** belong at your repository
root: `Assets`, `Packages`, `ProjectSettings`, `.github`, `.gitignore` and the
other root files. Upload the project files, not just the ZIP.

## GitHub Desktop

1. Extract `TurkuWorld.zip` to a normal folder.
2. In GitHub Desktop, use **File → Add local repository** and select `TurkuWorld`.
3. If it says the folder is not a Git repository, choose **create a repository here**. Keep the existing `.gitignore`, README and licences.
4. Commit any remaining changes with a message such as `Add initial Turku world`.
5. Click **Publish repository**. Choose your repository name and visibility, then publish.

This route handles the project's thousands of asset/metadata files together.
You can also clone an empty GitHub repository with Desktop, copy the entire
contents of `TurkuWorld` into it, then commit and push. Include the dotfiles and
`.github` folder when copying.

## Command line

Create an empty repository on GitHub without adding another README, gitignore
or licence. In a terminal opened inside `TurkuWorld`, run:

```sh
git init -b main
git add .
git commit -m "Add initial Turku world"
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the two placeholders with your actual repository. If Git asks for
authentication, sign in through your normal GitHub client. If it requests an
author name/email, configure your own Git identity before committing.

## What runs automatically

**Project checks** runs on pushes and pull requests. It checks tracked Unity
metadata, duplicate GUIDs, package JSON, large files, scene references, source
boundaries, saved mesh geometry, player spawn ground and bridge surfaces. The
JSON result is downloadable from the workflow run as `map-validation`.

The checks need no Unity licence or repository secrets. They do **not** compile
the Unity project, play-test it, publish a website or build a game executable.
Unity remains **6000.3.10f1 / URP 17.3.0**. An automated Unity build can be added
when the game has a target platform and a suitable Unity CI licence setup.

The workflow commands were run locally before delivery; the workflow itself
has not been run on GitHub and this package has not been published to an account.
The current local results are recorded in `VALIDATION.md` and the three validation JSON files. Unity import and gameplay remain untested here.

## Fixing the texture failure in your existing repository

The eight JPG files in the supplied GitHub ZIP were Git LFS pointer text, not images. Version 0.4.0 includes the actual licensed JPEG bytes. Its `.gitattributes` explicitly keeps these textures in ordinary Git, so GitHub's ZIP download is self-contained.

Copy this update into your existing checkout, including `.gitattributes`, `.github`, `Assets`, `Tools` and `Documentation`. Keep your `.git` folder and your own `Assets/Game` work. Then run:

```sh
git add --renormalize .
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check_repository.py
python Tools/validate_project.py --output .artifacts/validation.json
python Tools/validate_city_update.py --output .artifacts/city-update-validation.json
python Tools/validate_details.py --output .artifacts/detail-validation.json
git diff --cached --stat
```

Review and commit through your usual Git client, then push. Do not copy a Unity `Library` cache into the repository. The new checks reject LFS pointer images and invalid JPEGs; the texture hash check is still enforced.

Version 0.1.1 also checks that the new Input System package is present, its backend is selected, and project C# files contain no legacy input calls.

Version 0.1.2 checks the saved scene hierarchy and the references between GraphicsSettings, the included URP pipeline and renderer. Include `OPEN_TURKU.cmd` when copying the repository contents; it opens the saved scene directly on Windows.

## Growing the project

- Put gameplay scripts, UI, prefabs and your working scenes in `Assets/Game`.
- Keep the map module in `Assets/Turku`; the generator has fixed paths there.
- Commit `.meta` files, `Assets`, `Packages` and `ProjectSettings` together.
- After Unity's first successful import, commit its generated `Packages/packages-lock.json` and any refreshed rendering settings. The initial URP pipeline and renderer assets are already included.
- Unity caches, builds, local editor settings and local secret files are already ignored.
- The supplied files fit ordinary Git. Git LFS is not required for this delivery. If you later add very large models/audio/textures, set up LFS for those files before committing them. Do not broadly put `.unity`, `.meta` or text `.asset` files in LFS.

See [CONTRIBUTING.md](../CONTRIBUTING.md) for the local checks and editing rules.

Official references:

- https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-an-existing-project-to-github-using-github-desktop
- https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository
- https://github.com/actions/checkout
- https://github.com/actions/setup-python
- https://github.com/actions/upload-artifact

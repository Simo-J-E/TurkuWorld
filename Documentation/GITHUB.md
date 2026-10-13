# Put Version 1 on GitHub

Extract the ZIP. The contents of `TurkuWorld` belong at the repository root,
including `Assets`, `Packages`, `ProjectSettings`, `Tools`, `Documentation` and
the included Git configuration/workflow files. Upload the project, not only its ZIP.

In GitHub Desktop, use **File → Add local repository**, select `TurkuWorld`,
and create a repository there if needed. Retain the supplied ignore rules and
licences, commit the project, then use **Publish repository** with your chosen
name and visibility. Nothing has been published to a GitHub account here.

Alternatively, create an empty remote repository and run:

```sh
git init -b main
git add .
git commit -m "Add Turku World version 1"
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the placeholders with your repository. Use your own Git identity and
normal authentication. Before committing future changes:

```sh
git add .
python -m pip install -r Tools/requirements-ci.txt
python Tools/check.py
```

The included **Project checks** workflow runs this same suite on pushes and
pull requests. Reports are available as its `map-validation` artifact. It needs
no Unity licence or secrets and does not build or play-test Unity.

Keep assets and `.meta` files together. Game additions belong in `Assets/Game`.
Commit `Packages/packages-lock.json` after the first successful Unity import.
Caches, local editor settings, builds and temporary reports are ignored.

The eight texture JPEGs contain actual image bytes and are stored in ordinary
Git. Existing checks reject LFS pointer text and invalid images. The delivered
files fit ordinary Git; a later large-asset expansion may require Git LFS.

When integrating with an existing game repository, review changes and preserve
your own gameplay work. Do not overwrite authored files merely to match this
baseline. See [EDITING.md](EDITING.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).

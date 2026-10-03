"""Check tracked Unity assets before a push. Uses the Git index, so run git add first."""
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
result = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True)
tracked = set(result.stdout.decode('utf-8').split('\0')) - {''}
errors = []
required = {
    '.gitignore', '.gitattributes', '.github/workflows/checks.yml',
    'Packages/manifest.json', 'ProjectSettings/ProjectVersion.txt',
    'Assets/Turku/Scenes/TurkuWorld.unity', 'README.md',
}
for name in sorted(required - tracked):
    errors.append(f'Required file is not tracked: {name}')

generated_roots = {'library', 'temp', 'obj', 'logs', 'usersettings', 'build', 'builds', '.artifacts'}
directories = set()
for name in tracked:
    directories.update(str(p) for p in PurePosixPath(name).parents if str(p) != '.')
guid_owners = {}
largest = ('', 0)
for name in sorted(tracked):
    p = ROOT / name
    if not p.is_file():
        errors.append(f'Tracked file is absent from the working tree: {name}')
        continue
    size = p.stat().st_size
    if size > largest[1]:
        largest = (name, size)
    if size >= 100 * 1024 * 1024:
        errors.append(f'File is too large for normal GitHub Git; use Git LFS: {name}')
    if PurePosixPath(name).parts[0].lower() in generated_roots:
        errors.append(f'Generated/local folder was committed: {name}')
    if p.suffix.lower() in {'.jpg','.jpeg','.png'} and p.read_bytes()[:50].startswith(b'version https://git-lfs.github.com/spec/'):
        errors.append(f'Unresolved Git LFS image pointer: {name}')
    if not name.startswith('Assets/'):
        continue
    if name.endswith('.meta'):
        target = name[:-5]
        if target not in tracked and target not in directories:
            errors.append(f'Orphaned Unity metadata: {name}')
        match = re.search(r'^guid: ([0-9a-f]{32})$', p.read_text(encoding='utf-8'), re.MULTILINE)
        if not match:
            errors.append(f'Invalid Unity GUID in {name}')
        elif match[1] in guid_owners:
            errors.append(f'Duplicate Unity GUID: {name} and {guid_owners[match[1]]}')
        else:
            guid_owners[match[1]] = name
    elif not any(part.startswith('.') for part in PurePosixPath(name).parts):
        if name + '.meta' not in tracked:
            errors.append(f'Missing tracked .meta file: {name}')
for directory in sorted(directories):
    if directory.startswith('Assets/') and directory + '.meta' not in tracked:
        errors.append(f'Missing folder metadata: {directory}.meta')

for name in ('Packages/manifest.json', 'Packages/packages-lock.json'):
    if name in tracked:
        try:
            json.loads((ROOT / name).read_text())
        except (ValueError, OSError) as error:
            errors.append(f'Invalid package JSON: {name}: {error}')

if errors:
    for error in errors:
        print('ERROR:', error)
    sys.exit(1)
print(f'PASS: {len(tracked)} tracked files, Unity metadata pairs and GUIDs, package JSON and file sizes.')
print(f'Largest file: {largest[0]} ({largest[1] / 1024 / 1024:.2f} MiB).')

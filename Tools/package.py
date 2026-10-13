"""Create one complete versioned Unity source-project ZIP, without local caches."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ('Assets', 'Packages', 'ProjectSettings', 'Documentation', 'Tools', '.github')
ROOT_FILES = ('README.md', 'START_HERE.txt', 'VERSION', 'CONTRIBUTING.md',
              'LICENSE-CODE.txt', 'OPEN_TURKU.cmd', 'OPEN_TURKU.command',
              '.gitignore', '.gitattributes', '.editorconfig')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, help='Optional output ZIP path.')
    args = parser.parse_args()
    version = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        parser.error('VERSION must contain a three-part release number.')
    settings = (ROOT / 'ProjectSettings/ProjectSettings.asset').read_text()
    if f'  bundleVersion: {version}\n' not in settings:
        parser.error('VERSION and the Unity bundle version differ.')
    short = version[:-2] if version.endswith('.0') else version
    output = (args.output or ROOT.parent / f'TurkuWorld-v{short}.zip').resolve()
    files = [ROOT / name for name in ROOT_FILES]
    files += [p for name in FOLDERS for p in (ROOT / name).rglob('*')
              if p.is_file() and '__pycache__' not in p.parts
              and p.suffix not in ('.pyc', '.pyo') and p.resolve() != output]
    if any(p.name.endswith('.regenerated') for p in files):
        parser.error('Resolve generated-file proposals before packaging.')
    if not all(p.is_file() for p in files):
        parser.error('A required project file is missing.')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.zip.tmp')
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(set(files)):
                archive.write(path, 'TurkuWorld/' + path.relative_to(ROOT).as_posix())
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise RuntimeError('Archive integrity check failed.')
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f'{output}: {len(set(files))} files, {output.stat().st_size / 1048576:.2f} MiB')
    with output.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    print('SHA256:', digest)
    print('Complete source project. Unity executable build and Play Mode are not performed by this command.')


if __name__ == '__main__':
    main()

"""Create an importable Unity asset package containing only the visual update.

Run from any directory: python Tools/package_visual_update.py /absolute/output.unitypackage
Unity package import must still be tested in the editor; this verifies archive structure.
"""
import argparse
import io
from pathlib import Path
import re
import tarfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
args=parser.parse_args()
folders=[ROOT/'Assets/Turku'/name for name in ('Meshes','Materials','Textures')]
paths=[]
for folder in folders:
    paths.append(folder)
    paths.extend(p for p in sorted(folder.rglob('*')) if not p.name.endswith('.meta'))
assert paths and all(p.is_dir() or p.suffix in {'.asset','.mat','.shader','.hlsl','.jpg','.txt'} for p in paths)
seen=set()
with tarfile.open(args.output,'w:gz',format=tarfile.GNU_FORMAT,compresslevel=6) as archive:
    def add(name,data):
        entry=tarfile.TarInfo(name);entry.size=len(data);entry.mode=0o644;entry.mtime=0
        archive.addfile(entry,io.BytesIO(data))
    for path in paths:
        metadata=Path(str(path)+'.meta').read_bytes()
        guid=re.search(rb'^guid: ([a-f0-9]{32})',metadata,re.M)[1].decode()
        assert guid not in seen,guid
        seen.add(guid)
        directory=tarfile.TarInfo(guid);directory.type=tarfile.DIRTYPE;directory.mode=0o755
        archive.addfile(directory)
        add(guid+'/pathname',path.relative_to(ROOT).as_posix().encode('utf-8'))
        add(guid+'/asset.meta',metadata)
        if path.is_file():add(guid+'/asset',path.read_bytes())
with tarfile.open(args.output,'r:gz') as archive:
    names=archive.getnames();count=0
    for entry in archive.getmembers():
        assert not entry.name.startswith('/') and '..' not in Path(entry.name).parts
        if entry.name.endswith('/pathname'):
            path=archive.extractfile(entry).read().decode()
            assert path.startswith(tuple('Assets/Turku/'+name for name in ('Meshes','Materials','Textures')))
            assert not path.endswith(('.unity','.cs'))
            guid=entry.name.split('/')[0]
            assert guid+'/asset.meta' in names
            source=ROOT/path
            if source.is_file():assert archive.extractfile(guid+'/asset').read()==source.read_bytes()
            count+=1
    assert count==len(paths)
print(f'PASS: {count} visual assets/folders; archive bytes match project; no scene or C# scripts.')
print(f'{args.output}: {args.output.stat().st_size/1048576:.2f} MiB')

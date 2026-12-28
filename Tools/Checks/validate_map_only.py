"""Validate map-only scene and reusable indoor environment prefabs."""
import argparse, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=ROOT/'.artifacts/map-only-validation.json')
args = parser.parse_args()
errors = []
guids = {m[1] for p in (ROOT/'Assets').rglob('*.meta') if (m := re.search(r'^guid: ([a-f0-9]{32})', p.read_text(), re.M))}
paths = ['Scenes/TurkuWorld.unity', 'Interiors/Classroom/Classroom.prefab', 'Interiors/Bar/MirageInterior.prefab']
for rel in paths:
    path = ROOT/'Assets/Turku'/rel
    text = path.read_text()
    ids = re.findall(r'^--- !u!\d+ &(-?\d+)', text, re.M)
    valid = set(ids)
    if len(ids) != len(valid): errors.append(rel + ': duplicate IDs')
    for ref in re.findall(r'\{fileID: (-?\d+)\}', text):
        if ref != '0' and ref not in valid: errors.append(rel + ': missing local reference ' + ref)
    for guid in set(re.findall(r'guid: ([a-f0-9]{32})', text)):
        if guid not in guids and not guid.startswith('0000000000000000'): errors.append(rel + ': missing asset ' + guid)
    if re.search(r'^  m_Name: "?((Player -|Marilyn guest |Guest \d+|Student \d+|03 Students and teacher|Teacher$))', text, re.M):
        errors.append(rel + ': character present')
    if 'CharacterController:' in text or 'AudioSource:' in text:
        errors.append(rel + ': gameplay component present')
    if text.count('MeshRenderer:') < 10: errors.append(rel + ': missing geometry')
report = dict(status='FAIL' if errors else 'PASS', errors=errors, files=paths)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
raise SystemExit(bool(errors))

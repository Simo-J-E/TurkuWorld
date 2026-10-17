"""Losslessly repack native meshes, keeping all triangles, vertex attributes and GUIDs.

Only single-submesh, interleaved 12-float meshes from this project's generator
are accepted. Triangle order and every float bit are verified before writing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def pack(text):
    vertex_match = re.search(r'_typelessdata: ([a-f0-9]+)', text)
    index_match = re.search(r'm_IndexBuffer: ([a-f0-9]+)', text)
    if not vertex_match or not index_match:
        raise ValueError('Unsupported mesh buffer')
    if len(re.findall(r'    firstByte:', text)) != 1 or '    firstByte: 0' not in text:
        raise ValueError('Expected one submesh with no index offset')
    # Read floats as raw words so NaN payloads or signed zero cannot be changed.
    words = np.frombuffer(bytes.fromhex(vertex_match[1]), '<u4').reshape(-1, 12)
    dtype = '<u2' if 'm_IndexFormat: 0' in text else '<u4'
    indices = np.frombuffer(bytes.fromhex(index_match[1]), dtype)
    if len(indices) % 3 or indices.max() >= len(words):
        raise ValueError('Invalid triangle indices')
    used, first = np.unique(indices, return_index=True)
    order = np.concatenate((used[np.argsort(first)], np.setdiff1d(np.arange(len(words)), used)))
    remap = np.empty(len(words), dtype=np.uint32)
    remap[order] = np.arange(len(words))
    packed_words = words[order]
    packed_indices = remap[indices].astype('<u2' if len(words) <= 65535 else '<u4')
    if not np.array_equal(words[indices], packed_words[packed_indices]):
        raise RuntimeError('Triangle attributes changed')
    if not np.array_equal(np.sort(order), np.arange(len(words))):
        raise RuntimeError('Vertices were removed or duplicated')
    before = hashlib.sha256(words[indices].tobytes()).hexdigest()
    after = hashlib.sha256(packed_words[packed_indices].tobytes()).hexdigest()
    result = re.sub(r'(_typelessdata: )[a-f0-9]+', lambda m:m[1]+packed_words.tobytes().hex(), text)
    result = re.sub(r'(m_IndexBuffer: )[a-f0-9]+', lambda m:m[1]+packed_indices.tobytes().hex(), result)
    result = re.sub(r'm_IndexFormat: [01]', 'm_IndexFormat: '+str(int(packed_indices.dtype.itemsize==4)), result)
    return result, dict(vertices=len(words), triangles=len(indices)//3,
                        index_bytes_saved=indices.nbytes-packed_indices.nbytes,
                        index_format_bits=packed_indices.dtype.itemsize*8,
                        triangle_attributes_before=before, triangle_attributes_after=after)


def refresh_records(hashes):
    def visit(value):
        changed = False
        if isinstance(value, dict):
            path = value.get('path')
            if path in hashes:
                for key in ('sha256', 'after_sha256'):
                    if key in value and value[key] != hashes[path]:
                        value[key] = hashes[path]; changed = True
            for v in value.values(): changed = visit(v) or changed
        elif isinstance(value, list):
            for v in value: changed = visit(v) or changed
        return changed
    records = list((ROOT/'Assets').rglob('*.json')) + list((ROOT/'Documentation/Sources').glob('*.json'))
    updated = []
    for path in records:
        text = path.read_text()
        if 'sha256' not in text: continue
        value = json.loads(text)
        if visit(value):
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
            updated.append(path.relative_to(ROOT).as_posix())
    registry = ROOT/'Tools/Resources/generated-files.json'
    value = json.loads(registry.read_text())
    value.update(hashes)
    for path in updated:
        if path in value: value[path] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    registry.write_text(json.dumps(value, indent=2)+'\n')
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'.artifacts/optimization.json')
    args = parser.parse_args()
    meshes = sorted((ROOT/'Assets/Turku/Meshes').glob('*.asset'))
    meshes += sorted((ROOT/'Assets/Game/Characters').rglob('*.asset'))
    hashes, before_digest, after_digest = {}, hashlib.sha256(), hashlib.sha256()
    totals = dict(meshes=0, vertices=0, triangles=0, index_bytes_saved=0, uint16_meshes=0,
                  files_changed=0, source_bytes_before=0, source_bytes_after=0)
    for path in meshes:
        original = path.read_text()
        packed, result = pack(original)
        relative = path.relative_to(ROOT).as_posix()
        for key in ('vertices','triangles','index_bytes_saved'): totals[key] += result[key]
        totals['meshes'] += 1
        totals['uint16_meshes'] += result['index_format_bits']==16
        totals['source_bytes_before'] += len(original.encode())
        totals['source_bytes_after'] += len(packed.encode())
        before_digest.update((relative+result['triangle_attributes_before']).encode())
        after_digest.update((relative+result['triangle_attributes_after']).encode())
        if packed != original:
            temporary = path.with_suffix('.packing')
            temporary.write_text(packed); temporary.replace(path)
            totals['files_changed'] += 1
        hashes[relative] = hashlib.sha256(packed.encode()).hexdigest()
        if totals['meshes'] % 500 == 0: print(f"Packed {totals['meshes']}/{len(meshes)} meshes", flush=True)
    updated = refresh_records(hashes)
    report = dict(status='PASS', method='First-use vertex order; 16-bit indices where safe; no quantization or decimation',
        **totals, canonical_triangle_attributes_before=before_digest.hexdigest(),
        canonical_triangle_attributes_after=after_digest.hexdigest(), refreshed_records=updated,
        preserved=['Every vertex bit, triangle order, normals, UVs and colours',
                   'Mesh names, GUID metadata, bounds, scene references, collisions and textures'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__=='__main__': main()

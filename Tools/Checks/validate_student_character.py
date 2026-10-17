"""Check the saved student rig, visibility, dimensions and mesh buffers.
Does not execute Unity, PhysX or the C# animation/camera controller.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'Assets/Game/Characters/Student'


def documents(text):
    return {int(i): (t, b) for t, i, b in re.findall(
        r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)', text, re.M | re.S)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / '.artifacts/student-validation.json')
    args = parser.parse_args()
    record = json.loads((BASE / 'student-character.json').read_text())
    errors = []

    def check(ok, description):
        if not ok:
            errors.append(description)

    assets = {}
    triangles = 0
    for item in record['assets'].values():
        path = ROOT / item['path']
        text = path.read_text()
        vertices = np.frombuffer(bytes.fromhex(re.search(
            r'_typelessdata: ([a-f0-9]+)', text)[1]), '<f4').reshape(-1, 12)
        indices = np.frombuffer(bytes.fromhex(re.search(
            r'm_IndexBuffer: ([a-f0-9]+)', text)[1]), ('<u2' if re.search(r'm_IndexFormat: 0', text) else '<u4')).reshape(-1, 3)
        name = path.stem
        check(hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], name + ': unrecorded mesh change')
        check(np.isfinite(vertices).all(), name + ': non-finite coordinates')
        check(indices.max() < len(vertices), name + ': invalid index')
        cross = np.cross(vertices[indices[:, 1], :3] - vertices[indices[:, 0], :3],
                         vertices[indices[:, 2], :3] - vertices[indices[:, 0], :3])
        area = np.linalg.norm(cross, axis=1)
        check((area > 1e-8).all(), name + ': degenerate geometry')
        check(((cross * vertices[indices, 3:6].mean(axis=1)).sum(axis=1) > 0).all(), name + ': reversed normals')
        check(np.allclose(np.linalg.norm(vertices[:, 3:6], axis=1), 1, atol=1e-5), name + ': non-unit normals')
        check((vertices[:, 9] == 0).all(), name + ': city textures applied to clothing')
        check(((vertices[:, 6:9] >= 0) & (vertices[:, 6:9] <= 1)).all(), name + ': invalid colours')
        assets[item['guid']] = vertices
        triangles += len(indices)

    scene = documents((ROOT / 'Assets/Turku/Scenes/TurkuWorld.unity').read_text())
    prefab = documents((ROOT / record['prefab']).read_text())
    owned = {i: scene[i] for i in record['scene_ids']}
    fragment = ''.join(f'--- !u!{scene[i][0]} &{i}\n{scene[i][1]}' for i in record['scene_ids'])
    check(hashlib.sha256(fragment.encode()).hexdigest() == record['fragment_sha256'], 'Scene rig differs from recorded version')
    script_guid = re.search(r'guid: (\w+)', (BASE / 'StudentAvatar.cs.meta').read_text())[1]
    required_joints = ['hips', 'torso', 'head', 'leftUpperArm', 'rightUpperArm',
                       'leftForearm', 'rightForearm', 'leftThigh', 'rightThigh', 'leftShin', 'rightShin']
    height = 0
    for label, docs in [('prefab', prefab), ('scene', owned)]:
        controllers = [b for t, b in docs.values() if t == '114' and script_guid in b]
        check(len(controllers) == 1, label + ': expected one StudentAvatar')
        body = controllers[0]
        joints = [int(re.search(r'^  ' + field + r': \{fileID: (\d+)', body, re.M)[1]) for field in required_joints]
        check(len(set(joints)) == len(required_joints), label + ': joint references duplicated')
        check(all(docs.get(i, (None,))[0] == '4' for i in joints), label + ': missing joints')
        head_renderer = int(re.search(r'headRenderer: \{fileID: (\d+)', body)[1])
        check(docs.get(head_renderer, (None,))[0] == '23', label + ': missing head renderer')
        transforms = {}
        bygo = {}
        for key, (kind, b) in docs.items():
            if kind == '1':
                check('m_IsActive: 1' in b and 'm_StaticEditorFlags: 0' in b, label + ': inactive/static avatar object')
            if kind == '4':
                parent = int(re.search(r'm_Father: \{fileID: (\d+)', b)[1])
                go = int(re.search(r'm_GameObject: \{fileID: (\d+)', b)[1])
                position = np.array(list(map(float, re.search(
                    r'm_LocalPosition: \{x: (.*?), y: (.*?), z: (.*?)\}', b).groups())))
                transforms[key] = parent, position
                bygo[go] = key
                if parent in docs:
                    check(f'  - {{fileID: {key}}}' in docs[parent][1], label + ': disconnected child transform')
            if kind in ('54', '64', '65', '135', '136', '143'):
                check(False, label + ': visual mesh adds unwanted collision/physics')
            if kind == '23':
                check('m_Enabled: 1' in b and 'm_CastShadows: 1' in b, label + ': mesh hidden or not casting shadows')
        seen = []
        positions = []
        for kind, b in docs.values():
            if kind != '33':
                continue
            mesh = re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)', b)[1]
            check(mesh in assets, label + ': unresolved student mesh')
            seen.append(mesh)
            go = int(re.search(r'm_GameObject: \{fileID: (\d+)', b)[1])
            current = bygo[go]
            offset = np.zeros(3)
            visited = set()
            while current in transforms:
                if current in visited:
                    raise ValueError('Cyclic student hierarchy')
                visited.add(current)
                current, position = transforms[current]
                offset += position
            positions.append(assets[mesh][:, :3] + offset)
        check(set(seen) == set(assets) and len(seen) == 11, label + ': incomplete/duplicated visible body')
        points = np.concatenate(positions)
        low, high = points.min(axis=0), points.max(axis=0)
        height = float(high[1] - low[1])
        check(1.70 <= height <= 1.90 and -.005 <= low[1] <= .02, label + ': wrong height or feet below player origin')
        check(high[0] - low[0] < .75, label + ': oversized body')

    root = record['root_transform']
    parent = record['player_transform']
    check(f'm_Father: {{fileID: {parent}}}' in scene[root][1], 'Student does not follow player')
    check(f'  - {{fileID: {root}}}' in scene[parent][1], 'Player does not list student child')
    controller_guid = re.search(r'guid: (\w+)', (ROOT / 'Assets/Turku/Scripts/ExplorerController.cs.meta').read_text())[1]
    controller = next(b for t, b in scene.values() if t == '114' and controller_guid in b)
    check('  thirdPerson: 1\n' in controller, 'Player does not start in third person')
    check(float(re.search(r'thirdPersonDistance: ([\d.]+)', controller)[1]) >= 2, 'Default camera too close')
    check('cameraCollisionMask:' in controller and 'm_Bits: 4294967291' in controller, 'Obstacle mask is missing')
    camera_id = int(re.search(r'viewCamera: \{fileID: (\d+)', controller)[1])
    camera = scene[camera_id][1]
    camera_go = int(re.search(r'm_GameObject: \{fileID: (\d+)', camera)[1])
    camera_transform = next(b for t, b in scene.values() if t == '4' and f'm_GameObject: {{fileID: {camera_go}}}' in b)
    camera_position = np.array(list(map(float, re.search(
        r'm_LocalPosition: \{x: (.*?), y: (.*?), z: (.*?)\}', camera_transform).groups())))
    x, y, z, w = map(float, re.search(
        r'm_LocalRotation: \{x: (.*?), y: (.*?), z: (.*?), w: (.*?)\}', camera_transform).groups())
    rotation = np.array([[1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w],
                         [2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w],
                         [2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y]])
    camera_points = (points - camera_position) @ rotation
    tangent = math.tan(math.radians(float(re.search(r'field of view: ([\d.]+)', camera)[1])) / 2)
    near = float(re.search(r'near clip plane: ([\d.]+)', camera)[1])
    check((camera_points[:, 2] > near).all(), 'Default camera clips the character')
    ndc = camera_points[:, :2] / (camera_points[:, 2:3] * tangent)
    for aspect in (4/3, 16/9, 21/9):
        check((np.abs(ndc / [aspect, 1]) < 1).all(), 'Body is outside default camera framing')
    screen_height = float(np.ptp(ndc[:, 1]) / 2)
    check(.25 < screen_height < .8, 'Default character is too small or too large on screen')
    check('m_Enabled: 1' in camera and 'm_Bits: 4294967295' in camera, 'Player camera is disabled or excludes body layer')
    check(record['unrelated_scene_documents_changed'] == [], 'Unrelated scene changes recorded')
    check(record['preserved_existing_documents'] > 30000, 'Missing city preservation audit')
    result = dict(status='FAIL' if errors else 'PASS', meshes=len(assets), triangles=triangles,
                  height_metres=round(height, 3), default_screen_height_percent=round(screen_height*100, 1), checks=['Mesh buffers and normals', 'Prefab and scene joints',
                  'Full body visible and non-static', 'Player attachment and default third-person camera',
                  'Human scale and foot alignment'], errors=errors,
                  limitations=['Unity import, C# compilation, animation and camera collision require Unity Play Mode.'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()

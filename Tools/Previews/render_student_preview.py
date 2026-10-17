"""Render the saved student prefab for review; this is not Unity/URP output.

Requires numpy, Pillow and moderngl (EGL). No reference photos are used.
"""
import json
import math
import re
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'Assets/Game/Characters/Student'


def documents(text):
    return {int(i): (t, b) for t, i, b in re.findall(
        r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)', text, re.M | re.S)}


def vector(body, field):
    return np.array([float(v) for v in re.search(
        re.escape(field) + r': \{([^}]+)\}', body)[1].replace('x:', '').replace(
        'y:', '').replace('z:', '').replace('w:', '').split(',')])


def saved_meshes(pose=None):
    docs = documents((BASE / 'Student.prefab').read_text())
    transforms = {}
    bygo = {}
    for key, (kind, body) in docs.items():
        if kind != '4':
            continue
        go = int(re.search(r'm_GameObject: \{fileID: (\d+)', body)[1])
        parent = int(re.search(r'm_Father: \{fileID: (\d+)', body)[1])
        p = vector(body, 'm_LocalPosition')
        q = vector(body, 'm_LocalRotation')
        x, y, z, w = q / np.linalg.norm(q)
        matrix = np.eye(4)
        matrix[:3, :3] = np.array([
            [1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w],
            [2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w],
            [2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y]])
        matrix[:3, :3] *= vector(body, 'm_LocalScale')
        matrix[:3, 3] = p
        name = json.loads(re.search(r'm_Name: (.*)', docs[go][1])[1])
        if pose and name in pose:
            a = math.radians(pose[name])
            matrix[:3, :3] = [[1, 0, 0], [0, math.cos(a), -math.sin(a)],
                              [0, math.sin(a), math.cos(a)]]
        transforms[key] = parent, matrix
        bygo[go] = key

    def world(key):
        parent, matrix = transforms[key]
        return world(parent) @ matrix if parent else matrix

    paths = {re.search(r'guid: (\w+)', p.read_text())[1]: Path(str(p)[:-5])
             for p in (BASE / 'Meshes').glob('*.meta')}
    meshes = []
    for _, (kind, body) in docs.items():
        if kind != '33':
            continue
        go = int(re.search(r'm_GameObject: \{fileID: (\d+)', body)[1])
        path = paths[re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)', body)[1]]
        text = path.read_text()
        vertices = np.frombuffer(bytes.fromhex(re.search(
            r'_typelessdata: ([a-f0-9]+)', text)[1]), '<f4').reshape(-1, 12).copy()
        indices = np.frombuffer(bytes.fromhex(re.search(
            r'm_IndexBuffer: ([a-f0-9]+)', text)[1]), ('<u2' if re.search(r'm_IndexFormat: 0', text) else '<u4'))
        matrix = world(bygo[go])
        vertices[:, :3] = vertices[:, :3] @ matrix[:3, :3].T + matrix[:3, 3]
        vertices[:, 3:6] = vertices[:, 3:6] @ np.linalg.inv(matrix[:3, :3])
        meshes.append((vertices, indices))
    return meshes


def render(ctx, program, eye, target, pose=None, width=500, height=720, fov=32):
    eye = np.array(eye, float)
    forward = np.array(target, float) - eye
    forward /= np.linalg.norm(forward)
    side = np.cross([0, 1, 0], forward)
    side /= np.linalg.norm(side)
    up = np.cross(forward, side)
    view = np.eye(4)
    view[:3, :3] = [side, up, -forward]
    view[:3, 3] = -view[:3, :3] @ eye
    f = 1 / math.tan(math.radians(fov) / 2)
    near, far = .05, 40
    projection = np.array([[f/(width/height), 0, 0, 0], [0, f, 0, 0],
                           [0, 0, (far+near)/(near-far), 2*far*near/(near-far)],
                           [0, 0, -1, 0]])
    program['mvp'].write((projection @ view).T.astype('f4').tobytes())
    fbo = ctx.simple_framebuffer((width, height))
    fbo.use()
    fbo.clear(.88, .90, .92, 1, depth=1)
    for vertices, indices in saved_meshes(pose):
        vb = ctx.buffer(vertices[:, :9].astype('f4').tobytes())
        ib = ctx.buffer(indices.tobytes())
        vao = ctx.vertex_array(program, [(vb, '3f 3f 3f', 'p', 'n', 'c')], ib)
        vao.render()
        vao.release()
        ib.release()
        vb.release()
    result = Image.frombytes('RGB', (width, height), fbo.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    fbo.release()
    return result


def main():
    ctx = moderngl.create_standalone_context(backend='egl')
    ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
    ctx.front_face = 'cw'
    program = ctx.program(vertex_shader='''#version 330
    in vec3 p; in vec3 n; in vec3 c; uniform mat4 mvp;
    out vec3 normal; out vec3 colour;
    void main(){normal=n; colour=c; gl_Position=mvp*vec4(p,1);}
    ''', fragment_shader='''#version 330
    in vec3 normal; in vec3 colour; out vec4 frag;
    void main(){vec3 n=normalize(normal);
      float light=.52+.56*max(0.,dot(n,normalize(vec3(-.4,.9,.5))));
      frag=vec4(pow(pow(colour,vec3(2.2))*light,vec3(1./2.2)),1);}
    ''')
    poses = [None, None, {'Left thigh': 30, 'Right thigh': -30,
                         'Left shin and shoe': 34, 'Right shin and shoe': 0,
                         'Left upper arm': -22, 'Right upper arm': 22,
                         'Left forearm': -19, 'Right forearm': -19}]
    sheet = Image.new('RGB', (1500, 805), '#e0e5eb')
    draw = ImageDraw.Draw(sheet)
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font = ImageFont.truetype(font_path, 23) if Path(font_path).exists() else ImageFont.load_default()
    small = ImageFont.truetype(font_path, 17) if Path(font_path).exists() else ImageFont.load_default()
    for i, (name, eye) in enumerate([('Front', [.8, 1.15, 3.8]),
                                    ('Back', [-.9, 1.25, -3.8]),
                                    ('Walking pose', [2.7, 1.4, 2.9])]):
        sheet.paste(render(ctx, program, eye, [0, .92, 0], poses[i]), (i*500, 45))
        draw.text((i*500+24, 15), name, font=font, fill='#1b2330')
    draw.text((24, 774), 'Saved mesh review — independent OpenGL render; Unity appearance and animation require Play Mode.', font=small, fill='#394656')
    out = ROOT / 'Documentation/Previews/student-character.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    # Exact default camera framing (72-degree FOV) in an empty inspection view.
    angle = math.radians(12)
    eye = [.3, 1.4+.04*math.cos(angle)+3.4*math.sin(angle), .04*math.sin(angle)-3.4*math.cos(angle)]
    forward = [0, -math.sin(angle), math.cos(angle)]
    render(ctx, program, eye, np.array(eye)+forward, width=1280, height=720, fov=72).save(
        ROOT / '.artifacts/student-default-camera.png')
    print(out)


if __name__ == '__main__':
    main()

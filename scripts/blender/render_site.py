"""The site's pictures of the printed game: ships, islands and whole tables, built from the real parts.

    blender -b --python scripts/blender/render_site.py -- OUT_DIR SHOT[,SHOT..] [--samples N] [--pct N]

Every ship comes from nuxt-site/shared/data/ship-assemblies.json, in its own filament colors, as in the site's 3D view.
The Queen's Fleet and Corsairs fly the paper flags from the base set. Paid hulls need their STLs in paid-sets/.
`shot` at the bottom lists what there is. Sizes are millimetres times 0.01.
"""
import json, math, random, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector, Euler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from seascape.context import ctx
from seascape.materials import plastic
from seascape.ships import bend_sail
from seascape.util import import_stl, link, new_material, bsdf_of, part_object, place_matrix, recalc_normals, set_object_material, setin, srgb

U = .01
ctx.S = U
ctx.W = {}
REPO = HERE.parents[1]
D = json.loads((REPO / 'nuxt-site/shared/data/ship-assemblies.json').read_text())
BASE = 'assets/stls/base-set'
M = {}


def mats():
    p = lambda n, c, **k: plastic(n, srgb(c), **k)
    M.update({
        'blue-grey': p('q', '#b9c6d6'), 'black-hull': p('c', '#34343a', rough=.4), 'black': p('k', '#2a2a2e', rough=.42),
        'gunmetal': p('g', '#1d1d20', rough=.42), 'wood': p('w', '#8a5a34'), 'mast-wood': p('mw', '#74482a'),
        'white': p('s', '#f1eee6', rough=.55, layers=False, translucent=.25), 'pine': p('p', '#b98f62'), 'rust': p('r', '#7d4526'),
        'stone': p('st', '#a19f98'), 'grey': p('gr', '#9a9a9a'), 'neon-green': p('n', '#7ee04a', rough=.4),
        'gold': p('au', '#e0a030', rough=.33, metallic=.55), 'ink': p('ink', '#161412', rough=.8, layers=False),
        'island': p('i', '#72b558', rough=.55), 'reef': p('rf', '#e0a7b4', rough=.55), 'rock': p('rk', '#e8772e', rough=.5),
        'shadow-petg': p('sh', '#58b9b4', rough=.4, sss=.25), 'black-sail': p('bs', '#2a2a2e', rough=.55, layers=False, translucent=.05)})
    # The gradient filament: teal at the keel to purple at the rail
    m = M['shadow-petg']; nt = m.node_tree; b = bsdf_of(m)
    tc, sep, ramp, rng = (nt.nodes.new(n) for n in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB', 'ShaderNodeMapRange'))
    rng.inputs['From Max'].default_value = 60
    nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], rng.inputs[0]); nt.links.new(rng.outputs[0], ramp.inputs[0])
    for e, c in zip(ramp.color_ramp.elements, ('#4fd0b4', '#a386dd')): e.color = srgb(c)
    ramp.color_ramp.elements.new(.45).color = srgb('#62a8e0'); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])


def sheet(part):
    """A sail, flat, from the site's preview mesh, which is already cut finely enough to bend."""
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(REPO / part['preview'].lstrip('/')))
    o = next(x for x in bpy.data.objects if x not in old and x.type == 'MESH'); me = o.data
    for x in set(bpy.data.objects) - old: bpy.data.objects.remove(x)
    for v in me.vertices: x, y, z = v.co; v.co = (x, z, -y)
    recalc_normals(me); return bpy.data.objects.new('sail', me)


def group(name):
    o = link(bpy.data.objects.new(name, None)); o.scale = (U,) * 3
    return o


def add(root, o, mat, m=None):
    link(o); o.parent = root
    if m is not None: o.matrix_basis = m
    set_object_material(o, mat)
    return o


def paper_flag(root, key, top, size, yaw):
    path = HERE / f'hero/flag-{key}.png'
    if not path.exists(): return
    img = bpy.data.images.load(str(path), check_existing=True); w, h = img.size; a = h / w
    m = new_material(f'flag-{key}'); nt = m.node_tree; b = bsdf_of(m)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .8
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=8, size=1); g = bpy.context.active_object; me = g.data; bpy.data.objects.remove(g)
    for v in me.vertices:
        x, y = v.co.x + .5, v.co.y * a
        v.co = (x, .07 * x * math.sin(7 * x), y)
    me.shade_smooth()
    o = add(root, bpy.data.objects.new('flag', me), m, Matrix.Translation(Vector(top) - Vector((0, 0, size * a / 2 + 2))) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(size, 4))
    return o


def ship(key, at=(0, 0), turn=0, gun=None, drop=(), flags=True, coin=True, cannon=True, flagyaw=0):
    """One assembled ship. gun picks a cannon socket by number, drop leaves out placements by number."""
    s, parts = D['ships'][key], D['parts']
    r = group(key); r.location = (at[0] * U, at[1] * U, .5 * U); r.rotation_euler[2] = math.radians(turn)
    add(r, part_object('hull', s['hull']['source'], 40), M[s['hull']['color']])
    for f in s.get('fittings', []): add(r, part_object(f['name'], f['source'], 40), M[f['color']])
    masts = [p for p in s['placements'] if p['part'].startswith(('mast', 'coin'))]
    gone = {i for i in drop}; mi = -1
    for i, p in enumerate(s['placements']):
        c, part = p['color'], parts[p['part']]
        if i in gone or p.get('onMast') is not None and s['placements'].index(masts[p['onMast']]) in gone: continue
        if p['part'].startswith('coin') and not coin or p['part'] == 'cannon' and not cannon: continue
        if part.get('sail'):
            mast = masts[p['onMast']]; o = sheet(part)
            bend_sail(o.data, part['holes'], p.get('chordRatio', .88)); o.data.shade_smooth()
            zs = [v.co.z for v in o.data.vertices]
            z = p['sailBottom'] - min(zs) if 'sailBottom' in p else mast['at'][2] + parts[mast['part']]['height'] - p.get('holeFromTop', 6) - max(zs)
            add(r, o, M['black-sail'] if c == 'black' else M[c], Matrix.Translation((mast['at'][0], mast['at'][1], z)))
            continue
        if p['part'] == 'cannon' and gun is not None: p = dict(p, **s['sockets']['cannon'][gun])
        mt = M['mast-wood'] if p['part'].startswith('mast') and c == 'wood' else M[c]
        add(r, part_object(p['part'], part['source'], 35), mt, place_matrix(p['at'], p.get('rotZ', 0), part.get('anchor', (0, 0, 0)), p.get('rotX', 0)))
        if p['part'].startswith('mast') and flags:
            paper_flag(r, key, (p['at'][0], p['at'][1], p['at'][2] + part['height']), 30, flagyaw)
    return r


def piece(stl, mat, at=(0, 0, 0), turn=0, scale=1, tilt=(0, 0)):
    """A loose part, sitting on the table with its middle at `at`."""
    me = part_object(stl, f'{BASE}/{stl}.stl', 40); r = group(stl)
    co = np.array([v.co for v in me.data.vertices]); lo, hi = co.min(0), co.max(0)
    inner = Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y') @ Matrix.Translation(-Vector((lo + hi) / 2))
    z = min((inner @ Vector(c)).z for c in co[::max(1, len(co) // 4000)])
    r.location = (at[0] * U, at[1] * U, (at[2] - z * scale) * U); r.rotation_euler[2] = math.radians(turn); r.scale = (U * scale,) * 3
    o = add(r, me, M[mat], inner); return o


def island(at, turn=0, flag=None, mat='island', scale=1):
    o = piece('island', mat, (*at, 0), turn, scale); r = o.parent
    bpy.context.view_layer.update()
    if flag:
        co = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) / U
        near = co[np.hypot(co[:, 0] - at[0], co[:, 1] - at[1]) < 4]; top = near[:, 2].max() if len(near) else co[:, 2].max()
        g = group('pole'); g.location = (at[0] * U, at[1] * U, (top - 8) * U)
        c = 'black' if flag == 'corsairs' else 'mast-wood'
        add(g, part_object('mast-short', f'{BASE}/mast-short.stl', 35), M[c], place_matrix((0, 0, 0), -90, D['parts']['mast-short']['anchor']))
        paper_flag(g, flag, (0, 0, 78), 34, turn - 20)
    return o


def coin(design, at, turn=0, z=0):
    o = piece(f'coin-{design}', 'gold', (*at, z), turn)
    # The engraving in black: faces below the top face
    me = o.data; me.shade_flat()
    if len(o.material_slots) < 2:
        if len(me.materials) < 2: me.materials.append(M['ink'])
    top = max(v.co.z for v in me.vertices); mid = [(min(v.co[i] for v in me.vertices) + max(v.co[i] for v in me.vertices)) / 2 for i in (0, 1)]
    for p in me.polygons:
        if p.normal.z > .5 and .1 < top - p.center.z < 1.2 and math.hypot(p.center.x - mid[0], p.center.y - mid[1]) < 6.9: p.material_index = 1
    return o


def ball(at, heading=0):
    """A cannonball in the air, point first. `heading` is in degrees from +x."""
    return piece('cannonball', 'neon-green', at, heading - 90, tilt=(-78, 0))


def table(img=None, size=(2400, 1600), color='#2b5f92', at=(0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(at[0] * U, at[1] * U, 0)); o = bpy.context.active_object; o.scale = (size[0] * U, size[1] * U, 1)
    m = new_material('mat'); b = bsdf_of(m); b.inputs['Roughness'].default_value = .85; setin(b, 'Specular IOR Level', .2); b.inputs['Base Color'].default_value = srgb(color)
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img)
        tc, mp = m.node_tree.nodes.new('ShaderNodeTexCoord'), m.node_tree.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (size[0] / 1100, size[1] / 825, 1)
        m.node_tree.links.new(tc.outputs['UV'], mp.inputs[0]); m.node_tree.links.new(mp.outputs[0], t.inputs[0]); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    o.data.materials.append(m); return o


def catcher():
    o = table(size=(6000, 6000)); o.is_shadow_catcher = True; return o


def light(energy=1.0, sun=(-38, -28, 0), soft=6, fill=.75):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.93, .96, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = fill
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.2 * energy; l.angle = math.radians(soft); l.color = (1, .96, .89)
    o = link(bpy.data.objects.new('sun', l)); o.rotation_euler = Euler([math.radians(a) for a in sun])


def camera(kind, look=(0, 0, 0), dist=600, elev=30, azim=-60, lens=70, width=None):
    c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); bpy.context.scene.camera = o; look = Vector(look) * U
    e, a = math.radians(elev), math.radians(azim)
    o.location = look + Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))) * dist * U
    o.rotation_euler = (0, 0, a) if elev >= 89.9 else (look - o.location).to_track_quat('-Z', 'Y').to_euler()
    c.clip_end = 1000; c.lens = lens
    if kind == 'ortho': c.type = 'ORTHO'; c.ortho_scale = width * U
    return o


def focus(cam, at, f=2.8):
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (cam.location - Vector(at) * U).length; cam.data.dof.aperture_fstop = f


def go(out, res, samples, pct=100, clear=True):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        s.cycles.device = 'GPU'
    except Exception as e: print('no gpu', e)
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = pct; s.render.film_transparent = clear
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if clear else 'RGB'
    s.render.filepath = str(out); bpy.ops.render.render(write_still=True)


FLEETS = list(D['ships'])


def shot(name, a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import seascape.util as u; u._mesh_cache.clear(); M.clear(); mats(); random.seed(4)
    kind, _, key = name.partition(':')
    out = a['out'] / f'{name.replace(":", "-")}.png'; n, pct = a['samples'], a['pct']
    if kind in ('obl', 'obr'):                               # a ship as you see it standing at the table, facing right or left
        ship(key, turn=180 + (-24 if kind == 'obl' else 156), flagyaw=150 if kind == 'obl' else -30); catcher(); light(soft=5, sun=(-28, -22, 0)); camera('ortho', (12, -8, 26), 900, 50, 0, width=235); go(out, (1500, 1200), n, pct)
    elif kind == 'part':                                       # one coin from above: part:coin-full-sail
        coin(key[5:], (0, 0), 0); catcher(); light(soft=5, sun=(-22, -18, 0)); camera('ortho', (0, 0, 1), 900, 90, 0, width=23); go(out, (700, 700), n, pct)
    elif kind == 'look':                                       # terrain as you see it standing at the table
        if key.startswith('island'): island((0, 0), 20, {'island-queens': 'queens-fleet', 'island-corsairs': 'corsairs'}.get(key)); w = 200
        else: piece({'rock': 'rock1'}.get(key, key), key, turn=30); w = 110
        catcher(); light(soft=5); camera('ortho', (0, 0, 34 if w == 200 else 10), 900, 50, 0, width=w); go(out, (1000, 1000), n, pct)
    else:
        import importlib; sys.path.insert(0, str(HERE)); scenes = importlib.import_module('site_scenes'); getattr(scenes, kind)(sys.modules[__name__], out, n, pct, key)


if __name__ == '__main__':
    v = sys.argv[sys.argv.index('--') + 1:]; opt = lambda k, d: int(v[v.index(k) + 1]) if k in v else d
    a = dict(out=Path(v[0]).resolve(), samples=opt('--samples', 96), pct=opt('--pct', 100)); a['out'].mkdir(parents=True, exist_ok=True)
    sys.modules['render_site'] = sys.modules[__name__]
    names = [n for s in v[1].split(',') for n in ([f'{s[:-2]}:{f}' for f in FLEETS] if s.endswith(':*') else [s])]
    for s in names: shot(s, a); print('DONE', s, flush=True)

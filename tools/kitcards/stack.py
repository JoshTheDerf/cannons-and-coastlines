"""Stack exported cards into plates for the Snapmaker U1, with an interface layer between levels.

  python3 stack.py PLATE [...]                  plates from cards.yml, into build/kitcards/plates/
  python3 stack.py --stl                        every exported card as one STL, into kit-cards/stl/
  python3 stack.py --try NAME HEADS CARD:LEVELS[:COPIES[:SLATS]] ...     one without writing it down first

HEADS is the filaments by head, like brown,gold,black,white. The cards are the 3MF files CubbyCAD exports into
build/kitcards/<rules>/. slice.sh turns a plate into something you can open or print.
"""
import json, re, sys, uuid, zipfile
import numpy as np, shapely, trimesh, yaml
from pathlib import Path
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).parent
CFG = yaml.safe_load((HERE / 'cards.yml').read_text())
OUT = HERE.parents[1] / 'build/kitcards'
L = CFG['layer']
AREA = (3, 3, 249, 266)                                        # the strip on the right is for the wipe tower
GAP = 3
SLOW = dict(outer_wall_speed=50, inner_wall_speed=50, internal_solid_infill_speed=50, top_surface_speed=50, gap_infill_speed=50, bridge_speed=40)
# With shells the slicer splits the interface wherever a gap is under or over it, and it tears along those joins
ONE_SHEET = dict(SLOW, wall_loops=3, top_shell_layers=0, bottom_shell_layers=0, sparse_infill_density='100%', sparse_infill_pattern='zig-zag',
                 infill_direction=45, solid_infill_direction=45, sparse_infill_speed=50, minimum_sparse_infill_area=0, only_one_wall_top=0, detect_overhang_wall=0)


def by_color(rgb):
    rgb = rgb[:7].lower()
    return min(CFG['filaments'], key=lambda n: sum(abs(int(CFG['filaments'][n]['rgb'][i:i + 2], 16) - int(rgb[i:i + 2], 16)) for i in (1, 3, 5)))


def load(name, rules=None):
    """[(part name, filament, mesh)] in the order the card lists them, sitting on z = 0."""
    path = OUT / (rules or CFG['rules']) / f'{name}.3mf'
    z = zipfile.ZipFile(path)
    obj, model = z.read('3D/Objects/object_1.model').decode(), z.read('3D/3dmodel.model').decode()
    colors = json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
    meshes = {}
    for i, body in re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', obj, re.S):
        num = lambda tag, keys: np.array([[float(re.search(rf'\b{k}="([^"]+)"', t).group(1)) for k in keys] for t in re.findall(rf'<{tag} [^>]*>', body)])
        meshes[i] = trimesh.Trimesh(num('vertex', 'xyz'), num('triangle', ('v1', 'v2', 'v3')).astype(int), process=True)
    at = {o: list(map(float, t.split()))[9:] for o, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', model)}
    lift = json.loads((OUT / 'cad' / f'{name}.lift.json').read_text())    # CubbyCAD drops every color to the bed
    parts = []
    for o, body in re.findall(r'<object id="(\d+)">(.*?)</object>', z.read('Metadata/model_settings.config').decode(), re.S):
        for pid, p in re.findall(r'<part id="(\d+)"[^>]*>(.*?)</part>', body, re.S):
            n = re.search(r'key="name" value="([^"]*)"', p).group(1)
            m = meshes[pid].copy(); m.apply_translation((*at[o][:2], lift.get(n, 0) - m.bounds[0][2]))
            parts.append((n, by_color(colors[int(re.search(r'key="extruder" value="(\d+)"', p).group(1)) - 1]), m))
    lo, hi = np.min([m.bounds[0] for *_, m in parts], 0), np.max([m.bounds[1] for *_, m in parts], 0)
    for *_, m in parts:
        m.apply_translation((-lo[0], -lo[1], -lo[2]))
    return dict(name=name, parts=parts, size=hi - lo, layers=round((hi - lo)[2] / L))


def slab(m, z):
    """Cross section of a mesh as shapely polygons, whatever state the mesh is in."""
    for d in (0, .013, -.017, .031):
        s = m.section((0, 0, 1), (0, 0, z + d))
        if s is None:
            continue
        p, T = s.to_2D(to_2D=np.eye(4))
        if len(p.polygons_full):
            return unary_union([q.buffer(0) for q in p.polygons_full])
    return Polygon()


def interface(card, slats=0):
    """What goes between two levels: what the upper one stands on, joined up where its ties are so it lifts off in one piece."""
    foot = unary_union([slab(m, L / 2) for n, _, m in card['parts'] if not n.endswith('ies')]).buffer(0.2)
    links = []
    for n, _, m in card['parts']:
        if n.endswith('ies'):
            for t in m.split(only_watertight=False):
                links.append(Polygon(t.vertices[:, :2]).convex_hull.minimum_rotated_rectangle.buffer(1.2, join_style='mitre'))
    g = unary_union([foot, *links])
    if slats:                                                  # strips across, kept together by a rim
        rim = foot.difference(foot.buffer(-1.3))
        x0, y0, x1, y1 = g.bounds
        bars = unary_union([box(x0, y, x1, y + 0.9) for y in np.arange(y0, y1, 0.9 + slats)])
        g = unary_union([rim, foot.intersection(bars), *links])
    r = 0.4
    while g.geom_type != 'Polygon' and r < 3:                  # still in pieces: bridge the narrowest gaps
        g = unary_union([g, g.buffer(r).buffer(-r + 0.02)]); r += 0.2
    return g.simplify(0.02)


def full_sheet(card):
    """One sheet under everything the upper level stands on, across the narrow gaps too, so it peels off whole."""
    foot = unary_union([slab(m, L / 2) for *_, m in card['parts']]).buffer(0.01)
    r = CFG['sheet']['close']
    g = foot.buffer(r).buffer(-r)
    return unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 12]) for p in getattr(g, 'geoms', [g])]).simplify(0.02)


def dots(card):
    """Same plastic, no interface: small dots in a one layer gap, where the bottom of one level is right over the top of the next."""
    k = CFG['dots']; half = k['size'] / 2
    solid = [m for n, _, m in card['parts'] if not n.endswith('ies')]
    foot, top = unary_union([slab(m, L / 2) for m in solid]), unary_union([slab(m, (card['layers'] - 0.5) * L) for m in solid])
    out = []
    for p in getattr(foot, 'geoms', [foot]):
        both = p.intersection(top)
        room = both.buffer(-half * 0.8)
        if room.area < 0.5:
            room = both.buffer(-0.2)
        x0, y0, x1, y1 = p.bounds
        g = np.stack(np.meshgrid(np.arange(x0, x1, 0.35), np.arange(y0, y1, 0.35)), -1).reshape(-1, 2)
        can, need = g[shapely.contains_xy(room, *g.T)], g[shapely.contains_xy(p, *g.T)]
        if not len(can):
            sys.exit(f"{card['name']}: nothing for the dots to stand on")
        got = [can[np.argmin(can.sum(1))]]
        while True:                                            # always where it's furthest from the dots so far
            d = np.min([np.hypot(*(can - q).T) for q in got], 0)
            if d.max() < k['apart']:
                break
            got.append(can[d.argmax()])
        out += [box(x - half, y - half, x + half, y + half) for x, y in got]
    return unary_union(out)


def extrude(g, h):
    out = [trimesh.creation.extrude_polygon(p, h, engine='earcut') for p in getattr(g, 'geoms', [g]) if p.area > 0.05]
    return trimesh.util.concatenate(out)


def mesh_xml(m):
    v = ''.join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
    t = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f'<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>'


def place(sizes):
    """Shelves, biggest first. Fails if the plate is too full."""
    x0, y0, x1, y1 = AREA
    spots, x, y, deep = {}, x0, y0, 0
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], i))
    shelves = []
    for i in order:
        w, d = sizes[i][:2]
        for s in shelves:
            if s['x'] + w <= x1 and d <= s['deep'] + 1e-6:
                break
        else:
            top = shelves[-1]['y'] + shelves[-1]['deep'] + GAP if shelves else y0
            s = dict(x=x0, y=top, deep=d); shelves.append(s)
            if top + d > y1:
                sys.exit(f'This plate is too full: {top + d:.0f} mm deep of {y1}')
        spots[i] = (s['x'], s['y']); s['x'] += w + GAP
    return [spots[i] for i in range(len(sizes))]


def write(path, heads, objects):
    """objects: [(name, [(part name, head, mesh, settings)])], already in place on the bed."""
    ns = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" requiredextensions="p"'
    head = f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>'
    pid, files, tops, items, listed = 0, {}, '', '', ''
    for name, parts in objects:
        lo = np.min([m.bounds[0] for _, _, m, _ in parts], 0); hi = np.max([m.bounds[1] for _, _, m, _ in parts], 0)
        c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0])
        body, comps, plist = '', '', ''
        f = f'/3D/Objects/object_{len(files) + 1}.model'
        for n, h, m, extra in parts:
            pid += 1; m = m.copy(); m.apply_translation(-c)
            body += f'<object id="{pid}" p:UUID="{uuid.uuid4()}" type="model">{mesh_xml(m)}</object>'
            comps += f'<component p:path="{f}" objectid="{pid}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
            keys = ''.join(f'<metadata key="{k}" value="{v}"/>' for k, v in extra.items())
            plist += f'<part id="{pid}" subtype="normal_part"><metadata key="name" value="{n}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{h}"/>{keys}</part>'
        files[f] = f'{head}<resources>{body}</resources><build/></model>'
        pid += 1
        tops += f'<object id="{pid}" p:UUID="{uuid.uuid4()}" type="model"><components>{comps}</components></object>'
        items += f'<item objectid="{pid}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {c[0]:.4f} {c[1]:.4f} 0" printable="1"/>'
        listed += f'<object id="{pid}"><metadata key="name" value="{name}"/><metadata key="extruder" value="{parts[0][1]}"/><metadata key="slice_closing_radius" value="0.001"/>{plist}</object>'
    rel = 'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as o:
        o.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        o.writestr('_rels/.rels', f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{rel}"/></Relationships>')
        o.writestr('3D/3dmodel.model', f'{head}<metadata name="Application">Kit card stacks</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources>{tops}</resources><build p:UUID="{uuid.uuid4()}">{items}</build></model>')
        o.writestr('3D/_rels/3dmodel.model.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Target="{f}" Id="rel-{i}" Type="{rel}"/>' for i, f in enumerate(files, 1)) + '</Relationships>')
        for f, d in files.items():
            o.writestr(f[1:], d)
        o.writestr('Metadata/model_settings.config', f'<?xml version="1.0" encoding="UTF-8"?><config>{listed}</config>')


def tower(cards, levels, heads, slats=0):
    """One stack at the origin as [(part, head, mesh, settings)], and the volume of what's between the levels by filament.
    cards is one card, or several that repeat bottom to top. slats is a number, or 'dots' for the same plastic with a gap."""
    walls, parts, between_, z, n = CFG['walls'], [], {}, 0, 0
    made = {}
    for i in range(levels):
        for card in cards:
            n += 1; below = cards[(n - 2) % len(cards)]
            own = {f: walls.get(a, walls['default']) for a, f, _ in reversed(card['parts']) if not a.endswith('ies')}      # a tie only joins a part with the same settings
            key = card['name'], below['name']
            if n > 1 and (material(card) == material(below) or slats == 'dots'):
                if key not in made:
                    fil = card['parts'][0][1] if slats == 'dots' else between(card['name'])
                    g = dots(card) if slats == 'dots' else full_sheet(card) if 'press' in card['name'] else interface(card, slats)
                    rim = g.difference(g.buffer(-3 * 0.42)).area
                    how = dict(SLOW) if slats == 'dots' else dict(ONE_SHEET, sparse_infill_density=CFG['sheet']['fill']) if 'press' in card['name'] else ONE_SHEET
                    full = 1 if slats == 'dots' or 'press' not in card['name'] else int(CFG['sheet']['fill'][:-1]) / 100
                    made[key] = fil, extrude(g, L), (rim + (g.area - rim) * full) * L, how
                fil, sheet, vol, how = made[key]
                s = sheet.copy(); s.apply_translation((0, 0, z))
                parts.append((f'Interface {n - 1}', heads.index(fil) + 1, s, how))
                between_[fil] = between_.get(fil, 0) + vol; z += L
            for a, f, m in card['parts']:
                m = m.copy(); m.apply_translation((0, 0, z))
                parts.append((f'{a} {n}' if levels * len(cards) > 1 else a, heads.index(f) + 1, m, dict(wall_loops=own[f])))
            z += card['layers'] * L
    return parts, between_


def material(card):
    return CFG['filaments'].get(card['parts'][0][1], {}).get('type', 'PLA')


def between(card):
    return CFG['interface']['sails' if 'sails' in card else 'default']


def build(name, heads, stacks, folder=OUT / 'plates', slats=None, recolor=None, printer='u1'):
    cards, objects, sizes, sheets = {}, [], [], {}
    slats = CFG['slats'] if slats is None else slats
    for s in stacks:
        c, levels, copies, gaps = [*s, *[None] * (4 - len(s))]
        row = CFG['towers'].get(c, [c])
        for q in row:
            if q in cards:
                continue
            rules, _, n = q.rpartition('/')                    # v0.8/card-deck for another version's export
            cards[q] = load(n, rules)
            if printer != 'u1':                                # one filament, so the coins keep an open recess
                cards[q]['parts'] = [(p, heads[0], m) for p, _, m in cards[q]['parts'] if p != 'Recesses']
            if recolor:
                cards[q]['parts'] = [(p, recolor.get(f, f), m) for p, f, m in cards[q]['parts']]
        plain = c.split('/')[-1]
        t, vol = tower([cards[q] for q in row], levels, heads, slats if gaps is None else gaps)
        for k in range(copies or 1):
            objects.append((f'{plain} x{levels}' + (f' ({k + 1})' if (copies or 1) > 1 else ''), t)); sizes.append(np.max([cards[q]['size'] for q in row], 0))
        for f, v in vol.items():
            w = sheets.setdefault(plain, {}); w[f] = w.get(f, 0) + v * (copies or 1)
    out = []
    spots, mid = place(sizes), (0, 0)
    if printer != 'u1':                                        # no wipe tower, so it goes in the middle of the bed
        mid = [128 - (min(p[i] for p in spots) + max(p[i] + s[i] for p, s in zip(spots, sizes))) / 2 for i in (0, 1)]
    for (n, t), (x, y) in zip(objects, [(x + mid[0], y + mid[1]) for x, y in spots]):
        out.append((n, [(a, h, m.copy().apply_translation((x, y, 0)), e) for a, h, m, e in t]))
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / f'{name}.3mf', heads, out)
    (folder / f'{name}.heads').write_text(' '.join(CFG['filaments'][h]['profile'] if h in CFG['filaments'] else h for h in heads))
    (folder / f'{name}.printer').write_text(printer)
    (folder / f'{name}.sheets').write_text(json.dumps(sheets))
    tall = max(m.bounds[1][2] for _, t in out for _, _, m, _ in t)
    print(f'{name}: {len(out)} stacks, {tall:.1f} mm tall')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--stl':
        out = HERE.parents[1] / 'kit-cards/stl'; out.mkdir(parents=True, exist_ok=True)
        for f in sorted((OUT / CFG['rules']).glob('card-*.3mf')):
            trimesh.util.concatenate([m for *_, m in load(f.stem)['parts']]).export(out / f'{f.stem}.stl')
    elif a[0] == '--try':
        num = lambda s: [v if i == 0 or v == 'dots' else float(v) if i == 3 else int(v) for i, v in enumerate(s.split(':'))]
        build(a[1], a[2].split(','), [num(s) for s in a[3:]])
    else:
        for n in a:
            build(n, CFG['plates'][n]['heads'], CFG['plates'][n]['stacks'], OUT / 'plates', CFG['plates'][n].get('slats'), CFG['plates'][n].get('recolor'), CFG['plates'][n].get('printer', 'u1'))

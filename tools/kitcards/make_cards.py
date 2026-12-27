"""Builds the kit card scenes for CubbyCAD out of the parts already there.

  python3 make_cards.py [CARD ...]      writes build/kitcards/cad/card-*.cubby (all of them, or the ones named)
                                        and part-sail-torn.cubby, the one part that's new

Every card is made of copies of the original nodes. All this adds is the layout, the small ties that hold a card
together, and the trims that make a part a whole number of 0.28 mm layers with a flat top. Counts come from cards.yml
(RULES=v0.8 in front of the command overrides the `rules` line).
Coins, masts, cargo, barrels and wheels are CubbyCAD arrays driven by part parameters, so the counts can be changed
in the editor too. Fetch the originals first with `cubby.py get`.
"""
import copy, json, math, os, sys, uuid
from pathlib import Path
import numpy as np, trimesh, yaml
from shapely import affinity
from shapely.geometry import Point, Polygon, box as rect
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union
import flag_shape, flags
from cubby import WORKSPACE
from geo import section
from torn_sail import outline as torn_outline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAD, STL = ROOT / 'build/kitcards/cad', ROOT / 'assets/stls/base-set'
CFG = yaml.safe_load((HERE / 'cards.yml').read_text())
RULES = os.environ.get('RULES', CFG['rules'])
L = CFG['layer']
TIE, TIE_LAYERS = 0.8, 2                       # width, and how many layers thick
COLOR = {n: f['rgb'] for n, f in CFG['filaments'].items()}
PAINT = CFG['colors']
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])      # print frame (z up) to CubbyCAD (y up)


# --- CubbyCAD nodes ---------------------------------------------------------------------------------------------
def quat(R):
    w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = math.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = math.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    if w > 1e-6:
        return [math.copysign(x, R[2, 1] - R[1, 2]), math.copysign(y, R[0, 2] - R[2, 0]), math.copysign(z, R[1, 0] - R[0, 1]), w]
    if x > 1e-6:
        return [x, math.copysign(y, R[0, 1]), math.copysign(z, R[0, 2]), 0]
    return [0, y, math.copysign(z, R[1, 2]), 0] if y > 1e-6 else [0, 0, 1, 0]


def transform(P):
    M = C @ P @ np.linalg.inv(C)
    up = np.linalg.norm(M[:3, 1])                              # only ever stretched in height
    R = M[:3, :3] / [1, up, 1]
    return dict(position=M[:3, 3].tolist(), rotation=quat(R), scale=[1, up, 1])


def fresh(n):
    n = copy.deepcopy(n)
    n['id'] = str(uuid.uuid4())
    n.pop('exportConfig', None)
    if 'children' in n:
        n['children'] = [fresh(c) for c in n['children']]
    return n


def group(name, children, P=np.eye(4), color=None, **k):
    g = dict(id=str(uuid.uuid4()), type='group', name=name, transform=transform(P), children=children, **k)
    if color:
        g['material'] = dict(color=COLOR[color])
        for c in children:
            paint(c, COLOR[color])
    return g


def paint(n, color):
    n['material'] = dict(n.get('material') or {}, color=color)
    for c in n.get('children', []):
        paint(c, color)


def block(name, x, y, z, cut=False, angle=0):
    """A box from its x, y and z ranges in the print frame, turned `angle` degrees about its own middle."""
    P = move((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, z[0]) @ turn(angle)
    n = dict(id=str(uuid.uuid4()), type='primitive', name=name, transform=transform(P),
             geometry=dict(type='box', params=dict(width=x[1] - x[0], height=z[1] - z[0], depth=y[1] - y[0], bevel=0, bevelSegments=1)))
    if cut:
        n['contribution'] = 'subtract'
    return n


def extrude(name, shape, z, cut=False):
    """An outline as CubbyCAD sketches pulled up over a z range, one for each separate piece. Holes run the other way round,
    which is how CubbyCAD knows them."""
    line = lambda r: [dict(type='line', start=[round(v, 3) for v in a], end=[round(v, 3) for v in b]) for a, b in zip(r.coords, r.coords[1:])]
    out = []
    for g in map(orient, getattr(shape, 'geoms', [shape])):
        sketch = dict(id=str(uuid.uuid4()), name=name, version=1, canvas=dict(width=200, height=200, origin=[0, 0]),
                      contours=[dict(id=str(uuid.uuid4()), closed=True, winding='cw' if i else 'ccw', segments=line(r)) for i, r in enumerate((g.exterior, *g.interiors))])
        out.append(dict(id=str(uuid.uuid4()), type='primitive', name=name, transform=transform(move(0, 0, z[0])),
                        geometry=dict(type='sketchExtrude', params=dict(depth=z[1] - z[0], axis='z'), sketch=sketch)))
        if cut:
            out[-1]['contribution'] = 'subtract'
    return out


def array(n, nx=1, ny=1, nz=1, dx=0, dy=0, dz=0, ex=None, ey=None):
    """Repeats a node nx by ny. ex and ey are expressions over the part's parameters that drive the counts."""
    mid = 'mod_' + uuid.uuid4().hex[:8]
    n.setdefault('modifiers', []).append(dict(id=mid, kind='array-grid', enabled=True, countX=nx, countY=nz, countZ=ny,
                                              offsetX=dx, offsetY=dz, offsetZ=-dy))
    e = n.setdefault('expressions', {})
    if ex: e[f'modifiers.{mid}.countX'] = ex
    if ey: e[f'modifiers.{mid}.countZ'] = ey
    return n


def move(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = x, y, z
    return M


def turn(deg):
    a = math.radians(deg); M = np.eye(4)
    M[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    return M


def frame(*rows):
    M = np.eye(4); M[:3, :3] = rows
    return M


ON_BACK = frame([1, 0, 0], [0, 0, 1], [0, -1, 0])            # the part's height runs along the bed, its +y side goes down
ON_SIDE = frame([1, 0, 0], [0, 0, -1], [0, 1, 0])            # the part's -y side goes down


def original(part, name):
    return next(n for n in json.loads((CAD / f'{part}.cubby').read_text())['children'] if n.get('name') == name)


def linked(part):
    """A linked instance of a whole part, for one whose bevels don't survive being copied. It follows the original."""
    ids = json.loads((CAD / f'{part}.cubby').read_text())['id']
    return dict(id=str(uuid.uuid4()), type='primitive', name=part, transform=transform(np.eye(4)),
                geometry=dict(type='part-ref', partModelId=f'{WORKSPACE}::{part}.cubby', partId=ids))


def param(name, value, label, lo=1, hi=40):
    return dict(name=name, value=value, label=label, min=lo, max=hi, step=1)


def save(name, nodes, params=(), note='', lift=None):
    s = dict(version=1, unit='mm', name=name, id=str(uuid.uuid4()), description=note, children=nodes)
    if params:
        s['parameters'] = list(params)
    (CAD / f'{name}.cubby').write_text(json.dumps(s))
    # CubbyCAD's 3MF export drops each top level group to the bed, so stack.py needs to know where they belong
    lift = {k: round(v, 4) for k, v in {**{n['name']: lowest(n) for n in nodes if n['name'].endswith('ies')}, **(lift or {})}.items()}
    (CAD / f'{name}.lift.json').write_text(json.dumps(lift))
    print(name, f'{len(json.dumps(s)) // 1024} KB')


def lowest(n):
    """Bottom of a group of ties. A block sits on its own position."""
    y = n['transform']['position'][1]
    return y + min(lowest(c) for c in n['children']) if n.get('children') else y


def ties(n, z0):
    return (z0 * L, (z0 + n) * L)


# --- the cards --------------------------------------------------------------------------------------------------
def torn_sail():
    """part-sail-torn: the torn sail as a flat extrude. The sculpted original stays in part-sails."""
    h = group('sail-torn', extrude('torn sail', torn_outline()[1], (0, CFG['sails']['layers'] * L)), color=PAINT['sail'])
    save('part-sail-torn', [h], (), 'The torn sail as an extrude, with the same tears and stronger strands. The sculpted one is in part-sails.')


def coin(design, at, colors, layers=None):
    """(gold nodes, black nodes) for one coin with its bottom at z = 0 and valleys, not lobes, facing its neighbours."""
    top = (layers or CFG['coins']['layers']) * L
    grow = max(1, top / 3)                                     # a card thicker than the 3 mm coin gets a thicker coin
    src = original('part-coins', f'coin-{design}')
    c = trimesh.load(STL / f'coin-{design}.stl').bounds.mean(axis=0)
    P = move(*at) @ turn(11.25) @ np.diag([1, 1, grow, 1]) @ move(-c[0], -c[1], 2.25)
    if top < 3:
        P = move(0, 0, top - 3) @ P                            # trimmed from underneath, the face stays
    X, Y = (at[0] - 9, at[0] + 9), (at[1] - 9, at[1] + 9)
    trim = block('Trim to whole layers', X, Y, (-1, 0), cut=True)
    body = fresh(src)
    if colors == 1:
        return [group(design, [group('coin', [body], P), trim])], []
    # the art goes one layer deep and black fills it level with the face. The artwork itself isn't changed
    art = body['children'][-1]
    lift = (3 - L / grow) - 2.5                                       # the recess floor is 2.5 above the coin's bottom now
    art['transform']['position'][2] += lift
    inlay = fresh(art); inlay.pop('contribution', None)
    holder = group('art', [group('art', [inlay], np.eye(4))]); holder['transform'] = copy.deepcopy(src['transform'])
    black = group(design, [group('art', [holder], P), block('Trim to the face', X, Y, (top, top + 20), cut=True)])
    return [group(design, [group('coin', [body], P), trim])], [black]


def coins(name, counts, colors):
    k = CFG['coins']; p, cols = k['pitch'], counts['columns']
    counts = {d: n for d, n in counts.items() if d != 'columns'}
    total = sum(counts.values()); rows = -(-total // cols)      # a single design fills whole rows
    z = ties(TIE_LAYERS, k['layers'] // 2 - 1)
    a, b = (7.0, p - 7.0), (-TIE / 2, TIE / 2)
    params, gold, black = (), [], []
    if len(counts) == 1:                                       # one design: arrays, so the count is two numbers in the editor
        params = [param('columns', cols, 'Coins across', 2, 12), param('rows', rows, 'Rows', 2, 12)]
        g, bl = coin(next(iter(counts)), (0, 0), colors)
        gold = [array(n, cols, rows, dx=p, dy=p, ex='columns', ey='rows') for n in g]
        black = [array(n, cols, rows, dx=p, dy=p, ex='columns', ey='rows') for n in bl]
        tie = [array(block('Tie across', a, b, z), cols - 1, rows, dx=p, dy=p, ex='columns - 1', ey='rows'),
               array(block('Tie up', b, a, z), cols, rows - 1, dx=p, dy=p, ex='columns', ey='rows - 1')]
    else:
        spots = [(i % cols * p, i // cols * p) for i in range(total)]
        for at, d in zip(spots, [d for d, n in counts.items() for _ in range(n)]):
            g, bl = coin(d, at, colors); gold += g; black += bl
        tie = [block('Tie', (x + a[0], x + a[1]), (y + b[0], y + b[1]), z) for x, y in spots if (x + p, y) in spots]
        tie += [block('Tie', (x + b[0], x + b[1]), (y + a[0], y + a[1]), z) for x, y in spots if (x, y + p) in spots]
    nodes = [group('Coins', gold, color=PAINT['coin']), group('Ties', tie, color=PAINT['coin'])]
    if black:
        nodes.append(group('Recesses', black, color=PAINT['coin recess']))
    save(name, nodes, params, f'{total} coins from part-coins, held by small ties. Press them out by bending the card.',
         dict(Recesses=(k['layers'] - 1) * L))


def slotted(src, loose=None, cut=None):
    """A mast from part-mast lying down with the top at high y, with a half-lap slot for a flag. The original's top 13 mm is a
    separate piece with a slit for the paper flag, so the cylinder under it is stretched to the full height here instead."""
    P = move(0, 0, 2.016) @ ON_BACK
    if src == 'Mast Short':
        P = P @ move(-10, 0, 0)
    top = {'Mast Tall': 93, 'Mast Short': 78}[src]; body = fresh(original('part-mast', src))
    body['children'] = [c for c in body['children'] if not c['name'].startswith('flag-assembly')]
    pole = next(c for c in body['children'] if c['geometry']['type'] == 'mesh')['transform']; foot = 121.5    # the mesh is 80 long and ends there
    end = foot * pole['scale'][1] + pole['position'][1]
    pole['scale'][1] = top / 80; pole['position'][1] = end - foot * top / 80
    j = flags.joint(loose); w, m = j['mast_w'] / 2, CFG['flags']['mouth']
    slot = Polygon([(-w, top - j['mast_d']), (w, top - j['mast_d']), (w, top - m), (w + m, top), (w + m, top + 5), (-w - m, top + 5), (-w - m, top), (-w, top - m)])
    slot = cut(top) if cut else slot
    return [group('mast', [body], P), *extrude('Slot for a flag', slot, (-1, 9), cut=True)]


def mast_nodes(k, layers, slot=False):
    """(mast nodes, tie nodes). Tall masts run right from x = 0 and short ones left, so tall ones are next to the coins."""
    m = CFG['masts']; p, top = m['pitch'], layers * L
    spots, z = (16, 38, 60), ties(TIE_LAYERS, layers // 2 - 1)

    def one(src):
        P = move(0, 0, 2.016) @ ON_BACK
        if src == 'Mast Short':
            P = P @ move(-10, 0, 0)
        notch = [array(block('Notch, so no nub sticks out', (2.45, 4) if s > 0 else (-4, -2.45), (spots[0] - .8, spots[0] + .8), (-1, 9), cut=True),
                       1, len(spots), dy=spots[1] - spots[0]) for s in (-1, 1)]
        return group(src, [*(slotted(src) if slot else [group('mast', [fresh(original('part-mast', src))], P)]),
                           block('Flat top', (-5, 5), (-5, 100), (top, 9), cut=True), *notch])

    masts, tie = [], []
    if k['tall']:
        masts.append(array(one('Mast Tall'), k['tall'], dx=p, ex='tall'))
    if k['short']:
        masts.append(array(group('Mast Short', [one('Mast Short')], move(-p if k['tall'] else 0)), k['short'], dx=-p, ex='short'))
    gap = lambda n, x, dx, e: array(block('Tie', (x + 2.1, x + p - 2.1), (spots[0] - TIE / 2, spots[0] + TIE / 2), z), n, len(spots), dx=dx, dy=spots[1] - spots[0], ex=e)
    if k['tall'] > 1:
        tie.append(gap(k['tall'] - 1, 0, p, 'tall - 1'))
    n = k['short'] - (0 if k['tall'] else 1)
    if n > 0:
        tie.append(gap(n, -p, -p, 'short' if k['tall'] else 'short - 1'))
    return masts, tie


def mast_params(k):
    return [param(n, k[n], label) for n, label in (('tall', 'Tall masts'), ('short', 'Short masts')) if k[n]]


def masts(name, k):
    m, t = mast_nodes(k, CFG['masts']['layers'])
    save(name, [group('Masts', m, color=PAINT['mast']), group('Ties', t, color=PAINT['mast'])], mast_params(k),
         'Masts from part-mast, lying side by side with a second flat on top so they stack.')


def rigging(name, k):
    """Masts and a column of coins on one card, all the same thickness."""
    n = CFG['rigging']['layers']; p, q = CFG['masts']['pitch'], CFG['coins']['pitch']
    m, t = mast_nodes(k, n)
    x, y = (k['tall'] - 1) * p + 2.75 + 0.6 + 7.36, 7.4
    z = ties(TIE_LAYERS, n // 2 - 1)
    g, bl = coin(k['design'], (0, 0), 2 if PAINT['coin recess'] else 1, n)
    along = lambda node, e='coins', count=k['coins']: array(node, 1, count, dy=q, ey=e)
    place = lambda nodes: group('Coin column', nodes, move(x, y))
    if k['tall'] > 0:                                          # the column follows the masts when their number changes
        shift = lambda c: (c.setdefault('expressions', {}).update({'position.x': f'tall * {p} + {round(x - k["tall"] * p, 4)}'}), c)[1]
    else:
        shift = lambda c: c
    gold = shift(place([along(c) for c in g]))
    tie = shift(place([along(block('Tie to mast', (2.1 - (x - (k['tall'] - 1) * p), -7.0), (-TIE / 2, TIE / 2), z))]))
    up = shift(place([along(block('Tie up', (-TIE / 2, TIE / 2), (7.0, q - 7.0), z), 'coins - 1', k['coins'] - 1)]))
    nodes = [group('Masts', m, color=PAINT['mast']), group('Ties', t + [tie], color=PAINT['mast']),
             group('Coins', [gold], color=PAINT['coin']), group('Coin ties', [up], color=PAINT['coin'])]
    if bl:
        nodes.append(group('Recesses', [shift(place([along(c) for c in bl]))], color=PAINT['coin recess']))
    save(name, nodes, mast_params(k) + [param('coins', k['coins'], 'Coins', 2, 6)], 'Masts from part-mast and coins from part-coins on one card, all 3.64 mm thick.',
         dict(Recesses=(n - 1) * L))


STRAPS = dict(crate=[(16, 19), (34, 37)], barrel=[(13, 17), (30, 34)])         # in layers


def straps(make, bands, height, size, body, strap):
    """A part split into its own colour and whole layers of a second one, as {colour: [node]}. No strap colour leaves it whole."""
    if not strap or strap == body:
        return {body: [make()]}
    cuts = [block('Straps go here', (-size, size), (-size, size), (a * L, b * L), cut=True) for a, b in bands]
    edges = [0, *[v for b in bands for v in b], None]
    rest = [block('Between the straps', (-size, size), (-size, size), (-1 if i == 0 else edges[i] * L, 99 if edges[i + 1] is None else edges[i + 1] * L), cut=True)
            for i in range(0, len(edges), 2)]
    return {body: [group('body', [make(), *cuts])], strap: [group('straps', [make(), *rest])]}


def crate(P):
    """One crate on its end. The straps are the two raised bands round its middle."""
    make = lambda: group('crate', [linked('part-cargo')], move(0, 5.75, 7.375) @ ON_SIDE)
    return {c: [group('Crate', n, P)] for c, n in straps(make, STRAPS['crate'], 53, 12, PAINT['crate'], PAINT['crate straps']).items()}


def layered(parts, extra=()):
    """Top level nodes for a card, one per colour, from [{colour: nodes}, ...]."""
    out = {}
    for p in parts:
        for c, n in p.items():
            out.setdefault(c, []).extend(n)
    return [group(f'{c.capitalize()} parts', n, color=c) for c, n in out.items()] + list(extra)


def cargo(name, k):
    g = CFG['cargo']; p, top = g['pitch'], g['layers'] * L
    z1, z2 = ties(TIE_LAYERS, 12), ties(TIE_LAYERS, 40)
    parts, tie, gap = [], [], 0.8
    for row in range(k['rows']):
        # rows sit bottom to bottom, so those ties and the side ones are in the part of the crate that's down in the ship
        up = row % 2
        base = row // 2 * (2 * 11.5 + 2 * gap) + (gap if up else 0)
        one = crate(move(0, base + 5.75) @ turn(180) if up else move(0, base - 5.75))
        parts.append({c: [array(q, k['columns'], dx=p, ex='columns') for q in n] for c, n in one.items()})
        y = base + (2.2 if up else -2.2)
        for z in (z1, z2):
            if k['columns'] > 1:
                tie.append(array(block('Tie across', (3.5, p - 3.5), (y - TIE / 2, y + TIE / 2), z), k['columns'] - 1, dx=p, ex='columns - 1'))
            if up:
                tie.append(array(block('Tie between bottoms', (-TIE / 2, TIE / 2), (base - gap - .3, base + .3), z), k['columns'], dx=p, ex='columns'))
    save(name, layered(parts, [group('Ties', tie, color=PAINT['crate'])]), [param('columns', k['columns'], 'Crates across', 2, 12)],
         'Crates from part-cargo, standing on their ends.', {f"{(PAINT['crate straps'] or '').capitalize()} parts": STRAPS['crate'][0][0] * L})


def barrel(P):
    make = lambda: group('barrel', [fresh(original('part-barrel', 'Barrel')), block('Flat top', (-6, 6), (-6, 6), (CFG['barrels']['layers'] * L, 15), cut=True)])
    return {c: [group('Barrel', n, P)] for c, n in straps(make, STRAPS['barrel'], 46, 9, PAINT['barrel'], PAINT['barrel hoops']).items()}


def barrels(name, k):
    p = CFG['barrels']['pitch']
    parts = {c: [array(q, k['columns'], k['rows'], dx=p, dy=p, ex='columns', ey='rows') for q in n] for c, n in barrel(np.eye(4)).items()}
    tie = []
    for zz in (14, 31):
        z = ties(TIE_LAYERS, zz)
        tie += [array(block('Tie across', (4.2, p - 4.2), (-TIE / 2, TIE / 2), z), k['columns'] - 1, k['rows'], dx=p, dy=p, ex='columns - 1', ey='rows'),
                array(block('Tie up', (-TIE / 2, TIE / 2), (4.2, p - 4.2), z), k['columns'], k['rows'] - 1, dx=p, dy=p, ex='columns', ey='rows - 1')]
    save(name, layered([parts], [group('Ties', tie, color=PAINT['barrel hoops'] or PAINT['barrel'])]),
         [param('columns', k['columns'], 'Barrels across', 2, 12), param('rows', k['rows'], 'Rows', 2, 12)], 'Barrels from part-barrel, standing up.', {f"{(PAINT['barrel hoops'] or '').capitalize()} parts": STRAPS['barrel'][0][0] * L})


def wheel(P):
    src = json.loads((CAD / 'part-movement-wheel.cubby').read_text())['children'][0]
    return {PAINT['wheel']: [group('Wheel', [fresh(src)], P @ move(0, 6.5, 5) @ ON_SIDE)]}


def wheels(name, k):
    p = CFG['wheels']['pitch']
    tie = array(block('Tie', (7.1, p - 7.1), (1 - TIE / 2, 1 + TIE / 2), ties(TIE_LAYERS, 17)), k['columns'] - 1, dx=p, ex='columns - 1')
    save(name, layered([{c: [array(q, k['columns'], dx=p, ex='columns') for q in n] for c, n in wheel(np.eye(4)).items()}], [group('Ties', [tie], color=PAINT['wheel'])]),
         [param('columns', k['columns'], 'Wheels', 2, 16)], 'Wheels from part-movement-wheel, on their sides as they print now.')


def tie_between(a, b, z, n, apart, where=None, width=TIE, bite=0.35, reach=0.6):
    """Up to n ties across the narrow gap between two outlines, at least `apart` from each other."""
    line, found = a.exterior, []
    spots = sorted(((b.distance(line.interpolate(s)), s) for s in np.arange(0, line.length, 0.25)))
    for d, s in spots:
        q = line.interpolate(s)
        if d > spots[0][0] + reach or len(found) == n:
            break
        if (where and not where.contains(q)) or any(q.distance(f) < apart for f in found):
            continue
        found.append(q)
    out = []
    for q in found:
        r = nearest_points(q, b.exterior)[1]
        d, ang = q.distance(r), math.degrees(math.atan2(r.y - q.y, r.x - q.x))
        m = ((q.x + r.x) / 2, (q.y + r.y) / 2)
        out.append(block('Tie', (m[0] - d / 2 - bite, m[0] + d / 2 + bite), (m[1] - width / 2, m[1] + width / 2), z, angle=ang))
    return out


def slide(a, b, direction, gap, far=80):
    """How far along `direction` b has to go to clear a by `gap`."""
    lo, hi, grown = 0, far, a.buffer(gap)
    while hi - lo > 0.02:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if grown.intersects(affinity.translate(b, direction[0] * mid, direction[1] * mid)) else (lo, mid)
    return hi


def cannon_nest(count):
    """(cannon nodes, outlines, the part of each outline a tie may touch, ties between them)"""
    src = original('part-cannon-v2', 'Cannon')
    shape = section(trimesh.load(STL / 'cannon.stl'), 'y', 0.5)                 # in x and z
    flat = affinity.scale(shape, 1, -1, origin=(0, 0))                          # as it lies on the bed
    c = flat.envelope.centroid
    flat = affinity.translate(flat, -c.x, -c.y)
    body = affinity.translate(rect(-11.7, -18, 8.1, 1), -c.x, -c.y)              # the peg and the ridge on the back, never the arms past x = 8.1
    place, shapes, hold, tie = [], [], [], []
    for i in range(count):
        a = 180 * (i % 2)
        s = affinity.rotate(flat, a, origin=(0, 0))
        dy = max([slide(o, s, (0, 1), 0.7) for o in shapes] or [0])
        place.append(move(0, dy) @ turn(a) @ move(-c.x, -c.y, 4) @ ON_SIDE)
        shapes.append(affinity.translate(s, 0, dy)); hold.append(affinity.translate(affinity.rotate(body, a, origin=(0, 0)), 0, dy))
    for i in range(count - 1):
        for z0 in (8, 19):
            tie += tie_between(shapes[i], shapes[i + 1], ties(TIE_LAYERS, z0), 2, 6, hold[i])
    return [group('Cannon', [fresh(src)], P) for P in place], shapes, hold, tie


def cannons(name, k):
    nodes, _, _, tie = cannon_nest(k['count'])
    save(name, [group('Cannons', nodes, color=PAINT['cannon']), group('Ties', tie, color=PAINT['cannon'])], (),
         'Cannons from part-cannon-v2, on their sides as they print now. The shape is unchanged.')


def deck(name, k):
    """Everything thick for one player tied into one block, printed a single level high, so nothing needs a flat top."""
    nodes, outlines, hold, tie = cannon_nest(k['cannons'])
    parts, x0 = [{PAINT['cannon']: nodes}], min([o.bounds[0] for o in outlines] or [0])
    y = min([o.bounds[1] for o in outlines] or [0]); gap = 0.8
    mids = dict(crate=(12, 40), wheel=(10, 17), barrel=(14, 31))
    disc = rect(-7.25, -6.5, 7.25, 6.5).intersection(Point(0, 1).buffer(7.25))
    kinds = [('wheel', wheel, 90, disc, 15.0, 13.0), ('crate', crate, -90, rect(-3.7, -5.75, 3.7, 5.75), 8.06, 11.5), ('barrel', barrel, 0, Point(0, 0).buffer(4.49), 9.0, 9.0)]
    column = []
    for kind, make, a, plan, long, deep in kinds:
        for _ in range(k.get(kind + 's', 0)):
            at = move(x0 - gap - deep / 2, y + long / 2) @ turn(a)
            parts.append(make(at))
            column.append((kind, affinity.translate(affinity.rotate(plan, a, origin=(0, 0)), at[0, 3], at[1, 3])))
            y += long + 0.65
    tied = 0
    for (ka, a), (kb, b) in zip(column, column[1:]):
        for z0 in (mids[ka] if ka == kb else (12,)):
            cx = a.centroid.x                                  # crates: near the bottom, where the sides are straight
            tie += tie_between(a, b, ties(TIE_LAYERS, z0), 1, 5, rect(cx + 2, -99, cx + 5, 199) if 'crate' in (ka, kb) else None, reach=0.6 if 'crate' in (ka, kb) else 0.3)
    for kind, a in column:                                     # and each one to the back of a cannon, if one is close enough
        for o, h in zip(outlines, hold):
            if a.distance(o) < 4.5:
                for z0 in (6, 21):
                    t = tie_between(a, o, ties(TIE_LAYERS, z0), 1, 5, h, reach=3.5)
                    tie += t; tied += len(t)
    print(f'  {len(column)} pieces in the column, {tied} ties to the cannons')
    save(name, layered(parts, [group('Ties', tie, color=PAINT['cannon'])]), (), 'Crates, wheels and cannons for one player, tied together. Prints one level high with no interface.')


def sails(name, k):
    s = CFG['sails']; depth = s['layers'] * L
    src = original(k['part'], k['sail'])
    if k['part'] == 'part-sail-torn':
        g, c, stretch = torn_outline()[1], Point(0, 0), 1
    else:
        mesh = trimesh.load(STL / 'sail.stl')
        g = section(mesh, 'z', 0.13); c = g.envelope.centroid
        g, stretch = affinity.translate(g, -c.x, -c.y), depth / mesh.extents[2]     # 0.4 mm up to two whole layers
    solid = g.buffer(0.01).simplify(0.05)
    nodes, shapes, tie = [], [], []
    at = lambda row, col: affinity.rotate(solid, 180 * ((row + col) % 2), origin=(0, 0))
    xs = {}
    for row in range(k['rows']):                               # a wide-end pair and a narrow-end pair nest differently
        x = [0]
        for col in range(1, k['columns']):
            x.append(x[-1] + slide(at(row, col - 1), at(row, col), (1, 0), s['gap']))
        xs[row] = [v - x[-1] / 2 for v in x]
    dy = max(slide(affinity.translate(at(0, c), xs[0][c]), affinity.translate(at(1, d), xs[1 % k['rows']][d]), (0, 1), s['gap'], 90)
             for c in range(k['columns']) for d in range(k['columns'])) if k['rows'] > 1 else 0
    grid = {}
    for row in range(k['rows']):
        for col in range(k['columns']):
            a = 180 * ((row + col) % 2)
            x, y = xs[row][col], row * dy
            grid[row, col] = affinity.translate(affinity.rotate(solid, a, origin=(0, 0)), x, y)
            n = group('Sail', [fresh(src)], move(x, y) @ turn(a) @ move(-c.x, -c.y, 0))
            n['transform']['scale'] = [1, stretch, 1]
            nodes.append(n)
    for (r, q), a in grid.items():
        for o, n, apart in (((r, q + 1), 2, 24), ((r + 1, q), 2, 14)):
            if o in grid:
                tie += tie_between(a, grid[o], ties(1, 0), n, apart, width=0.6, bite=0.4, reach=2)
    save(name, [group('Sails', nodes, color=PAINT['sail']), group('Ties', tie, color=PAINT['sail'])], (),
         f'Sails from part-sails, {s["layers"]} layers of 0.28 mm.')


# --- press-out cards --------------------------------------------------------------------------------------------
# One size and one thickness for every card in the stack: a frame, with the pieces tied to it and to each other by one layer
# along the bottom, so nothing is higher or lower than the frame.
SIDEWAYS = turn(-90)                                           # cards are laid out upright and then turned, to fit six on the bed


class Press:
    """A framed card being filled in. Pieces come as (outline, {color: nodes}) already in place."""
    def __init__(self, layers, color):
        k = CFG['press']
        self.w, self.h = k['size']; self.rail, self.gap, self.tie_w = k['rail'], k['gap'], k['tie']
        self.n, self.top, self.color = layers, layers * L, color
        self.shapes, self.nodes, self.ties = [], {}, {}
        self.recess = PAINT['coin recess']                     # a color that's only in the top layer
        self.resize()

    def resize(self):
        r = self.rail
        self.bars = [rect(0, 0, self.w, r), rect(0, self.h - r, self.w, self.h), rect(0, r, r, self.h - r), rect(self.w - r, r, self.w, self.h - r)]

    def tie(self, a, b, n=1, apart=6, where=None, reach=0.3, color=None):
        got = tie_between(a, b, (0, L), n, apart, where, width=self.tie_w, bite=0.4, reach=reach)
        if len(got) < n:
            print(f'  only {len(got)} of {n} ties near {a.centroid.x:.0f},{a.centroid.y:.0f}')
        self.ties.setdefault(color or self.color, []).extend(got)

    def save(self, name, names, note):
        """names: what each color's group is called in the 3MF."""
        out, lift = [], {}
        r = self.rail
        frame_ = [group('Frame', [block('Frame', (0, self.w), (0, self.h), (0, self.top)), block('Inside', (r, self.w - r), (r, self.h - r), (-1, self.top + 1), cut=True)])]
        for c in [self.color, *[c for c in self.nodes if c != self.color]]:
            out.append(group(names[c], self.nodes.get(c, []) + (frame_ if c == self.color else []), SIDEWAYS, color=c))
        for c, t in self.ties.items():
            out.append(group('Ties' if c == self.color else f'{c.capitalize()} ties', t, SIDEWAYS, color=c))
        if self.recess in self.nodes:
            lift[names[self.recess]] = (self.n - 1) * L
        save(name, out, (), note, lift)


def press_rig(name, k):
    """Masts, coins and cargo for one player."""
    n = CFG['press']['layers']; top, wood = n * L, PAINT['mast']
    c = Press(n, wood); r, g = c.rail, c.gap
    p, q = CFG['masts']['pitch'], CFG['coins']['pitch']
    y0 = r + g
    wide = (k['tall'] + k.get('short', 0) - 1) * p + 5.5 + (0.6 + 14.8 if k.get('coins') else 0)
    c.w = c.w if c.w - wide < 25 else wide + 2 * (r + g)      # a card with less on it is narrower
    c.resize()
    x = (c.w - wide) / 2 + 2.75                                # in the middle, so the gaps beside it are small enough to print over
    spots = (16, 38, 60)
    lines = []
    count = k.get('short', 0) + k['tall']
    m, _ = mast_nodes(dict(tall=k['tall'], short=k.get('short', 0)), n, k.get('flags') != 'paper')
    x += p * k.get('short', 0)
    c.nodes[wood] = [group('Masts', m, move(x, y0))]
    for i in range(count):                                     # outlines, only for the ties
        cx = x + p * (i - k.get('short', 0)); lines.append(rect(cx - 2.75, y0, cx + 2.75, y0 + 77)); c.shapes.append(('mast', lines[-1]))
    z = (0, L)
    t = c.ties.setdefault(wood, [])
    edges = [(r - .3, lines[0].bounds[0] + .7)] + [(a.bounds[2] - .7, b.bounds[0] + .7) for a, b in zip(lines, lines[1:])]
    for a, b in edges:
        t += [block('Tie', (a, b), (y0 + s - c.tie_w / 2, y0 + s + c.tie_w / 2), z) for s in spots]
    x = lines[-1].bounds[2]
    if k.get('coins'):
        cx = x + 0.6 + 7.36; gold, black = [], []
        total = (k['coins'] - 1) * q + 14.8; cy = (c.h - total) / 2 + 7.4
        for i in range(k['coins']):
            a, b = coin(k['design'], (cx, cy + i * q), 2 if PAINT['coin recess'] else 1, n)
            gold += a; black += b
            t.append(block('Tie to mast', (x - .7, cx - 7.0), (cy + i * q - c.tie_w / 2, cy + i * q + c.tie_w / 2), z))
        c.nodes.setdefault(PAINT['coin'], []).extend(gold)
        if black: c.nodes.setdefault(PAINT['coin recess'], []).extend(black)
        up = [(cy + i * q + 7.0, cy + (i + 1) * q - 7.0) for i in range(k['coins'] - 1)]
        c.ties[PAINT['coin']] = [block('Tie up', (cx - c.tie_w / 2, cx + c.tie_w / 2), v, z) for v in up]
        t += [block('Tie to frame', (cx - c.tie_w / 2, cx + c.tie_w / 2), v, z) for v in ((r - .3, cy - 7.0), (cy + (k['coins'] - 1) * q + 7.0, c.h - r + .3))]
        x = cx + 7.4
    for v in (cy - 7.4 + 3 * q / 2, c.h - cy + 7.4 - 3 * q / 2):   # steadies the coins from the other side
        i = round((v - cy) / q); v = cy + i * q
        t.append(block('Tie to frame', (cx + 7.0, c.w - r + .3), (v - c.tie_w / 2, v + c.tie_w / 2), z))
    c.save(name, {wood: 'Wood', PAINT['coin']: 'Coins', PAINT['coin recess']: 'Recesses'}, 'Press-out card: masts from part-mast and coins from part-coins in a frame, all 3.64 mm thick.')


def flag_nodes(fleet, **k):
    """(outline, {color: nodes}) for one flag, flat with its bottom edge at y = 0."""
    f = CFG['flags']['fleets'][fleet]; n = CFG['flags']['layers']; top = n * L
    body, art = flags.flag(fleet, **k)
    if f['depth'] == 'full':
        return body, {f['field']: extrude('flag', body.difference(art), (0, top)), f['color']: extrude(f['emblem'], art, (0, top))}
    cuts = [c for z in ((-1, L), (top - L, top + 1)) for c in extrude('Room for the ' + f['emblem'], art, z, cut=True)]
    return body, {f['field']: extrude('flag', body, (0, top)) + cuts,
                  f['color']: [e for z in ((0, L), (top - L, top)) for e in extrude(f['emblem'], art, z)]}


def press_flags(name, k):
    """Flags in the same frame, three across and four up when the card is on its side."""
    n = CFG['flags']['layers']; fleets = CFG['flags']['fleets']; w, h = CFG['flags']['size']
    c = Press(n, fleets[next(iter(k))]['field']); c.recess = None
    dx, dy = w + c.gap, h + c.gap; x0, y0 = (c.h - 2 * dx - w) / 2, (c.w - 3 * dy - h) / 2
    up = move(c.w) @ turn(90)                                  # they lie across the card, which is drawn standing up
    place = lambda g, i: affinity.translate(affinity.rotate(affinity.translate(g, x0 + i % 3 * dx, y0 + i // 3 * dy), 90, origin=(0, 0)), c.w)
    i, all_ = 0, []
    for fleet, count in k.items():
        if i % 3 or i + count > 12:
            raise SystemExit(f'{name}: 12 flags at most, and every fleet starts a new row of 3')
        body, nodes = flag_nodes(fleet)
        for j, (nx, ny) in enumerate(((3, count // 3), (count % 3, 1))):
            if nx * ny:
                for color, m in nodes.items():
                    one = array(group(fleet, [fresh(q) for q in m]), nx, ny, dx=dx, dy=dy)
                    c.nodes.setdefault(color, []).append(group(f'{fleet} flags', [one], up @ move(x0, y0 + (i // 3 + j * (count // 3)) * dy)))
        all_ += [(place(body, i + j), fleets[fleet]['field'], i + j) for j in range(count)]
        i += count
    at = {i: g for g, _, i in all_}
    low, high, left, right = rect(c.w - c.rail, 0, c.w, c.h), rect(0, 0, c.rail, c.h), rect(0, 0, c.w, c.rail), rect(0, c.h - c.rail, c.w, c.h)
    for g, color, i in all_:                                   # clear of the slot, and never on the thin strip beside it
        for x in (9.5, 20):
            spot = place(rect(x - .3, -.1, x + .3, .1), i)
            c.tie(g, at.get(i - 3, low) if i > 2 else low, where=spot, color=color)
            if i + 3 not in at:
                c.tie(g, high, where=place(rect(x - .3, h - .1, x + .3, h + .1), i), reach=9, color=color)
        c.tie(g, at[i - 1] if i % 3 else left, where=place(rect(-.1, 7, .1, h - 1), i), color=color)
        if i % 3 == 2 or i + 1 not in at:
            c.tie(g, right, where=place(rect(w * .6, 1, w + .1, h - 1), i), color=color)
    c.shapes = [('flag', g) for g, *_ in all_]
    c.save(name, {f: dict(gold='Gold', black='Black', brown='Brown')[f] for f in COLOR if f != 'white'},
           'Press-out card: flags that cross the top of a mast in a half-lap.')


def flag_test(name, k):
    """The joint by itself in one color, loose: a mast top and a flag for each clearance, marked with 1, 2 or 3 holes."""
    n = CFG['flags']['layers']; w, h = CFG['flags']['size']; color = PAINT['mast']; out = []
    cuts = lambda i, x, y, dx, dy: extrude('Mark', unary_union([affinity.translate(flags.ring(.6), x + dx * j, y + dy * j) for j in range(i + 1)]), (-1, 9), cut=True)
    for i, loose in enumerate(k['loose']):
        x, long = i * 9, k['mast']
        out.append(group(f'Mast top {i + 1}', [*slotted('Mast Tall', loose), block('Flat top', (-5, 5), (-5, 100), (CFG['press']['layers'] * L, 9), cut=True),
                                              block('Only the top', (-5, 5), (-5, 93 - long), (-1, 9), cut=True), *cuts(i, 0, 93 - long + 4, 0, 2.6)], move(x, long - 93)))
        body, art = flags.flag(k['flags'][i], loose)
        out.append(group(f'Flag {i + 1}', [*extrude('flag', body, (0, n * L)), *extrude('emblem', art, ((n - 1) * L, 9), cut=True), *cuts(i, 1.9, h - 2.2, 2.6, 0)],
                         move(len(k['loose']) * 9, i * (h + 2))))
    save(name, [group('Masts', out, color=color)], (), 'Three clearances for the joint between a flag and a mast.')


def flag_card(name, k):
    """The test card: masts and waving flags in one frame, one color, at its own layer height. It doesn't stack."""
    t = CFG['flag_test']; l, color = t['layer'], PAINT['mast']; r, g, tw = CFG['press']['rail'], CFG['press']['gap'], CFG['press']['tie']
    z, top = (0, t['tie_layers'] * l), flag_shape.THICK; W = CFG['press']['size'][1]; nodes, tie = [], []
    masts = [('Mast Tall', 93)] * k['tall'] + [('Mast Short', 78)] * k['short']
    arts = {f: flag_shape.flag(f) for f in set(k['flags'])}; one = next(iter(arts.values()))[0].buffer(.01).simplify(.05)
    x0, y0, x1, y1 = one.bounds
    step = slide(one, one, (0, 1), g); side = x1 - x0 + 2.4
    rows = -(-len(k['flags']) // 2); left = (W - side - (x1 - x0)) / 2; low = r + g - y0
    shapes = [affinity.translate(one, left - x0 + i % 2 * side, low + i // 2 * step) for i in range(len(k['flags']))]
    y = low + (rows - 1) * step + y1 + g + 2.75; lines = []
    for i, (src, long) in enumerate(masts[::-1]):              # the short one goes next to the flags
        nodes.append(group(src, [*slotted(src, cut=flag_shape.slot_in_mast), block('Flat top', (-5, 5), (-5, 100), (t['mast'], 9), cut=True)],
                           move(r + g, y) @ turn(-90)))
        lines.append(rect(r + g, y - 1.9, r + g + long, y + 1.9)); y += 5.5 + g      # as wide as it is on the bed
    T = y - 2.75 + r; bars = [rect(0, 0, W, r), rect(0, T - r, W, T)]
    nodes.append(group('Frame', [block('Frame', (0, W), (0, T), (0, t['frame'])), block('Inside', (r, W - r), (r, T - r), (-1, 9), cut=True)]))
    for i, f in enumerate(k['flags']):
        body, art = arts[f]; P = move(left - x0 + i % 2 * side, low + i // 2 * step)
        nodes.append(group(f'{f} flag', [*extrude('flag', body, (0, top)), *extrude('emblem', art, (top - l, 9), cut=True)], P))
    join = lambda a, b, n, apart, **o: tie.extend(tie_between(a, b, z, n, apart, width=tw, bite=.4, **o))
    for i, q in enumerate(shapes):
        x = q.bounds[0]; clear = rect(x + 10, -9, x + 31, 99)  # away from the slot and the thin tail tips
        if i < 2:
            join(q, bars[0], 2, 11, reach=6, where=clear)
        join(q, shapes[i + 2] if i + 2 < len(shapes) else lines[0], 2, 11, reach=6, where=clear.intersection(rect(-9, q.centroid.y, 70, 99)).union(rect(x + 2.6, q.centroid.y, x + 4, 99)) if i + 2 >= len(shapes) else clear)     # and never on a mast's prongs
        if i % 2:
            join(q, rect(W - r, 0, W, T), 1, 9, reach=.4)
            join(shapes[i - 1], q, 1, 9, reach=.6)
        else:
            join(q, rect(0, 0, r, T), 1, 9, reach=.4, where=rect(0, -9, x + .3, 99))
    foot = r + g
    for a, b in [*zip(lines, lines[1:]), (lines[-1], bars[1])]:
        for x in (10, 39, 68):
            tie.append(block('Tie', (foot + x - tw / 2, foot + x + tw / 2), (a.bounds[3] - .4, b.bounds[1] + .4), z))
    print(f'  {len(tie)} ties, {W} x {T:.1f} mm, flags {step:.1f} apart')
    save(name, [group('Solid', nodes, color=color), group('Ties', tie, color=color)], (), 'Test card: two tall masts, a short one and four waving flags, 0.2 mm layers, one color.')


# --- solid parts in blocks that stack ----------------------------------------------------------------------------
def chest_block(k):
    """Cargo on its back with the lock up, rows bottom to bottom, tied low on the ends and across the bottoms where the ship hides it."""
    n = CFG['blocks']['cargo']; top, gap = n * L, 0.8
    lay = move(0, 0, 3.94) @ frame([0, 1, 0], [0, 0, 1], [1, 0, 0])                  # length runs across, height up the card, lock up
    dx = 14.75 + gap; nodes, tie = [], []
    for row in range(k['rows']):
        up = row % 2; base = row // 2 * (2 * 11.5 + 2 * gap) + (gap if up else 0)
        P = move(0, base) if up else move(0, base) @ turn(180)
        one = group('Crate', [group('crate', [linked('part-cargo')], P @ lay), block('Lock level with the edge', (-9, 9), (base - 13, base + 13), (top, top + 2), cut=True)])
        nodes.append(array(one, k['columns'], dx=dx))
        y = base + (2.2 if up else -2.2)
        for z in (ties(TIE_LAYERS, 4), ties(TIE_LAYERS, 21)):
            if k['columns'] > 1:
                tie.append(array(block('Tie across', (7.375 - .5, dx - 7.375 + .5), (y - TIE / 2, y + TIE / 2), z), k['columns'] - 1, dx=dx))
            if up:
                tie.append(array(block('Tie between bottoms', (-5.4, -5.4 + TIE), (base - gap - .4, base + .4), z), k['columns'], dx=dx))
                tie.append(array(block('Tie between bottoms', (5.4 - TIE, 5.4), (base - gap - .4, base + .4), z), k['columns'], dx=dx))
    return PAINT['crate'], 'Crates', nodes, tie, 'Crates from part-cargo, whole, lying on their backs.'


def barrel_block(k):
    p = CFG['barrels']['pitch']; tie = []
    one = group('Barrel', [fresh(original('part-barrel', 'Barrel')), block('Flat top', (-6, 6), (-6, 6), (CFG['barrels']['layers'] * L, 15), cut=True)])
    for zz in (14, 31):
        z = ties(TIE_LAYERS, zz)
        if k['columns'] > 1:
            tie.append(array(block('Tie across', (4.2, p - 4.2), (-TIE / 2, TIE / 2), z), k['columns'] - 1, k['rows'], dx=p, dy=p))
        if k['rows'] > 1:
            tie.append(array(block('Tie up', (-TIE / 2, TIE / 2), (4.2, p - 4.2), z), k['columns'], k['rows'] - 1, dx=p, dy=p))
    return PAINT['barrel'], 'Barrels', [array(one, k['columns'], k['rows'], dx=p, dy=p)], tie, 'Barrels from part-barrel, whole, standing up.'


def block_card(name, k):
    """One color, whole parts, level on top and underneath."""
    color, what, nodes, tie, note = dict(crates=chest_block, barrels=barrel_block)[k['of']](k)
    save(name, [group(what, nodes, color=color), group('Ties', tie, color=color)], (), note)


def press_sails(name, k):
    """Two sails in the same frame as the rest."""
    s = CFG['sails']; c = Press(s['layers'], PAINT['sail']); r = c.rail
    nodes, shapes, w, h = sail_pair(k)
    x, y = (c.w - h) / 2, (c.h - w) / 2                        # the pair lies across the card
    P = move(x + h / 2, y + w / 2) @ turn(90)
    c.nodes[PAINT['sail']] = [group('Pair', nodes, P)]
    out = [affinity.translate(affinity.rotate(q, 90, origin=(0, 0)), x + h / 2, y + w / 2) for q in shapes]
    c.shapes = [('sail', q) for q in out]
    c.tie(out[0], out[1], 3, 18, reach=3)
    inner = unary_union(c.bars)
    for q in out:
        for b in c.bars:
            if q.distance(b) < 6.5:
                c.tie(q, b, 2, 24, reach=2.5)
    c.save(name, {PAINT['sail']: 'Sails'}, 'Press-out card: two sails from part-sails or part-sail-torn.')


def sail_pair(k):
    """Two sails nested head to tail about the origin: (nodes, outlines, width, height)."""
    s = CFG['sails']; depth = s['layers'] * L; src = original(k['part'], k['sail'])
    if k['part'] == 'part-sail-torn':
        g, c, stretch = torn_outline()[1], Point(0, 0), 1
    else:
        mesh = trimesh.load(STL / 'sail.stl'); g = section(mesh, 'z', 0.13); c = g.envelope.centroid
        g, stretch = affinity.translate(g, -c.x, -c.y), depth / mesh.extents[2]
    g = g.buffer(0.01).simplify(0.05); b = affinity.rotate(g, 180, origin=(0, 0))
    dx = slide(g, b, (1, 0), CFG['press']['gap'])
    both = unary_union([g, affinity.translate(b, dx)]).bounds
    ox, oy = -(both[0] + both[2]) / 2, -(both[1] + both[3]) / 2
    nodes, shapes = [], []
    for x, a in ((0, 0), (dx, 180)):
        n = group('Sail', [fresh(src)], move(x + ox, oy) @ turn(a) @ move(-c.x, -c.y, 0)); n['transform']['scale'] = [1, stretch, 1]
        nodes.append(n); shapes.append(affinity.translate(affinity.rotate(g, a, origin=(0, 0)), x + ox, oy))
    return nodes, shapes, both[2] - both[0], both[3] - both[1]


if __name__ == '__main__':
    want = sys.argv[1:]
    todo = [('part-sail-torn', torn_sail)]
    counts = CFG['counts'][RULES]
    for n, c in counts['coins'].items():
        todo += [(n, lambda n=n, c=c: coins(n, c, 1)), (n + '-black', lambda n=n, c=c: coins(n + '-black', c, 2))]
    for kind, make in dict(rigging=rigging, deck=deck, masts=masts, cargo=cargo, barrels=barrels, wheels=wheels, cannons=cannons, sails=sails,
                           press_rig=press_rig, blocks=block_card, press_sails=press_sails, press_flags=press_flags, flag_test=flag_test, flag_card=flag_card).items():
        todo += [(n, lambda n=n, c=c, make=make: make(n, c)) for n, c in counts.get(kind, {}).items()]
    for n, make in todo:
        if not want or n in want:
            make()

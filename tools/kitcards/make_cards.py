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
from shapely.geometry import Point, box as rect
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union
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
    g = orient(torn_outline()[1])                              # holes run the other way round, which is how CubbyCAD knows them
    line = lambda r: [dict(type='line', start=[round(v, 3) for v in a], end=[round(v, 3) for v in b]) for a, b in zip(r.coords, r.coords[1:])]
    sketch = dict(id=str(uuid.uuid4()), name='torn sail', version=1, canvas=dict(width=200, height=200, origin=[0, 0]),
                  contours=[dict(id=str(uuid.uuid4()), closed=True, winding='cw' if i else 'ccw', segments=line(r)) for i, r in enumerate((g.exterior, *g.interiors))])
    n = dict(id=str(uuid.uuid4()), type='primitive', name='torn sail', transform=dict(position=[0, 0, 0], rotation=[0, 0, 0, 1], scale=[1, 1, 1]),
             geometry=dict(type='sketchExtrude', params=dict(depth=CFG['sails']['layers'] * L, axis='z'), sketch=sketch))
    h = group('sail-torn', [n], color=PAINT['sail'])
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


def mast_nodes(k, layers):
    """(mast nodes, tie nodes). Tall masts run right from x = 0 and short ones left, so tall ones are next to the coins."""
    m = CFG['masts']; p, top = m['pitch'], layers * L
    spots, z = (16, 38, 60), ties(TIE_LAYERS, layers // 2 - 1)

    def one(src):
        P = move(0, 0, 2.016) @ ON_BACK
        if src == 'Mast Short':
            P = P @ move(-10, 0, 0)
        notch = [array(block('Notch, so no nub sticks out', (2.45, 4) if s > 0 else (-4, -2.45), (spots[0] - .8, spots[0] + .8), (-1, 9), cut=True),
                       1, len(spots), dy=spots[1] - spots[0]) for s in (-1, 1)]
        return group(src, [group('mast', [fresh(original('part-mast', src))], P),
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
UPRIGHT = frame([0, 1, 0], [0, 0, 1], [1, 0, 0])               # a part's long side, seen from its side: y runs across, height up the card
ENDWAYS = frame([0, 0, 1], [1, 0, 0], [0, 1, 0])               # seen from its end: height runs across the card
SIDEWAYS = turn(-90)                                           # cards are laid out upright and then turned, to fit six on the bed


def box_nodes(name, polys, z):
    return [block(name, (p.bounds[0], p.bounds[2]), (p.bounds[1], p.bounds[3]), z) for p in polys]


class Press:
    """A framed card being filled in. Pieces come as (outline, {color: nodes}) already in place."""
    def __init__(self, layers, color):
        k = CFG['press']
        self.w, self.h = k['size']; self.rail, self.gap, self.tie_w = k['rail'], k['gap'], k['tie']
        self.n, self.top, self.color = layers, layers * L, color
        r = self.rail
        self.bars = [rect(0, 0, self.w, r), rect(0, self.h - r, self.w, self.h), rect(0, r, r, self.h - r), rect(self.w - r, r, self.w, self.h - r)]
        self.shapes, self.nodes, self.ties = [], {}, {}

    def bar(self, x0, y0, x1, y1):
        self.bars.append(rect(x0, y0, x1, y1)); return self.bars[-1]

    def add(self, shape, nodes, tag=''):
        self.shapes.append((tag, shape))
        for c, n in nodes.items():
            self.nodes.setdefault(c, []).extend(n)
        return shape

    def tie(self, a, b, n=1, apart=6, where=None, reach=0.3, color=None):
        got = tie_between(a, b, (0, L), n, apart, where, width=self.tie_w, bite=0.4, reach=reach)
        if len(got) < n:
            print(f'  only {len(got)} of {n} ties near {a.centroid.x:.0f},{a.centroid.y:.0f}')
        self.ties.setdefault(color or self.color, []).extend(got)

    def save(self, name, names, note):
        """names: what each color's group is called in the 3MF."""
        out, lift = [], {}
        frame_ = box_nodes('Frame', self.bars, (0, self.top))
        for c in [self.color, *[c for c in self.nodes if c != self.color]]:
            out.append(group(names[c], self.nodes.get(c, []) + (frame_ if c == self.color else []), SIDEWAYS, color=c))
        for c, t in self.ties.items():
            out.append(group('Ties' if c == self.color else f'{c.capitalize()} ties', t, SIDEWAYS, color=c))
        if PAINT['coin recess'] in self.nodes:
            lift[names[PAINT['coin recess']]] = (self.n - 1) * L
        save(name, out, (), note, lift)


def slotted(make, lay, at, slot, inlay, top):
    """A slab of a part, lying down, with a half-lap slot and black lines one layer deep in its face."""
    cut = [block('Slab, under', (-20, 20), (-20, 20), (-20, 0), cut=True), block('Slab, over', (-20, 20), (-20, 20), (top, top + 20), cut=True),
           block('Half-lap slot', *slot, (-1, top + 1), cut=True)]
    lines = [block('Line', *b, (top - L, top + 1), cut=True) for b in inlay] if PAINT['crate straps'] else []
    body = group('Piece', [group('part', [make()], lay), *cut, *lines], at)
    black = [group('Lines', [block('Line', *b, (top - L, top)) for b in inlay], at)] if lines else []
    return body, black


def slot_sizes(top, half, loose):
    """(half the slot's width, how far each slot goes past the middle)"""
    return top / 2 + loose / 2, CFG['press']['deeper'] / 2


def chest(top, loose, marks=0):
    """The two pieces of a cargo chest, as [(outline, color nodes from a position)]. Both are slices of part-cargo.
    The long one has its slot in the top and the other drops onto it from above."""
    mesh = trimesh.load(STL / 'cargo.stl'); s, d = slot_sizes(top, 5.75, loose); mid = 5.75
    side = affinity.translate(section(mesh, 'x', 0.06), 0, 0)
    end = affinity.translate(section(mesh, 'y', 0.02), -0.06, 0); end = affinity.affine_transform(end, [0, 1, 1, 0, 0, 0])
    line, w = (6.55, 7.4), 2.95
    dots = [((-5.6 + 1.6 * i, -4.8 + 1.6 * i), (2.2, 3.0)) for i in range(marks)]
    dots2 = [((7.9 + 1.2 * i, 8.6 + 1.2 * i), (-.4, .4)) for i in range(marks)]
    long = (side.difference(rect(-s, mid - d, s, 20)), UPRIGHT @ move(-0.06), ((-s, s), (mid - d, 20)),
            [((-7.15, -s), line), ((s, 7.15), line), ((-w, -s), (0.5, 10.7)), ((s, w), (0.5, 10.7)), *dots], (0, 0))
    short = (end.difference(rect(-1, -s, mid + d, s)), ENDWAYS @ move(-0.06), ((-1, mid + d), (-s, s)), [(line, (-3.65, 3.65)), *dots2], (0, 0))
    return [_piece(lambda: linked('part-cargo'), top, *p) for p in (long, short)]


def cask(top, loose):
    """The two pieces of a barrel, slices of part-barrel that cross in the middle."""
    mesh = trimesh.load(STL / 'barrel.stl'); s, d = slot_sizes(top, 6.55, loose); mid = 6.55
    prof = section(mesh, 'x', 0.02); prof = max(getattr(prof, 'geoms', [prof]), key=lambda g: g.area)
    turned = affinity.affine_transform(prof, [0, 1, 1, 0, 0, 0])                 # height runs across
    hoop = [(3.75, 4.6), (8.45, 9.3)]
    a = (turned.difference(rect(mid - d, -s, 20, s)), ENDWAYS, ((mid - d, 20), (-s, s)), [(hoop[0], (-4.2, 4.2)), (hoop[1], (-4.2, -s)), (hoop[1], (s, 4.2))], (0, 0))
    b = (turned.difference(rect(-1, -s, mid + d, s)), ENDWAYS @ turn(90), ((-1, mid + d), (-s, s)), [(hoop[1], (-4.2, 4.2)), (hoop[0], (-4.2, -s)), (hoop[0], (s, 4.2))], (0, 0))
    return [_piece(lambda: fresh(original('part-barrel', 'Barrel')), top, *p) for p in (a, b)]


def _piece(make, top, shape, lay, slot, inlay, _):
    x, y = shape.bounds[:2]
    def put(px, py):                                           # by its lower left corner
        body, black = slotted(make, move(0, 0, top / 2) @ lay, move(px - x, py - y), slot, inlay, top)
        return affinity.translate(shape, px - x, py - y), {PAINT['crate']: [body], **({PAINT['crate straps']: black} if black else {})}
    put.size = (shape.bounds[2] - x, shape.bounds[3] - y)
    return put


def press_rig(name, k):
    """Masts, coins and cargo for one player."""
    n = CFG['press']['layers']; top, wood = n * L, PAINT['mast']
    c = Press(n, wood); r, g = c.rail, c.gap
    p, q = CFG['masts']['pitch'], CFG['coins']['pitch']
    y0 = r + g; x = r + g + 2.75
    spots = (16, 38, 60)
    lines = []
    count = k.get('short', 0) + k['tall']
    m, _ = mast_nodes(dict(tall=k['tall'], short=k.get('short', 0)), n)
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
    # the column of cargo, against the frame on the right
    right, y, prev = c.w - r, r + g, c.bars[0]
    pieces = []
    tests = k.get('loose') or [CFG['press']['loose']] * k.get('chests', 0)
    chests = [chest(top, v, i + 1 if k.get('loose') else 0) for i, v in enumerate(tests)]
    pieces += [('long', a) for a, _ in chests] + [('short', b) for _, b in chests]
    for _ in range(k.get('barrels', 0)):
        pieces += [('cask', q_) for q_ in cask(top, CFG['press']['loose'])]
    for tag, put in pieces:
        w, h = put.size
        s = c.add(*put(right - g - w, y), tag)
        c.tie(s, c.bars[3], 2, 5, reach=1.2)
        c.tie(s, prev, 1 if tag == 'cask' else 2, 5, reach=1.2)
        prev = s; y = s.bounds[3] + g
    left = x + 0.6
    if y < c.h - r - 8:                                        # what's left over gets bars, so any card can go on top
        room = c.h - r - y; bars = math.ceil((room - 7) / (7 + r)) + (1 if room > 7 else 0)
        first = c.bar(left, y, right + .1, y + r)
        c.tie(prev, first, 2, 5, reach=1.2)
        step = (room - r) / max(1, bars)
        for i in range(1, bars):
            c.bar(left, y + i * step, right + .1, y + i * step + r)
        c.bar(left, y, left + r, c.h - r + .1)
    else:
        c.tie(prev, c.bars[1], 2, 5, reach=1.2)
    print(f'  {name}: inside {left:.1f} to {right:.1f}, column ends at {y:.1f} of {c.h - r:.1f}')
    c.save(name, {wood: 'Wood', PAINT['coin']: 'Coins', PAINT['coin recess']: 'Recesses'}, 'Press-out card: masts from part-mast, coins from part-coins and cargo made of slices of part-cargo or part-barrel.')


def press_casks(name, k):
    """Barrels on their own small card, for the Stone Fleet."""
    n = CFG['press']['layers']; c = Press(n, PAINT['barrel']); r, g = c.rail, c.gap
    pieces = [q for _ in range(k['barrels']) for q in cask(n * L, CFG['press']['loose'])]
    w, h = pieces[0].size; cols = k['columns']; rows = -(-len(pieces) // cols)
    c.w, c.h = 2 * r + cols * w + (cols + 1) * g, 2 * r + rows * h + (rows + 1) * g
    c.bars = [rect(0, 0, c.w, r), rect(0, c.h - r, c.w, c.h), rect(0, r, r, c.h - r), rect(c.w - r, r, c.w, c.h - r)]
    grid = {}
    for i, put in enumerate(pieces):
        a, b = i % cols, i // cols
        s = grid[a, b] = c.add(*put(r + g + a * (w + g), r + g + b * (h + g)))
        c.tie(s, grid[a - 1, b] if a else c.bars[2], 1, 5, reach=1.5)
        c.tie(s, grid[a, b - 1] if b else c.bars[0], 1, 5, reach=1.5)
        if a == cols - 1: c.tie(s, c.bars[3], 1, 5, reach=1.5)
        if b == rows - 1: c.tie(s, c.bars[1], 1, 5, reach=1.5)
    c.save(name, {PAINT['barrel']: 'Wood', PAINT['barrel hoops']: 'Recesses'}, 'Press-out card: barrels made of two slices of part-barrel.')


def press_sails(name, k):
    """Two sails in the same frame as the rest."""
    s = CFG['sails']; c = Press(s['layers'], PAINT['sail']); r = c.rail
    nodes, shapes, w, h = sail_pair(k)
    x, y = (c.w - h) / 2, (c.h - w) / 2                        # the pair lies across the card
    if k.get('bar'):                                           # so there's no opening too wide to print over
        x = r + c.gap
        c.bar((x + h + c.w - r - r) / 2, r, (x + h + c.w - r - r) / 2 + r, c.h - r)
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
                           press_rig=press_rig, press_casks=press_casks, press_sails=press_sails).items():
        todo += [(n, lambda n=n, c=c, make=make: make(n, c)) for n, c in counts.get(kind, {}).items()]
    for n, make in todo:
        if not want or n in want:
            make()

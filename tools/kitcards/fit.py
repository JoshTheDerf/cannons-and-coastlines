"""Check the parts off the cards against the loose parts they replace and the coin slot in every hull.

  python3 fit.py

A card part that stays inside its loose part goes everywhere the loose one goes. Only the coin gets thicker,
so that one is checked against the hulls. They come from the main checkout, because the paid ones aren't in git:
set GAME if yours is somewhere else.
"""
import json, os, warnings
import numpy as np, trimesh
from pathlib import Path
import flags, stack
from geo import section
from shapely import affinity
from shapely.geometry import Point, box

warnings.filterwarnings('ignore')
GAME = Path(os.environ.get('GAME', Path.home() / 'Projects/cannons-and-coastlines'))
SHIPS = json.loads((GAME / 'nuxt-site/shared/data/ship-assemblies.json').read_text())
rot = lambda a, axis: trimesh.transformations.rotation_matrix(np.radians(a), axis)


def bodies(card, *names):
    """Separate pieces of a card, without the ties."""
    m = trimesh.util.concatenate([m for n, _, m in stack.load(card)['parts'] if n in names])
    return m.split(only_watertight=False)


def outside(card, loose, axis='z', step=0.5):
    """How far the card part sticks out of the loose one at its worst, in mm, over cross sections. Both lined up already."""
    i, worst = 'xyz'.index(axis), 0
    for at in np.arange(card.bounds[0][i] + 0.1, card.bounds[1][i], step):
        a, b = section(card, axis, at), section(loose, axis, at)
        out = a.difference(b)
        if not out.is_empty:
            worst = max(worst, max(b.distance(Point(p)) for g in getattr(out, 'geoms', [out]) for p in g.exterior.coords) if not b.is_empty else 9)
    return worst


def standing_mast(long):
    """A mast of about that length off the press-out card, standing on the origin with its thickness along x."""
    b = [q for q in bodies('card-press-rig', 'Wood') if q.extents[1] < 6 and abs(q.extents[0] - long) < 1][0].copy()
    b.apply_translation(-np.array([b.bounds[0][0], *b.bounds.mean(0)[1:]]))
    b.apply_transform(np.array([[0, 0, -1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.0]]))
    return b


def flag_on(card, top):
    """[(filament, mesh)] of the first flag on a card, sitting in the slot of a mast whose top is at that height."""
    w, h = flags.CFG['flags']['size']; j = flags.joint(); g = flags.CFG['press']['gap']; out = []
    c = stack.load(card); x, y = (c['size'][0] - 3 * w - 2 * g) / 2, (c['size'][1] - 4 * h - 3 * g) / 2
    for n, f, m in c['parts']:
        b = [] if n.endswith('ies') else [q for q in m.split(only_watertight=False) if (q.bounds[0][:2] > (x - .1, y - .1)).all() and (q.bounds[1][:2] < (x + w + .1, y + h + .1)).all()]
        if b:
            q = trimesh.util.concatenate(b); q.apply_translation((-x - flags.CFG['flags']['strip'] - j['flag_w'] / 2, -y, -j['thick'] / 2))
            q.apply_transform(rot(90, (1, 0, 0))); q.apply_translation((0, 0, top - j['mast_d'] - j['flag_d'])); out.append((f, q))
    return out


def flag_joint(card):
    mast = standing_mast(93); flag = trimesh.util.concatenate([q for _, q in flag_on(card, 93)]); j = flags.joint(); low = 93 - j['mast_d'] - j['flag_d']
    hit, near = 0, 9
    for z in np.arange(low + .1, 93, .4):
        a, b = stack.slab(mast, z), stack.slab(flag, z); hit = max(hit, a.intersection(b).area); near = min(near, a.distance(b))
    side = min(g.bounds[3] - g.bounds[1] for g in stack.slab(mast, 92).geoms)
    print(f"{card}: slots {j['mast_d']:.2f} deep, overlap {hit:.2f} mm2, {near:.2f} mm free each side, {side:.2f} mm of mast beside the slot, flag bottom {93 - low:.2f} below the mast top")


if __name__ == '__main__':
    for c in ('card-press-flags-queens', 'card-press-flags-corsairs'):
        flag_joint(c)
    ref = {n: trimesh.load(GAME / SHIPS['parts'][n]['source']) for n in ('mast', 'mast-short')}
    masts = sorted(bodies('card-masts-coins', 'Masts'), key=lambda b: b.extents[1])
    for n, m in (('mast', masts[-1]), ('mast-short', masts[0])):
        m = m.copy(); m.apply_transform(rot(90, (1, 0, 0)))    # standing up again, with the flat it prints on at y = 2.016
        m.apply_translation((ref[n].bounds.mean(0)[0] - m.bounds.mean(0)[0], 2.016 - m.bounds[1][1], ref[n].bounds[0][2] - m.bounds[0][2]))
        print(f'{n}: {np.round(m.extents, 2)} against {np.round(ref[n].extents, 2)}, sticks out {outside(m, ref[n]):.2f} mm')
    coin = min(bodies('card-masts-coins', 'Coins'), key=lambda b: b.bounds[0][1])
    wide, thick = coin.extents[0], stack.load('card-masts-coins')['size'][2]
    print(f'coin: {wide:.2f} across, {thick:.2f} thick')
    for name, s in SHIPS['ships'].items():
        hull = trimesh.load(GAME / s['hull']['source'])
        for k in s['sockets'].get('coin', []):
            x, y, z = k['at']; row = []
            for h in np.arange(-1, 8, 1.0):                    # the slot at several heights, and the coin standing in it on edge
                free = box(x - 15, y - 15, x + 15, y + 15).difference(section(hull, 'z', z + h + .05))
                hole = [g for g in getattr(free, 'geoms', [free]) if g.distance(Point(x, y)) < .4 and g.area > 3]
                if hole:
                    a = hole[0].bounds; row.append((h, round(a[2] - a[0], 2), round(a[3] - a[1], 2)))
            print(f'{name:16} coin slot runs along {k["along"]}, (height, x, y):', row)

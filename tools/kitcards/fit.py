"""Check the parts off the cards against the loose parts they replace and the coin slot in every hull.

  python3 fit.py

A card part that stays inside its loose part goes everywhere the loose one goes. Only the coin gets thicker,
so that one is checked against the hulls. They come from the main checkout, because the paid ones aren't in git:
set GAME if yours is somewhere else.
"""
import json, os, warnings
import numpy as np, trimesh
from pathlib import Path
import stack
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


if __name__ == '__main__':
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

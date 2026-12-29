"""Check the parts off the cards against the loose parts they replace and the coin slot in every hull.

  python3 fit.py

A card part that stays inside its loose part goes everywhere the loose one goes. Only the coin gets thicker,
so that one is checked against the hulls. They come from the main checkout, because the paid ones aren't in git:
set GAME if yours is somewhere else.
"""
import json, os, warnings
from functools import cache
from multiprocessing import Pool
import numpy as np, trimesh
from pathlib import Path
import flag_shape, flags, stack
from geo import section
from shapely import affinity
from shapely.geometry import Point, box

warnings.filterwarnings('ignore')
GAME = Path(os.environ.get('GAME', Path.home() / 'Projects/cannons-and-coastlines'))
SHIPS = json.loads((GAME / 'nuxt-site/shared/data/ship-assemblies.json').read_text())
rot = lambda a, axis: trimesh.transformations.rotation_matrix(np.radians(a), axis)


@cache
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


def standing_mast(long, card='card-press-rig', names=('Wood',)):
    """A mast of about that length off a card, standing where mast.stl stands: its middle at x = 0, the side it prints on at y = 2.016."""
    b = [q for q in bodies(card, *names) if q.extents[1] < 6 and abs(q.extents[0] - long) < 1][0].copy()
    b.apply_translation(-np.array([b.bounds[0][0], b.bounds.mean(0)[1], b.bounds[0][2]]))
    b.apply_transform(np.array([[0, 1.0, 0, 0], [0, 0, -1, 2.016], [1, 0, 0, 0], [0, 0, 0, 1]]))
    return b


def flag_joint(fleet, long=93):
    """The flag across the mast's slot, both as drawn, plus the sizes measured off the cards."""
    body, _ = flag_shape.flag(fleet); t = flag_shape.THICK
    flag = trimesh.creation.extrude_polygon(body, t); flag.apply_translation((0, 0, -t / 2))
    flag.apply_transform(rot(90, (1, 0, 0))); flag.apply_transform(rot(90, (0, 0, 1))); flag.apply_translation((0, 0, long))
    mast = standing_mast(long); y = mast.bounds.mean(0)[1]; flag.apply_translation((0, y, 0))
    hit, near = 0, 9
    for z in np.arange(long - 12.9, long - .05, .4):
        a, b = stack.slab(mast, z), stack.slab(flag, z)
        if not b.is_empty:
            hit = max(hit, a.intersection(b).area); near = min(near, a.distance(b))
    printed = [q for n, _, m in stack.load(f'card-press-flags-{fleet}')['parts'] if not n.endswith('ies') for q in m.split(only_watertight=False) if abs(q.extents[0] - flag.extents[1]) < .3 and q.extents[2] < 1]
    if printed:
        size = printed[0].extents
        assert len(printed) == 6 and abs(size[0] - flag.extents[1]) < .05 and abs(size[2] - t) < .001, (len(printed), size, flag.extents)
    print(f'{fleet:10} flag on a {long} mm mast: overlap {hit:.2f} mm2, {near:.3f} mm free each side')
    return hit < .005 and near > .03


def masts_in(name, ship):
    """Every mast in a hull's sockets, new against old: how much of each is inside the hull's walls."""
    hull = trimesh.load(GAME / ship['hull']['source']); ok = True
    for p in ship['placements']:
        if not p['part'].startswith('mast'):
            continue
        k = SHIPS['parts'][p['part']]; old = trimesh.load(GAME / k['source']); new = standing_mast(k['height'])
        old.apply_translation((-k['anchor'][0], -k['anchor'][1], 0)); new.apply_translation((0, -k['anchor'][1], 0)); worst, near = {}, {}
        for n, m in (('old', old), ('new', new)):
            m.apply_transform(rot(p.get('rotZ', 0), (0, 0, 1))); m.apply_translation(p['at'])
            worst[n], near[n] = 0, 9
            for z in np.arange(p['at'][2] + .15, hull.bounds[1][2], 1):
                h, q = section(hull, 'z', z), section(m, 'z', z)
                if not h.is_empty and h.distance(Point(p['at'][:2])) < 6:
                    worst[n] = max(worst[n], h.intersection(q).area); near[n] = min(near[n], h.distance(q))
        good = worst['new'] <= worst['old'] + .02; ok &= good
        print(f"{name:15} {p['part']:10} at x {p['at'][0]:6.1f}: new one {worst['new']:.2f} mm2 into the wall and {near['new']:.2f} mm clear, old one {worst['old']:.2f} and {near['old']:.2f}", '' if good else '  <-- CHECK')
    return ok


if __name__ == '__main__':
    with Pool(6) as pool:
        good = pool.starmap(flag_joint, [(f, n) for f in flags.CFG['flags']['fleets'] if f != 'blank' for n in (93, 78)], 1)
        good += pool.starmap(masts_in, SHIPS['ships'].items(), 1)
    for n, long in (('mast', 93), ('mast-short', 78)):         # against the loose masts, everywhere but the top
        ref = trimesh.load(GAME / SHIPS['parts'][n]['source']); ref.apply_translation((-ref.bounds.mean(0)[0], 0, 0))
        for card, names in (('card-press-rig', ('Wood',)), ('card-one-color-masts', ('Solid',))):
            m = standing_mast(long, card, names); out = outside(m, ref); good.append(out < .06)
            print(f'{n} from {card}: {np.round(m.extents, 2)} against {np.round(ref.extents, 2)}, sticks out {out:.2f} mm')
    print('Everything fits' if all(good) else 'SOMETHING DOES NOT FIT')
    coin = min(bodies('card-press-rig', 'Coins'), key=lambda b: b.bounds[0][1])
    wide, thick = coin.extents[0], stack.load('card-press-rig')['size'][2]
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

"""Look for plastic printed over nothing, layer by layer, in two levels of a stack.

  python3 layers.py CARD [...]        lists each layer with something over air: how big, how far it reaches, and whether it's held on two sides
  python3 layers.py --joined          checks that the ties hold every card together in one piece

A patch that touches the layer below on both sides is a bridge. One that touches on one side is an overhang, and
one that touches nowhere is loose.
"""
import sys, warnings
from multiprocessing import Pool
import numpy as np
from shapely.ops import unary_union
import stack
from geo import section

warnings.filterwarnings('ignore')


def scan(name, levels=2, mode=0):
    cards = [stack.load(c) for c in stack.CFG['towers'].get(name, [name])]
    L = stack.layer_of(cards[0]['name'])
    parts, _ = stack.tower(cards, levels, list(stack.CFG['filaments']), mode)
    n = round(max(m.bounds[1][2] for _, _, m, _ in parts) / L)
    below, found = None, []
    for i in range(n):
        z = (i + 0.53) * L                                     # off the middle, where some parts have a seam
        here = unary_union([section(m, 'z', z) for _, _, m, _ in parts if m.bounds[0][2] < z < m.bounds[1][2]]).buffer(0.01)
        if below is not None:
            air = here.difference(below.buffer(0.3))           # a line can hang over by most of its width
            for g in getattr(air, 'geoms', [air]):
                if g.is_empty or g.area < 0.3:
                    continue
                reach = 0
                while not g.buffer(-reach - 0.05).is_empty:
                    reach += 0.05
                touch = g.buffer(0.35).intersection(below)
                sides = len([q for q in getattr(touch, 'geoms', [touch]) if q.area > 0.02])
                found.append((i + 1, round(g.area, 1), round(2 * reach, 1), sides, tuple(round(v) for v in g.centroid.coords[0])))
        below = here
    print(f'{name}: {n} layers, {len(found)} patches over air')
    seen = {}
    for l, a, w, s, c in found:
        seen.setdefault((l, a, w, s), []).append(c)
    for (l, a, w, s), c in seen.items():
        if w > 1.2 or s == 0:
            print(f'  layer {l:3}: {len(c)} x {a} mm2, {w} mm wide, ' + {0: 'LOOSE', 1: 'one side or all round'}.get(s, f'held in {s} places') + f'  at {c[:3]}')


def joined(name):
    """How many separate pieces a card is in, going by what touches what in each layer."""
    L = stack.layer_of(name)
    parts = [b for _, _, m in stack.load(name)['parts'] for b in m.split(only_watertight=False) if b.volume > 0.05]
    group = list(range(len(parts)))
    top = max(b.bounds[1][2] for b in parts)
    for i in range(round(top / L)):
        z = (i + 0.5) * L
        cut = {k: section(b, 'z', z).buffer(0.02) for k, b in enumerate(parts) if b.bounds[0][2] < z < b.bounds[1][2]}
        for a in cut:
            for b in cut:
                if a < b and group[a] != group[b] and cut[a].intersects(cut[b]):
                    group = [group[a] if g == group[b] else g for g in group]
    for a, p in enumerate(parts):                              # colors on top of each other, like the crate straps
        for b, q in enumerate(parts):
            if group[a] != group[b] and abs(p.bounds[1][2] - q.bounds[0][2]) < 0.01 and section(p, 'z', p.bounds[1][2] - 0.05).intersects(section(q, 'z', q.bounds[0][2] + 0.05)):
                group = [group[a] if g == group[b] else g for g in group]
    print(f'{name}: {"one piece" if len(set(group)) == 1 else f"IN {len(set(group))} PIECES"}')


if __name__ == '__main__':
    if sys.argv[1] == '--joined':
        with Pool(6) as pool:
            pool.map(joined, [f.stem for f in sorted((stack.OUT / stack.CFG['rules']).glob('card-*.3mf'))], 1)
        sys.exit()
    for n in sys.argv[1:]:
        scan(n)

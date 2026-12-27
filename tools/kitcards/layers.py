"""Look for plastic printed over nothing, layer by layer, in two levels of a stack.

  python3 layers.py CARD [...]        lists each layer with something over air: how big, how far it reaches, and whether it's held on two sides

A patch that touches the layer below on both sides is a bridge. One that touches on one side is an overhang, and
one that touches nowhere is loose.
"""
import sys, warnings
import numpy as np
from shapely.ops import unary_union
import stack
from geo import section

warnings.filterwarnings('ignore')
L = stack.L


def scan(name, levels=2):
    card = stack.load(name)
    parts = stack.tower(card, levels, list(stack.CFG['filaments']), stack.between(name))
    n = levels * (card['layers'] + 1) - 1
    below, found = None, []
    for i in range(n):
        z = (i + 0.5) * L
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


if __name__ == '__main__':
    for n in sys.argv[1:]:
        scan(n)

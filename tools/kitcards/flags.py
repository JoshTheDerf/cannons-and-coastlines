"""The emblems on the flags. The flag itself and its joint are in flag_shape.py.

  python3 flags.py --trace      reads the lion and the skull out of the paper flags' SVGs again, into flag-art.json

The Queen's Fleet and Corsairs emblems are the paper flags' own artwork. The other fleets don't have flags yet, so theirs
are simple drafts drawn here.
"""
import json, math, re, sys
from pathlib import Path
import numpy as np, yaml
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon, box, shape, mapping
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
CFG = yaml.safe_load((HERE / 'cards.yml').read_text())
ART = HERE / 'flag-art.json'
SVG = HERE.parents[1] / 'assets/stls/base-set'
LION = 'm 55.303277,31.605873'


def rings(d, n=6):
    """An SVG path's loops as polygons."""
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path
    pen = RecordingPen(); parse_path(d, pen)
    out, now = [], []
    for op, pts in pen.value:
        if op == 'moveTo':
            out.append(now); now = [pts[0]]
        elif op == 'lineTo':
            now.append(pts[0])
        elif op in ('curveTo', 'qCurveTo'):
            c = [np.array(q) for q in (now[-1], *pts)]
            for t in np.linspace(0, 1, n + 1)[1:]:
                q = c
                while len(q) > 1:
                    q = [u + (v - u) * t for u, v in zip(q, q[1:])]
                now.append(tuple(q[0]))
    return [Polygon(r).buffer(0) for r in (*out, now) if len(r) > 3]


def trace():
    out = {}
    for name, file, start in (('lion', 'queens-fleet', LION), ('skull', 'corsairs', 'm 58.314863,70.061331')):
        text = (SVG / f'flag-{file}.svg').read_text()
        d = next(m for m in re.findall(r'\bd="([^"]+)"', text) if m.lower().startswith(start))
        g, loops = Polygon(), rings(d)
        first = max(loops[:40], key=lambda r: r.area).centroid
        loops = [r for r in loops if r.centroid.distance(first) < 25]        # one flag of the sheet
        for r in loops:
            g = g.symmetric_difference(r)
        g = affinity.scale(g, 1, -1, origin=(0, 0))
        x0, y0, x1, y1 = g.bounds
        print(name, len(loops), 'loops, size', round(x1 - x0, 1), round(y1 - y0, 1))
        k = 1 / (y1 - y0)
        g = affinity.scale(affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2), k, k, origin=(0, 0))
        out[name] = mapping(g.simplify(0.002))
    ART.write_text(json.dumps(out))


def ring(r, n=48, a=0):
    return Polygon([(r * math.cos(a + 2 * math.pi * i / n), r * math.sin(a + 2 * math.pi * i / n)) for i in range(n)])


def emblem(name):
    """1 high, about its own middle."""
    if name in ('lion', 'skull'):
        return shape(json.loads(ART.read_text())[name]).buffer(0)
    if name == 'coin':                                         # Treasure: a coin with a square hole
        return ring(.5).difference(box(-.17, -.17, .17, .17))
    if name == 'moon':                                         # Shadow
        return ring(.5).difference(affinity.translate(ring(.42), .24, .1))
    if name == 'tower':                                        # Stone
        return unary_union([box(-.3, -.5, .3, .3), *[box(x, .25, x + .17, .5) for x in (-.39, -.085, .22)], box(-.39, .12, .39, .3)]).difference(box(-.1, -.5, .1, -.12))
    if name == 'gear':                                         # Industry
        teeth = [affinity.rotate(box(-.095, .3, .095, .5), 45 * i, origin=(0, 0)) for i in range(8)]
        return unary_union([ring(.38), *teeth]).difference(ring(.16))
    if name == 'sun':                                          # Islanders
        rays = [affinity.rotate(Polygon([(-.09, .31), (.09, .31), (0, .5)]), 36 * i, origin=(0, 0)) for i in range(10)]
        return unary_union([ring(.24), *rays])
    if name == 'pyramid':                                      # Stone: a stepped pyramid with a door
        steps = [box(-w, y, w, y + .26) for w, y in ((.68, -.5), (.5, -.27), (.32, -.04))]
        return unary_union([*steps, box(-.17, .19, .17, .5)]).difference(box(-.11, -.51, .11, -.16))
    if name == 'fret':                                         # Stone: a square spiral
        t = .15
        return unary_union([box(-.5, -.5, .5, -.5 + t), box(.5 - t, -.5, .5, .5), box(-.5, .5 - t, .5, .5), box(-.5, -.17, -.5 + t, .5), box(-.5, -.17, .16, -.17 + t), box(.16 - t, -.17, .16, .17)])
    if name == 'turtle':                                       # Islanders, seen from above and swimming up
        def egg(x, y, w, h, a=0): return affinity.translate(affinity.rotate(affinity.scale(ring(1), w, h, origin=(0, 0)), a, origin=(0, 0)), x, y)
        def fin(m): return unary_union([egg(m * .36, .17, .085, .25, m * 52), egg(m * .25, -.33, .06, .13, m * 38)])
        shell = egg(0, -.04, .25, .31)
        return unary_union([shell.difference(egg(0, -.04, .17, .23)), egg(0, -.04, .09, .14), egg(0, .37, .09, .13), fin(1).difference(shell), fin(-1).difference(shell)])
    if name == 'wave':                                         # Islanders: a curling wave
        o = affinity.translate(ring(.5), .0, .0)
        curl = o.difference(affinity.translate(ring(.33), .1, -.06)).difference(box(.0, -.6, .6, .06))
        hook = affinity.translate(ring(.12), .33, .06)
        return unary_union([curl, hook, Polygon([(-.5, 0), (-.36, -.3), (-.1, -.4), (.3, -.36), (.68, -.42), (.68, -.5), (-.75, -.5), (-.6, -.3)])])
    if name == 'palm':                                         # Islanders: a palm on its island
        trunk = Polygon([(-.13, -.42), (.03, -.42), (.06, -.1), (.13, .16), (.17, .36), (.05, .36), (.02, .18), (-.06, -.1)])
        def leaf(a, l, m): return affinity.translate(affinity.rotate(affinity.scale(ring(.5).difference(affinity.translate(ring(.5), 0, -.26)), l, l * .95, origin=(0, 0)), a, origin=(0, 0)), *m)
        leaves = [leaf(40, .62, (-.14, .12)), leaf(-40, .62, (.3, .12)), leaf(12, .62, (-.17, .28)), leaf(-12, .62, (.33, .28))]
        return unary_union([trunk, *leaves, affinity.translate(affinity.scale(ring(1), .46, .13, origin=(0, 0)), 0, -.5).intersection(box(-1, -.5, 1, 1))])
    raise SystemExit(f'No emblem called {name}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--trace']:
        trace()

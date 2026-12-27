"""The flags: outlines, emblems and the half-lap that joins them to a mast, all in mm with the hoist at x = 0 and the bottom at y = 0.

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
FINE = 0.42                                                    # nothing thinner than one line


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
    raise SystemExit(f'No emblem called {name}')


def outline(kind, w, h):
    return {'square': box(0, 0, w, h),
            'clipped': Polygon([(0, 0), (w, 0), (w, h * .52), (w * .7, h), (0, h)]),        # the paper lion flag's shape
            'swallow': Polygon([(0, 0), (w, 0), (w - h * .3, h / 2), (w, h), (0, h)]),
            'point': Polygon([(0, 0), (w - h * .4, 0), (w, h / 2), (w - h * .4, h), (0, h)]),
            'slant': Polygon([(0, 0), (w - h * .35, 0), (w, h), (0, h)])}[kind].buffer(-.5).buffer(.5)


def joint(loose=None):
    """Sizes of the half-lap: how wide and deep each slot is."""
    k, mast = CFG['flags'], CFG['press']['layers'] * CFG['layer']
    c = k['loose'] if loose is None else loose
    thick = k['layers'] * CFG['layer']
    return dict(thick=thick, mast_w=thick + c, mast_d=k['lap'] + CFG['flags']['deeper'] / 2, flag_w=mast + c, flag_d=k['lap'] + CFG['flags']['deeper'] / 2)


def flag(fleet, loose=None):
    """(whole outline with the slot cut out, emblem). A mast goes in the slot, so the field starts past it."""
    k, f, j = CFG['flags'], CFG['flags']['fleets'][fleet], joint(loose)
    w, h = k['size']
    a, b = k['strip'], k['strip'] + j['flag_w']
    m = k['mouth']
    slot = unary_union([box(a, -1, b, j['flag_d']), Polygon([(a - m, 0), (a, m), (b, m), (b + m, 0), (b + m, -1), (a - m, -1)])])
    body = outline(f['shape'], w, h).difference(slot)
    e = emblem(f['emblem']); tall = f.get('tall', .78) * h
    e = affinity.translate(affinity.scale(e, tall, tall, origin=(0, 0)), b + (w - b) * f.get('at', .47), h * f.get('up', .5))
    e = e.buffer(-FINE / 2 * .8).buffer(FINE / 2 * .8).intersection(body.buffer(-.8))    # drops what's too thin to print
    e = e.buffer(.12).buffer(-.12).simplify(.03)
    return body, MultiPolygon([p for p in getattr(e, 'geoms', [e]) if p.area > .35])


if __name__ == '__main__':
    if sys.argv[1:] == ['--trace']:
        trace()

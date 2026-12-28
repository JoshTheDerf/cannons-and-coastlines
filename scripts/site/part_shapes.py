"""Trace the printed parts into flat outlines for the site's price coins, page edges and loading wheel.

  python scripts/site/part_shapes.py

Reads the base-set STLs and writes nuxt-site/app/assets/css/parts.css (masks for the page). Needs trimesh, shapely and scipy.
"""
from pathlib import Path
import numpy as np, shapely, trimesh
from shapely import affinity
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
STL = ROOT / 'assets/stls/base-set'


def load(p):
    return trimesh.load(p, force='mesh')


def shadow(m, ax=(0, 1), tol=.05, grow=.02):
    """The outline of everything in a mesh, seen along the axis that isn't in `ax`."""
    t = m.triangles[:, :, list(ax)]
    p = shapely.polygons(t)
    p = p[shapely.area(p) > 1e-4]
    p = shapely.buffer(shapely.make_valid(p), grow, quad_segs=1)
    return shapely.union_all(p).buffer(-grow).simplify(tol)


def cut(m, z, ax=2, tol=.1):
    """A flat slice through a mesh."""
    n = np.zeros(3); n[ax] = 1
    o = np.zeros(3); o[ax] = z
    s = m.section(plane_origin=o, plane_normal=n)
    if s is None: return Polygon()
    keep = [i for i in range(3) if i != ax]
    out = Polygon()
    for r in sorted((Polygon(np.asarray(d)[:, keep]).buffer(0) for d in s.discrete if len(d) > 3), key=lambda g: -g.area):
        out = out.symmetric_difference(r)
    return out.simplify(tol)


def big(g, least=.3):
    return MultiPolygon([p for p in getattr(g, 'geoms', [g]) if p.area > least])


def path(g, dp=2):
    f = lambda v: f'{round(v, dp):g}'
    out = []
    for p in getattr(g, 'geoms', [g]):
        for r in (p.exterior, *p.interiors):
            c = list(r.coords)[:-1]
            out.append('M' + 'L'.join(f'{f(x)} {f(y)}' for x, y in c) + 'Z')
    return ''.join(out)


def entry(gs, dp=2):
    """One or more shapes sharing a frame, flipped to y down with the frame's corner at 0, 0."""
    gs = gs if isinstance(gs, list) else [gs]
    x0, y0, x1, y1 = unary_union(gs).bounds
    gs = [affinity.scale(affinity.translate(g, -x0, -y1), 1, -1, origin=(0, 0)) for g in gs]
    d = [path(g, dp) for g in gs]
    return dict(box=[round(x1 - x0, 2), round(y1 - y0, 2)], d=d[0] if len(d) == 1 else d)


def strip(g, w=1200, n=240, tall=None):
    """An outline unrolled into a wavy edge that repeats: how far out the outline is, all the way round. Filled below the edge."""
    g = max(getattr(g, 'geoms', [g]), key=lambda p: p.area); c = g.centroid; far = max(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])
    r = []
    for t in np.linspace(0, 2 * np.pi, n, endpoint=False):
        hit = g.exterior.intersection(shapely.LineString([c, (c.x + far * np.cos(t), c.y + far * np.sin(t))]))
        r.append(max(np.hypot(q[0] - c.x, q[1] - c.y) for q in shapely.get_coordinates(hit)))
    r = np.array(r + r[:1]); k = w / (2 * np.pi * r.mean()); y = (r.max() - r) * k; h = y.max() if tall is None else tall; y = y * h / y.max()
    pts = 'L'.join(f'{w * i / n:.0f} {v:.1f}' for i, v in enumerate(y))
    return dict(box=[w, round(float(h), 1)], d=f'M{pts}L{w} {h + 4:.1f}L0 {h + 4:.1f}Z')


def svg(box, body, extra=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:g}" for v in box)}"{extra}>{body}</svg>'


def uri(s):
    return 'url("data:image/svg+xml,' + s.replace('"', "'").replace('%', '%25').replace('#', '%23').replace('<', '%3C').replace('>', '%3E') + '")'


def main():
    css = {}
    # The coin, seen flat, and its edge unrolled for ticket edges
    coin = load(STL / 'coin-brace-for-impact.stl'); ax = [i for i in range(3) if i != int(np.argmin(coin.extents))]
    g = shadow(coin, ax, .03); g = Polygon(max(getattr(g, 'geoms', [g]), key=lambda q: q.area).exterior); e = entry(g)
    css['coin'] = uri(svg([0, 0, *e['box']], f'<path d="{e["d"]}"/>'))
    # The coast: the foot of the island, unrolled
    isl = load(STL / 'island.stl'); lo, hi = isl.bounds[:, 2]
    c = strip(cut(isl, lo + (hi - lo) * .02, tol=.3), tall=46)
    css['coast'] = uri(svg([0, 0, c['box'][0], c['box'][1]], f'<path d="{c["d"]}"/>', ' preserveAspectRatio="none"'))
    # The wheel, end on: round, with one flat that makes it click
    m = load(STL / 'movement-wheel.stl'); lo, hi = m.bounds[:, 1]
    e = entry(big(cut(m, lo + .4, 1, .04), .05)); css['wheel'] = uri(svg([0, 0, *e['box']], f'<path fill-rule="evenodd" d="{e["d"]}"/>'))
    (ROOT / 'nuxt-site/app/assets/css/parts.css').write_text(
        '/* Outlines of the printed parts, written by scripts/site/part_shapes.py. Use them as masks. */\n:root {\n' + ''.join(f'  --part-{k}: {v};\n' for k, v in css.items()) + '}\n')
    for k, v in css.items(): print(k, len(v))


if __name__ == '__main__': main()

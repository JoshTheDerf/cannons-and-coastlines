"""The torn sail as one flat outline that can be extruded, a bit stronger than the sculpted original.

Same tears in the same places. Hairline cracks and pinholes are closed, thin strands between holes are wider, notches
have round ends (a sharp one is where a rip starts) and there's a solid ring round every mast hole.
"""
from pathlib import Path
import trimesh
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union
from geo import section

STL = Path(__file__).resolve().parents[2] / 'assets/stls/base-set'
RING, PINHOLE, STRAND = 2.4, 1.2, 2.4                  # mm of ring round a mast hole, mm2, mm of thinnest strand


def biggest(g):
    return max(getattr(g, 'geoms', [g]), key=lambda q: q.area)


def outline():
    """(torn sail before, after), centred on the whole sail's outline."""
    whole = biggest(section(trimesh.load(STL / 'sail.stl'), 'z', 0.13))
    torn = biggest(section(trimesh.load(STL / 'sail-damaged.stl'), 'z', 0.2))
    def mast_holes(g):
        return sorted((Polygon(i) for i in g.interiors), key=lambda h: h.centroid.y)
    holes = [h for h in mast_holes(whole) if abs(h.centroid.x - whole.envelope.centroid.x) < 2]
    theirs = [min(mast_holes(torn), key=lambda q: abs(q.area - holes[0].area) + abs(q.centroid.x - 121.74) + abs(q.centroid.y - y)) for y in (7, 62.5)]
    # the torn one is the same sail lying the other way up, so line up the bottom and top mast holes
    a, b = sorted(theirs, key=lambda h: h.centroid.y)
    best = None
    for turn in (0, 180):
        w = affinity.rotate(whole, turn, origin=(0, 0))
        h = sorted((affinity.rotate(q, turn, origin=(0, 0)) for q in holes), key=lambda q: q.centroid.y)
        d = (a.centroid.x - h[0].centroid.x, a.centroid.y - h[0].centroid.y)
        err = abs(h[-1].centroid.y + d[1] - b.centroid.y) + torn.difference(affinity.translate(w, *d).buffer(.3)).area
        if best is None or err < best[0]:
            best = (err, affinity.translate(w, *d), [affinity.translate(q, *d) for q in h])
    _, w, holes = best
    full = Polygon(w.exterior)
    keep = full.union(torn)
    g = torn.buffer(0.45).buffer(-0.45)                        # hairline cracks and sharp notch ends
    g = Polygon(g.exterior, [i for i in g.interiors if Polygon(i).area > PINHOLE])
    g = g.union(unary_union([h.buffer(RING) for h in holes]))
    g = biggest(g.buffer(-0.5).buffer(0.5))                    # splinters
    for _ in range(3):                                         # thin strands grow until they're wide enough
        r = STRAND / 2
        thin = g.difference(g.buffer(-r).buffer(r * 1.03))
        thin = unary_union([q for q in getattr(thin, 'geoms', [thin]) if q.area > 0.25])
        g = g.union(thin.buffer(0.35)).intersection(keep)
    g = biggest(g.buffer(0.4).buffer(-0.8).buffer(0.4))
    g = Polygon(g.exterior, [i for i in g.interiors if Polygon(i).area > PINHOLE])
    g = biggest(g.difference(unary_union(holes))).simplify(0.04)
    c = full.envelope.centroid
    return affinity.translate(torn, -c.x, -c.y), affinity.translate(g, -c.x, -c.y)


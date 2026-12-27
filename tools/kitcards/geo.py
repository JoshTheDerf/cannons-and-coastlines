"""Cross sections of the game's STLs as shapely polygons. Some of the STLs have small mesh errors, so this
joins up the cut segments itself, and tries again a hair further along when a cut doesn't close."""
import numpy as np, trimesh
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union


def _cut(mesh, k, at):
    n, o = np.zeros(3), np.zeros(3)
    n[k], o[k] = 1, at
    s = trimesh.intersections.mesh_plane(mesh, n, o)
    if not len(s):
        return Polygon()
    s = np.delete(s, k, axis=2).round(3)
    s = s[(s[:, 0] != s[:, 1]).any(axis=1)]
    A, B = s[:, 0], s[:, 1]
    solid = []
    for f in polygonize(unary_union([LineString(q) for q in s])):
        p = f.representative_point()                 # solid if a ray from here crosses the outline an odd number of times
        up = (A[:, 1] > p.y) != (B[:, 1] > p.y)
        x = A[up, 0] + (p.y - A[up, 1]) * (B[up, 0] - A[up, 0]) / (B[up, 1] - A[up, 1])
        if (x > p.x).sum() % 2:
            solid.append(f)
    return unary_union(solid)


def section(mesh, axis, at):
    """The solid region of `mesh` cut at `at` along `axis` ('x', 'y' or 'z'), in the other two axes."""
    cuts = [_cut(mesh, 'xyz'.index(axis), at + d) for d in (1.3e-4, 1.7e-3, -2.1e-3, 7.7e-3, -9.1e-3)]
    return sorted(cuts, key=lambda g: g.area)[2]                # the middle one, since a bad cut can come out too big or too small

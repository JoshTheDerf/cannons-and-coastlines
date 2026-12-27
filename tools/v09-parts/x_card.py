"""Draft press-out terrain for v0.9: rocks, a reef and an island, each made of two crossed panels.
Run with the kit-cards venv:  python x_card.py OUTDIR
Panels are 4 layers of 0.28 mm. Each pair crosses in one half-lap: slot from the top in one, from the bottom in
the other, each half the height plus 0.25 mm. Nothing here has been test printed."""
import sys, os, math, random
import numpy as np, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity as af
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
T, SLOT, EXTRA = 1.12, 1.2, 0.25

def crag(w, h, seed, peak=0.0, foot=7):
    """A rock's outline: jagged, widest at the feet, standing on two feet so it can't rock."""
    r = random.Random(seed); hw, top, n = w / 2, 6, 6                    # flat-ish top 12 mm wide: 5 mm beside the slot
    def side(sg):
        out = [(sg * hw, 0), (sg * (hw - r.uniform(0, 1)), foot * .7)]
        for i in range(1, n):
            u = i / n; out.append((sg * (hw - u * (hw - top)) + r.uniform(-1.5, 1.5) * (i < n - 1), h * (0.12 + 0.84 * u ** (0.75 + .1 * sg)) * r.uniform(.9, 1)))
        return out + [(sg * top, h * (.98 if sg * peak < 0 else 1))]
    pts = side(-1) + side(1)[::-1]
    p = Polygon(pts).buffer(0)
    p = p.buffer(-.4).buffer(.4)
    return p.difference(box(-hw * .55, -1, hw * .55, 1.0))            # stands on its feet only

def isle(w, h, seed):
    """A low island with a beach at each end, and a narrow slot by the summit for a paper flag."""
    r = random.Random(seed); hw = w / 2
    pts = [(-hw, 0), (-hw, 4), (-hw * .8, 7), (-hw * .62, 15), (-hw * .5, 17), (-hw * .33, h * .8), (-hw * .12, h), (hw * .14, h), (hw * .3, h * .74), (hw * .52, h * .6), (hw * .66, 12), (hw * .82, 6), (hw, 4), (hw, 0)]
    return Polygon([(x, y + (r.uniform(-1, 1) if y > 6 and abs(x) > hw * .2 else 0)) for x, y in pts]).difference(box(-hw * .7, -1, hw * .7, 1.0)).difference(box(11.7, h * .55, 12.3, h + 5))   # 0.6 mm slot for a paper flag

def cross(p, h, top):
    half = h / 2
    return p.difference(box(-SLOT / 2, half - EXTRA, SLOT / 2, h + 5) if top else box(-SLOT / 2, -2, SLOT / 2, half + EXTRA))

def ext(p, t=T, z=0):
    ps = list(p.geoms) if hasattr(p, 'geoms') else [p]
    ms = [trimesh.creation.extrude_polygon(q, t) for q in ps]; m = trimesh.util.concatenate(ms); m.apply_translation([0, 0, z]); return m

RW, RH = 57, 50
rocks = [[cross(crag(RW, RH, 3 + 10 * k, pk), RH, True), cross(crag(RW, RH, 4 + 10 * k, -pk), RH, False)] for k, pk in ((0, 4), (1, -3))]
IW, IH = 112, 40
isl = [cross(isle(IW, IH, 5), IH, True), cross(isle(IW, IH, 6), IH, False)]
FW, FH = 62, 13
reef = [cross(crag(FW, FH, 21, 5, 4), FH, True), cross(crag(FW, FH, 22, -6, 4), FH, False)]

def report(name, pr, h):
    a = sum(p.area for p in pr)
    # the strip beside a slot, out to the edge of the piece, at every height the slot runs
    strip = 99
    for k, p in enumerate(pr):
        for y in np.arange(h / 2 + .5, h * .96, 1) if k == 0 else np.arange(1.2, h / 2, 1):
            for sx in (-1, 1): strip = min(strip, p.intersection(box(0, y, 60, y + .1) if sx > 0 else box(-60, y, 0, y + .1)).area * 10)
    lap = h / 2; g = a * T / 1000 * 1.27
    pts = [c for p in pr for c in p.exterior.coords]; hw = max(abs(x) for x, y in pts)
    cg = sum(p.area * p.centroid.y for p in pr) / a; foot = hw * math.cos(math.pi / 4)
    print(f'{name}: {a*T/1000:.2f} cm3, {g:.1f} g, lap {lap:.1f} mm each, {strip:.1f} mm beside the slot, blocks {2*foot:.0f} mm at worst angle, tips past {math.degrees(math.atan2(foot, cg)):.0f} deg, cg {cg:.0f} mm, gap between tips {hw*math.sqrt(2):.0f} mm')
report('rock', rocks[0], RH); report('island', isl, IH); report('reef', reef, FH)

def card(items, W, H, name, frame=3.0):
    """items: (polygon, x, y) with (x, y) the piece's origin on the card. A frame, bars between rows, and thin ties."""
    solid = [box(0, 0, W, H).difference(box(frame, frame, W - frame, H - frame))]
    placed = [af.translate(p, x, y) for p, x, y in items]
    bars = [box(0, y, W, y + 2) for y in card.rows]
    bars = [b.difference(unary_union(placed).buffer(.8)) for b in bars]
    fr = unary_union(solid + bars); fr = max(fr.geoms, key=lambda g: g.area) if hasattr(fr, 'geoms') else fr
    ties = []
    for p in placed:                                                     # three or four ties a piece, 1 mm wide, 2 layers
        b = p.bounds; n = 0
        for tx in (.2, .38, .62, .8):
            for ydir in (-1, 1):
                x = b[0] + (b[2] - b[0]) * tx; ray = box(x - .5, b[1] - 6, x + .5, b[3] + 6).difference(p)
                for g in (ray.geoms if hasattr(ray, 'geoms') else [ray]):
                    c = g.centroid.y
                    if (c - (b[1] + b[3]) / 2) * ydir <= 0: continue
                    s = g.intersection(box(x - 1, b[1] - 6, x + 1, b[3] + 6)).difference(fr)
                    for q in (s.geoms if hasattr(s, 'geoms') else [s]):
                        if q.area and q.length < 24 and q.buffer(.05).intersects(fr) and q.buffer(.05).intersects(p) and not any(q.intersects(o) for o in placed if o is not p) and n < 5: ties.append(q.buffer(.15, cap_style=3)); n += 1
        if n < 2: print('  !! few ties', name, n, [round(v) for v in b])
    ms = [ext(fr)] + [ext(p) for p in placed] + ([ext(unary_union(ties), .56)] if ties else [])
    m = trimesh.util.concatenate(ms); m.export(f'{OUT}/{name}.stl')
    print(f'{name}: {W} x {H} mm, pieces {len(placed)}, bodies on frame {fr.area*T/1000*1.27:.1f} g of {sum(q.volume for q in ms)/1000*1.27:.1f} g')
    return placed, fr, ties

W = 126
def rowpack():
    y = 3 + 1.5; items = []; card.rows = []
    def bar():
        nonlocal y; card.rows.append(y); y += 2 + 1.5
    for p in isl: items.append((p, W / 2, y)); y += IH + 1.5; bar()
    for a, b in rocks: items += [(a, 3 + 1.4 + RW / 2, y), (b, W - 3 - 1.4 - RW / 2, y)]; y += RH + 1.5; bar()
    card.rows.pop(); y -= 3.5
    return items, y + 3
it, H = rowpack(); full = card(it, W, round(H, 1), 'card-terrain')
def only(pairs, h, w, name, W):
    y = 4.5; items = []; card.rows = []
    for i, (a, b) in enumerate(pairs):
        items += [(a, 4.4 + w / 2, y), (b, W - 4.4 - w / 2, y)]; y += h + 1.5
        if i < len(pairs) - 1: card.rows.append(y); y += 3.5
    return card(items, W, round(y + 3, 1), name)
only(rocks, RH, RW, 'card-2-rocks', 126); only([reef], FH, FW, 'card-reef', 136)
def assembled(pr, name):
    a = ext(pr[0]); b = ext(pr[1])
    for m, ang in ((a, 0), (b, math.pi / 2)):
        m.apply_translation([0, 0, -T / 2]); m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); m.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
    trimesh.util.concatenate([a, b]).export(f'{OUT}/{name}.stl')
assembled(rocks[0], 'x-rock'); assembled(rocks[1], 'x-rock-b'); assembled(isl, 'x-island'); assembled(reef, 'x-reef')
for i, p in enumerate(rocks[0]): ext(p).export(f'{OUT}/rock-panel-{i}.stl')
# Drawing of the card
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(W / 25.4, H / 25.4), dpi=130)
def fill(p, c):
    for q in (p.geoms if hasattr(p, 'geoms') else [p]):
        from matplotlib.path import Path; from matplotlib.patches import PathPatch
        rings = [q.exterior] + list(q.interiors); v = np.concatenate([np.array(r.coords) for r in rings]); cd = np.concatenate([[1] + [2] * (len(r.coords) - 2) + [79] for r in rings]); ax.add_patch(PathPatch(Path(v, cd), fc=c, ec='none'))
fill(full[1], '#8d9299'); [fill(t, '#d06a4a') for t in full[2]]
for i, p in enumerate(full[0]): fill(p, '#6fae5c' if i < 2 else '#6b7078')
ax.set_xlim(-2, W + 2); ax.set_ylim(-2, H + 2); ax.set_aspect('equal'); ax.axis('off'); fig.savefig(f'{OUT}/card-terrain.png', bbox_inches='tight', facecolor='white')

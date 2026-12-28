"""Whole tables for render_site.py: the box cover, the rules pictures and everything laid out. Sizes are mm."""
import math, random
from pathlib import Path

MAT = str(Path(__file__).resolve().parents[2] / 'build/sea-mat.png')
Q, C = 'queens-fleet', 'corsairs'


def _turn(r, at, radius, a0, a1, wide=5):
    """A white arrow lying on the table, round `at` from one heading to another."""
    import bpy
    pt = lambda a, q: ((at[0] + q * math.cos(math.radians(a))) * r.U, (at[1] + q * math.sin(math.radians(a))) * r.U, .4 * r.U)
    n = 48; edge = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    vs = [pt(a, radius - wide / 2) for a in edge] + [pt(a, radius + wide / 2) for a in edge]; fs = [(i, i + n + 1, i + n + 2, i + 1) for i in range(n)]
    k = len(vs); vs += [pt(a1, radius - wide * 1.8), pt(a1, radius + wide * 1.8), pt(a1 + math.copysign(math.degrees(wide * 3.4 / radius), a1 - a0), radius)]; fs.append((k, k + 1, k + 2))
    me = bpy.data.meshes.new('turn'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('turn', me); bpy.context.collection.objects.link(o)
    m = r.new_material('turn'); r.bsdf_of(m).inputs['Base Color'].default_value = r.srgb('#ffd34d'); r.bsdf_of(m).inputs['Roughness'].default_value = 1; me.materials.append(m)


def _sea(r, size=(7000, 5000)): return r.table(MAT, size)


def step(r, out, n, pct, key):
    """One picture for each step of the rules, all from the same side of the table."""
    _sea(r); r.light(1.0, (-40, -30, 0), 5, .72); look, dist, elev, az, lens = (0, 0, 30), 520, 32, -14, 60
    if key == 'setup':
        for i in range(3):
            r.ship(Q, (-190 + i * 190, -250), 90 + 180, cannon=False); r.ship(C, (-190 + i * 190, 330), 90, cannon=False)
        r.island((-140, 40), 0); r.island((170, 60), 70); r.piece('rock1', 'rock', (15, 120, 0), 30); r.piece('reef', 'reef', (10, -60, 0), 0)
        look, dist, elev = (0, 25, 10), 1300, 42
    elif key == 'steer':
        r.ship(Q, (-40, -10), 200, cannon=False); r.piece('rock1', 'rock', (170, 70, 0), 40); r.island((-230, 260), 20); _turn(r, (-40, -10), 104, 12, -58); look, dist = (15, 10, 36), 540
    elif key == 'fire':
        # The two broadsides face each other, and the ball is on the line between them
        at, t = (150, 110), 312; (x, y, z), h = r.aim(Q, at, t, 0); on = lambda d: (x + d * math.cos(math.radians(h)), y + d * math.sin(math.radians(h)))
        r.ship(Q, at, t, gun=0); r.ship(C, on(178), t, gun=5); r.ball((*on(58), 38), h); r.piece('rock1', 'rock', (-60, 250, 0), 30); look, dist, elev, az = (52, 40, 34), 530, 27, -8
    elif key == 'island':
        r.island((60, 60), 10, Q); r.ship(Q, (-62, -20), 205, cannon=False); r.coin('full-sail', (20, -50), 20); look, dist, elev = (5, 20, 44), 580, 30
    elif key == 'hits':
        r.ship(C, (0, 0), 200, drop=(0,), cannon=False)
        m = r.piece('mast', 'black', (90, -65, 30), -30, tilt=(68, 20)); r.ball((52, -34, 52), 200); r.piece('rock1', 'rock', (-170, 120, 0), 10); look, dist, elev, az = (18, -10, 50), 430, 20, -8
    elif key == 'coins':
        ds = ['skilled-gunner', 'repair-crew', 'boarding-party', 'brace-for-impact', 'full-sail', 'evasive-maneuver']
        spots = [(-24 + i % 3 * 24, 13 - i // 3 * 26) for i in range(6)]
        for i in range(400):
            q = (random.uniform(-88, 88), random.uniform(-62, 66))
            if all(math.hypot(q[0] - x, q[1] - y) > 17.5 for x, y in spots): spots.append(q); r.coin(ds[i % 6], q, random.uniform(0, 360))
        for i, d in enumerate(ds): r.coin(d, (-24 + (i % 3) * 24, 13 - (i // 3) * 26), 0)
        look, dist, elev, az, lens = (0, 0, 4), 250, 60, 0, 60
    elif key == 'win':
        r.island((30, 90), 10, Q); r.ship(Q, (-110, -20), 200, cannon=False)
        for i in range(3): r.piece('mast', 'black', (40 + i * 13, -65 - i * 3, 0), 12, tilt=(90, 0))
        for i in range(3): r.piece('cargo', 'wood', (105 + i * 17, -60 + i * 2, 0), 20 * i)
        look, dist, elev = (15, 25, 44), 620, 28
    c = r.camera('persp', look, dist, elev, az, lens)
    if key not in ('coins', 'setup'): r.focus(c, look, 5)
    r.go(out, (1200, 900), n, pct, clear=False)


def knoll(r, out, n, pct, key):
    """Everything in the base set for one fleet, laid out in rows. `key` is queens-fleet or corsairs, with -tall for phones."""
    tall = key.endswith('-tall'); key = key.removesuffix('-tall')
    q = key == Q; hull = 'blue-grey' if q else 'black-hull'; m = 'mast-wood' if q else 'black'
    P = dict(hulls=(-72, 278), masts=(88, 290), sails=(0, 128), cargo=(-122, 34), wheels=(-52, 34), cannons=(60, 34), balls=(0, -6), coins=(0, -40), island=(-82, -140), rock=(28, -140), reef=(108, -140)) if tall else \
        dict(hulls=(-243, 74), masts=(-110, 92), cargo=(-137, 20), wheels=(-82, 20), sails=(42, 66), cannons=(-236, -42), balls=(-92, -42), coins=(74, -42), island=(240, 70), rock=(196, -38), reef=(272, -34))
    r.catcher(); r.light(1.0, (-30, -22, 0), 5, .75)
    def lay(g, i, cols, dx, dy, count):
        rows = math.ceil(count / cols); x, y = P[g]
        return x + (i % cols - (min(cols, count) - 1) / 2) * dx, y - (i // cols - (rows - 1) / 2) * dy
    for i in range(3):
        x, y = lay('hulls', i, 1, 0, 48, 3); g = r.group('h'); g.location = (x * r.U, y * r.U, 0); g.rotation_euler[2] = math.pi
        r.add(g, r.part_object('hull', r.D['ships'][key]['hull']['source'], 40), r.M[hull])
    for i in range(8): r.piece('mast' if i < 6 else 'mast-short', m if i < 6 else 'mast-wood', (*lay('masts', i, 1, 0, 11, 8), 0), 90, tilt=(90, 0))
    for i in range(6): r.piece('sail' if q else 'sail-damaged', 'white' if q else 'black-sail', (*lay('sails', i, 3, 57, 75, 6), 0))
    nc = 6 if q else 3
    for i in range(nc): r.piece('cargo', 'wood', (*lay('cargo', i, 3, 15, 20, nc), 0))
    for i in range(3): r.piece('movement-wheel', 'grey', (*lay('wheels', i, 3, 19, 0, 3), 0), tilt=(90, 0))
    for i in range(4): r.piece('cannon', 'gunmetal', (*lay('cannons', i, 4, 37, 0, 4), 0), tilt=(90, 0))
    for i in range(10): r.piece('cannonball', 'neon-green', (*lay('balls', i, 10, 14, 0, 10), 0))
    ds = ['brace-for-impact'] * 5 + ['full-sail'] * 2 + ['evasive-maneuver'] * 2 + ['skilled-gunner'] * 5 + ['repair-crew'] * 4 + ['boarding-party'] * 2
    for i, d in enumerate(ds): r.coin(d, lay('coins', i, 10, 18, 19, 20))
    r.island(P['island']); r.piece('rock1', 'rock', (*P['rock'], 0), 0 if tall else 0); r.piece('reef', 'reef', (*P['reef'], 0))
    r.camera('ortho', (0, 66, 0) if tall else (0, 33, 0), 900, 90, 0, width=566 if tall else 640); r.go(out, (1200, 1980) if tall else (2400, 880), n, pct)

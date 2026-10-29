"""Ships built from the real parts: the base-set STLs assembled from
nuxt-site/shared/data/ship-assemblies.json exactly as the site's 3D preview
assembles them (sockets, anchors, the sail bend), then scaled up by
film.S. Also their flags, guns, and firing a shot from one.

A ship is a "rig" dict: root (the empty the parts hang off, scaled to
metres; animate it to sail), hull, cannon and cannon_rest (its basis),
and lists sails, sails_on_mast {mast index: [sail]}, masts, mast_at,
mast_tops (hull mm), cargo, flags."""

import json
import math

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from .core import import_stl, link, quick_eval, recalc_normals
from .fx import alive_between, ballistic_keys, muzzle_flash, smoke_trail
from .materials import bsdf_of, gn_group, new_material, nodes, setin

BALL_RADIUS_MM = 5.0   # the kit's cannonball is a 10 mm sphere


def load_assemblies(repo):
    return json.loads((repo / "nuxt-site/shared/data/ship-assemblies.json").read_text())


# ---------------------------------------------------------------- parts

def part_object(film, name, stl, smooth=35.0):
    """A new object on the (shared) mesh of `stl` (repo-relative), unlinked.
    One mesh per STL: both ships' masts are the same mast."""
    me = film.cache.get(("stl", stl))
    if me is None:
        o = import_stl(film.repo / stl)
        me = o.data
        bpy.data.objects.remove(o)
        if smooth:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(smooth))
        film.cache[("stl", stl)] = me
    return bpy.data.objects.new(name, me)


def set_object_material(obj, mat):
    """Parts share one mesh per STL (both ships' masts are the same mast),
    so the material goes on the object's slot, not the mesh's: otherwise the
    last ship built paints every copy (the Corsair's black masts came out
    Queen's Fleet wood)."""
    if not obj.data.materials:
        obj.data.materials.append(None)
    slot = obj.material_slots[0]
    slot.link = "OBJECT"
    slot.material = mat


def place_matrix(at, rot_z=0.0, anchor=(0, 0, 0), rot_x=0.0, scale=1.0):
    """world = at + Rz(rotZ) * Rx(rotX) * s * (p - anchor), as in
    shipAssembly.ts (which has no scale; s shrinks a part about its anchor)."""
    return (Matrix.Translation(Vector(at))
            @ Matrix.Rotation(math.radians(rot_z), 4, "Z")
            @ Matrix.Rotation(math.radians(rot_x), 4, "X")
            @ Matrix.Scale(scale, 4)
            @ Matrix.Translation(-Vector(anchor)))


def bend_sail(me, holes, chord_ratio):
    """Port of bendSail() in nuxt-site/app/lib/shipAssembly.ts: thread the flat
    sheet on its mast, bowing alternately toward bow and stern between holes.
    Rewrites `me` in place."""
    def arc_angle(ratio):
        lo, hi = 1e-4, 2 * math.pi - 1e-4
        for _ in range(60):
            mid = (lo + hi) / 2
            if math.sin(mid / 2) / (mid / 2) > ratio:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    x0, y0 = holes[0]
    xn, yn = holes[-1]
    ln = math.hypot(xn - x0, yn - y0)
    ax, ay = (xn - x0) / ln, (yn - y0) / ln
    along = lambda x, y: (x - x0) * ax + (y - y0) * ay
    stops = [along(x, y) for x, y in holes]
    segs = []
    z = 0.0
    for i in range(len(stops) - 1):
        Ls = stops[i + 1] - stops[i]
        c = min(chord_ratio, 0.999) * Ls
        th = arc_angle(c / Ls)
        segs.append(dict(s0=stops[i], L=Ls, c=c, th=th, R=Ls / th,
                         d=1 if i % 2 == 0 else -1, z0=z))
        z += c
    span = z
    first, last = segs[0], segs[-1]
    zs = [v.co.z for v in me.vertices]
    zmid = (min(zs) + max(zs)) / 2
    for v in me.vertices:
        px, py = v.co.x, v.co.y
        s = along(px, py)
        u = -(px - x0) * ay + (py - y0) * ax
        w = v.co.z - zmid
        if s <= 0:
            a = first["th"] / 2
            zz, fwd = s * math.cos(a), s * first["d"] * math.sin(a)
            nz, nf = -first["d"] * math.sin(a), math.cos(a)
        elif s >= stops[-1]:
            a = last["th"] / 2
            t = s - stops[-1]
            zz, fwd = span + t * math.cos(a), -t * last["d"] * math.sin(a)
            nz, nf = last["d"] * math.sin(a), math.cos(a)
        else:
            sg = next((q for q in segs if s <= q["s0"] + q["L"]), last)
            a = sg["th"] / 2 - (s - sg["s0"]) / sg["R"]
            zz = sg["z0"] + sg["c"] / 2 - sg["R"] * math.sin(a)
            fwd = sg["d"] * sg["R"] * (math.cos(a) - math.cos(sg["th"] / 2))
            nz, nf = -sg["d"] * math.sin(a), math.cos(a)
        v.co = (-(fwd + w * nf), u, zz + w * nz)
    me.update()


def sail_ripple_group(film):
    """Wind stirring the canvas: a travelling wave pushed through the sheet
    (sail-local X, fore and aft, the way the sheet bellies), strongest at the
    free edges and still at the mast (sail-local Y = 0), about half a
    millimetre at model scale. Two waves at odd ratios so it never repeats
    visibly; phase drifts with height so each sail moves on its own. One
    group shared by every sail."""
    ng = film.cache.get("sail-ripple")
    if ng:
        return ng
    ng, N, L, gi, go = gn_group("sail-ripple")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    st = N.new("GeometryNodeInputSceneTime")

    def wave(ky, kz, w, amp):
        a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"
        L.new(sep.outputs["Y"], a.inputs[0]); a.inputs[1].default_value = ky
        b = N.new("ShaderNodeMath"); b.operation = "MULTIPLY_ADD"
        L.new(sep.outputs["Z"], b.inputs[0]); b.inputs[1].default_value = kz
        L.new(a.outputs[0], b.inputs[2])
        c = N.new("ShaderNodeMath"); c.operation = "MULTIPLY_ADD"
        L.new(st.outputs["Seconds"], c.inputs[0]); c.inputs[1].default_value = -w
        L.new(b.outputs[0], c.inputs[2])
        sn = N.new("ShaderNodeMath"); sn.operation = "SINE"
        L.new(c.outputs[0], sn.inputs[0])
        m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"
        L.new(sn.outputs[0], m.inputs[0]); m.inputs[1].default_value = amp
        return m.outputs[0]

    w1 = wave(0.22, 0.09, 5.5, 0.45)
    w2 = wave(0.51, -0.17, 8.3, 0.2)
    sm = N.new("ShaderNodeMath"); sm.operation = "ADD"
    L.new(w1, sm.inputs[0]); L.new(w2, sm.inputs[1])
    ay = N.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"
    L.new(sep.outputs["Y"], ay.inputs[0])
    pin = N.new("ShaderNodeMapRange"); pin.interpolation_type = "SMOOTHSTEP"
    pin.inputs["From Min"].default_value = 1.5
    pin.inputs["From Max"].default_value = 18.0
    L.new(ay.outputs[0], pin.inputs["Value"])
    dx = N.new("ShaderNodeMath"); dx.operation = "MULTIPLY"
    L.new(sm.outputs[0], dx.inputs[0]); L.new(pin.outputs[0], dx.inputs[1])
    off = N.new("ShaderNodeCombineXYZ")
    L.new(dx.outputs[0], off.inputs["X"])
    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(off.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], go.inputs[0])
    film.cache["sail-ripple"] = ng
    return ng


# ---------------------------------------------------------------- ships

def build_ship(film, data, M, coll, key, model, cannon, gun_scale):
    """Assemble ship `model` (a key of data["ships"]) as rig `key`, with
    materials M keyed by kit colour. `cannon` = {"at", "rotZ"} is the socket
    the gun goes in (the kit's own placement shows it in its default
    socket; a broadside needs the one facing the enemy); the gun is drawn
    at `gun_scale` (at true size it is a third of the beam and walls off a
    deck camera)."""
    ship = data["ships"][model]
    parts = data["parts"]
    root = link(bpy.data.objects.new(f"{key}-root", None), coll)
    root.scale = (film.S, film.S, film.S)
    rig = {"root": root, "objs": [], "key": key}

    def add(obj, mat, matrix=None):
        link(obj, coll)
        obj.parent = root
        if matrix is not None:
            obj.matrix_basis = matrix
        if obj.data and mat:
            set_object_material(obj, mat)
        rig["objs"].append(obj)
        return obj

    hull_mat = M[ship["hull"]["color"]]
    rig["hull"] = add(part_object(film, f"{key}-hull", ship["hull"]["source"]), hull_mat)

    masts = [p for p in ship["placements"] if p["part"].startswith("mast")]
    for i, p in enumerate(ship["placements"]):
        part = parts[p["part"]]
        stl = part.get("source") or f"assets/stls/base-set/{p['part']}.stl"
        color = p["color"]
        if part.get("sail"):
            # Each sail is bent on its own copy of the sheet.
            mast = masts[p.get("onMast", 0)]
            o = import_stl(film.repo / f"assets/stls/base-set/{p['part']}.stl")
            o.name = f"{key}-sail{i}"
            bend_sail(o.data, part["holes"], p.get("chordRatio", 0.88))
            recalc_normals(o.data)
            o.data.shade_smooth()
            zmin = min(v.co.z for v in o.data.vertices)
            if "sailBottom" in p:
                z = p["sailBottom"] - zmin
            else:
                z = mast["at"][2] + parts[mast["part"]]["height"] - p.get("holeFromTop", 6) - (
                    max(v.co.z for v in o.data.vertices) - zmin)
            mat = M["black-sail"] if color == "black" else M[color]
            add(o, mat, Matrix.Translation((mast["at"][0], mast["at"][1], z)))
            rig.setdefault("sails", []).append(o)
            rig.setdefault("sails_on_mast", {}).setdefault(p.get("onMast", 0), []).append(o)
            o.modifiers.new("Wind", "NODES").node_group = sail_ripple_group(film)
            continue
        if p["part"] == "cannon":
            p = dict(p, at=cannon["at"], rotZ=cannon["rotZ"])
        m = place_matrix(p["at"], p.get("rotZ", 0), part.get("anchor", (0, 0, 0)), p.get("rotX", 0),
                         gun_scale if p["part"] == "cannon" else 1.0)
        mat = M["mast-wood"] if p["part"].startswith("mast") and color == "wood" else M[color]
        o = add(part_object(film, f"{key}-{p['part']}{i}", stl), mat, m)
        if p["part"] == "cannon":
            rig["cannon"] = o
            rig["cannon_rest"] = m.copy()
        if p["part"] in ("cargo", "barrel"):
            rig.setdefault("cargo", []).append(o)
        if p["part"].startswith("mast"):
            rig.setdefault("masts", []).append(o)
            rig.setdefault("mast_at", []).append(Vector(p["at"]))
            rig.setdefault("mast_tops", []).append(
                Vector((p["at"][0], p["at"][1], p["at"][2] + part["height"])))
    return rig


def deck_height(rig, x, y):
    """Hull-space deck height at (x, y): cast down onto the hull mesh. The
    ray tree is built once per rig."""
    tree = rig.get("hull_bvh")
    if tree is None:
        bm = bmesh.new()
        bm.from_mesh(rig["hull"].data)
        tree = rig["hull_bvh"] = BVHTree.FromBMesh(bm)
        bm.free()
    hit = tree.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] else 20.0


def gn_keep_z(obj, h, above):
    """Keep only the part of `obj` above (or below) local height h: a
    broken part (a fallen mast and its stump) is one mesh cut in two."""
    ng, N, L, gi, go = gn_group(f"{obj.name}-cut")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"
    cmp.operation = "LESS_THAN" if above else "GREATER_THAN"
    L.new(sep.outputs["Z"], cmp.inputs[0]); cmp.inputs[1].default_value = h
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "FACE"
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(cmp.outputs[0], dl.inputs["Selection"])
    L.new(dl.outputs[0], go.inputs[0])
    obj.modifiers.new("Cut", "NODES").node_group = ng


# ---------------------------------------------------------------- flags

def build_flags(film, coll, rigs, specs, flag_dir):
    """Every mast flies its faction's flag (flag_dir/flag-<model>.png, a
    single flag cut from the kit's flag sheet) at the masthead, streaming
    downwind and waving. specs[key] gives each rig's "heading" (degrees,
    the hull's yaw) and, if it borrows another ship's model, "model"."""
    ng, N, L, gi, go = gn_group("flag-wave")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    st = N.new("GeometryNodeInputSceneTime")
    # Travelling wave from hoist (x=0) to fly (x=1), growing toward the fly.
    ph = N.new("ShaderNodeMath"); ph.operation = "MULTIPLY_ADD"
    L.new(sep.outputs["X"], ph.inputs[0]); ph.inputs[1].default_value = 9.0
    tt = N.new("ShaderNodeMath"); tt.operation = "MULTIPLY"
    # ~0.8 Hz: a flag this size in a fresh breeze, not a fast flutter.
    L.new(st.outputs["Seconds"], tt.inputs[0]); tt.inputs[1].default_value = -5.0
    L.new(tt.outputs[0], ph.inputs[2])
    sn = N.new("ShaderNodeMath"); sn.operation = "SINE"
    L.new(ph.outputs[0], sn.inputs[0])
    ph2 = N.new("ShaderNodeMath"); ph2.operation = "MULTIPLY_ADD"
    L.new(sep.outputs["Z"], ph2.inputs[0]); ph2.inputs[1].default_value = 3.0
    L.new(ph.outputs[0], ph2.inputs[2])
    sn2 = N.new("ShaderNodeMath"); sn2.operation = "SINE"
    L.new(ph2.outputs[0], sn2.inputs[0])
    amp = N.new("ShaderNodeMath"); amp.operation = "MULTIPLY"
    L.new(sep.outputs["X"], amp.inputs[0]); amp.inputs[1].default_value = 0.09
    s12 = N.new("ShaderNodeMath"); s12.operation = "MULTIPLY_ADD"
    L.new(sn2.outputs[0], s12.inputs[0]); s12.inputs[1].default_value = 0.4
    L.new(sn.outputs[0], s12.inputs[2])
    dz = N.new("ShaderNodeMath"); dz.operation = "MULTIPLY"
    L.new(s12.outputs[0], dz.inputs[0]); L.new(amp.outputs[0], dz.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(dz.outputs[0], comb.inputs["Y"])
    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], go.inputs[0])

    for key in rigs:
        path = flag_dir / f"flag-{specs[key].get('model', key)}.png"
        if not path.exists():
            film.log(f"no {path}, skipping {key} flag")
            continue
        m = new_material(f"{key}-flag")
        nt, Nm, Lm = nodes(m)
        b = bsdf_of(m)
        tex = Nm.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path))
        Lm.new(tex.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.7
        setin(b, "Sheen Weight", 0.4)
        tr = Nm.new("ShaderNodeBsdfTranslucent")
        Lm.new(tex.outputs["Color"], tr.inputs["Color"])
        mix = Nm.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.25
        Lm.new(b.outputs[0], mix.inputs[1]); Lm.new(tr.outputs[0], mix.inputs[2])
        # The flag art carries its own outline in alpha (the Queen's Fleet
        # ensign is notched at the fly): cut the cloth to it.
        tex.image.alpha_mode = "STRAIGHT"
        cut = Nm.new("ShaderNodeMixShader")
        clear = Nm.new("ShaderNodeBsdfTransparent")
        Lm.new(tex.outputs["Alpha"], cut.inputs[0])
        Lm.new(clear.outputs[0], cut.inputs[1])
        Lm.new(mix.outputs[0], cut.inputs[2])
        Lm.new(cut.outputs[0], Nm["Material Output"].inputs["Surface"])

        w, h = tex.image.size
        aspect = h / w
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=16, size=1.0)
        proto = bpy.context.active_object
        me = proto.data
        bpy.data.objects.remove(proto)
        # Grid spans -0.5..0.5; move the hoist edge to x=0 and stand it up
        # (cloth in XZ). The wave above runs in this space: along X, out of
        # the cloth along Y.
        me.transform(Matrix.Translation((0.5, 0, 0)))
        me.transform(Matrix.Diagonal((1, aspect, 1, 1)))
        me.transform(Matrix.Rotation(math.radians(90), 4, "X"))
        me.materials.append(m)
        rig = rigs[key]
        yaw = math.degrees(math.atan2(film.wind.y, film.wind.x))
        # 26 mm long at the masthead; the fore flags a touch smaller, as on
        # a real rig.
        for mi, top in enumerate(rig["mast_tops"]):
            o = link(bpy.data.objects.new(f"{key}-flag{mi}", me), coll)
            rig.setdefault("flags", []).append(o)
            mod = o.modifiers.new("Wave", "NODES"); mod.node_group = ng
            o.parent = rig["root"]
            size = 26.0 if mi == len(rig["mast_tops"]) - 1 else 22.0
            o.matrix_basis = (Matrix.Translation(top - Vector((0, 0, size * aspect * 0.5 + 1.0)))
                              @ Matrix.Rotation(math.radians(yaw - specs[key]["heading"] + mi * 7), 4, "Z")
                              @ Matrix.Scale(size, 4))


# ---------------------------------------------------------------- guns

def find_bore(cannon_obj):
    """The cannon's bore axis in its own STL space: shoot rays in from the
    muzzle end (+X) and take the band of heights that go deepest. Returns
    the muzzle point on the axis and the bore radius (mm)."""
    me = cannon_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    tree = BVHTree.FromBMesh(bm)
    best = []
    for zi in range(4, 72):
        z = zi * 0.25
        hit = tree.ray_cast(Vector((40, 0, z)), Vector((-1, 0, 0)))
        x = hit[0].x if hit[0] else -99
        best.append((x, z))
    bm.free()
    xmin = min(x for x, _ in best)
    deep = [z for x, z in best if x < xmin + 1.5]
    zc = (min(deep) + max(deep)) / 2
    radius = (max(deep) - min(deep)) / 2
    tip = max(v.co.x for v in me.vertices)
    return Vector((tip, 0, zc)), radius


def train_gun(film, cannon, rest, bore, p1, f0, f1, frames):
    """Swing the gun from `rest` to lie along the launch direction that puts
    a ball from its muzzle, fired at f0, on p1 at f1, turning over `frames`
    (first, last) and holding there. Yaw about the deck's vertical, then
    elevation, both about the gun's own origin (its mount). Returns the
    trained basis."""
    sc = bpy.context.scene
    with quick_eval():
        sc.frame_set(f0)
        parent = cannon.matrix_world @ cannon.matrix_basis.inverted()
    T = (f1 - f0) / film.fps
    loc, rot, scl = rest.decompose()
    r = (rest.to_3x3() @ Vector((1, 0, 0))).normalized()
    basis = rest
    for _ in range(3):                             # the muzzle moves as the gun turns
        muzzle = parent @ basis @ bore
        v = (p1 - muzzle) / T + Vector((0, 0, 0.5 * film.g * T))
        d = (parent.to_3x3().inverted() @ v).normalized()
        yaw = math.atan2(d.y, d.x) - math.atan2(r.y, r.x)
        pitch = math.asin(max(-1, min(1, d.z))) - math.asin(max(-1, min(1, r.z)))
        Rz = Matrix.Rotation(yaw, 3, "Z")
        across = (Rz @ Vector((-r.y, r.x, 0))).normalized()
        R = Matrix.Rotation(-pitch, 3, across) @ Rz
        basis = Matrix.Translation(loc) @ (R @ rot.to_matrix()).to_4x4() @ Matrix.Diagonal(scl).to_4x4()
    for f, m in ((frames[0], rest), (frames[1], basis)):
        cannon.matrix_basis = m
        cannon.keyframe_insert("location", frame=f)
        cannon.keyframe_insert("rotation_euler", frame=f)
    film.log(f"{cannon.name} trained {math.degrees(yaw):.1f} deg yaw, "
             f"{math.degrees(pitch):.1f} deg elevation over frames {frames[0]}-{frames[1]}")
    return basis


def build_ball(film, coll, mat, name, gun_scale):
    """The kit's cannonball, on its own mesh with its origin at the centre
    of its round end, drawn at the guns' scale."""
    o = part_object(film, name, "assets/stls/base-set/cannonball.stl", smooth=0)
    o.data = o.data.copy()
    me = o.data
    # Origin at the round end's centre: the ball is a 10 mm sphere drawn up
    # into a point for printing, bbox 62.9..72.9 x 126.5..136.5 x 0..13.
    me.transform(Matrix.Translation((-67.9, -131.5, -5.0)))
    me.shade_smooth()
    link(o, coll)
    o.scale = (film.S * gun_scale,) * 3
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o


def fire(film, coll, rig, ball_mat, name, shot, target_fn, gun_scale, loaded_from=None, train=None):
    """`rig`'s gun fires at frame shot["fire"]; the ball flies shot["flight"]
    frames to target_fn(impact frame) -> (point, after), and after(ball,
    impact frame) stages whatever happens there (splash, splinters, ...).

    The ball rides loaded in the bore from `loaded_from` (the film's first
    frame by default; later means a reload, hidden until then). `train`
    (first, last frame) first swings the gun onto the target. Then the
    ball's arc and smoke trail, the gun's recoil and the muzzle flash.
    Returns (muzzle, direction, impact point) in world space."""
    sc = bpy.context.scene
    loaded_from = film.f_start if loaded_from is None else loaded_from
    cannon = rig["cannon"]
    bore, radius = find_bore(cannon)
    f0 = shot["fire"]
    f1 = f0 + shot["flight"]
    if train:
        # A new target: bring the gun round onto it before it fires.
        p_aim, _ = target_fn(f1)
        rig["cannon_rest"] = train_gun(film, cannon, rig["cannon_rest"], bore, p_aim, f0, f1, train)

    with quick_eval():
        sc.frame_set(f0)
        cm = cannon.matrix_world.copy()
    muzzle = cm @ bore
    direction = (cm.to_3x3() @ Vector((1, 0, 0))).normalized()

    ball = build_ball(film, coll, ball_mat, name + "-ball", gun_scale)
    # Loaded: the ball rides in the bore, round end out and its printing
    # point back toward the breech, until the gun fires. (Its +Z is the point.)
    seat = Matrix.Translation(bore - Vector((radius * 1.6 + 2.0, 0, 0))) @ \
        Matrix.Rotation(math.radians(-90), 4, "Y")
    with quick_eval():
        poses = []
        for f in range(loaded_from, f0):
            sc.frame_set(f)
            poses.append((f, (cannon.matrix_world @ seat).decompose()))
    for f, (loc, rot, _) in poses:
        ball.rotation_mode = "QUATERNION"
        ball.location = loc
        ball.rotation_quaternion = rot
        ball.keyframe_insert("location", frame=f)
        ball.keyframe_insert("rotation_quaternion", frame=f)

    if loaded_from > film.f_start:
        # Reloaded: this ball only goes in once the last one is away.
        alive_between(film, ball, loaded_from, film.f_end + 1)
    p1, after = target_fn(f1)
    v = ballistic_keys(film, ball, muzzle, p1, f0, f1)
    smoke_trail(film, coll, name, muzzle, v, f0, f1, ball_radius(film, gun_scale))
    after(ball, f1)

    # Recoil: the tensioned gun kicks back along its own axis and settles.
    rest = rig["cannon_rest"]
    for f, back in ((f0 - 1, 0.0), (f0, 3.5), (f0 + 2, 2.4), (f0 + 8, 0.4), (f0 + 14, 0.0)):
        cannon.matrix_basis = rest @ Matrix.Translation((-back, 0, 0))
        cannon.keyframe_insert("location", frame=f)
    muzzle_flash(film, coll, name, muzzle, direction, f0, seed=len(name) + f0)
    return muzzle, direction, p1


def ball_radius(film, gun_scale):
    """The drawn cannonball's radius in metres."""
    return BALL_RADIUS_MM * film.S * gun_scale

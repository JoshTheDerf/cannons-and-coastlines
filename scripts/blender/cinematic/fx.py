"""Effects that need no simulation or baking: every particle is a point
whose motion is closed-form in geometry nodes (launch position, velocity,
birth frame), every puff of smoke or flame a keyed volume. Any frame
renders on its own, so a render can be split across runs."""

import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

from .core import ballistic, constant_keys, hull_xy, link
from .materials import gn_group, new_material, nodes, volume_material, emissive


# ---------------------------------------------------------------- keyed flight

def ballistic_keys(film, obj, p0, p1, f0, f1):
    """Key `obj` along the ballistic arc from p0 at frame f0 to p1 at f1,
    round end leading and spinning about its axis, as a ball leaves the
    barrel. Returns the launch velocity."""
    G = film.g
    T = (f1 - f0) / film.fps
    v = (p1 - p0 - Vector((0, 0, -0.5 * G * T * T))) / T
    for f in range(f0, f1 + 1):
        t = (f - f0) / film.fps
        p = ballistic(p0, v, t, G)
        vel = v + Vector((0, 0, -G * t))
        # Round end leading, point trailing, as it left the barrel.
        rot = Vector((0, 0, -1)).rotation_difference(vel.normalized())
        spinq = Matrix.Rotation(t * 25.0, 4, "Z").to_quaternion()
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = rot @ spinq
        obj.location = p
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_quaternion", frame=f)
    return v


def alive_between(film, o, f_on, f_off):
    """Render `o` only from f_on to f_off. Cycles pre-evaluates every
    volume's density every frame, live or not, and ~100 smoke puffs doing
    that cost ~27 s a frame before a single sample was traced."""
    for f, hidden in ((film.f_start, True), (f_on, False), (f_off + 1, True)):
        o.hide_render = hidden
        o.keyframe_insert("hide_render", frame=max(film.f_start, f))
    constant_keys(o, "hide_render")


# ---------------------------------------------------------------- point clouds

def points_object(name, coll, pts, attrs):
    """A vertex-only mesh object with per-point attributes:
    attrs = {name: (FLOAT or FLOAT_VECTOR, [value per point])}."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [], [])
    for aname, (kind, vals) in attrs.items():
        at = me.attributes.new(aname, kind, "POINT")
        flat = [c for v in vals for c in (v if isinstance(v, (tuple, list, Vector)) else (v,))]
        at.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", flat)
    return link(bpy.data.objects.new(name, me), coll)


def particles(name, coll, pts, vel, birth, size, spin):
    """points_object() with the attributes gn_ballistic() reads."""
    return points_object(name, coll, pts, {
        "vel": ("FLOAT_VECTOR", vel), "birth": ("FLOAT", birth),
        "size": ("FLOAT", size), "spin": ("FLOAT_VECTOR", spin)})


def gn_ballistic(film, obj, instance, life, drag=0.0, shrink=True, spin=True):
    """Points carry `vel` (m/s), `birth` (frame), `size` and `spin` (rad/s,
    Euler). Each flies p + v t + g t^2 / 2 from its birth frame, lives `life`
    frames, and is an instance of `instance`."""
    fps = film.fps
    ng, N, L, gi, go = gn_group(f"{obj.name}-fx")

    def attr(name, dtype="FLOAT"):
        n = N.new("GeometryNodeInputNamedAttribute")
        n.data_type = dtype
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]

    def math_(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def vmath(op, a, b=None, scale=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        L.new(a, n.inputs[0])
        if b is not None:
            L.new(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                L.new(scale, n.inputs["Scale"])
        return n.outputs[0]

    st = N.new("GeometryNodeInputSceneTime")
    t = math_("DIVIDE", math_("SUBTRACT", st.outputs["Frame"], attr("birth")), fps)
    # Quadratic drag stand-in: distance travelled saturates as (1-e^-kt)/k.
    if drag > 0:
        tv = math_("DIVIDE", math_("SUBTRACT", 1.0, math_("EXPONENT", math_("MULTIPLY", t, -drag))), drag)
    else:
        tv = t
    off = vmath("SCALE", attr("vel", "FLOAT_VECTOR"), scale=tv)
    gz = math_("MULTIPLY", math_("MULTIPLY", t, t), -0.5 * film.g)
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(gz, comb.inputs["Z"])
    off = vmath("ADD", off, comb.outputs[0])
    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs[0], sp.inputs["Geometry"])
    L.new(off, sp.inputs["Offset"])

    dead = N.new("FunctionNodeCompare"); dead.data_type = "FLOAT"; dead.operation = "LESS_THAN"
    L.new(t, dead.inputs[0]); dead.inputs[1].default_value = 0.0
    old = N.new("FunctionNodeCompare"); old.data_type = "FLOAT"; old.operation = "GREATER_THAN"
    L.new(t, old.inputs[0]); old.inputs[1].default_value = life / fps
    orr = N.new("FunctionNodeBooleanMath"); orr.operation = "OR"
    L.new(dead.outputs[0], orr.inputs[0]); L.new(old.outputs[0], orr.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"
    L.new(sp.outputs[0], dl.inputs["Geometry"])
    L.new(orr.outputs[0], dl.inputs["Selection"])

    oi = N.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = instance
    oi.transform_space = "ORIGINAL"
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dl.outputs[0], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    size = attr("size")
    if shrink:
        k = math_("SUBTRACT", 1.0, math_("DIVIDE", t, life / fps))
        size = math_("MULTIPLY", size, math_("POWER", math_("MAXIMUM", k, 0.0), 0.5))
    L.new(size, iop.inputs["Scale"])
    if spin:
        rot = vmath("SCALE", attr("spin", "FLOAT_VECTOR"), scale=t)
        e2r = N.new("FunctionNodeEulerToRotation")
        L.new(rot, e2r.inputs[0])
        L.new(e2r.outputs[0], iop.inputs["Rotation"])
    # One mesh, not one instance per drop: Cycles builds acceleration data
    # per instance, and tens of thousands of them cost far more to set up
    # each frame than rendering the frame does.
    real = N.new("GeometryNodeRealizeInstances")
    L.new(iop.outputs[0], real.inputs[0])
    L.new(real.outputs[0], go.inputs[0])
    mod = obj.modifiers.new("FX", "NODES")
    mod.node_group = ng
    return obj


def fx_source(name, coll, kind, mat, size=1.0):
    """A small mesh used only as an instance by the FX point clouds: a
    "drop" (sphere), "shard" (splinter) or "streak" (rain). Parked far
    under the sea so it never shows itself."""
    if kind == "drop":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size)
    elif kind == "shard":
        bpy.ops.mesh.primitive_cube_add(size=size)
        o = bpy.context.active_object
        o.scale = (1.0, 0.25, 0.12)
        bpy.ops.object.transform_apply(scale=True)
    elif kind == "streak":
        bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=size * 0.012, depth=size)
    o = bpy.context.active_object
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    link(o, coll)
    o.location = (0, 0, -900)
    o.data.materials.append(mat)
    if kind == "drop":
        o.data.shade_smooth()
    return o


# ---------------------------------------------------------------- water and wood

def splash(film, coll, name, center, frame, drop_obj, scale=1.0, n=300, seed=1):
    """A cannonball entering the sea: a tight crown column and a wider skirt
    of heavier drops, all launched over the first few frames."""
    wind = film.wind
    rnd = random.Random(seed)
    pts, vel, birth, size, spin = [], [], [], [], []
    for i in range(n):
        crown = rnd.random() < 0.55
        a = rnd.uniform(0, 2 * math.pi)
        if crown:
            r = rnd.uniform(0, 0.6) * scale
            up = rnd.uniform(9, 17) * math.sqrt(scale)
            out = rnd.uniform(0.3, 2.2) * math.sqrt(scale)
            s = rnd.uniform(0.05, 0.14) * scale
        else:
            r = rnd.uniform(0.3, 1.2) * scale
            up = rnd.uniform(3, 8) * math.sqrt(scale)
            out = rnd.uniform(2.5, 6.0) * math.sqrt(scale)
            s = rnd.uniform(0.08, 0.2) * scale
        pts.append(center + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(-0.2, 0.3))))
        vel.append((math.cos(a) * out + wind.x * 1.5, math.sin(a) * out + wind.y * 1.5, up))
        birth.append(frame + rnd.uniform(0, 3.5) + (0 if crown else 1.0))
        size.append(s)
        spin.append((0, 0, 0))
    o = particles(name, coll, pts, vel, birth, size, spin)
    # Short-lived: the spray falls back into the sea rather than hanging
    # in the air as a cloud of white blobs.
    gn_ballistic(film, o, drop_obj, life=38, drag=0.35, spin=False)
    return o


def splinters(film, coll, name, center, normal, frame, shard_obj, n=160, seed=3):
    """A burst of tumbling shards thrown out of a hit, around `normal`."""
    rnd = random.Random(seed)
    pts, vel, birth, size, spin = [], [], [], [], []
    for i in range(n):
        d = (normal + Vector((rnd.gauss(0, 0.55), rnd.gauss(0, 0.55), rnd.gauss(0.35, 0.4)))).normalized()
        sp = rnd.uniform(4, 16)
        pts.append(center + Vector((rnd.gauss(0, 0.25), rnd.gauss(0, 0.25), rnd.gauss(0, 0.25))))
        vel.append(tuple(d * sp))
        birth.append(frame + rnd.uniform(0, 1.2))
        size.append(rnd.uniform(0.12, 0.45))
        spin.append((rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(-20, 20)))
    o = particles(name, coll, pts, vel, birth, size, spin)
    gn_ballistic(film, o, shard_obj, life=40, drag=0.25, shrink=False)
    return o


def bow_spray(film, coll, name, drop, pose_fn, speed, bow_x, n=2400, seed=60):
    """Spray thrown off the bow as it shoulders into the swell, a steady
    stream with gusts, launched from wherever the bow is at each drop's
    birth frame. pose_fn(frame) -> (world XY, heading in radians); bow_x is
    the stem's hull-axis x (m); speed the ship's way (m/s)."""
    rnd = random.Random(seed)
    pts, vel, birth, size = [], [], [], []
    for i in range(n):
        f = rnd.uniform(film.f_start - 20, film.f_end)
        # Gusty: more spray when the bow meets a crest.
        if rnd.random() > 0.55 + 0.45 * math.sin(f * 0.21 + seed):
            continue
        side = rnd.choice((-1, 1))
        base, h = pose_fn(f)
        p = hull_xy(base, h, (bow_x + rnd.uniform(0, 5), side * rnd.uniform(0.3, 2.5)))
        fwd = Vector((-math.cos(h), -math.sin(h), 0))
        out = Vector((math.sin(h), -math.cos(h), 0)) * side * -1
        v = out * rnd.uniform(1.5, 4.5) + fwd * speed * rnd.uniform(0.6, 1.0) + Vector((0, 0, rnd.uniform(1.5, 4.0)))
        pts.append((p.x, p.y, rnd.uniform(0.1, 0.6)))
        vel.append(tuple(v))
        birth.append(f)
        size.append(rnd.uniform(0.03, 0.1))
    o = particles(name, coll, pts, vel, birth, size, [(0, 0, 0)] * len(pts))
    gn_ballistic(film, o, drop, life=28, drag=0.4, spin=False)
    return o


# ---------------------------------------------------------------- smoke and fire

def puff(film, coll, name, mat):
    """A unit sphere to fill with a volume. All puffs share one mesh; the
    material goes on the object's slot so each can carry its own."""
    me = film.cache.get("puff")
    if me is None:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        me = film.cache["puff"] = bpy.data.meshes.new("puff")
        bm.to_mesh(me)
        bm.free()
    o = link(bpy.data.objects.new(name, me), coll)
    if not o.data.materials:
        o.data.materials.append(None)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = mat
    o.visible_shadow = False
    return o


def muzzle_flash(film, coll, name, origin, direction, frame, seed=0):
    """The gun going off: a short burst of flame out of the muzzle (glowing
    volume, flaring and gone in four frames), a spray of sparks, and a
    flash of light on the deck and water."""
    rnd = random.Random(seed)
    fire = volume_material(f"{name}-fire", (0.2, 0.15, 0.12, 1), 0.5,
                           emission=((1.0, 0.36, 0.05, 1), 160.0),
                           noise_scale=4.5, edge=(0.46, 0.6))
    rot = Vector((1, 0, 0)).rotation_difference(direction).to_euler()
    # A jet out of the barrel and a rounder bloom around the muzzle.
    for k, (reach, stretch, size) in enumerate(((1.1, 2.8, 0.42), (0.3, 1.1, 0.5))):
        o = puff(film, coll, f"{name}-fire{k}", fire)
        o.rotation_euler = (rot.x, rot.y, rot.z + rnd.uniform(-0.2, 0.2))
        for f, grow, dens, glow in ((frame - 1, 0.01, 0, 0), (frame, 1.0, 1.0, 1.0),
                                    (frame + 1, 1.5, 0.8, 0.55), (frame + 2, 1.8, 0.5, 0.18),
                                    (frame + 3, 2.0, 0.2, 0.03), (frame + 4, 2.1, 0.0, 0.0)):
            sz = size * grow
            o.scale = (sz * stretch, sz, sz)
            o.location = origin + direction * reach * min(grow, 1.6)
            o.color = (dens, glow, 0, 1)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("color", frame=f)
        alive_between(film, o, frame - 1, frame + 4)

    sm, _ = emissive(f"{name}-spark", (1.0, 0.55, 0.15, 1), 60.0)
    spark = fx_source(f"{name}-spark-src", coll, "drop", sm, size=1.0)
    pts, vel, birth, size_, spin = [], [], [], [], []
    for i in range(70):
        d = (direction + Vector((rnd.gauss(0, .25), rnd.gauss(0, .25), rnd.gauss(0.05, .2)))).normalized()
        pts.append(origin + direction * 0.3)
        vel.append(tuple(d * rnd.uniform(10, 32)))
        birth.append(frame + rnd.uniform(0, 1.5))
        size_.append(rnd.uniform(0.02, 0.05))
        spin.append((0, 0, 0))
    sp = particles(f"{name}-sparks", coll, pts, vel, birth, size_, spin)
    gn_ballistic(film, sp, spark, life=10, drag=1.5, spin=False)
    sp.visible_shadow = False

    ld = bpy.data.lights.new(f"{name}-flashlight", "POINT")
    ld.color = (1.0, 0.6, 0.25)
    ld.shadow_soft_size = 0.6
    lo = link(bpy.data.objects.new(f"{name}-flashlight", ld), coll)
    lo.location = origin + direction * 1.5
    # Bright on the deck and the gun, not across the water on the enemy.
    for f, e in ((frame - 1, 0), (frame, 40000), (frame + 1, 16000), (frame + 2, 3000), (frame + 4, 0)):
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return lo


def smoke_trail(film, coll, name, p0, v, f0, f1, ball_r):
    """A ball's smoke trail from launch (p0, v) at f0 to f1: overlapping
    puffs laid along its arc every half frame, each stretched along the
    flight so they merge into one streak, then swelling, drifting with the
    wind and thinning out. ball_r is the ball's radius (m). All trails
    share one smoke material."""
    G, fps = film.g, film.fps
    mat = film.cache.get("ball-trail")
    if mat is None:
        mat = film.cache["ball-trail"] = volume_material("ball-trail", film.W["smoke"], 2.2)
    b = f0 + 0.5
    k = 0
    while b < f1:
        t = (b - f0) / fps
        p = ballistic(p0, v, t, G)
        vel = v + Vector((0, 0, -G * t))
        spacing = vel.length * 0.5 / fps
        # Puffs appear where the ball was up to half a frame ago; push each
        # forward by that lag plus the ball's radius so the streak starts
        # at the ball's leading face, not a metre behind it.
        p = p + vel.normalized() * (ball_r + spacing)
        o = puff(film, coll, f"{name}-trail{k:02d}", mat)
        o.rotation_euler = Vector((1, 0, 0)).rotation_difference(vel.normalized()).to_euler()
        born = math.ceil(b)
        for f, (sx, sr), c in ((born - 1, (0.001, 0.001), 0.0), (born, (spacing * 0.9, 0.3), 1.0),
                               (born + 8, (spacing * 1.1, 0.6), 0.6), (born + 20, (spacing * 1.3, 1.0), 0.3),
                               (born + 36, (spacing * 1.5, 1.4), 0.0)):
            o.scale = (sx, sr, sr)
            o.location = p + (film.wind * 1.2 + Vector((0, 0, 0.35))) * max(0, f - b) / fps
            o.color = (c, 0, 0, 1)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("color", frame=f)
        alive_between(film, o, born - 1, born + 36)
        b += 0.5
        k += 1


# ---------------------------------------------------------------- rain

def rain(film, coll, center, cameras):
    """Rain as a point cloud in a box around the cameras' path (`center`):
    each drop falls along the wind-leaned direction and wraps back to the
    top. Weather keys: rain (drop count), rain_alpha, rain_glow."""
    W, wind = film.W, film.wind
    # A thin, faintly lit streak, not refractive glass: at streak size the
    # refraction is invisible, and rays bouncing through thousands of glass
    # drops were the most expensive thing in the frame.
    m = new_material("Rain")
    nt, N, L = nodes(m)
    N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.75, 0.8, 0.86, 1)
    em.inputs["Strength"].default_value = W["rain_glow"] * 4
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = W["rain_alpha"]
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    streak = fx_source("rain-streak", coll, "streak", m, size=0.55)

    fall = Vector((wind.x * 0.28, wind.y * 0.28, -1.0)).normalized()
    speed = 9.0
    # The deck cameras sit inside this box for the whole shot.
    lo = center + Vector((-35, -35, -2))
    hi = center + Vector((50, 35, 30))
    rnd = random.Random(11)
    pts = []
    for _ in range(W["rain"]):
        pts.append((rnd.uniform(lo.x, hi.x), rnd.uniform(lo.y, hi.y), rnd.uniform(lo.z, hi.z)))
    me = bpy.data.meshes.new("rain")
    me.from_pydata(pts, [], [])
    obj = link(bpy.data.objects.new("Rain", me), coll)

    ng, N, L, gi, go = gn_group("rain-fx")
    st = N.new("GeometryNodeInputSceneTime")
    pos = N.new("GeometryNodeInputPosition")
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    sc.inputs[0].default_value = tuple(fall * speed)
    L.new(st.outputs["Seconds"], sc.inputs["Scale"])
    add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"
    L.new(pos.outputs[0], add.inputs[0]); L.new(sc.outputs[0], add.inputs[1])
    wrap = N.new("ShaderNodeVectorMath"); wrap.operation = "WRAP"
    L.new(add.outputs[0], wrap.inputs[0])
    wrap.inputs[1].default_value = tuple(hi)
    wrap.inputs[2].default_value = tuple(lo)
    setp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs[0], setp.inputs["Geometry"])
    L.new(wrap.outputs[0], setp.inputs["Position"])
    oi = N.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = streak
    iop = N.new("GeometryNodeInstanceOnPoints")
    # Keep a 3 m bubble around each camera clear: drops at arm's length
    # render as big dark bars across the frame.
    keep = setp.outputs[0]
    for cam in cameras:
        ci = N.new("GeometryNodeObjectInfo")
        ci.inputs["Object"].default_value = cam
        ci.transform_space = "ORIGINAL"
        pos2 = N.new("GeometryNodeInputPosition")
        dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
        L.new(pos2.outputs[0], dist.inputs[0]); L.new(ci.outputs["Location"], dist.inputs[1])
        near_cam = N.new("FunctionNodeCompare"); near_cam.data_type = "FLOAT"; near_cam.operation = "LESS_THAN"
        L.new(dist.outputs["Value"], near_cam.inputs[0]); near_cam.inputs[1].default_value = 3.0
        dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"
        L.new(keep, dl.inputs["Geometry"]); L.new(near_cam.outputs[0], dl.inputs["Selection"])
        keep = dl.outputs[0]
    L.new(keep, iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    # Cylinder is along Z; lean it along the fall direction.
    q = Vector((0, 0, 1)).rotation_difference(-fall).to_euler()
    iop.inputs["Rotation"].default_value = q
    real = N.new("GeometryNodeRealizeInstances")   # see gn_ballistic
    L.new(iop.outputs[0], real.inputs[0])
    L.new(real.outputs[0], go.inputs[0])
    mod = obj.modifiers.new("Rain", "NODES")
    mod.node_group = ng
    # The wrap teleports drops, which motion blur would smear across the frame.
    obj.cycles.use_motion_blur = False
    obj.visible_shadow = False
    return obj

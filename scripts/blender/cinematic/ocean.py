"""The sea: one FFT ocean tiled around the action and faded flat into a
horizon plane, reading its height back (cached on disk), floating a hull on
it, ship wakes drawn by the sea shader, and baking it for a render."""

import hashlib
import json
import math
import time

import bpy
import numpy as np

from .core import hull_xy, link, linear_extrapolate
from .materials import gn_group, nodes


def ocean_modifier(film, obj, size, res, repeat=1, seed=7):
    """An Ocean modifier shaped by the weather, its clock keyed to run in
    real time forever (0 -> 1 s over one second, extrapolated)."""
    W = film.W
    m = obj.modifiers.new("Ocean", "OCEAN")
    m.geometry_mode = "GENERATE"
    m.spatial_size = size
    m.resolution = res
    m.viewport_resolution = res
    m.repeat_x = m.repeat_y = repeat
    m.random_seed = seed
    m.wind_velocity = W["wind"]
    m.wave_scale = W["wave_scale"]
    m.wave_scale_min = 0.01
    m.choppiness = W["chop"]
    m.wave_alignment = 0.35
    m.wave_direction = math.atan2(film.wind.y, film.wind.x)
    m.damping = 0.5
    m.depth = 200
    m.spectrum = "PHILLIPS"
    m.use_normals = True
    m.use_foam = True
    m.foam_layer_name = "foam"
    m.foam_coverage = W["foam"]
    m.time = 0.0
    m.keyframe_insert("time", frame=0)
    m.time = 1.0
    m.keyframe_insert("time", frame=film.fps)
    linear_extrapolate(obj)
    return m


def gn_fade_waves(obj, center, r0, r1):
    """Geometry nodes after the ocean: scale wave height to zero between
    radii r0 and r1 from `center` (object space), so the tiled sea lies
    flat by its edge and meets the horizon plane with no step."""
    ng, N, L, gi, go = gn_group(f"{obj.name}-fade")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    flat = N.new("ShaderNodeCombineXYZ")
    L.new(sep.outputs["X"], flat.inputs["X"]); L.new(sep.outputs["Y"], flat.inputs["Y"])
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    L.new(flat.outputs[0], dist.inputs[0]); dist.inputs[1].default_value = (center[0], center[1], 0)
    fade = N.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value = r0
    fade.inputs["From Max"].default_value = r1
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    L.new(dist.outputs["Value"], fade.inputs["Value"])
    z = N.new("ShaderNodeMath"); z.operation = "MULTIPLY"
    L.new(sep.outputs["Z"], z.inputs[0]); L.new(fade.outputs[0], z.inputs[1])
    out = N.new("ShaderNodeCombineXYZ")
    L.new(sep.outputs["X"], out.inputs["X"]); L.new(sep.outputs["Y"], out.inputs["Y"])
    L.new(z.outputs[0], out.inputs["Z"])
    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(out.outputs[0], sp.inputs["Position"])
    L.new(sp.outputs[0], go.inputs[0])
    obj.modifiers.new("Fade", "NODES").node_group = ng


def build_ocean(film, coll, mat, center, tile=256, repeat=3, fade=(250.0, 360.0), res=32):
    """One FFT ocean, tiled. The simulated patch is periodic, so its copies
    join without a seam (separate patches of different sizes did not, and
    showed as steps in the water). The repeat x repeat tiles are centred on
    `center` (world XY, the action); the waves fade flat between the `fade`
    radii, where a flat plane at the same level carries the sea to the
    horizon on shader ripples alone. Returns the tiled object ("Ocean Near"),
    the one to sample and bake."""
    me = bpy.data.meshes.new("ocean")
    near = link(bpy.data.objects.new("Ocean Near", me), coll)
    # Tiles run +X/+Y from the first; put the middle one over the centre.
    half = tile * (repeat - 1) / 2
    near.location = (center.x - half, center.y - half, 0)
    ocean_modifier(film, near, tile, res, repeat=repeat)
    gn_fade_waves(near, (half, half), *fade)
    me.materials.append(mat)
    # No deformation blur on the sea: its waves barely move in a 1/48 s
    # shutter, and blurring 2.4M moving vertices needs several copies of
    # them on the GPU, which ran an 8 GB card out of memory.
    near.cycles.use_deform_motion = False
    # The rest of the sea to the horizon: a square frame of four quads around
    # the tiled ocean (a single quad with a hole cut by geometry nodes lost
    # its only face, since that face's centre lies inside the hole).
    edge = fade[1] + 10
    far = 30000.0
    cx, cy = center.x, center.y
    vs = [(cx - far, cy - far), (cx + far, cy - far), (cx + far, cy + far), (cx - far, cy + far),
          (cx - edge, cy - edge), (cx + edge, cy - edge), (cx + edge, cy + edge), (cx - edge, cy + edge)]
    hme = bpy.data.meshes.new("ocean-horizon")
    hme.from_pydata([(x, y, -0.02) for x, y in vs], [],
                    [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    horizon = link(bpy.data.objects.new("Ocean Horizon", hme), coll)
    horizon.data.materials.append(mat)
    return near


# ---------------------------------------------------------------- reading the sea

def sample_ocean(near, frames, points_fn):
    """Sea height under sample points for every frame, read off the
    evaluated tiled ocean (with chop, so the heights are where the surface
    actually is). points_fn(frame) -> {name: [(x, y), ...]} in world XY;
    returns {frame: {name: [height, ...]}}."""
    sc = bpy.context.scene
    out = {}
    loc = np.array(near.location)
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = near.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(-1, 3) + loc
        res = {}
        for key, pts in points_fn(f).items():
            hs = []
            for x, y in pts:
                sel = (np.abs(co[:, 0] - x) < 1.2) & (np.abs(co[:, 1] - y) < 1.2)
                c = co[sel]
                if len(c) == 0:
                    hs.append(0.0)
                    continue
                d2 = (c[:, 0] - x) ** 2 + (c[:, 1] - y) ** 2
                w = 1.0 / (d2 + 0.05)
                hs.append(float((c[:, 2] * w).sum() / w.sum()))
            res[key] = hs
        out[f] = res
    return out


def sea_height_at(near, frame, x, y):
    return sample_ocean(near, [frame], lambda f: {"p": [(x, y)]})[frame]["p"][0]


def cached_samples(film, near, frames, points_fn, key_extra):
    """sample_ocean() every other frame (linearly filled in between; hulls
    low-pass the heights anyway), kept on disk in film.build. Evaluating
    the FFT ocean is the slow part of building a scene, so the result is
    keyed by everything that shapes it: the ocean's settings and place, the
    frame range, and `key_extra`, which must capture whatever moves the
    sample points (the ships' courses and speeds)."""
    mod = near.modifiers["Ocean"]
    key = json.dumps([[getattr(mod, a) for a in ("spatial_size", "resolution", "random_seed",
                      "wind_velocity", "wave_scale", "choppiness", "wave_alignment",
                      "wave_direction", "damping", "depth")], list(near.location),
                      frames[0], frames[-1], *key_extra], default=float)
    path = film.build / f"ocean-samples-{hashlib.sha1(key.encode()).hexdigest()[:12]}.json"
    if path.exists():
        raw = json.loads(path.read_text())
        return {int(f): v for f, v in raw.items()}
    t0 = time.time()
    # Foam and the other objects' modifiers do not change the heights;
    # switch them off while sampling (foam alone doubles the evaluation time).
    mod.use_foam = False
    others = [(m, m.show_viewport) for o in bpy.data.objects if o is not near for m in o.modifiers]
    for m, _ in others:
        m.show_viewport = False
    coarse = frames[::2] + ([frames[-1]] if (len(frames) - 1) % 2 else [])
    got = sample_ocean(near, coarse, points_fn)
    mod.use_foam = True
    for m, v in others:
        m.show_viewport = v
    out = {}
    for f in frames:
        if f in got:
            out[f] = got[f]
            continue
        a, b = f - 1, f + 1
        out[f] = {k: [(x + y) / 2 for x, y in zip(got[a][k], got[b][k])] for k in got[a]}
    film.build.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    film.log(f"sampled the sea in {time.time() - t0:.0f}s -> {path.name}")
    return out


def flotation(samples, key, local, frames, first):
    """How a hull rides the sea: fit a plane (heave, slope along, slope
    across) to the sea heights under its sample points `local` (hull-axis
    metres) each frame, and low-pass it, heave faster than tilt (a ship
    does not follow every ripple, and has less inertia to heave than to
    roll). Run from the first of `frames` so the hull is settled by
    `first`; yields (frame, heave, pitch, roll) from `first` on, in metres
    and radians."""
    A = np.array([[1, x, y] for x, y in local])
    state = None
    for f in frames:
        h = np.array(samples[f][key])
        a, bx, by = np.linalg.lstsq(A, h, rcond=None)[0]
        if state is None:
            state = [a, bx, by]
        else:
            state[0] += (a - state[0]) * 0.6
            state[1] += (bx - state[1]) * 0.35
            state[2] += (by - state[2]) * 0.35
        if f < first:
            continue
        # Stay afloat: where a swell stands higher under part of the hull
        # than the fitted plane, lift the ship to meet it rather than
        # let the wave swallow that end (a lagging plane fit left the
        # stern buried in a crest).
        fitted = [state[0] + state[1] * x + state[2] * y for x, y in local]
        excess = max(hh - ff for hh, ff in zip(h, fitted))
        lift = max(0.0, excess - 0.3) * 0.85
        pitch = math.atan(state[1]) * 0.9
        roll = math.atan(state[2]) * 0.9
        yield f, state[0] + lift, pitch, roll


# ---------------------------------------------------------------- wakes

def wake_origin(film, coll, name, pose_fn, transom_x):
    """An empty riding a ship's transom (no heave), +X pointing astern,
    keyed every other frame. pose_fn(frame) -> (world XY Vector, heading
    in radians); transom_x is the transom's hull-axis x in metres. The sea
    shader draws that ship's wake in this empty's space."""
    o = link(bpy.data.objects.new(name, None), coll)
    for f in range(film.f_start, film.f_end + 2, 2):
        base, h = pose_fn(f)
        o.location = (*hull_xy(base, h, (transom_x, 0.0)), 0.0)
        o.rotation_euler = (0, 0, h)
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    return o


def add_wakes(sea, origins, length=70.0, half0=3.5):
    """Ship wakes as part of the sea's own foam, not as meshes laid on it:
    a Kelvin V (19.5 deg) opening astern of each transom from `half0` m
    wide, densest in the churn straight behind, fading over `length` m.
    The foam texture is world-space, so a wake stays on the water as its
    ship sails on. (Wake meshes shrink-wrapped to the ocean held copies of
    its whole surface and pushed a render past the laptop's memory.)"""
    nt, N, L = nodes(sea)
    total = N["foam_total"]
    geo = N.new("ShaderNodeNewGeometry")
    grain = N.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 0.45
    grain.inputs["Detail"].default_value = 10
    grain.inputs["Roughness"].default_value = 0.65
    L.new(geo.outputs["Position"], grain.inputs["Vector"])
    prev = total.inputs[0].links[0].from_socket
    for origin in origins:
        tc = N.new("ShaderNodeTexCoord")
        tc.object = origin
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        # Behind the transom only (x > 0), fading with distance astern.
        along = N.new("ShaderNodeMapRange")
        along.inputs["From Min"].default_value = 0.0
        along.inputs["From Max"].default_value = length
        along.inputs["To Min"].default_value = 1.0
        along.inputs["To Max"].default_value = 0.0
        L.new(sep.outputs["X"], along.inputs["Value"])
        ahead = N.new("ShaderNodeMath"); ahead.operation = "GREATER_THAN"
        L.new(sep.outputs["X"], ahead.inputs[0]); ahead.inputs[1].default_value = 0.0
        half = N.new("ShaderNodeMath"); half.operation = "MULTIPLY_ADD"
        L.new(sep.outputs["X"], half.inputs[0])
        half.inputs[1].default_value = math.tan(math.radians(19.5))
        half.inputs[2].default_value = half0
        ay = N.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"
        L.new(sep.outputs["Y"], ay.inputs[0])
        rel = N.new("ShaderNodeMath"); rel.operation = "DIVIDE"
        L.new(ay.outputs[0], rel.inputs[0]); L.new(half.outputs[0], rel.inputs[1])
        band = N.new("ShaderNodeValToRGB")
        e = band.color_ramp.elements
        e[0].position = 0.0; e[0].color = (0.9, 0.9, 0.9, 1)
        e[1].position = 1.0; e[1].color = (0, 0, 0, 1)
        for pos, v in ((0.22, 0.25), (0.35, 0.08), (0.8, 0.12), (0.9, 0.6), (0.97, 0.0)):
            el = band.color_ramp.elements.new(pos); el.color = (v, v, v, 1)
        L.new(rel.outputs[0], band.inputs[0])
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"
        L.new(band.outputs[0], k.inputs[0]); L.new(along.outputs[0], k.inputs[1])
        k2 = N.new("ShaderNodeMath"); k2.operation = "MULTIPLY"
        L.new(k.outputs[0], k2.inputs[0]); L.new(ahead.outputs[0], k2.inputs[1])
        # Break it into foam: the grain has to beat (1 - strength).
        thr = N.new("ShaderNodeMath"); thr.operation = "SUBTRACT"
        L.new(grain.outputs["Fac"], thr.inputs[0])
        omk = N.new("ShaderNodeMath"); omk.operation = "SUBTRACT"
        omk.inputs[0].default_value = 1.0
        L.new(k2.outputs[0], omk.inputs[1])
        L.new(omk.outputs[0], thr.inputs[1])
        fo = N.new("ShaderNodeMapRange")
        fo.inputs["From Min"].default_value = -0.18
        fo.inputs["From Max"].default_value = 0.0
        L.new(thr.outputs[0], fo.inputs["Value"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        L.new(prev, mx.inputs[0]); L.new(fo.outputs[0], mx.inputs[1])
        prev = mx.outputs[0]
    L.new(prev, total.inputs[0])


# ---------------------------------------------------------------- baking

def bake_ocean(film, obj, frames, folder):
    """Bake `obj`'s Ocean modifier into `folder` for the frames about to
    render, so each frame reads its waves from disk instead of recomputing
    the FFT on the CPU.

    Only for a render: save the .blend before this, unbaked, so the saved
    scene stays procedural and opens anywhere (a baked modifier points at
    cache files that would not exist on another machine). Checks one vertex
    against the live simulation so a time mismatch between the bake and the
    ships' sampled motion cannot slip by."""
    sc = bpy.context.scene
    f0, f1 = frames
    m = obj.modifiers["Ocean"]
    probe_f = (f0 + f1) // 2
    sc.frame_set(probe_f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    live = me.vertices[len(me.vertices) // 3].co.copy()
    obj.evaluated_get(dg).to_mesh_clear()
    folder.mkdir(parents=True, exist_ok=True)
    m.filepath = str(folder)
    m.frame_start, m.frame_end = f0, f1 + 1
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.ocean_bake(modifier="Ocean")
    sc.frame_set(probe_f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    baked = me.vertices[len(me.vertices) // 3].co.copy()
    obj.evaluated_get(dg).to_mesh_clear()
    err = (baked - live).length
    film.log(f"baked {obj.name} frames {f0}-{f1 + 1}; check at {probe_f}: {err:.4f} m")
    if err > 0.02:
        raise SystemExit(f"[{film.tag}] baked {obj.name} disagrees with the live ocean by {err:.3f} m; "
                         "the ships would not ride these waves. Not rendering.")

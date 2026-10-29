"""The Film context and the small Blender utilities every module uses."""

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


class Film:
    """What the helpers need to know about the film being built, passed
    explicitly instead of read from module globals.

    scale    metres per model millimetre (the pieces are modelled in mm)
    fps      frame rate; the closed-form effects turn frames into seconds
    frames   (first, last) frame of the cut
    weather  the look: a dict of sea, sky and light settings (see the scene
             script's WEATHERS for the keys)
    wind     unit Vector the wind blows toward, for waves, smoke, flags, rain
    repo     repository root, where the STLs are
    build    folder for caches (sampled sea heights, ocean bakes)
    tag      prefix for log lines

    `cache` memoises datablocks that are made once and shared (a mesh per
    STL, the puff sphere, the sail ripple), keyed by what they are."""

    def __init__(self, *, scale, fps, frames, weather, wind, repo, build, gravity=9.81, tag="film"):
        self.S = scale
        self.fps = fps
        self.f_start, self.f_end = frames
        self.W = weather
        self.wind = wind
        self.g = gravity
        self.repo = Path(repo)
        self.build = Path(build)
        self.tag = tag
        self.cache = {}

    def log(self, msg):
        print(f"[{self.tag}] {msg}", flush=True)


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def recalc_normals(me):
    """STL winding is whatever the exporter left; make every face point out
    so shading, coat and backface-dependent effects are right."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()


def import_stl(path):
    """A new object from the STL at `path`, unlinked, normals fixed."""
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = next(o for o in bpy.data.objects if o not in before)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    recalc_normals(obj.data)
    return obj


def hull_xy(base, heading, local):
    """World XY of a hull-axis point `local` (x, y metres) on a ship whose
    origin is at world XY `base`, turned to `heading` (radians)."""
    x, y = local
    return Vector((base.x + x * math.cos(heading) - y * math.sin(heading),
                   base.y + x * math.sin(heading) + y * math.cos(heading)))


def ballistic(p0, v, t, g):
    """Where a body launched from p0 at v is after t seconds (no drag)."""
    return p0 + v * t + Vector((0, 0, -0.5 * g * t * t))


# ---------------------------------------------------------------- animation

def iter_fcurves(idblock):
    """Every F-curve on `idblock`'s action. Blender 5 keeps them in layered
    actions (layers > strips > channel bags) rather than action.fcurves."""
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def linear_extrapolate(idblock):
    """Straight-line keys that run on forever: a clock keyed 0 -> 1 over one
    second (ocean time, a drifting texture) then covers any frame."""
    for fc in iter_fcurves(idblock):
        fc.extrapolation = "LINEAR"
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def constant_keys(idblock, *paths):
    """Hold each key until the next (switches and flashes, not fades), on
    every F-curve, or only those whose data path contains one of `paths`."""
    for fc in iter_fcurves(idblock):
        if not paths or any(p in fc.data_path for p in paths):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


class quick_eval:
    """Switch every modifier off while the build steps through frames just
    to read keyed transforms (where a cannon is at frame N). Otherwise each
    frame_set re-runs the ocean FFT, geometry nodes and all, a few seconds a
    frame, which made building the scene take longer than rendering it."""
    def __enter__(self):
        self.saved = [(m, m.show_viewport) for o in bpy.data.objects for m in o.modifiers]
        for m, _ in self.saved:
            m.show_viewport = False
        return self

    def __exit__(self, *exc):
        for m, v in self.saved:
            m.show_viewport = v

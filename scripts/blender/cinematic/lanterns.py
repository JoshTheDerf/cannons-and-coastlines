"""Ship lanterns: small glowing lantern pieces with a soft point light in
each, riding on a ship's rig, enough to light its own hull, canvas and the
water alongside so a ship reads at night.

How bright they burn is the weather's call (key "lanterns": 0 in daylight,
where none are built at all, a glimmer at dusk, full at night); their
colour is the ship's."""

import bmesh
import bpy
from mathutils import Vector

from .core import link
from .materials import emissive
from .ships import deck_height, set_object_material

WARM = (1.0, 0.66, 0.36)   # default lantern light: candle behind horn

# Where a ship carries its lanterns, in hull mm, as (name, x, y, height
# above the deck there, light power in W at full strength). The bow is
# hull -X. Two at the stern (the brightest, as on a flagship), one on the
# bow, one either side amidships; the masthead light is added on the
# aftmost mast (the one least likely to be shot away).
SPOTS = (
    ("stern-port", 52.0, -6.0, 6.0, 400.0),
    ("stern-starboard", 52.0, 6.0, 6.0, 400.0),
    ("bow", -50.0, 0.0, 4.0, 250.0),
    ("waist-port", 8.0, -11.0, 5.0, 200.0),
    ("waist-starboard", 8.0, 11.0, 5.0, 200.0),
)
MASTHEAD_W = 150.0


def lantern_mesh(film):
    """One small six-sided lantern (hull mm, origin at its middle), shared."""
    me = film.cache.get("lantern")
    if me is None:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=1.1, radius2=1.1, depth=2.6)
        me = film.cache["lantern"] = bpy.data.meshes.new("lantern")
        bm.to_mesh(me)
        bm.free()
    return me


def add_lanterns(film, coll, rig, color=WARM, spots=SPOTS, masthead=True):
    """Hang lanterns on `rig` (parented to its root, so they ride with the
    ship), coloured `color`, at the weather's strength. Returns them, also
    kept in rig["lanterns"] (not among the parts a deck camera hides)."""
    k = film.W.get("lanterns", 0.0)
    if not k:
        return []
    key = rig["key"]
    mat, _ = emissive(f"{key}-lantern", (*color, 1), 14.0 * k)
    places = [(name, Vector((x, y, deck_height(rig, x, y) + h)), w) for name, x, y, h, w in spots]
    if masthead and rig.get("mast_tops"):
        top = max(rig["mast_tops"], key=lambda v: v.x)   # aftmost
        places.append(("masthead", top + Vector((-1.5, 0.0, 2.0)), MASTHEAD_W))
    out = []
    for name, at, watts in places:
        o = link(bpy.data.objects.new(f"{key}-lantern-{name}", lantern_mesh(film)), coll)
        o.parent = rig["root"]
        o.location = at
        set_object_material(o, mat)
        # The glass must not shut its own light in.
        o.visible_shadow = False
        ld = bpy.data.lights.new(f"{key}-lantern-{name}", "POINT")
        ld.color = color
        ld.energy = watts * k
        ld.shadow_soft_size = 0.35          # m: a soft pool, not a pin-point
        if hasattr(ld, "use_soft_falloff"):
            ld.use_soft_falloff = True
        lo = link(bpy.data.objects.new(f"{key}-lantern-{name}-light", ld), coll)
        lo.parent = rig["root"]
        lo.location = at
        lo.scale = (1 / film.S,) * 3        # sizes in metres, not hull mm
        out += [o, lo]
    rig.setdefault("lanterns", []).extend(out)
    return out

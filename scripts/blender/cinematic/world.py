"""The world around the ships: sky, sun and lightning for each weather, and
the land (the kit's own terrain pieces blown up to landscape size, and
procedural headlands beyond).

Weather keys used here: sun (unit-ish vector toward the sun), sun_energy,
sun_angle, sun_color, mist_start, mist_depth, lightning."""

import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector, noise

from .core import constant_keys, link, linear_extrapolate
from .materials import bsdf_of, emissive, new_material, nodes
from .ships import part_object, set_object_material


# ---------------------------------------------------------------- sky

def set_mist(film, w):
    w.mist_settings.start = film.W["mist_start"]
    w.mist_settings.depth = film.W["mist_depth"]
    w.mist_settings.falloff = "LINEAR"


def build_world(film, lightning=()):
    """The sky the weather asks for (its "sky" key)."""
    kind = film.W["sky"]
    if kind == "storm":
        return sky_storm(film, lightning)
    if kind == "night":
        return sky_night(film)
    return sky_clear(film)


def sky_clear(film):
    """Physical sky, cumulus (weather "clouds", "cloud_lit", "cloud_shade"),
    and a rainbow (weather "rainbow") on the rain curtain opposite the sun.
    A low sun turns the physical sky golden by itself."""
    W, wind = film.W, film.wind
    w = bpy.data.worlds.new("Sunny")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt, N, L = nodes(w)
    bg = N["Background"]
    sun = Vector(film.W["sun"]).normalized()
    sky = N.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False          # the sun lamp is the sun; it is behind the camera
    sky.sun_elevation = math.asin(sun.z)
    # Cycles puts the sky's sun at azimuth (rotation - 90 deg).
    sky.sun_rotation = math.atan2(sun.y, sun.x) + math.pi / 2
    sky.altitude = 20
    sky.air_density = 1.0
    sky.aerosol_density = 1.2
    sky.ozone_density = 1.0
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    zc = N.new("ShaderNodeMath"); zc.operation = "MAXIMUM"; zc.inputs[1].default_value = 0.0
    L.new(sep.outputs["Z"], zc.inputs[0])

    # Cumulus: a plane projection (xy/z) so the deck recedes to the horizon.
    zs = N.new("ShaderNodeMath"); zs.operation = "ADD"; zs.inputs[1].default_value = 0.08
    L.new(zc.outputs[0], zs.inputs[0])
    cz = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L.new(zs.outputs[0], cz.inputs[i])
    proj = N.new("ShaderNodeVectorMath"); proj.operation = "DIVIDE"
    L.new(tc.outputs["Generated"], proj.inputs[0]); L.new(cz.outputs[0], proj.inputs[1])
    val = N.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0
    val.outputs[0].keyframe_insert("default_value", frame=0)
    val.outputs[0].default_value = 0.006
    val.outputs[0].keyframe_insert("default_value", frame=film.fps)
    drift = N.new("ShaderNodeVectorMath"); drift.operation = "MULTIPLY_ADD"
    L.new(val.outputs[0], drift.inputs[0])
    drift.inputs[1].default_value = (wind.x, wind.y, 0)
    L.new(proj.outputs[0], drift.inputs[2])
    cl = N.new("ShaderNodeTexNoise"); cl.noise_dimensions = "4D"
    cl.inputs["Scale"].default_value = 0.9
    cl.inputs["Detail"].default_value = 7
    cl.inputs["Roughness"].default_value = 0.58
    L.new(drift.outputs[0], cl.inputs["Vector"]); L.new(val.outputs[0], cl.inputs["W"])
    cover = N.new("ShaderNodeMapRange")
    cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = W["clouds"]
    L.new(cl.outputs["Fac"], cover.inputs["Value"])
    # Self-shadowed puffs: the denser middle of each cloud goes grey.
    shade = N.new("ShaderNodeValToRGB")
    shade.color_ramp.elements[0].position = 0.55
    shade.color_ramp.elements[0].color = (*W["cloud_lit"], 1)
    shade.color_ramp.elements[1].position = 0.8
    shade.color_ramp.elements[1].color = (*W["cloud_shade"], 1)
    L.new(cl.outputs["Fac"], shade.inputs[0])
    low = N.new("ShaderNodeMapRange")
    low.inputs["From Min"].default_value = 0.0
    low.inputs["From Max"].default_value = 0.06
    L.new(zc.outputs[0], low.inputs["Value"])
    mask = N.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
    L.new(cover.outputs[0], mask.inputs[0]); L.new(low.outputs[0], mask.inputs[1])
    withcl = N.new("ShaderNodeMix"); withcl.data_type = "RGBA"
    L.new(mask.outputs[0], withcl.inputs[0])
    L.new(sky.outputs[0], withcl.inputs[6]); L.new(shade.outputs[0], withcl.inputs[7])

    # Rainbow: 40.5-42.5 deg from the antisolar point, violet inside, red
    # outside, only above the horizon, patchy where the shower thins.
    anti = -sun
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dot.inputs[0]); dot.inputs[1].default_value = tuple(anti)
    acos = N.new("ShaderNodeMath"); acos.operation = "ARCCOSINE"
    L.new(dot.outputs["Value"], acos.inputs[0])
    band = N.new("ShaderNodeMapRange")
    band.inputs["From Min"].default_value = math.radians(39.8)
    band.inputs["From Max"].default_value = math.radians(42.9)
    L.new(acos.outputs[0], band.inputs["Value"])
    bow = N.new("ShaderNodeValToRGB")
    ce = bow.color_ramp.elements
    ce[0].position = 0.0; ce[0].color = (0, 0, 0, 1)
    ce[1].position = 1.0; ce[1].color = (0, 0, 0, 1)
    for pos, col in ((0.12, (0.20, 0.02, 0.35)), (0.3, (0.05, 0.12, 0.6)), (0.5, (0.08, 0.5, 0.12)),
                     (0.68, (0.7, 0.62, 0.05)), (0.84, (0.75, 0.12, 0.03))):
        e = ce.new(pos); e.color = (*col, 1)
    L.new(band.outputs[0], bow.inputs[0])
    patch = N.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 2.5
    patch.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Generated"], patch.inputs["Vector"])
    pm = N.new("ShaderNodeMapRange")
    pm.inputs["From Min"].default_value = 0.35
    pm.inputs["From Max"].default_value = 0.6
    pm.inputs["To Min"].default_value = 0.25
    pm.inputs["To Max"].default_value = 1.0
    L.new(patch.outputs["Fac"], pm.inputs["Value"])
    horizon = N.new("ShaderNodeMapRange")
    horizon.inputs["From Min"].default_value = 0.0
    horizon.inputs["From Max"].default_value = 0.04
    L.new(sep.outputs["Z"], horizon.inputs["Value"])
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"
    L.new(pm.outputs[0], k.inputs[0]); L.new(horizon.outputs[0], k.inputs[1])
    k2 = N.new("ShaderNodeMath"); k2.operation = "MULTIPLY"
    L.new(k.outputs[0], k2.inputs[0]); k2.inputs[1].default_value = W["rainbow"]
    add = N.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
    L.new(k2.outputs[0], add.inputs[0])
    L.new(withcl.outputs[2], add.inputs[6]); L.new(bow.outputs[0], add.inputs[7])
    L.new(add.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = W["sky_strength"]
    linear_extrapolate(w.node_tree)
    set_mist(film, w)
    return w


def sky_storm(film, lightning, glow_dir=(0.85, -0.25, 0.25)):
    """A squall sky: bright storm light low on the horizon toward
    `glow_dir` (where the sun is behind the cloud), a bruised, drifting
    cloud deck overhead, and the whole sky flashing for each (frame,
    strength) in `lightning`. Weather "sky_strength" dims or lifts it all."""
    wind, base = film.wind, film.W["sky_strength"]
    w = bpy.data.worlds.new("Storm")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt, N, L = nodes(w)
    bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    # Horizon-to-zenith gradient: a bright band of storm light low in the
    # west (behind the islands), bruised grey overhead.
    grad = N.new("ShaderNodeValToRGB")
    cr = grad.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.13, 0.145, 0.155, 1)
    cr.elements[1].position = 0.35
    cr.elements[1].color = (0.022, 0.026, 0.031, 1)
    e = cr.elements.new(0.08)
    e.color = (0.06, 0.068, 0.075, 1)
    zc = N.new("ShaderNodeMath"); zc.operation = "MAXIMUM"; zc.inputs[1].default_value = 0.0
    L.new(sep.outputs["Z"], zc.inputs[0])
    L.new(zc.outputs[0], grad.inputs[0])

    # Brighter where the sun is behind the cloud.
    sun_dir = Vector(glow_dir).normalized()
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dot.inputs[0])
    dot.inputs[1].default_value = tuple(sun_dir)
    glow = N.new("ShaderNodeMapRange")
    glow.inputs["From Min"].default_value = 0.55
    glow.inputs["From Max"].default_value = 1.0
    glow.inputs["To Max"].default_value = 1.0
    L.new(dot.outputs["Value"], glow.inputs["Value"])
    gpow = N.new("ShaderNodeMath"); gpow.operation = "POWER"; gpow.inputs[1].default_value = 2.2
    L.new(glow.outputs[0], gpow.inputs[0])

    # Cloud deck: noise on a plane projection (xy / z) so it recedes to the
    # horizon, drifting with the wind.
    zs = N.new("ShaderNodeMath"); zs.operation = "ADD"; zs.inputs[1].default_value = 0.06
    L.new(zc.outputs[0], zs.inputs[0])
    proj = N.new("ShaderNodeVectorMath"); proj.operation = "DIVIDE"
    L.new(tc.outputs["Generated"], proj.inputs[0])
    cz = N.new("ShaderNodeCombineXYZ")
    L.new(zs.outputs[0], cz.inputs[0]); L.new(zs.outputs[0], cz.inputs[1]); L.new(zs.outputs[0], cz.inputs[2])
    L.new(cz.outputs[0], proj.inputs[1])
    drift = N.new("ShaderNodeVectorMath"); drift.operation = "ADD"
    L.new(proj.outputs[0], drift.inputs[0])
    tv = N.new("ShaderNodeCombineXYZ")
    val = N.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0
    val.outputs[0].keyframe_insert("default_value", frame=0)
    val.outputs[0].default_value = 0.02
    val.outputs[0].keyframe_insert("default_value", frame=film.fps)
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; mx.inputs[1].default_value = wind.x
    my = N.new("ShaderNodeMath"); my.operation = "MULTIPLY"; my.inputs[1].default_value = wind.y
    L.new(val.outputs[0], mx.inputs[0]); L.new(val.outputs[0], my.inputs[0])
    L.new(mx.outputs[0], tv.inputs[0]); L.new(my.outputs[0], tv.inputs[1])
    L.new(tv.outputs[0], drift.inputs[1])
    cl = N.new("ShaderNodeTexNoise"); cl.noise_dimensions = "4D"
    cl.inputs["Scale"].default_value = 0.4
    cl.inputs["Detail"].default_value = 12
    cl.inputs["Roughness"].default_value = 0.62
    cl.inputs["Distortion"].default_value = 0.35
    L.new(drift.outputs[0], cl.inputs["Vector"])
    L.new(val.outputs[0], cl.inputs["W"])
    cramp = N.new("ShaderNodeValToRGB")
    cramp.color_ramp.elements[0].position = 0.45
    cramp.color_ramp.elements[0].color = (1.9, 1.9, 1.95, 1)
    cramp.color_ramp.elements[1].position = 0.6
    cramp.color_ramp.elements[1].color = (0.22, 0.24, 0.27, 1)
    L.new(cl.outputs["Fac"], cramp.inputs[0])
    sky = N.new("ShaderNodeMix"); sky.data_type = "RGBA"; sky.blend_type = "MULTIPLY"
    sky.inputs[0].default_value = 1.0
    L.new(grad.outputs[0], sky.inputs[6]); L.new(cramp.outputs[0], sky.inputs[7])
    lit = N.new("ShaderNodeMix"); lit.data_type = "RGBA"; lit.blend_type = "ADD"
    L.new(gpow.outputs[0], lit.inputs[0])
    L.new(sky.outputs[2], lit.inputs[6])
    lit.inputs[7].default_value = (0.20, 0.22, 0.25, 1)
    L.new(lit.outputs[2], bg.inputs["Color"])
    # Lightning: the whole sky flashes.
    bg.inputs["Strength"].default_value = base
    bg.inputs["Strength"].keyframe_insert("default_value", frame=film.f_start)
    for f, k in lightning:
        for ff, kk in ((f - 1, 1.0), (f, 1.0 + 7.0 * k), (f + 1, 1.0 + 2.0 * k), (f + 2, 1.0)):
            bg.inputs["Strength"].default_value = kk * base
            bg.inputs["Strength"].keyframe_insert("default_value", frame=ff)
    linear_extrapolate(w.node_tree)
    constant_keys(w.node_tree, "Strength", "inputs[1]")
    set_mist(film, w)
    return w


def sky_night(film):
    """Moonlit night: deep blue deepening to near-black overhead, a pale
    glow around the moon (weather "sun" points at it; the sun lamp is the
    moonlight), and stars (weather "stars", 0 for none) fading out toward
    the horizon haze."""
    W = film.W
    w = bpy.data.worlds.new("Night")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt, N, L = nodes(w)
    bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    zc = N.new("ShaderNodeMath"); zc.operation = "MAXIMUM"; zc.inputs[1].default_value = 0.0
    L.new(sep.outputs["Z"], zc.inputs[0])
    grad = N.new("ShaderNodeValToRGB")
    cr = grad.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*W["sky_horizon"], 1)
    cr.elements[1].position = 0.5
    cr.elements[1].color = (*W["sky_zenith"], 1)
    L.new(zc.outputs[0], grad.inputs[0])
    # Moon glow: a soft halo, brighter close in.
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dot.inputs[0])
    dot.inputs[1].default_value = tuple(Vector(W["sun"]).normalized())
    halo = N.new("ShaderNodeMapRange")
    halo.inputs["From Min"].default_value = 0.9
    halo.inputs["From Max"].default_value = 1.0
    L.new(dot.outputs["Value"], halo.inputs["Value"])
    hp = N.new("ShaderNodeMath"); hp.operation = "POWER"; hp.inputs[1].default_value = 4.0
    L.new(halo.outputs[0], hp.inputs[0])
    glow = N.new("ShaderNodeMix"); glow.data_type = "RGBA"; glow.blend_type = "ADD"
    L.new(hp.outputs[0], glow.inputs[0])
    L.new(grad.outputs[0], glow.inputs[6])
    glow.inputs[7].default_value = (0.25, 0.3, 0.42, 1)
    # Stars: the nearest-cell distance of a fine Voronoi on the view
    # direction; only the few directions very close to a cell point light.
    vor = N.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 420.0
    L.new(tc.outputs["Generated"], vor.inputs["Vector"])
    pin = N.new("ShaderNodeMapRange")
    pin.inputs["From Min"].default_value = 0.06
    pin.inputs["From Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], pin.inputs["Value"])
    tw = N.new("ShaderNodeMath"); tw.operation = "MULTIPLY"
    L.new(pin.outputs[0], tw.inputs[0]); L.new(vor.outputs["Color"], tw.inputs[1])   # uneven brightness
    up = N.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value = 0.05
    up.inputs["From Max"].default_value = 0.3
    L.new(zc.outputs[0], up.inputs["Value"])
    st = N.new("ShaderNodeMath"); st.operation = "MULTIPLY"
    L.new(tw.outputs[0], st.inputs[0]); L.new(up.outputs[0], st.inputs[1])
    sk = N.new("ShaderNodeMath"); sk.operation = "MULTIPLY"
    L.new(st.outputs[0], sk.inputs[0]); sk.inputs[1].default_value = W["stars"]
    stars = N.new("ShaderNodeMix"); stars.data_type = "RGBA"; stars.blend_type = "ADD"
    L.new(sk.outputs[0], stars.inputs[0])
    L.new(glow.outputs[2], stars.inputs[6])
    stars.inputs[7].default_value = (1.0, 1.0, 1.0, 1)
    L.new(stars.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = W["sky_strength"]
    set_mist(film, w)
    return w


# ---------------------------------------------------------------- lights

def build_lights(film, coll, lightning=(), strike_dir=(0.6, -0.3, 0.65)):
    """The sun lamp for the weather and, when it has lightning, a hard
    white flash from `strike_dir` for each (frame, strength)."""
    W = film.W
    sd = bpy.data.lights.new("Sun", "SUN")
    sd.energy = W["sun_energy"]
    sd.angle = math.radians(W["sun_angle"])
    sd.color = W["sun_color"]
    so = link(bpy.data.objects.new("Sun", sd), coll)
    # A sun lamp shines down its -Z, so its +Z points at the sun.
    so.rotation_euler = Vector(W["sun"]).normalized().to_track_quat("Z", "Y").to_euler()
    if not W["lightning"]:
        return
    ld = bpy.data.lights.new("Lightning", "SUN")
    ld.angle = math.radians(2)
    ld.color = (0.8, 0.85, 1.0)
    lo = link(bpy.data.objects.new("Lightning", ld), coll)
    lo.rotation_euler = Vector(strike_dir).normalized().to_track_quat("Z", "Y").to_euler()
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=film.f_start)
    for f, k in lightning:
        for ff, kk in ((f - 1, 0.0), (f, 14.0 * k), (f + 1, 4.0 * k), (f + 2, 0.0)):
            ld.energy = kk
            ld.keyframe_insert("energy", frame=ff)
    constant_keys(ld)


def lightning_bolt(film, coll, strikes, top=(1500, -1300, 900)):
    """A forked bolt from `top` down to the sea, glowing only on each
    (frame, strength) in `strikes`."""
    rnd = random.Random(8)
    pts = [Vector(top)]
    while pts[-1].z > 0:
        p = pts[-1]
        pts.append(p + Vector((rnd.gauss(0, 35), rnd.gauss(0, 35), -rnd.uniform(40, 90))))
    cu = bpy.data.curves.new("bolt", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 2.5
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    # Two forks.
    for start in (5, 9):
        q = [pts[start]]
        for _ in range(5):
            q.append(q[-1] + Vector((rnd.gauss(30, 30), rnd.gauss(0, 30), -rnd.uniform(30, 70))))
        s2 = cu.splines.new("POLY")
        s2.points.add(len(q) - 1)
        for i, p in enumerate(q):
            s2.points[i].co = (*p, 1)
    o = link(bpy.data.objects.new("Lightning Bolt", cu), coll)
    m, em = emissive("bolt", (0.75, 0.82, 1.0, 1), 0.0)
    cu.materials.append(m)
    em.inputs["Strength"].keyframe_insert("default_value", frame=film.f_start)
    for f, k in strikes:
        for ff, kk in ((f - 1, 0.0), (f, 400.0 * k), (f + 1, 60 * k), (f + 2, 0.0)):
            em.inputs["Strength"].default_value = kk
            em.inputs["Strength"].keyframe_insert("default_value", frame=ff)
    constant_keys(m.node_tree)
    o.visible_shadow = False
    return o


# ---------------------------------------------------------------- land

def terrain_material(name, base, rough=0.8, wet_line=True):
    """Noise-mottled ground in shades of `base`, with (wet_line) a dark,
    glossy wet band just above the water."""
    m = new_material(name)
    nt, N, L = nodes(m)
    b = bsdf_of(m)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.08
    nz.inputs["Detail"].default_value = 10
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    r, g, bb, _ = base
    ramp.color_ramp.elements[0].color = (r * 0.55, g * 0.55, bb * 0.55, 1)
    ramp.color_ramp.elements[1].color = (min(1, r * 1.3), min(1, g * 1.3), min(1, bb * 1.3), 1)
    L.new(nz.outputs["Fac"], ramp.inputs[0])
    col = ramp.outputs[0]
    if wet_line:
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        band = N.new("ShaderNodeMapRange")
        band.inputs["From Min"].default_value = 2.5
        band.inputs["From Max"].default_value = 0.5
        L.new(sep.outputs["Z"], band.inputs["Value"])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        L.new(band.outputs[0], mix.inputs[0])
        L.new(col, mix.inputs[6])
        mix.inputs[7].default_value = (0.35, 0.35, 0.33, 1)
        col = mix.outputs[2]
        rr = N.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value = rough
        rr.inputs["To Max"].default_value = 0.25
        L.new(band.outputs[0], rr.inputs["Value"])
        L.new(rr.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    L.new(col, b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    nz2 = N.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 1.5
    nz2.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    L.new(nz2.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def place_piece(film, coll, stl, name, mat, at, rot_z, scale, sink=0.0):
    """One of the kit's terrain STLs, stood with the middle of its base at
    `at` (world m), turned rot_z degrees, scaled `scale` metres per mm and
    sunk `sink` m into the sea."""
    o = part_object(film, name, stl, smooth=40)
    link(o, coll)
    me = o.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    anchor = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(v.co.z for v in me.vertices))
    o.matrix_world = (Matrix.Translation(Vector(at) + Vector((0, 0, -sink)))
                      @ Matrix.Rotation(math.radians(rot_z), 4, "Z")
                      @ Matrix.Scale(scale, 4)
                      @ Matrix.Translation(-Vector(anchor)))
    set_object_material(o, mat)
    return o


def backdrop_island(coll, name, center, radius, height, seed, mat):
    """Distant headland: a noise heightfield under a soft radial mask, so it
    rises out of the sea with a ragged ridge line."""
    n = 120
    bm = bmesh.new()
    verts = []
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            u, v = i / n * 2 - 1, j / n * 2 - 1
            r = math.hypot(u * 1.0, v * 1.9)
            mask = max(0.0, 1 - r) ** 1.3
            p = Vector((u * 2.2, v * 1.2, 0)) + off
            h = 0.55 + 0.45 * noise.fractal(p, 0.55, 2.1, 6)
            ridge = 1 - abs(noise.noise(p * 1.7 + Vector((5, 1, 0))))
            z = height * mask * (h * 0.75 + ridge * 0.35)
            row.append(bm.verts.new((center.x + u * radius, center.y + v * radius * 0.55, z - height * 0.04)))
        verts.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    o = link(bpy.data.objects.new(name, me), coll)
    me.materials.append(mat)
    return o

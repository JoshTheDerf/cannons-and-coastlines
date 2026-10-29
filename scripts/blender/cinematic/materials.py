"""Node helpers and materials: FDM plastic, the kit's filament palette, the
toy-box sea, glowing and volume shaders."""

import bpy

from .core import linear_extrapolate


# ---------------------------------------------------------------- node helpers

def nodes(mat_or_tree):
    """(tree, nodes, links) of a material, world or node group."""
    nt = mat_or_tree.node_tree if hasattr(mat_or_tree, "node_tree") else mat_or_tree
    return nt, nt.nodes, nt.links


def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def bsdf_of(m):
    return m.node_tree.nodes["Principled BSDF"]


def setin(node, name, value):
    """Set an input if this Blender's node has it (Principled inputs come
    and go between versions)."""
    if name in node.inputs:
        node.inputs[name].default_value = value


def gn_group(name):
    """A new geometry-nodes group with one geometry in and one out.
    Returns (group, nodes, links, group input, group output)."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    return ng, N, L, gi, go


# ---------------------------------------------------------------- plastic

def plastic(film, name, color, rough=0.45, layers=True, metallic=0.0, translucent=0.0,
            sss=0.0):
    """FDM-printed PLA.

    What makes a print read as plastic rather than painted metal:
      - a dielectric with a satin finish: IOR 1.5, roughness ~0.45, no
        clear coat (a storm adds only a faint water film, weather "wet");
      - layer lines as real beads, not a sawtooth: each 0.2 mm layer is a
        rounded ridge (1 - (2t - 1)^2), and the valleys between beads are
        rougher than their crowns;
      - anisotropic highlights running along the layers (the beads act like
        brushed grooves), so a highlight streaks around the part instead of
        pooling into a hotspot;
      - light filament is a little translucent (subsurface), which is why a
        white print glows at thin edges and never looks like enamel.
    The parts are modelled in mm, so object-space Z is print height in mm.
    Every filament gets some subsurface; even black PLA scatters a little,
    and without it dark parts read as painted metal. Metal-free: the kit's
    cannon is black PLA too."""
    S = film.S
    m = new_material(name)
    nt, N, L = nodes(m)
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = color
    b.inputs["Metallic"].default_value = metallic
    b.inputs["IOR"].default_value = 1.5
    setin(b, "Specular IOR Level", 0.5)
    setin(b, "Coat Weight", film.W.get("wet", 0.0))
    setin(b, "Coat Roughness", 0.15)
    setin(b, "Sheen Weight", 0.0)
    if sss:
        setin(b, "Subsurface Weight", sss)
        # Neutral scatter: a warm radius turns black filament brown in sun.
        setin(b, "Subsurface Radius", (1.0, 0.95, 0.9))
        setin(b, "Subsurface Scale", 1.2 * S)   # ~1 mm of light travel in the filament
    if layers:
        tc = N.new("ShaderNodeTexCoord")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 5.0
        L.new(sep.outputs["Z"], mul.inputs[0])
        fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"
        L.new(mul.outputs[0], fr.inputs[0])
        cen = N.new("ShaderNodeMath"); cen.operation = "MULTIPLY_ADD"
        cen.inputs[1].default_value = 2.0; cen.inputs[2].default_value = -1.0
        L.new(fr.outputs[0], cen.inputs[0])
        sq = N.new("ShaderNodeMath"); sq.operation = "MULTIPLY"
        L.new(cen.outputs[0], sq.inputs[0]); L.new(cen.outputs[0], sq.inputs[1])
        bead = N.new("ShaderNodeMath"); bead.operation = "SUBTRACT"
        bead.inputs[0].default_value = 1.0
        L.new(sq.outputs[0], bead.inputs[1])
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.05 * S   # bead height ~0.05 mm
        L.new(bead.outputs[0], bump.inputs["Height"])
        # Faint surface grain so large flat faces are not mirror-even.
        grain = N.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 1.5
        grain.inputs["Detail"].default_value = 6
        L.new(tc.outputs["Object"], grain.inputs["Vector"])
        gb = N.new("ShaderNodeBump")
        gb.inputs["Strength"].default_value = 0.06
        L.new(grain.outputs["Fac"], gb.inputs["Height"])
        L.new(bump.outputs["Normal"], gb.inputs["Normal"])
        L.new(gb.outputs["Normal"], b.inputs["Normal"])
        rr = N.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value = rough + 0.12
        rr.inputs["To Max"].default_value = rough - 0.05
        L.new(bead.outputs[0], rr.inputs["Value"])
        # Highlights stretch along the layers: tangent circles the print's
        # vertical axis.
        tan = N.new("ShaderNodeTangent")
        tan.direction_type = "RADIAL"
        tan.axis = "Z"
        setin(b, "Anisotropic", 0.45)
        if "Tangent" in b.inputs:
            L.new(tan.outputs["Tangent"], b.inputs["Tangent"])
        L.new(rr.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    if translucent:
        out = N["Material Output"]
        tr = N.new("ShaderNodeBsdfTranslucent")
        tr.inputs["Color"].default_value = color
        mix = N.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = translucent
        L.new(b.outputs[0], mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
    return m


def queens_livery(film):
    """The Queen's Fleet hull as a painted man-o'-war, since blue-grey
    filament vanished against the sea: light wood planking with a faint
    grain along the length and a navy strake along the side between gold
    wale lines. Bands are by hull height in mm (object space), measured off
    the hull: waterline 7, sides up to a rail at ~15-21."""
    m = plastic(film, "Queen's Hull", (0.36, 0.2, 0.09, 1), rough=0.45, sss=0.12)
    nt, N, L = nodes(m)
    b = bsdf_of(m)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    nsep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Normal"], nsep.inputs[0])

    def cmp(sock, op, v):
        c = N.new("ShaderNodeMath"); c.operation = op
        L.new(sock, c.inputs[0]); c.inputs[1].default_value = v
        return c.outputs[0]

    def mul(*socks):
        out = socks[0]
        for sk in socks[1:]:
            n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY"
            L.new(out, n.inputs[0]); L.new(sk, n.inputs[1])
            out = n.outputs[0]
        return out

    def add(a, b_):
        n = N.new("ShaderNodeMath"); n.operation = "ADD"; n.use_clamp = True
        L.new(a, n.inputs[0]); L.new(b_, n.inputs[1])
        return n.outputs[0]

    z = sep.outputs["Z"]
    band = lambda lo, hi: mul(cmp(z, "GREATER_THAN", lo), cmp(z, "LESS_THAN", hi))
    side = cmp(nsep.outputs["Z"], "LESS_THAN", 0.6)   # hull sides, not deck or rail tops
    # Just the one painted strake along the side, between gold lines. (A
    # blue rail cap and gilded stern castle only half covered the carving,
    # which read as a mess.)
    blue = mul(band(9.7, 13.1), side)
    gold = mul(add(band(9.1, 9.7), band(13.1, 13.6)), side)

    # Planking: light wood with a grain stretched along the hull.
    grain_v = N.new("ShaderNodeVectorMath"); grain_v.operation = "MULTIPLY"
    L.new(tc.outputs["Object"], grain_v.inputs[0]); grain_v.inputs[1].default_value = (0.08, 1.2, 1.2)
    grain = N.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.0
    grain.inputs["Detail"].default_value = 4
    L.new(grain_v.outputs[0], grain.inputs["Vector"])
    wood = N.new("ShaderNodeValToRGB")
    wood.color_ramp.elements[0].color = (0.27, 0.14, 0.06, 1)
    wood.color_ramp.elements[1].color = (0.40, 0.23, 0.10, 1)
    L.new(grain.outputs["Fac"], wood.inputs[0])
    c1 = N.new("ShaderNodeMix"); c1.data_type = "RGBA"
    L.new(blue, c1.inputs[0]); L.new(wood.outputs[0], c1.inputs[6])
    c1.inputs[7].default_value = (0.075, 0.075, 0.09, 1)   # weathered slate, near the wood
    c2 = N.new("ShaderNodeMix"); c2.data_type = "RGBA"
    L.new(gold, c2.inputs[0]); L.new(c1.outputs[2], c2.inputs[6])
    c2.inputs[7].default_value = (1.0, 0.56, 0.13, 1)
    L.new(c2.outputs[2], b.inputs["Base Color"])
    met = N.new("ShaderNodeMath"); met.operation = "MULTIPLY"
    L.new(gold, met.inputs[0]); met.inputs[1].default_value = 0.7
    L.new(met.outputs[0], b.inputs["Metallic"])
    return m


def kit_materials(film):
    """The kit's filaments, keyed by the colour names ship-assemblies.json
    uses, plus the few looks the films need beyond them."""
    M = {}
    # Hull and fitting colours are the kit's filaments. The Corsair's black is
    # lifted a touch: under an overcast sky pure filament black is a hole.
    M["black-hull"] = plastic(film, "Corsair Hull", (0.035, 0.035, 0.038, 1), rough=0.42, sss=0.03)
    M["black"] = plastic(film, "Black PLA", (0.028, 0.028, 0.03, 1), rough=0.42, sss=0.03)
    M["black-sail"] = plastic(film, "Corsair Sail", (0.03, 0.03, 0.032, 1), rough=0.55,
                              layers=False, translucent=0.08, sss=0.03)
    M["blue-grey"] = queens_livery(film)   # the Queen's Fleet hull (kit colour key "blue-grey")
    M["white"] = plastic(film, "Sail White", (0.86, 0.84, 0.80, 1), rough=0.55,
                         layers=False, translucent=0.3, sss=0.3)
    M["wood"] = plastic(film, "Wood PLA", (0.30, 0.17, 0.08, 1), rough=0.5, sss=0.15)
    # The Queen's Fleet's masts: a dark walnut brown, deeper than the crates.
    M["mast-wood"] = plastic(film, "Mast Wood PLA", (0.075, 0.035, 0.015, 1), rough=0.48, sss=0.1)
    M["gunmetal"] = plastic(film, "Cannon", (0.03, 0.03, 0.03, 1), rough=0.4, sss=0.03)
    M["grey"] = plastic(film, "Grey PLA", (0.45, 0.45, 0.45, 1), sss=0.2)
    M["neon-green"] = plastic(film, "Cannonball", (0.22, 0.58, 0.10, 1), rough=0.42, sss=0.25)
    # Silk gold PLA: the one genuinely shiny filament, metallic-looking and
    # with strong layer lines.
    M["gold"] = plastic(film, "Coin Gold", (1.0, 0.56, 0.13, 1), rough=0.28, metallic=0.7)
    return M


# ---------------------------------------------------------------- other looks

def emissive(name, color, strength):
    """A pure emission material; returns it and its Emission node (to key)."""
    m = new_material(name)
    nt, N, L = nodes(m)
    N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    L.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    return m, em


def spray_material():
    m = new_material("Spray")
    b = bsdf_of(m)
    # Clear water, not white: droplets glint and refract; they only read as
    # white where many overlap.
    b.inputs["Base Color"].default_value = (0.8, 0.9, 0.9, 1)
    b.inputs["Roughness"].default_value = 0.08
    setin(b, "Transmission Weight", 0.9)
    b.inputs["IOR"].default_value = 1.33
    setin(b, "Subsurface Weight", 0.1)
    return m


def volume_material(name, color, density_k, emission=None, noise_scale=2.4, edge=(0.35, 0.68),
                    detail=6.0):
    """A soft noise-shaped volume whose strength is driven per object by
    the object's colour (keyframed), so every puff can share one material:
    red scales density, green scales emission. `emission` is (mid flame
    colour, strength) for fire."""
    m = new_material(name)
    nt, N, L = nodes(m)
    N.remove(N["Principled BSDF"])
    vol = N.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = color
    vol.inputs["Anisotropy"].default_value = 0.35
    oi = N.new("ShaderNodeObjectInfo")
    sepc = N.new("ShaderNodeSeparateColor")
    L.new(oi.outputs["Color"], sepc.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = noise_scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    L.new(tc.outputs["Object"], ln.inputs[0])
    fall = N.new("ShaderNodeMapRange")
    fall.inputs["From Min"].default_value = 1.0
    fall.inputs["From Max"].default_value = 0.25
    L.new(ln.outputs["Value"], fall.inputs["Value"])
    shape = N.new("ShaderNodeMapRange")
    shape.inputs["From Min"].default_value = edge[0]
    shape.inputs["From Max"].default_value = edge[1]
    L.new(nz.outputs["Fac"], shape.inputs["Value"])
    body = N.new("ShaderNodeMath"); body.operation = "MULTIPLY"
    L.new(fall.outputs[0], body.inputs[0]); L.new(shape.outputs[0], body.inputs[1])
    dens = N.new("ShaderNodeMath"); dens.operation = "MULTIPLY"
    L.new(body.outputs[0], dens.inputs[0]); L.new(sepc.outputs["Red"], dens.inputs[1])
    dk = N.new("ShaderNodeMath"); dk.operation = "MULTIPLY"; dk.inputs[1].default_value = density_k
    L.new(dens.outputs[0], dk.inputs[0])
    L.new(dk.outputs[0], vol.inputs["Density"])
    if emission:
        # Flame colour by heat: white-yellow in the dense core, through
        # orange, to a deep red at the ragged edges.
        heat = N.new("ShaderNodeValToRGB")
        he = heat.color_ramp.elements
        he[0].position = 0.0; he[0].color = (0.6, 0.04, 0.005, 1)
        he[1].position = 1.0; he[1].color = (1.0, 0.9, 0.6, 1)
        e = heat.color_ramp.elements.new(0.45); e.color = emission[0]
        L.new(body.outputs[0], heat.inputs[0])
        L.new(heat.outputs[0], vol.inputs["Emission Color"])
        es = N.new("ShaderNodeMath"); es.operation = "MULTIPLY"
        L.new(body.outputs[0], es.inputs[0]); L.new(sepc.outputs["Green"], es.inputs[1])
        ek = N.new("ShaderNodeMath"); ek.operation = "MULTIPLY"; ek.inputs[1].default_value = emission[1]
        L.new(es.outputs[0], ek.inputs[0])
        L.new(ek.outputs[0], vol.inputs["Emission Strength"])
    L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])
    return m


# ---------------------------------------------------------------- sea

def sea_material(film):
    """Toy-box sea: moulded plastic rather than real water. Dark green-teal
    from trough to crest, a satin (not glassy) finish, a little subsurface
    glow in the crests, hard-edged painted-on foam, wind ripples and (weather
    "rain_rings") the rings of rain drops.

    Every foam source (whitecaps here, ship wakes added by
    ocean.add_wakes) is MAXed into the node named "foam_total"."""
    W = film.W
    m = new_material("Sea")
    nt, N, L = nodes(m)
    b = bsdf_of(m)
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["IOR"].default_value = 1.45
    setin(b, "Specular IOR Level", 0.35)
    setin(b, "Coat Weight", 0.15)
    setin(b, "Coat Roughness", 0.2)
    setin(b, "Subsurface Weight", 0.15)
    setin(b, "Subsurface Radius", (0.3, 1.0, 0.9))
    setin(b, "Subsurface Scale", 0.4)
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    crest = N.new("ShaderNodeMapRange")
    crest.interpolation_type = "SMOOTHSTEP"
    crest.inputs["From Min"].default_value = -0.4
    crest.inputs["From Max"].default_value = 1.0
    L.new(sep.outputs["Z"], crest.inputs["Value"])
    body = N.new("ShaderNodeMix"); body.data_type = "RGBA"
    body.inputs[6].default_value = W["sea_deep"]
    body.inputs[7].default_value = W["sea_crest"]
    L.new(crest.outputs[0], body.inputs[0])

    foam = N.new("ShaderNodeAttribute"); foam.attribute_name = "foam"
    tc = N.new("ShaderNodeTexCoord")
    fn = N.new("ShaderNodeTexNoise")
    fn.inputs["Scale"].default_value = 0.35
    fn.inputs["Detail"].default_value = 8
    fn.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], fn.inputs["Vector"])
    fmul = N.new("ShaderNodeMath"); fmul.operation = "MULTIPLY"
    L.new(foam.outputs["Fac"], fmul.inputs[0])
    L.new(fn.outputs["Fac"], fmul.inputs[1])
    framp = N.new("ShaderNodeValToRGB")
    framp.color_ramp.elements[0].position = 0.36
    framp.color_ramp.elements[1].position = 0.40
    L.new(fmul.outputs[0], framp.inputs[0])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    foam_total = N.new("ShaderNodeMath"); foam_total.operation = "MAXIMUM"
    foam_total.name = "foam_total"
    L.new(framp.outputs[0], foam_total.inputs[0])
    foam_total.inputs[1].default_value = 0.0
    L.new(foam_total.outputs[0], col.inputs[0])
    L.new(body.outputs[2], col.inputs[6])
    col.inputs[7].default_value = (0.85, 0.9, 0.9, 1)
    L.new(col.outputs[2], b.inputs["Base Color"])
    rough = N.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.3
    rough.inputs["To Max"].default_value = 0.55
    L.new(foam_total.outputs[0], rough.inputs["Value"])
    L.new(rough.outputs[0], b.inputs["Roughness"])

    # Rain on the water: small wind ripples plus rings from drops, moving.
    ripple = N.new("ShaderNodeTexNoise"); ripple.noise_dimensions = "4D"
    ripple.inputs["Scale"].default_value = 3.0
    ripple.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], ripple.inputs["Vector"])
    t = N.new("ShaderNodeValue")
    t.outputs[0].default_value = 0.0
    t.outputs[0].keyframe_insert("default_value", frame=0)
    t.outputs[0].default_value = 1.5
    t.outputs[0].keyframe_insert("default_value", frame=film.fps)
    L.new(t.outputs[0], ripple.inputs["W"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.voronoi_dimensions = "4D"
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1.2
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    t2 = N.new("ShaderNodeValue")
    t2.outputs[0].default_value = 0.0
    t2.outputs[0].keyframe_insert("default_value", frame=0)
    t2.outputs[0].default_value = 4.0
    t2.outputs[0].keyframe_insert("default_value", frame=film.fps)
    L.new(t2.outputs[0], vor.inputs["W"])
    ring = N.new("ShaderNodeMath"); ring.operation = "SINE"
    rmul = N.new("ShaderNodeMath"); rmul.operation = "MULTIPLY"; rmul.inputs[1].default_value = 40.0
    L.new(vor.outputs["Distance"], rmul.inputs[0])
    L.new(rmul.outputs[0], ring.inputs[0])
    fade = N.new("ShaderNodeMath"); fade.operation = "MULTIPLY"
    inv = N.new("ShaderNodeMapRange")
    inv.inputs["From Min"].default_value = 0.0
    inv.inputs["From Max"].default_value = 0.25
    inv.inputs["To Min"].default_value = 1.0
    inv.inputs["To Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], inv.inputs["Value"])
    L.new(ring.outputs[0], fade.inputs[0])
    L.new(inv.outputs[0], fade.inputs[1])
    add = N.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.4 * W["rain_rings"]   # drop rings only where it rains
    L.new(fade.outputs[0], add.inputs[0])
    L.new(ripple.outputs["Fac"], add.inputs[2])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.03
    L.new(add.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    linear_extrapolate(m.node_tree)
    return m

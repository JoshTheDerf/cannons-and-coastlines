"""Cameras that stand on a ship's deck, and cutting between them."""

import bpy

from .core import constant_keys, iter_fcurves, link
from .ships import deck_height


def deck_camera(film, coll, name, rig, other, lens, eye, aim_height=50.0):
    """A camera standing on `rig`'s deck and riding its motion, kept level
    and aimed at the `other` ship, with a little hand-held float.

    `eye` is (x, y, height above the deck there) in hull mm. The pieces are
    game pieces, not scale models, so a "man's" eye height puts the camera
    behind the gun; pick the eye for the frame, not for realism.
    `aim_height` is the aim point's height on the other ship (hull mm):
    halfway up its rig keeps the waterline and the flags at the mastheads
    (~100 mm) both in frame."""
    S = film.S
    x, y, h = eye
    z = deck_height(rig, x, y) + h
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_start = 0.1
    cd.clip_end = 20000
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 5.6
    cam = link(bpy.data.objects.new(name, cd), coll)
    cam.parent = rig["root"]
    cam.location = (x, y, z)
    cam.scale = (1 / S, 1 / S, 1 / S)   # cancel the model scale of the parent
    target = link(bpy.data.objects.new(f"{name} Target", None), coll)
    target.parent = other["root"]
    target.location = (0, 0, aim_height)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    cd.dof.focus_object = target
    # Hand-held: noise on the aim point (in the target ship's mm).
    for f in (film.f_start, film.f_end):
        target.keyframe_insert("location", frame=f)
    for fc in iter_fcurves(target):
        md = fc.modifiers.new("NOISE")
        md.scale = 30
        md.strength = (1.2, 1.2, 0.8)[fc.array_index] / S * 0.25
        md.phase = fc.array_index * 11 + len(name)
    return cam


def hide_rig_from_camera(film, rig, f_on, f_off):
    """A deck camera stands among its own ship's rig: the canvas would fill
    half the frame and a mast close by reads as a dark bar at the edge.
    Hide that ship's sails, masts and flags from the camera (only) from
    f_on until f_off, its shot: they still cast shadows, and the other
    shots show them."""
    for o in rig.get("sails", []) + rig.get("masts", []) + rig.get("flags", []):
        for f, vis in ((film.f_start, True), (f_on, False), (f_off, True)):
            if f > film.f_end:
                continue
            o.visible_camera = vis
            o.keyframe_insert("visible_camera", frame=f)
        constant_keys(o)


def cut_to(scene, label, frame, cam):
    """Switch the render camera to `cam` at `frame` (a camera-bound
    timeline marker, which renders pick up frame by frame)."""
    scene.timeline_markers.new(label, frame=frame).camera = cam

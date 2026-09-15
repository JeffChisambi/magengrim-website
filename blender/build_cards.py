# -*- coding: utf-8 -*-
"""Magengrim — KwathuPay card film for the laptop screen (EEVEE Next / Blender 5.x).

Ten seconds, five shots, cut like a card launch spot: a fanned stack, cards
tumbling through slatted daylight, a whiteout that resolves on one card
flexing, a macro of the chip, and the logo under a passing light. The film
opens and closes in white so it loops on a dissolve.

usage:
  blender -b -P build_cards.py -- still <frame> <out.png>   one test frame
  blender -b -P build_cards.py -- anim  <out_dir> [s e]     sequence (resumable)
"""
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "magengrim_cards.blend")
LOGO_SVG = r"C:\Users\nick\Downloads\logo.svg"
FPS, F_END = 30, 300
random.seed(7)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if argv else "still"


def lin(hexstr):
    """sRGB hex -> linear RGB tuple."""
    h = hexstr.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def setp(o, n, v):
    try:
        setattr(o, n, v)
        return True
    except Exception:
        return False


# brand
INK, INDIGO, PURPLE, LILAC = lin('0d0b1a'), lin('3d1f8e'), tuple(c * 0.7 for c in lin('673de6')), lin('9a7cf5')
PERI, PALE = lin('9EACE5'), lin('B8C7FA')          # the logo's two colours
WHITE = (0.86, 0.86, 0.88)
GOLD = (0.95, 0.66, 0.24)

# ============================================================ 0. clean slate
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights,
          bpy.data.cameras, bpy.data.node_groups, bpy.data.collections, bpy.data.worlds):
    for d in list(c):
        try:
            c.remove(d)
        except Exception:
            pass
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, F_END
sc.render.fps, sc.render.fps_base = FPS, 1.0

# warm, bright daylight world: the reference lives in an overexposed studio
sc.world = bpy.data.worlds.new("W")
sc.world.use_nodes = True
wn = sc.world.node_tree.nodes
wn["Background"].inputs["Color"].default_value = (1.0, 0.93, 0.84, 1.0)
wn["Background"].inputs["Strength"].default_value = 0.55

ROOT = bpy.data.collections.new("Cards")
sc.collection.children.link(ROOT)


def link(o, coll=ROOT):
    coll.objects.link(o)
    return o


# ============================================================ 1. materials
def mat_plastic(name, rgb, rough=0.32, sheen_tint=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.6
    p.inputs["Coat Roughness"].default_value = 0.08
    # thin-film tint in the coat: a glancing lilac→cyan sheen like the reference's
    # "holographic" laminate, invisible face-on
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].color = (*(sheen_tint or (0.75, 0.62, 1.0)), 1)
    ramp.color_ramp.elements[1].position = 1.0
    nt.links.new(lw.outputs["Fresnel"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Coat Tint"])
    # a whisper of surface grain so highlights don't read as CG-clean
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 900.0
    tex.inputs["Detail"].default_value = 2.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def mat_metal(name, rgb, rough=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = rough
    return m


def mat_flat(name, rgb, rough=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.3
    return m


def mat_emit(name, rgb, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


M_GOLD = mat_metal("Gold", GOLD, 0.28)
M_BACK = mat_flat("Backdrop", (0.92, 0.80, 0.64), 0.6)

# ============================================================ 2. geometry
def rounded_rect(name, w, h, r, segs=10, cuts_x=0):
    """A filled rounded rectangle in XY, centred; optional bisects along X for bending."""
    bm = bmesh.new()
    pts = []
    cx, cy = w / 2 - r, h / 2 - r
    corners = [(cx, cy, 0), (-cx, cy, math.pi / 2), (-cx, -cy, math.pi), (cx, -cy, 3 * math.pi / 2)]
    for ox, oy, a0 in corners:
        for i in range(segs + 1):
            a = a0 + (math.pi / 2) * i / segs
            pts.append(bm.verts.new((ox + r * math.cos(a), oy + r * math.sin(a), 0)))
    bm.faces.new(pts)
    for i in range(1, cuts_x):
        x = -w / 2 + w * i / cuts_x
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                               plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def solid(o, thick, bevel):
    s = o.modifiers.new("Solid", 'SOLIDIFY')
    s.thickness = thick
    s.offset = 0
    s.use_even_offset = True
    b = o.modifiers.new("Bevel", 'BEVEL')
    b.width = bevel
    b.segments = 3
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(40)
    o.data.shade_smooth()
    return o


# --- the logo: imported once, split by colour, turned into two thin meshes
def import_logo():
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=LOGO_SVG)
    new = [o for o in bpy.data.objects if o not in before]
    keep = {}
    for o in new:
        mn = o.data.materials[0].name if o.data.materials else ""
        if mn == "SVGMat":                       # the invisible yellow specks in the file
            bpy.data.objects.remove(o)
            continue
        keep.setdefault(mn, []).append(o)
    parts = []
    for mn, objs in keep.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.data.extrude = 0.00004
        o.data.resolution_u = 6
        bpy.ops.object.convert(target='MESH')
        o = bpy.context.view_layer.objects.active
        o.data.materials.clear()
        parts.append((mn, o))
    # bounds of the whole mark, so it can be scaled and centred as one
    xs, ys = [], []
    for _, o in parts:
        for v in o.data.vertices:
            xs.append(v.co.x)
            ys.append(v.co.y)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    for _, o in parts:
        for v in o.data.vertices:
            v.co.x -= cx
            v.co.y -= cy
        for c in list(o.users_collection):
            c.objects.unlink(o)
        o.hide_render = True
        o.hide_viewport = True
        link(o)
    for c in list(bpy.data.collections):
        if c.name.startswith("logo"):
            bpy.data.collections.remove(c)
    return parts, w, h


LOGO_PARTS, LOGO_W, LOGO_H = import_logo()
LOGO_WORD = next(o for mn, o in LOGO_PARTS if mn == "SVGMat.001")   # #9EACE5
LOGO_MARK = next(o for mn, o in LOGO_PARTS if mn == "SVGMat.002")   # #B8C7FA

CARD_W, CARD_H, CARD_R, CARD_T = 0.0856, 0.054, 0.0032, 0.00076
BODY_MESH = rounded_rect("CardBody", CARD_W, CARD_H, CARD_R, segs=10, cuts_x=48)
PAD_MESH = rounded_rect("ChipPad", 0.0031, 0.0024, 0.0006, segs=4)

CARD_MATS = {
    'ink':    (mat_plastic("Ink", INK, 0.28), (PALE, PERI)),
    'indigo': (mat_plastic("Indigo", INDIGO, 0.3), (PALE, PERI)),
    'purple': (mat_plastic("Purple", PURPLE, 0.3, (0.6, 0.85, 1.0)), (PALE, PERI)),
    'lilac':  (mat_plastic("Lilac", LILAC, 0.34), (INDIGO, INDIGO)),
    'peri':   (mat_plastic("Peri", PALE, 0.36), (INDIGO, INDIGO)),
    'white':  (mat_plastic("White", WHITE, 0.3), (INDIGO, INDIGO)),
    'gold':   (mat_metal("GoldCard", GOLD, 0.34), (INK, INK)),
}
LOGO_MATS = {}


def logo_mat(rgb):
    key = tuple(round(c, 4) for c in rgb)
    if key not in LOGO_MATS:
        LOGO_MATS[key] = mat_flat("Logo%d" % len(LOGO_MATS), rgb, 0.4)
    return LOGO_MATS[key]


def make_card(name, kind, bend_origin=None):
    """A card with chip and logo, all parented to an empty at the card centre."""
    m, (mark_rgb, word_rgb) = CARD_MATS[kind]
    root = link(bpy.data.objects.new(name, None))
    root.empty_display_size = 0.02

    body = link(bpy.data.objects.new(name + "_body", BODY_MESH.copy()))
    body.data.materials.append(m)
    solid(body, CARD_T, 0.00018)
    body.parent = root

    # chip: a 3x3 grid of rounded gold pads, top-left of the face
    chip = link(bpy.data.objects.new(name + "_chip", None))
    chip.parent = root
    chip.location = (-CARD_W / 2 + 0.0135, CARD_H / 2 - 0.0165, CARD_T / 2)
    for i in range(3):
        for j in range(3):
            pad = link(bpy.data.objects.new("%s_pad%d%d" % (name, i, j), PAD_MESH.copy()))
            pad.data.materials.append(M_GOLD)
            solid(pad, 0.00012, 0.00004)
            pad.parent = chip
            pad.location = ((i - 1) * 0.0034, (j - 1) * 0.0027, 0.00006)

    # logo: bottom-right, ~44% of the card width
    s = 0.038 / LOGO_W
    for src, rgb in ((LOGO_MARK, mark_rgb), (LOGO_WORD, word_rgb)):
        o = link(bpy.data.objects.new(name + "_" + src.name, src.data.copy()))
        o.data.transform(Matrix.Scale(s, 4))   # baked, so a bend sees true size
        o.data.materials.clear()
        o.data.materials.append(logo_mat(rgb))
        o.parent = root
        o.location = (CARD_W / 2 - 0.006 - 0.019, -CARD_H / 2 + 0.0055 + LOGO_H * s / 2, CARD_T / 2 + 0.00002)
        o.hide_render = False
        o.hide_viewport = False

    if bend_origin is not None:
        # one mesh, so the bend carries the chip and logo with the body
        bpy.context.view_layer.update()
        parts = [body] + list(chip.children) + [c for c in root.children if "Curve" in c.name]
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.convert(target='MESH')        # bakes solidify + bevel per part
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
        bpy.data.objects.remove(chip)
        sd = body.modifiers.new("Bend", 'SIMPLE_DEFORM')
        sd.deform_method = 'BEND'
        sd.deform_axis = 'Y'
        sd.origin = bend_origin
        fc = sd.driver_add("angle")
        fc.driver.type = 'SCRIPTED'
        v = fc.driver.variables.new()
        v.name = "b"
        v.type = 'SINGLE_PROP'
        v.targets[0].id = bend_origin
        v.targets[0].data_path = '["bend"]'
        fc.driver.expression = "b"
    return root


def key(o, frame, loc=None, rot=None, scale=None):
    sc.frame_set(frame)
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=frame)
    if rot is not None:
        o.rotation_euler = tuple(math.radians(a) for a in rot)
        o.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        o.scale = scale
        o.keyframe_insert("scale", frame=frame)


def fcurves(ad):
    """All F-curves of an animation-data block; Blender 5 keeps them in layered actions."""
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def ease(o, kind='BEZIER', easing='EASE_IN_OUT'):
    ad = o.animation_data
    if not ad or not ad.action:
        return
    for fc in fcurves(ad):
        for kp in fc.keyframe_points:
            kp.interpolation = kind
            kp.easing = easing


# ============================================================ 3. sets
# Each shot is its own set, spaced 5 m apart along X, with its own camera.
CAMS = []


def aim(cam, target):
    """Point a camera at a world-space point (its keyed positions all look here)."""
    d = Vector(target) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(name, loc, target, lens, fstop, focus, sensor=36):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.clip_start = 0.005
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    if isinstance(focus, bpy.types.Object):
        cd.dof.focus_object = focus
    else:
        cd.dof.focus_distance = focus
    cam = link(bpy.data.objects.new(name, cd))
    cam.location = loc
    cam["target"] = list(target)
    aim(cam, target)
    return cam


def ckey(cam, frame, loc):
    """Key a camera position, keeping it aimed at its target."""
    sc.frame_set(frame)
    cam.location = loc
    aim(cam, cam["target"])
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)


def backdrop(cx, size=6.0, wall=True):
    """Warm floor and a curved-feeling back wall behind a set."""
    me = bpy.data.meshes.new("Floor")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    bm.to_mesh(me)
    bm.free()
    f = link(bpy.data.objects.new("Floor", me))
    f.data.materials.append(M_BACK)
    f.location = (cx, 0, 0)
    if wall:
        w = link(bpy.data.objects.new("Wall", me.copy()))
        w.data.materials.append(M_BACK)
        w.location = (cx, size / 2 * 0.5, size / 2)
        w.rotation_euler = (math.radians(90), 0, 0)
    return f


def slats(cx, sun_dir, n=9, gap=0.16, width=0.075, length=4.0, dist=1.2, roll=32):
    """Thin bars hung up-sun of a set so the sun throws window-blind stripes."""
    grp = link(bpy.data.objects.new("Slats", None))
    grp.location = Vector((cx, 0, 0.1)) - sun_dir * dist
    grp.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()
    grp.rotation_euler.rotate_axis('Z', math.radians(roll))
    me = bpy.data.meshes.new("Slat")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bm.to_mesh(me)
    bm.free()
    mat = mat_flat("SlatMat", (0.05, 0.05, 0.05))
    for i in range(n):
        o = link(bpy.data.objects.new("Slat%d" % i, me))
        o.data.materials.append(mat)
        o.parent = grp
        o.location = ((i - (n - 1) / 2) * gap, 0, 0)
        o.scale = (width, length, 1)
        o.visible_camera = False
    return grp


# sun: low, warm, from behind-left of camera, soft-edged
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 5.5
sun.color = (1.0, 0.9, 0.76)
sun.angle = math.radians(0.6)
setp(sun, 'use_shadow_jitter', True)
setp(sun, 'shadow_jitter_overblur', 3.0)
sun_o = link(bpy.data.objects.new("Sun", sun))
sun_o.rotation_euler = (math.radians(52), math.radians(-18), math.radians(28))
SUN_DIR = (sun_o.rotation_euler.to_matrix() @ Vector((0, 0, -1))).normalized()

# a big soft fill from the camera side so the shadow side stays airy
def fill(cx, energy=35):
    ld = bpy.data.lights.new("Fill", 'AREA')
    ld.energy = energy
    ld.color = (1.0, 0.95, 0.9)
    ld.size = 2.4
    ld.shape = 'SQUARE'
    setp(ld, 'use_shadow', False)
    o = link(bpy.data.objects.new("Fill", ld))
    o.location = (cx - 0.4, -1.6, 1.4)
    o.rotation_euler = (math.radians(50), 0, math.radians(-14))
    return o


def shot(cam, f0, f1):
    m = sc.timeline_markers.new(cam.name, frame=f0)
    m.camera = cam
    CAMS.append((cam, f0, f1))


# ---------------------------------------------------------------- S1: fanned stack   f1-75
X1 = 0.0
backdrop(X1)
slats(X1, SUN_DIR, roll=36)
fill(X1)
kinds = ['ink', 'gold', 'purple', 'lilac', 'indigo', 'peri']
stack = []
for i, k in enumerate(kinds):
    c = make_card("S1_%s" % k, k)
    c.location = (X1 + i * 0.0045, -i * 0.0033, 0.02 + (5 - i) * (CARD_T + 0.0011))
    c.rotation_euler = (0, 0, math.radians(-12 + i * 5.2))
    stack.append(c)
# the stack breathes: a slow common rotation so the fan opens across the shot
piv = link(bpy.data.objects.new("S1_pivot", None))
piv.location = (X1, 0, 0.02)
for c in stack:
    c.parent = piv
    c.matrix_parent_inverse = piv.matrix_world.inverted()
key(piv, 1, rot=(0, 0, 0))
key(piv, 75, rot=(0, 0, 14))
ease(piv, 'LINEAR')
T1 = (X1 + 0.03, -0.018, 0.031)              # the fanned corner of the stack
foc1 = link(bpy.data.objects.new("S1_focus", None))
foc1.location = T1
cam1 = camera("Cam1", (X1 + 0.16, -0.15, 0.10), T1, 85, 6.5, foc1)
ckey(cam1, 1, (X1 + 0.17, -0.16, 0.108))
ckey(cam1, 75, (X1 + 0.15, -0.14, 0.094))
ease(cam1, 'LINEAR')
shot(cam1, 1, 75)

# ---------------------------------------------------------------- S2: tumble        f76-150
X2 = 5.0
backdrop(X2)
slats(X2, SUN_DIR, roll=30, gap=0.2, width=0.09)
fill(X2, 45)
tumble = []
lanes = [(-0.08, 0.04), (0.0, 0.10), (0.075, 0.0), (-0.035, -0.05), (0.045, -0.07), (0.1, 0.09), (-0.11, 0.11)]
for i, k in enumerate(['purple', 'ink', 'lilac', 'gold', 'peri', 'indigo', 'white']):
    c = make_card("S2_%s" % k, k)
    lx, ly = lanes[i]
    r0 = (random.uniform(-70, 70), random.uniform(-60, 60), random.uniform(0, 360))
    r1 = (r0[0] + random.uniform(-170, 170), r0[1] + random.uniform(-180, 180), r0[2] + random.uniform(-140, 140))
    # a slow drift down through the frame, so every card is in shot the whole time
    z0 = 0.36 + random.uniform(-0.07, 0.07) + 0.05
    key(c, 60, loc=(X2 + lx, ly, z0), rot=r0)
    key(c, 165, loc=(X2 + lx + random.uniform(-0.03, 0.03), ly + random.uniform(-0.02, 0.02), z0 - 0.11), rot=r1)
    ease(c, 'LINEAR')
    tumble.append(c)
cam2 = camera("Cam2", (X2, -0.62, 0.36), (X2, 0.02, 0.36), 60, 6.0, 0.62)
ckey(cam2, 76, (X2, -0.50, 0.37))
ckey(cam2, 150, (X2, -0.45, 0.33))
ease(cam2, 'LINEAR')
shot(cam2, 76, 150)

# ---------------------------------------------------------------- S3: whiteout flex f151-210
X3 = 10.0
backdrop(X3)
slats(X3, SUN_DIR, roll=20, gap=0.22, width=0.08)
fill(X3, 50)
bend_o = link(bpy.data.objects.new("S3_bend", None))
bend_o.location = (X3, 0, 0.05)
bend_o["bend"] = 0.0
c3 = make_card("S3_purple", 'purple', bend_origin=bend_o)
c3.location = (X3, 0, 0.05)
key(c3, 151, rot=(78, 0, -50))
key(c3, 210, rot=(22, 0, -12))
ease(c3, 'BEZIER', 'EASE_IN_OUT')
sc.frame_set(151); bend_o["bend"] = 1.25; bend_o.keyframe_insert('["bend"]', frame=151)
sc.frame_set(210); bend_o["bend"] = -0.05; bend_o.keyframe_insert('["bend"]', frame=210)
ease(bend_o, 'BEZIER', 'EASE_IN_OUT')
# a hot backlight raking through the card so the frame blows out and recovers
bl = bpy.data.lights.new("Back", 'AREA')
bl.energy = 320
bl.color = (1.0, 0.9, 0.78)
bl.size = 0.6
bl_o = link(bpy.data.objects.new("Back", bl))
bl_o.location = (X3 + 0.15, 0.35, 0.3)
bl_o.rotation_euler = (math.radians(-125), 0, math.radians(20))
cam3 = camera("Cam3", (X3 - 0.02, -0.16, 0.10), (X3, 0, 0.05), 70, 6.5, bend_o)
ckey(cam3, 151, (X3 - 0.05, -0.30, 0.15))
ckey(cam3, 210, (X3 - 0.03, -0.27, 0.135))
ease(cam3, 'LINEAR')
shot(cam3, 151, 210)

# ---------------------------------------------------------------- S4: chip macro    f211-250
X4 = 15.0
backdrop(X4)
slats(X4, SUN_DIR, roll=44, gap=0.14, width=0.07)
fill(X4, 40)
c4 = make_card("S4_purple", 'purple')
c4.location = (X4, 0, 0.03)
c4.rotation_euler = (0, 0, math.radians(-16))
bpy.context.view_layer.update()
chip4 = next(o for o in c4.children if o.name.endswith("_chip"))
T4 = tuple(c4.matrix_world @ Vector((-CARD_W / 2 + 0.0135, CARD_H / 2 - 0.0165, 0)))
cam4 = camera("Cam4", (X4 - 0.06, -0.06, 0.075), T4, 100, 7.0, chip4)
ckey(cam4, 211, (X4 - 0.066, -0.066, 0.08))
ckey(cam4, 250, (X4 - 0.055, -0.055, 0.07))
ease(cam4, 'LINEAR')
shot(cam4, 211, 250)

# ---------------------------------------------------------------- S5: logo + streak f251-300
X5 = 20.0
backdrop(X5)
slats(X5, SUN_DIR, roll=28, gap=0.18, width=0.08)
fill(X5, 40)
c5 = make_card("S5_ink", 'ink')
c5.location = (X5, 0, 0.03)
c5.rotation_euler = (0, 0, math.radians(6))
bpy.context.view_layer.update()
logo5 = [o for o in c5.children if "Curve" in o.name]
T5 = tuple(c5.matrix_world @ Vector((CARD_W / 2 - 0.025, -CARD_H / 2 + 0.012, 0)))
cam5 = camera("Cam5", (X5 + 0.02, -0.075, 0.075), T5, 70, 7.0, logo5[0])
ckey(cam5, 251, (X5 + 0.03, -0.09, 0.09))
ckey(cam5, 300, (X5 + 0.02, -0.08, 0.08))
ease(cam5, 'LINEAR')
# the passing light: a thin hot rod skimming the face, left to right
rod_me = bpy.data.meshes.new("Rod")
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.00025, radius2=0.00025, depth=0.14)
bm.to_mesh(me := rod_me)
bm.free()
rod = link(bpy.data.objects.new("Rod", rod_me))
rod.data.materials.append(mat_emit("RodEmit", (1.0, 0.96, 0.9), 3.5))
rod.rotation_euler = (math.radians(90), 0, 0)
key(rod, 251, loc=(X5 - 0.055, -0.02, 0.036))
key(rod, 300, loc=(X5 + 0.065, -0.02, 0.036))
ease(rod, 'LINEAR')
rl = bpy.data.lights.new("RodLight", 'AREA')
rl.energy = 0.5
rl.color = (1.0, 0.96, 0.9)
rl.size = 0.003
rl.size_y = 0.12
rl.shape = 'RECTANGLE'
rl_o = link(bpy.data.objects.new("RodLight", rl))
rl_o.parent = rod
rl_o.rotation_euler = (math.radians(-90), 0, 0)
rl_o.location = (0, 0, 0)
shot(cam5, 251, 300)

sc.camera = cam1

# ============================================================ 4. exposure: whiteouts
vs = sc.view_settings
for vt in ('AgX', 'Filmic', 'Standard'):
    if setp(vs, 'view_transform', vt):
        break
setp(vs, 'look', 'None')
vs.gamma = 1.0


def kexp(f, v):
    sc.frame_set(f)
    vs.exposure = v
    vs.keyframe_insert("exposure", frame=f)


kexp(1, 4.5); kexp(16, 0.0)                 # open from white
kexp(150, 0.0)
kexp(151, 5.0); kexp(178, 0.0)               # the whiteout resolve into S3
kexp(250, 0.0)
kexp(251, -0.1); kexp(284, -0.1); kexp(300, 4.5)   # close to white, so the loop dissolves
ease(sc, 'BEZIER', 'EASE_IN_OUT')
# the cuts must stay hard: constant hold across each shot boundary
for fc in fcurves(sc.animation_data):
    for kp in fc.keyframe_points:
        if int(kp.co.x) in (150, 250):
            kp.interpolation = 'CONSTANT'

# ============================================================ 5. render settings
r = sc.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.film_transparent = False
setp(r, 'use_motion_blur', True)
setp(r, 'motion_blur_shutter', 0.35)
ee = sc.eevee
setp(ee, 'taa_render_samples', 64)
setp(ee, 'use_raytracing', True)
setp(ee, 'ray_tracing_method', 'SCREEN')
setp(ee, 'use_shadows', True)
setp(ee, 'shadow_ray_count', 2)
setp(ee, 'shadow_step_count', 4)
setp(ee, 'use_bokeh_jittered', True)
rto = getattr(ee, 'ray_tracing_options', None)
if rto:
    setp(rto, 'resolution_scale', '1')
    setp(rto, 'screen_trace_quality', 0.5)
    setp(rto, 'use_denoise', True)
    setp(rto, 'trace_max_roughness', 0.8)
setp(r, 'dither_intensity', 1.0)
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.image_settings.compression = 15
r.use_overwrite = True
r.use_placeholder = False

# --- compositor: soft bloom plus streaks that only the rod is hot enough to trigger
setp(r, 'use_compositing', True)
CNG = bpy.data.node_groups.new("MG_CardsComp", "CompositorNodeTree")
sc.compositing_node_group = CNG
CNG.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
cn = CNG.nodes
rl_n = cn.new("CompositorNodeRLayers")
go = cn.new("NodeGroupOutput")
g1 = cn.new("CompositorNodeGlare")
setp(g1, 'glare_type', 'FOG_GLOW')
setp(g1, 'quality', 'HIGH')
for nm, v in (("Threshold", 1.6), ("Strength", 0.16), ("Size", 7)):
    if nm in g1.inputs:
        g1.inputs[nm].default_value = v
setp(g1, 'threshold', 1.6); setp(g1, 'mix', -0.6); setp(g1, 'size', 7)
g2 = cn.new("CompositorNodeGlare")
setp(g2, 'glare_type', 'STREAKS')
setp(g2, 'quality', 'HIGH')
for nm, v in (("Threshold", 10.0), ("Strength", 0.12), ("Streaks", 2), ("Streaks Angle", math.radians(90)), ("Fade", 0.9), ("Iterations", 3)):
    if nm in g2.inputs:
        try:
            g2.inputs[nm].default_value = v
        except Exception:
            pass
setp(g2, 'threshold', 10.0); setp(g2, 'streaks', 2); setp(g2, 'angle_offset', math.radians(90)); setp(g2, 'fade', 0.92)
CNG.links.new(rl_n.outputs["Image"], g1.inputs["Image"])
CNG.links.new(g1.outputs["Image"], g2.inputs["Image"])
CNG.links.new(g2.outputs["Image"], go.inputs[0])

try:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("SAVED", BLEND)
except Exception as ex:                      # a parallel render may hold the file
    print("save skipped:", ex)

# ============================================================ 6. go
if MODE == "still":
    fr = int(argv[1]) if len(argv) > 1 else 1
    out = argv[2] if len(argv) > 2 else os.path.join(HERE, "cards_test.png")
    sc.frame_set(fr)
    for cam, f0, f1 in CAMS:
        if f0 <= fr <= f1:
            sc.camera = cam
    r.filepath = out
    bpy.ops.render.render(write_still=True)
    print("STILL_DONE", out)
elif MODE == "stills":
    out_dir = argv[2]
    for fr in [int(x) for x in argv[1].split(",")]:
        sc.frame_set(fr)
        for cam, f0, f1 in CAMS:
            if f0 <= fr <= f1:
                sc.camera = cam
        r.filepath = os.path.join(out_dir, "t%03d.png" % fr)
        bpy.ops.render.render(write_still=True)
    print("STILLS_DONE")
elif MODE == "anim":
    # anim <dir> [start end]; frames already on disk are skipped, so a run
    # can be resumed or split across several Blender processes
    out_dir = argv[1]
    os.makedirs(out_dir, exist_ok=True)
    if len(argv) > 3:
        sc.frame_start, sc.frame_end = int(argv[2]), int(argv[3])
    r.use_overwrite = False
    r.filepath = os.path.join(out_dir, "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", out_dir)

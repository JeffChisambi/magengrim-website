# -*- coding: utf-8 -*-
"""Magengrim logo reveal - full scene builder (EEVEE Next / Blender 5.x)."""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Euler
sys.path.insert(0, r"C:\Users\nick\Desktop\Magengrim Website\blender")
import numpy as np
import importlib, lib_logo
importlib.reload(lib_logo)
L = lib_logo

LOGO = r"C:\Users\nick\Desktop\Magengrim Website\assets\images\logo.png"
BLEND = r"C:\Users\nick\Desktop\Magengrim Website\blender\magengrim_reveal.blend"
TARGET_W = 6.6           # world units across the full logo
FPS, F_END = 30, 300
random.seed(7)


def setp(o, n, v):
    try:
        setattr(o, n, v)
        return True
    except Exception:
        return False


# ============================================================ 0. clean slate
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials,
          bpy.data.lights, bpy.data.cameras, bpy.data.node_groups, bpy.data.collections):
    for d in list(c):
        try:
            c.remove(d)
        except Exception:
            pass
sc = bpy.context.scene
if not bpy.data.worlds:
    sc.world = bpy.data.worlds.new("W")
else:
    sc.world = bpy.data.worlds[0]


def newcoll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


C_MARK = newcoll("MARK")
C_WORD = newcoll("WORDMARK")
C_LGT = newcoll("LIGHTS")
C_ENV = newcoll("ENV")
C_RIG = newcoll("RIG")

# ============================================================ 1. trace logo
field, W, H = L.load_field(LOGO)
mask = field >= 0.5
lab, ncomp = L.label_components(mask)
loops = L.marching_squares(field, 0.5)

from collections import Counter


def comp_of(loop):
    c = Counter()
    for (x, y) in loop[::max(1, len(loop) // 30)]:
        xi, yi = int(round(x)), int(round(y))
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                Y, X = yi + dy, xi + dx
                if 0 <= Y < H and 0 <= X < W and lab[Y, X]:
                    c[int(lab[Y, X])] += 1
    return c.most_common(1)[0][0] if c else 0


groups = {}
for lp in loops:
    groups.setdefault(comp_of(lp), []).append(L.rdp(lp, 0.14))

allpts = [p for g in groups.values() for lp in g for p in lp]
minx = min(p[0] for p in allpts)
maxx = max(p[0] for p in allpts)
miny = min(p[1] for p in allpts)
maxy = max(p[1] for p in allpts)
SCALE = TARGET_W / (maxx - minx)
OFF = ((minx + maxx) * .5, (miny + maxy) * .5)

# split mark (upper) / wordmark (lower) at the empty band
rows = mask.any(axis=1)
band_mid = (miny + maxy) * .5
start = None
for y in range(H):
    if rows[y]:
        if start is not None:
            band_mid = (start + y) * .5
            break
        continue
    if rows[:y].any() and start is None:
        start = y

marks, words = [], []
for cid, g in groups.items():
    tot = sum(len(lp) for lp in g)
    ycen = sum(p[1] for lp in g for p in lp) / tot
    xcen = sum(p[0] for lp in g for p in lp) / tot
    (marks if ycen > band_mid else words).append((xcen, g))
marks.sort(key=lambda t: t[0])
words.sort(key=lambda t: t[0])


def finish(ob, angle=32.0):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:
        bpy.ops.object.shade_smooth()
    return ob


MARK_OBJS, WORD_OBJS = [], []
for i, (_, g) in enumerate(marks):
    ob = L.make_curve("MARK_%d" % i, g, SCALE, OFF, extrude=0.135, bevel=0.115, res=8, coll=C_MARK)
    MARK_OBJS.append(finish(ob))
LETTERS = "MAGENGRIM"
for i, (_, g) in enumerate(words):
    nm = "LTR_%02d_%s" % (i, LETTERS[i] if i < len(LETTERS) else "X")
    ob = L.make_curve(nm, g, SCALE, OFF, extrude=0.040, bevel=0.028, res=5, coll=C_WORD)
    WORD_OBJS.append(finish(ob))

ALL = MARK_OBJS + WORD_OBJS
bpy.context.view_layer.update()
pts = [ob.matrix_world @ Vector(c) for ob in ALL for c in ob.bound_box]
xs = [p.x for p in pts]
ys = [p.y for p in pts]
ctr = Vector(((min(xs) + max(xs)) * .5, (min(ys) + max(ys)) * .5, 0))
for ob in ALL:
    ob.location -= ctr
bpy.context.view_layer.update()
REST = {ob.name: ob.location.copy() for ob in ALL}
LOGO_H = max(ys) - min(ys)
ROOT = bpy.data.objects.new("LOGO_ROOT", None)
sc.collection.objects.link(ROOT)
ROOT.empty_display_size = 0.8
for ob in ALL:
    ob.parent = ROOT


# ============================================================ 2. materials
def nodemat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    out.location = (900, 0)
    return m, nt, out


SPECTRUM = [(0.00, (1.00, 0.10, 0.55)), (0.16, (0.62, 0.16, 1.00)),
            (0.32, (0.10, 0.45, 1.00)), (0.48, (0.05, 0.95, 0.95)),
            (0.62, (0.25, 1.00, 0.35)), (0.76, (1.00, 0.85, 0.10)),
            (0.88, (1.00, 0.35, 0.05)), (1.00, (1.00, 0.10, 0.55))]


def spectrum_ramp(nt, x, y):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.location = (x, y)
    e = r.color_ramp
    e.interpolation = 'EASE'
    while len(e.elements) > 1:
        e.elements.remove(e.elements[-1])
    e.elements[0].position = SPECTRUM[0][0]
    e.elements[0].color = (SPECTRUM[0][1][0], SPECTRUM[0][1][1], SPECTRUM[0][1][2], 1)
    for pos, col in SPECTRUM[1:]:
        el = e.elements.new(pos)
        el.color = (col[0], col[1], col[2], 1)
    return r


def iridescent_drive(nt, x=-1150, y=0, streak=9.0, detail=3.0):
    """facing/fresnel + streaky noise -> 0..1 driver for spectrum + thin film."""
    tex = nt.nodes.new('ShaderNodeTexCoord')
    tex.location = (x, y + 260)
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.location = (x + 190, y + 260)
    mapn.inputs['Scale'].default_value = (streak, 0.55, streak * 0.30)
    nt.links.new(tex.outputs['Object'], mapn.inputs['Vector'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.location = (x + 380, y + 260)
    noise.inputs['Scale'].default_value = 0.80
    noise.inputs['Detail'].default_value = detail
    noise.inputs['Roughness'].default_value = 0.40
    nt.links.new(mapn.outputs['Vector'], noise.inputs['Vector'])
    nrm = nt.nodes.new('ShaderNodeMapRange')
    nrm.location = (x + 560, y + 300)
    nrm.inputs[1].default_value = 0.30
    nrm.inputs[2].default_value = 0.70
    nrm.inputs[3].default_value = 0.0
    nrm.inputs[4].default_value = 1.0
    nrm.clamp = True
    nt.links.new(noise.outputs['Fac'], nrm.inputs[0])
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.location = (x + 380, y - 40)
    lw.inputs['Blend'].default_value = 0.35
    mix = nt.nodes.new('ShaderNodeMix')
    mix.location = (x + 580, y + 120)
    mix.data_type = 'FLOAT'
    mix.blend_type = 'MIX'
    mix.inputs['Factor'].default_value = 0.62
    nt.links.new(lw.outputs['Facing'], mix.inputs[2])
    nt.links.new(nrm.outputs['Result'], mix.inputs[3])
    return mix, lw, noise


# ---- glass (the mark)
M_GLASS, nt, out = nodemat("M_Glass")
bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
bs.location = (450, 0)
drv, lw, noise = iridescent_drive(nt, -1150, 0, streak=2.6, detail=1.6)
ramp = spectrum_ramp(nt, -420, 220)
nt.links.new(drv.outputs[0], ramp.inputs['Fac'])
film = nt.nodes.new('ShaderNodeMapRange')
film.location = (-420, -140)
film.inputs['To Min'].default_value = 200.0
film.inputs['To Max'].default_value = 1420.0
nt.links.new(drv.outputs[0], film.inputs['Value'])
# rim-weighted emission so the rainbow reads even against black
pw = nt.nodes.new('ShaderNodeMath')
pw.location = (-420, -420)
pw.operation = 'POWER'
pw.inputs[1].default_value = 2.2
nt.links.new(lw.outputs['Facing'], pw.inputs[0])
inv = nt.nodes.new('ShaderNodeMath')
inv.location = (-240, -420)
inv.operation = 'SUBTRACT'
inv.inputs[0].default_value = 1.0
nt.links.new(pw.outputs[0], inv.inputs[1])
emul = nt.nodes.new('ShaderNodeMath')
emul.location = (-60, -420)
emul.operation = 'MULTIPLY'
emul.inputs[1].default_value = 2.2
nt.links.new(inv.outputs[0], emul.inputs[0])
for k, v in (('Base Color', (0.97, 0.98, 1.0, 1)), ('Metallic', 0.0), ('Roughness', 0.048),
             ('IOR', 1.47), ('Transmission Weight', 1.0), ('Coat Weight', 0.20),
             ('Coat Roughness', 0.02), ('Coat IOR', 1.60), ('Thin Film IOR', 2.15),
             ('Specular IOR Level', 0.70)):
    try:
        bs.inputs[k].default_value = v
    except Exception:
        pass
bn = nt.nodes.new('ShaderNodeTexNoise')
bn.location = (-420, -700)
bn.inputs['Scale'].default_value = 2.6
bn.inputs['Detail'].default_value = 3.0
bn.inputs['Roughness'].default_value = 0.6
bump = nt.nodes.new('ShaderNodeBump')
bump.location = (-160, -700)
bump.inputs['Strength'].default_value = 0.055
bump.inputs['Distance'].default_value = 0.035
nt.links.new(bn.outputs['Fac'], bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
nt.links.new(film.outputs['Result'], bs.inputs['Thin Film Thickness'])
nt.links.new(ramp.outputs['Color'], bs.inputs['Emission Color'])
nt.links.new(emul.outputs[0], bs.inputs['Emission Strength'])
nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
for a in ('use_raytrace_refraction', 'use_screen_refraction'):
    setp(M_GLASS, a, True)
setp(M_GLASS, 'use_backface_culling', False)
setp(M_GLASS, 'refraction_depth', 0.0)
setp(M_GLASS, 'use_transparent_shadow', True)

# ---- chrome (the wordmark)
M_CHR, nt2, out2 = nodemat("M_Chrome")
b2 = nt2.nodes.new('ShaderNodeBsdfPrincipled')
b2.location = (450, 0)
drv2, lw2, _n2 = iridescent_drive(nt2, -1150, 0, streak=16.0, detail=2.0)
ramp2 = spectrum_ramp(nt2, -420, 220)
nt2.links.new(drv2.outputs[0], ramp2.inputs['Fac'])
mixc = nt2.nodes.new('ShaderNodeMix')
mixc.location = (0, 220)
mixc.data_type = 'RGBA'
mixc.blend_type = 'MIX'
mixc.inputs['Factor'].default_value = 0.20
mixc.inputs[6].default_value = (0.86, 0.88, 0.93, 1)
nt2.links.new(ramp2.outputs['Color'], mixc.inputs[7])
for k, v in (('Metallic', 0.0), ('Roughness', 0.100), ('Coat Weight', 1.0),
             ('Coat Roughness', 0.035), ('Coat IOR', 1.55), ('Thin Film IOR', 1.90),
             ('Specular IOR Level', 0.85)):
    try:
        b2.inputs[k].default_value = v
    except Exception:
        pass
film2 = nt2.nodes.new('ShaderNodeMapRange')
film2.location = (-420, -160)
film2.inputs['To Min'].default_value = 260.0
film2.inputs['To Max'].default_value = 620.0
nt2.links.new(drv2.outputs[0], film2.inputs['Value'])
nt2.links.new(film2.outputs['Result'], b2.inputs['Thin Film Thickness'])
nt2.links.new(mixc.outputs[2], b2.inputs['Base Color'])
pw2 = nt2.nodes.new('ShaderNodeMath'); pw2.location = (-420, -430); pw2.operation = 'POWER'
pw2.inputs[1].default_value = 2.4
nt2.links.new(lw2.outputs['Facing'], pw2.inputs[0])
iv2 = nt2.nodes.new('ShaderNodeMath'); iv2.location = (-240, -430); iv2.operation = 'SUBTRACT'
iv2.inputs[0].default_value = 1.0
nt2.links.new(pw2.outputs[0], iv2.inputs[1])
em2 = nt2.nodes.new('ShaderNodeMath'); em2.location = (-60, -430); em2.operation = 'MULTIPLY'
em2.inputs[1].default_value = 0.32
nt2.links.new(iv2.outputs[0], em2.inputs[0])
nt2.links.new(ramp2.outputs['Color'], b2.inputs['Emission Color'])
nt2.links.new(em2.outputs[0], b2.inputs['Emission Strength'])
nt2.links.new(b2.outputs['BSDF'], out2.inputs['Surface'])

for ob in MARK_OBJS:
    ob.data.materials.append(M_GLASS)
for ob in WORD_OBJS:
    ob.data.materials.append(M_CHR)

# ============================================================ 3. world + env ring
wd = sc.world
wd.use_nodes = True
wnt = wd.node_tree
for n in list(wnt.nodes):
    if n.type != 'OUTPUT_WORLD':
        wnt.nodes.remove(n)
wout = [n for n in wnt.nodes if n.type == 'OUTPUT_WORLD'][0]
wtc = wnt.nodes.new('ShaderNodeTexCoord')
wtc.location = (-1200, 0)
wmap = wnt.nodes.new('ShaderNodeMapping')
wmap.location = (-1010, 0)
wmap.inputs['Scale'].default_value = (1.0, 1.0, 1.6)
wnt.links.new(wtc.outputs['Generated'], wmap.inputs['Vector'])
wnoise = wnt.nodes.new('ShaderNodeTexNoise')
wnoise.location = (-820, 0)
wnoise.inputs['Scale'].default_value = 1.9
wnoise.inputs['Detail'].default_value = 2.5
wnoise.inputs['Roughness'].default_value = 0.45
wnt.links.new(wmap.outputs['Vector'], wnoise.inputs['Vector'])
wramp = spectrum_ramp(wnt, -600, 120)
wnt.links.new(wnoise.outputs['Fac'], wramp.inputs['Fac'])
wdim = wnt.nodes.new('ShaderNodeMix')
wdim.location = (-380, 120)
wdim.data_type = 'RGBA'
wdim.blend_type = 'MULTIPLY'
wdim.inputs[0].default_value = 1.0
wdim.inputs[7].default_value = (0.34, 0.34, 0.40, 1)
wnt.links.new(wramp.outputs['Color'], wdim.inputs[6])
# keep the visible backdrop near black; let reflections drink the colour
wlp = wnt.nodes.new('ShaderNodeLightPath')
wlp.location = (-600, -320)
wcam = wnt.nodes.new('ShaderNodeMix')
wcam.location = (-160, 0)
wcam.data_type = 'RGBA'
wcam.blend_type = 'MIX'
wcam.inputs[6].default_value = (0.30, 0.30, 0.36, 1)
wcam.inputs[7].default_value = (0.013, 0.015, 0.032, 1)
wnt.links.new(wlp.outputs['Is Camera Ray'], wcam.inputs[0])
wnt.links.new(wdim.outputs[2], wcam.inputs[6])
bgn = wnt.nodes.new('ShaderNodeBackground')
bgn.location = (60, 0)
bgn.inputs['Strength'].default_value = 1.15
wnt.links.new(wcam.outputs[2], bgn.inputs['Color'])
wnt.links.new(bgn.outputs['Background'], wout.inputs['Surface'])


def emit_mat(name, col, strength):
    m, nt3, o3 = nodemat(name)
    e = nt3.nodes.new('ShaderNodeEmission')
    e.location = (500, 0)
    e.inputs['Color'].default_value = (col[0], col[1], col[2], 1)
    e.inputs['Strength'].default_value = strength
    nt3.links.new(e.outputs['Emission'], o3.inputs['Surface'])
    return m, e


RING = bpy.data.objects.new("RING_PIVOT", None)
C_RIG.objects.link(RING)
RING.empty_display_size = 0.5
PALETTE = [(1.0, 0.10, 0.45), (0.72, 0.15, 1.0), (0.18, 0.35, 1.0), (0.05, 0.85, 1.0),
           (0.20, 1.0, 0.75), (1.0, 0.72, 0.12), (1.0, 0.30, 0.06), (1.0, 1.0, 1.0)]
EMITS = []
N = 14
for i in range(N):
    a = 2 * math.pi * i / N
    col = PALETTE[i % len(PALETTE)]
    m, e = emit_mat("E_%02d" % i, col, 13.0 if i % 3 else 26.0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    p = bpy.context.object
    for c in list(p.users_collection):
        c.objects.unlink(p)
    C_ENV.objects.link(p)
    p.name = "EMIT_%02d" % i
    rad = 17.5 + (i % 3) * 2.4
    p.location = (math.cos(a) * rad, math.sin(a) * rad, random.uniform(-4.5, 4.0))
    p.rotation_euler = Euler((math.pi / 2, 0, a + math.pi / 2))
    p.scale = (random.uniform(1.7, 4.9), random.uniform(8.5, 18.0), 1)
    p.data.materials.append(m)
    p.parent = RING
    EMITS.append((p, e))


def area(name, loc, rot, size, size_y, energy, col, spread=1.4):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'ELLIPSE'
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = col
    setp(ld, 'spread', spread)
    o = bpy.data.objects.new(name, ld)
    C_LGT.objects.link(o)
    o.location = loc
    o.rotation_euler = Euler(rot)
    return o


KEY = area("KEY", (-3.6, 3.0, 9.0), (math.radians(22), math.radians(-19), 0), 7, 4, 2600, (1, 0.98, 0.95))
KEY2 = area("KEY_SOFT", (2.8, -3.4, 8.4), (math.radians(-24), math.radians(17), 0), 8, 5, 950, (0.85, 0.9, 1.0))
RIMM = area("RIM_MAGENTA", (-7.0, -1.2, -3.2), (math.radians(-108), 0, math.radians(-52)), 7, 5, 1400, (1.0, 0.12, 0.55))
RIMC = area("RIM_CYAN", (7.2, -0.6, -3.0), (math.radians(-108), 0, math.radians(112)), 7, 5, 1400, (0.10, 0.75, 1.0))
RIMV = area("RIM_VIOLET", (0.4, 6.8, -2.4), (math.radians(-125), 0, math.radians(184)), 8, 4, 900, (0.62, 0.20, 1.0))
FILL = area("FILL_WARM", (1.6, -6.8, 4.2), (math.radians(58), 0, math.radians(14)), 9, 5, 900, (1.0, 0.68, 0.35))
for l in (RIMM, RIMC, RIMV, FILL):
    l.parent = RING
FLASH = area("FLASH", (0, 0, 6.0), (0, 0, 0), 10, 6, 0.0, (0.85, 0.92, 1.0))

# ============================================================ 4. camera
cd = bpy.data.cameras.new("CAM")
cd.lens = 52
cd.sensor_width = 36
CAM = bpy.data.objects.new("CAM", cd)
C_RIG.objects.link(CAM)
PIV = bpy.data.objects.new("CAM_PIVOT", None)
C_RIG.objects.link(PIV)
PIV.empty_display_size = 0.6
CAM.parent = PIV
CAM.location = (0, 0, 21.5)
CAM.rotation_euler = (0, 0, 0)
FOCUS = bpy.data.objects.new("FOCUS", None)
C_RIG.objects.link(FOCUS)
FOCUS.location = (0, 0, 0.0)
cd.dof.use_dof = True
cd.dof.focus_object = FOCUS
cd.dof.aperture_fstop = 2.0
setp(cd.dof, 'aperture_blades', 8)
sc.camera = CAM

# ============================================================ 5. animation
sc.frame_start, sc.frame_end = 1, F_END
sc.render.fps = FPS


def fcurves_of(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    try:
        return [fc for lay in ad.action.layers for st in lay.strips
                for cb in [st.channelbag(ad.action_slot)] if cb for fc in cb.fcurves]
    except Exception:
        try:
            return list(ad.action.fcurves)
        except Exception:
            return []


def K(ob, path, frame, value, interp='BEZIER', ease='EASE_OUT', back=1.7):
    holder, attr = ob, path
    if '.' in path:
        holder = ob.path_resolve(path.rsplit('.', 1)[0])
        attr = path.rsplit('.', 1)[1]
    if hasattr(value, '__len__'):
        tgt = getattr(holder, attr)
        for i, v in enumerate(value):
            tgt[i] = v
    else:
        setattr(holder, attr, value)
    ob.keyframe_insert(data_path=path, frame=frame)
    for fc in fcurves_of(ob):
        if fc.data_path != path:
            continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.5:
                kp.interpolation = interp
                kp.easing = ease
                if interp == 'BACK':
                    kp.back = back


# --- mark strokes slam in and overshoot (BACK easing = one clean impact beat)
FLY_IN, LAND, HIT = 1, 58, 30
starts = [(-15.0, 1.8, -8.0, (math.radians(46), math.radians(-58), math.radians(-38))),
          (15.0, -1.4, 8.0, (math.radians(-42), math.radians(58), math.radians(38)))]
for i, ob in enumerate(MARK_OBJS):
    sx, sy, sz, rot = starts[i % 2]
    rest = REST[ob.name]
    K(ob, 'location', FLY_IN, (rest.x + sx, rest.y + sy, rest.z + sz), 'BACK', 'EASE_OUT', back=1.45)
    K(ob, 'rotation_euler', FLY_IN, rot, 'BACK', 'EASE_OUT', back=1.30)
    K(ob, 'scale', FLY_IN, (1.55, 1.55, 1.55), 'BACK', 'EASE_OUT', back=1.20)
    K(ob, 'location', LAND, rest, 'BEZIER', 'EASE_IN_OUT')
    K(ob, 'rotation_euler', LAND, (0, 0, 0), 'BEZIER', 'EASE_IN_OUT')
    K(ob, 'scale', LAND, (1, 1, 1), 'BEZIER', 'EASE_IN_OUT')

# --- impact flash, and a late glint
K(FLASH.data, 'energy', HIT - 8, 0.0, 'BEZIER', 'EASE_IN')
K(FLASH.data, 'energy', HIT + 2, 6200.0, 'BEZIER', 'EASE_OUT')
K(FLASH.data, 'energy', HIT + 24, 0.0, 'BEZIER', 'EASE_OUT')
K(FLASH.data, 'energy', 246, 0.0, 'BEZIER', 'EASE_IN')
K(FLASH.data, 'energy', 256, 1500.0, 'BEZIER', 'EASE_OUT')
K(FLASH.data, 'energy', 280, 0.0, 'BEZIER', 'EASE_OUT')

# --- wordmark letters pop up, staggered left to right
POP0, STEP, DUR = 46, 3, 26
for i, ob in enumerate(WORD_OBJS):
    f0 = POP0 + i * STEP
    rest = REST[ob.name]
    K(ob, 'scale', f0, (0.001, 0.001, 0.001), 'BACK', 'EASE_OUT', back=2.1)
    K(ob, 'location', f0, (rest.x, rest.y - 0.42, rest.z - 1.5), 'BACK', 'EASE_OUT', back=1.7)
    K(ob, 'rotation_euler', f0, (math.radians(-72), 0, math.radians(-8)), 'BACK', 'EASE_OUT', back=1.5)
    K(ob, 'scale', f0 + DUR, (1, 1, 1), 'BEZIER', 'EASE_IN_OUT')
    K(ob, 'location', f0 + DUR, rest, 'BEZIER', 'EASE_IN_OUT')
    K(ob, 'rotation_euler', f0 + DUR, (0, 0, 0), 'BEZIER', 'EASE_IN_OUT')

# --- whole lockup breathes on its own axis through the hero section
K(ROOT, 'rotation_euler', 1, (math.radians(-2.5), math.radians(5.5), 0), 'BEZIER', 'EASE_IN_OUT')
K(ROOT, 'rotation_euler', 110, (math.radians(1.6), math.radians(-4.2), math.radians(0.4)), 'BEZIER', 'EASE_IN_OUT')
K(ROOT, 'rotation_euler', 225, (math.radians(-1.4), math.radians(4.6), math.radians(-0.4)), 'BEZIER', 'EASE_IN_OUT')
K(ROOT, 'rotation_euler', F_END, (0, math.radians(0.8), 0), 'BEZIER', 'EASE_IN_OUT')

# --- light ring sweep (drives the rainbow across the glass)
K(RING, 'rotation_euler', 1, (0, 0, math.radians(-46)), 'LINEAR')
K(RING, 'rotation_euler', F_END, (0, 0, math.radians(150)), 'LINEAR')

# --- camera move
K(PIV, 'rotation_euler', 1, (math.radians(9.5), math.radians(-13.0), math.radians(3.4)), 'BEZIER', 'EASE_IN_OUT')
K(PIV, 'rotation_euler', HIT, (math.radians(4.6), math.radians(-5.6), math.radians(1.3)), 'BEZIER', 'EASE_IN_OUT')
K(PIV, 'rotation_euler', 200, (math.radians(-3.4), math.radians(6.4), math.radians(-1.2)), 'BEZIER', 'EASE_IN_OUT')
K(PIV, 'rotation_euler', F_END, (math.radians(0.5), math.radians(1.0), 0), 'BEZIER', 'EASE_IN_OUT')
K(CAM, 'location', 1, (0, -0.30, 24.4), 'BEZIER', 'EASE_IN_OUT')
K(CAM, 'location', HIT, (0, -0.12, 21.1), 'BEZIER', 'EASE_IN_OUT')
K(CAM, 'location', 200, (0, 0.08, 21.3), 'BEZIER', 'EASE_IN_OUT')
K(CAM, 'location', F_END, (0, 0.02, 21.9), 'BEZIER', 'EASE_IN_OUT')
K(cd, 'dof.aperture_fstop', 1, 1.6, 'BEZIER', 'EASE_IN_OUT')
K(cd, 'dof.aperture_fstop', 150, 4.0, 'BEZIER', 'EASE_IN_OUT')
K(cd, 'dof.aperture_fstop', F_END, 7.0, 'BEZIER', 'EASE_IN_OUT')
K(cd, 'lens', 1, 52.0, 'BEZIER', 'EASE_IN_OUT')
K(cd, 'lens', 200, 59.0, 'BEZIER', 'EASE_IN_OUT')
K(cd, 'lens', F_END, 62.0, 'BEZIER', 'EASE_IN_OUT')

# ---------- iridescence shimmer: drift the noise field over time
for _m, _sk in ((M_GLASS, 0.9), (M_CHR, 0.45)):
    _mp = [n for n in _m.node_tree.nodes if n.bl_idname == 'ShaderNodeMapping'][0]
    _mp.inputs['Location'].default_value = (0, 0, 0)
    _mp.inputs['Location'].keyframe_insert('default_value', frame=1)
    _mp.inputs['Location'].default_value = (_sk * 1.7, _sk * 0.9, _sk * 2.4)
    _mp.inputs['Location'].keyframe_insert('default_value', frame=F_END)
    for _fc in fcurves_of(_m.node_tree):
        for _kp in _fc.keyframe_points:
            _kp.interpolation = 'LINEAR'

# ============================================================ 6. render settings
r = sc.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
r.film_transparent = False
setp(r, 'use_motion_blur', True)
setp(r, 'motion_blur_shutter', 0.42)
setp(r, 'motion_blur_position', 'CENTER')
setp(sc.eevee, 'motion_blur_steps', 1)
ee = sc.eevee
setp(ee, 'taa_render_samples', 64)
setp(ee, 'use_raytracing', True)
setp(ee, 'ray_tracing_method', 'SCREEN')
setp(ee, 'use_shadows', True)
setp(ee, 'shadow_ray_count', 2)
setp(ee, 'shadow_step_count', 6)
setp(ee, 'use_motion_blur', True)
setp(ee, 'motion_blur_shutter', 0.42)
rto = getattr(ee, 'ray_tracing_options', None)
if rto:
    setp(rto, 'resolution_scale', '1')
    setp(rto, 'screen_trace_quality', 0.35)
    setp(rto, 'screen_trace_thickness', 0.25)
    setp(rto, 'use_denoise', True)
    setp(rto, 'trace_max_roughness', 0.75)
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.image_settings.compression = 15
r.use_overwrite = False
r.use_placeholder = True
vs = sc.view_settings
for vt in ('AgX', 'Filmic', 'Standard'):
    if setp(vs, 'view_transform', vt):
        break
for lk in ('AgX - Punchy', 'Punchy', 'High Contrast', 'None'):
    if setp(vs, 'look', lk):
        break
vs.exposure = 0.15
vs.gamma = 1.0

# --- compositor (Blender 5.x node-group compositor): bloom, streaks, dispersion, vignette
setp(r, 'use_compositing', True)
for ngg in list(bpy.data.node_groups):
    if ngg.bl_idname == 'CompositorNodeTree':
        bpy.data.node_groups.remove(ngg)
CNG = bpy.data.node_groups.new("MG_Comp", "CompositorNodeTree")
sc.compositing_node_group = CNG
CNG.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
cn = CNG.nodes


def sock(node, name, value, idx=None):
    try:
        (node.inputs[idx] if idx is not None else node.inputs[name]).default_value = value
        return True
    except Exception:
        return False


rl = cn.new('CompositorNodeRLayers')
rl.location = (-900, 0)
go = cn.new('NodeGroupOutput')
go.location = (1000, 0)

bloom = cn.new('CompositorNodeGlare')
bloom.location = (-620, 0)
sock(bloom, 'Type', 'Bloom')
sock(bloom, 'Quality', 'High')
sock(bloom, 'Threshold', 1.10)
sock(bloom, 'Smoothness', 0.35)
sock(bloom, 'Size', 7.0)
sock(bloom, 'Strength', 0.30)
sock(bloom, 'Saturation', 1.45)

streak = cn.new('CompositorNodeGlare')
streak.location = (-340, 0)
sock(streak, 'Type', 'Streaks')
sock(streak, 'Quality', 'High')
sock(streak, 'Threshold', 1.45)
sock(streak, 'Smoothness', 0.25)
sock(streak, 'Streaks', 6)
sock(streak, 'Streaks Angle', math.radians(12))
sock(streak, 'Iterations', 4)
sock(streak, 'Fade', 0.90)
sock(streak, 'Color Modulation', 0.42)
sock(streak, 'Strength', 0.26)
sock(streak, 'Saturation', 1.25)

lensd = cn.new('CompositorNodeLensdist')
lensd.location = (-60, 0)
sock(lensd, 'Type', 'Radial')
sock(lensd, 'Distortion', 0.004)
sock(lensd, 'Dispersion', 0.022)
sock(lensd, 'Fit', True)

# gentle S-curve for contrast
crv = cn.new('CompositorNodeCurveRGB')
crv.location = (200, 0)
cm = crv.mapping.curves[3]
cm.points[0].location = (0.0, 0.0)
cm.points[1].location = (1.0, 1.0)
p = cm.points.new(0.30, 0.245)
p = cm.points.new(0.72, 0.775)
crv.mapping.update()
sock(crv, 'Factor', 0.85)

CNG.links.new(rl.outputs['Image'], bloom.inputs[0])
CNG.links.new(bloom.outputs['Image'], streak.inputs[0])
CNG.links.new(streak.outputs['Image'], lensd.inputs['Image'])
CNG.links.new(lensd.outputs['Image'], crv.inputs['Image'])

# saturation lift (AgX is conservative with neon)
hs = cn.new('CompositorNodeHueSat')
hs.location = (420, 0)
sock(hs, 'Saturation', 1.60)
sock(hs, 'Value', 1.02)
sock(hs, 'Factor', 1.0)
CNG.links.new(crv.outputs['Image'], hs.inputs['Image'])

# smooth radial vignette built from image coordinates
tail = hs
try:
    ic = cn.new('CompositorNodeImageCoordinates')
    ic.location = (-620, -520)
    CNG.links.new(rl.outputs['Image'], ic.inputs['Image'])
    vm = cn.new('ShaderNodeVectorMath')
    vm.location = (-380, -520)
    vm.operation = 'DISTANCE'
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    CNG.links.new(ic.outputs['Normalized'], vm.inputs[0])
    mr = cn.new('ShaderNodeMapRange')
    mr.location = (-160, -520)
    mr.data_type = 'FLOAT'
    mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs[1].default_value = 0.40
    mr.inputs[2].default_value = 0.86
    mr.inputs[3].default_value = 1.0
    mr.inputs[4].default_value = 0.30
    mr.clamp = True
    CNG.links.new(vm.outputs['Value'], mr.inputs[0])
    vmix = cn.new('ShaderNodeMix')
    vmix.location = (700, 0)
    vmix.data_type = 'RGBA'
    vmix.blend_type = 'MULTIPLY'
    vmix.inputs[0].default_value = 1.0
    CNG.links.new(hs.outputs['Image'], vmix.inputs[6])
    CNG.links.new(mr.outputs['Result'], vmix.inputs[7])
    tail = vmix
    CNG.links.new(vmix.outputs[2], go.inputs[0])
except Exception as _e:
    print("vignette skipped:", _e)
if tail is hs:
    CNG.links.new(hs.outputs['Image'], go.inputs[0])

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("BUILD_OK " + json.dumps({
    "marks": [o.name for o in MARK_OBJS], "letters": [o.name for o in WORD_OBJS],
    "scale": round(SCALE, 5), "loops": len(loops), "emits": len(EMITS),
    "view": vs.view_transform, "look": vs.look, "engine": r.engine,
    "comp_nodes": len(CNG.nodes), "blend": BLEND}, default=str))

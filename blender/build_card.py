# -*- coding: utf-8 -*-
"""Magengrim payment card - front and back product renders (EEVEE Next / Blender 5.x).

Renders two transparent PNGs, face-on and orthographic, so the web component can
tilt and flip them in CSS without perspective fighting the layout.
"""
import bpy, math, sys, os, json, random
from mathutils import Vector, Euler

HERE = r"C:\Users\nick\Desktop\Magengrim Website\blender"
sys.path.insert(0, HERE)
import numpy as np
import importlib, lib_logo
importlib.reload(lib_logo)
L = lib_logo

LOGO = r"C:\Users\nick\Desktop\Magengrim Website\assets\images\logo.png"
OUTDIR = r"C:\Users\nick\Desktop\Magengrim Website\assets\images"
BLEND = os.path.join(HERE, "magengrim_card.blend")
FONT = r"C:\Windows\Fonts\segoeuib.ttf"

CW, CH, CR = 8.56, 5.40, 0.34          # card width / height / corner radius
THICK, EDGE = 0.030, 0.022             # extrude half-depth, edge bevel
random.seed(11)


def setp(o, n, v):
    try:
        setattr(o, n, v)
        return True
    except Exception:
        return False


# ============================================================ scene reset
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials,
          bpy.data.lights, bpy.data.cameras, bpy.data.node_groups, bpy.data.collections,
          bpy.data.fonts):
    for d in list(c):
        try:
            c.remove(d)
        except Exception:
            pass
sc = bpy.context.scene
sc.world = bpy.data.worlds[0] if bpy.data.worlds else bpy.data.worlds.new("W")


def newcoll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


C_BODY = newcoll("BODY")
C_FRONT = newcoll("FRONT_ART")
C_BACK = newcoll("BACK_ART")
C_LGT = newcoll("LIGHTS")
C_ENV = newcoll("ENV")


def finish(ob, angle=32.0):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if ob.type in ('CURVE', 'FONT'):
        bpy.ops.object.convert(target='MESH')
        ob = bpy.context.object
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:
        bpy.ops.object.shade_smooth()
    return ob


# ============================================================ geometry helpers
def rounded_rect(w, h, r, seg=20):
    """CCW point loop for a rounded rectangle centred on the origin."""
    hw, hh = w * .5 - r, h * .5 - r
    pts = []
    for cx, cy, a0 in ((hw, hh, 0.0), (-hw, hh, math.pi * .5),
                       (-hw, -hh, math.pi), (hw, -hh, math.pi * 1.5)):
        for i in range(seg + 1):
            a = a0 + (math.pi * .5) * i / seg
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def arc(radius, a0, a1, seg=40):
    return [(math.cos(a0 + (a1 - a0) * i / seg) * radius,
             math.sin(a0 + (a1 - a0) * i / seg) * radius) for i in range(seg + 1)]


def plate(name, w, h, r, extrude, bevel, coll, loc=(0, 0, 0), seg=20):
    ob = L.make_curve(name, [rounded_rect(w, h, r, seg)], 1.0, (0, 0),
                      extrude=extrude, bevel=bevel, res=4, coll=coll)
    ob = finish(ob)
    ob.location = loc
    return ob


def text(name, body, size, coll, loc, align='LEFT', extrude=0.006, spacing=1.0):
    bpy.ops.object.text_add()
    t = bpy.context.object
    for c in list(t.users_collection):
        c.objects.unlink(t)
    coll.objects.link(t)
    t.name = name
    d = t.data
    d.body = body
    try:
        d.font = bpy.data.fonts.load(FONT)
    except Exception:
        pass
    d.size = size
    d.extrude = extrude
    d.bevel_depth = 0.0035
    d.bevel_resolution = 2
    d.align_x = align
    d.align_y = 'CENTER'
    d.space_character = spacing
    t = finish(t, 45)
    t.location = loc
    return t


# ============================================================ logo geometry
field, W, H = L.load_field(LOGO)
mask = field >= 0.5
lab, _n = L.label_components(mask)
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

rows = mask.any(axis=1)
band_mid, start = None, None
for y in range(H):
    if rows[y]:
        if start is not None:
            band_mid = (start + y) * .5
            break
    elif rows[:y].any() and start is None:
        start = y

mark_loops, word_loops = [], []
for g in groups.values():
    tot = sum(len(lp) for lp in g)
    ycen = sum(p[1] for lp in g for p in lp) / tot
    (mark_loops if ycen > band_mid else word_loops).extend(g)


def bbox(loops_):
    xs = [p[0] for lp in loops_ for p in lp]
    ys = [p[1] for lp in loops_ for p in lp]
    return min(xs), max(xs), min(ys), max(ys)


def logo_obj(name, loops_, target_w, coll, extrude, bevel):
    x0, x1, y0, y1 = bbox(loops_)
    s = target_w / (x1 - x0)
    ob = L.make_curve(name, loops_, s, ((x0 + x1) * .5, (y0 + y1) * .5),
                      extrude=extrude, bevel=bevel, res=4, coll=coll)
    return finish(ob)


# ============================================================ materials
SPECTRUM = [(0.00, (1.00, 0.10, 0.55)), (0.16, (0.62, 0.16, 1.00)),
            (0.32, (0.10, 0.45, 1.00)), (0.48, (0.05, 0.95, 0.95)),
            (0.62, (0.25, 1.00, 0.35)), (0.76, (1.00, 0.85, 0.10)),
            (0.88, (1.00, 0.35, 0.05)), (1.00, (1.00, 0.10, 0.55))]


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


def spectrum_ramp(nt, x, y):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.location = (x, y)
    e = r.color_ramp
    e.interpolation = 'EASE'
    while len(e.elements) > 1:
        e.elements.remove(e.elements[-1])
    e.elements[0].position = SPECTRUM[0][0]
    e.elements[0].color = (*SPECTRUM[0][1], 1)
    for pos, col in SPECTRUM[1:]:
        e.elements.new(pos).color = (*col, 1)
    return r


def irid_drive(nt, x=-1150, y=0, streak=3.0, detail=1.6, blend=0.35, fac=0.62):
    tex = nt.nodes.new('ShaderNodeTexCoord'); tex.location = (x, y + 260)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (x + 190, y + 260)
    mp.inputs['Scale'].default_value = (streak, 0.55, streak * 0.3)
    nt.links.new(tex.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.location = (x + 380, y + 260)
    nz.inputs['Scale'].default_value = 0.9
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = 0.40
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nr = nt.nodes.new('ShaderNodeMapRange'); nr.location = (x + 560, y + 300)
    nr.inputs[1].default_value = 0.30
    nr.inputs[2].default_value = 0.70
    nt.links.new(nz.outputs['Fac'], nr.inputs[0])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (x + 380, y - 40)
    lw.inputs['Blend'].default_value = blend
    mix = nt.nodes.new('ShaderNodeMix'); mix.location = (x + 700, y + 120)
    mix.data_type = 'FLOAT'
    mix.inputs['Factor'].default_value = fac
    nt.links.new(lw.outputs['Facing'], mix.inputs[2])
    nt.links.new(nr.outputs['Result'], mix.inputs[3])
    return mix, lw


# ---- card body: near-black metal under an oil-slick clearcoat
M_BODY, nt, out = nodemat("M_CardBody")
bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (450, 0)
drv, lw = irid_drive(nt, -1150, 0, streak=2.2, blend=0.28, fac=0.55)
ramp = spectrum_ramp(nt, -350, 240)
nt.links.new(drv.outputs[0], ramp.inputs['Fac'])
film = nt.nodes.new('ShaderNodeMapRange'); film.location = (-350, -120)
film.inputs['To Min'].default_value = 320.0
film.inputs['To Max'].default_value = 760.0
nt.links.new(drv.outputs[0], film.inputs['Value'])
# tint the dark base toward the spectrum only at grazing angles
tint = nt.nodes.new('ShaderNodeMix'); tint.location = (100, 240)
tint.data_type = 'RGBA'
tint.inputs[6].default_value = (0.014, 0.015, 0.021, 1)
nt.links.new(ramp.outputs['Color'], tint.inputs[7])
fres = nt.nodes.new('ShaderNodeMath'); fres.location = (-100, 60)
fres.operation = 'POWER'
fres.inputs[1].default_value = 2.0
nt.links.new(lw.outputs['Facing'], fres.inputs[0])
fsc = nt.nodes.new('ShaderNodeMath'); fsc.location = (260, 60)
fsc.operation = 'MULTIPLY'
fsc.inputs[1].default_value = 0.80
nt.links.new(fres.outputs[0], fsc.inputs[0])
nt.links.new(fsc.outputs[0], tint.inputs[0])
# faint brushed grain in the roughness
gr = nt.nodes.new('ShaderNodeTexNoise'); gr.location = (-350, -420)
gr.inputs['Scale'].default_value = 48.0
gr.inputs['Detail'].default_value = 2.0
grm = nt.nodes.new('ShaderNodeMapRange'); grm.location = (-120, -420)
grm.inputs[3].default_value = 0.185
grm.inputs[4].default_value = 0.255
nt.links.new(gr.outputs['Fac'], grm.inputs[0])
for k, v in (('Metallic', 0.88), ('IOR', 1.5), ('Coat Weight', 1.0),
             ('Coat Roughness', 0.045), ('Thin Film IOR', 1.65)):
    try:
        bs.inputs[k].default_value = v
    except Exception:
        pass
nt.links.new(tint.outputs[2], bs.inputs['Base Color'])
nt.links.new(grm.outputs['Result'], bs.inputs['Roughness'])
wv = nt.nodes.new('ShaderNodeTexNoise'); wv.location = (-350, -680)
wv.inputs['Scale'].default_value = 0.85
wv.inputs['Detail'].default_value = 1.0
wv.inputs['Roughness'].default_value = 0.3
wb = nt.nodes.new('ShaderNodeBump'); wb.location = (-110, -680)
wb.inputs['Strength'].default_value = 0.055
wb.inputs['Distance'].default_value = 0.10
nt.links.new(wv.outputs['Fac'], wb.inputs['Height'])
nt.links.new(wb.outputs['Normal'], bs.inputs['Normal'])
nt.links.new(film.outputs['Result'], bs.inputs['Thin Film Thickness'])
nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])

# ---- brand mark: bright dichroic chrome
M_MARK, nt2, out2 = nodemat("M_Mark")
b2 = nt2.nodes.new('ShaderNodeBsdfPrincipled'); b2.location = (450, 0)
d2, lw2 = irid_drive(nt2, -1150, 0, streak=4.5, blend=0.40, fac=0.60)
r2 = spectrum_ramp(nt2, -350, 240)
nt2.links.new(d2.outputs[0], r2.inputs['Fac'])
mix2 = nt2.nodes.new('ShaderNodeMix'); mix2.location = (100, 240)
mix2.data_type = 'RGBA'
mix2.inputs['Factor'].default_value = 0.55
mix2.inputs[6].default_value = (0.86, 0.90, 0.97, 1)
nt2.links.new(r2.outputs['Color'], mix2.inputs[7])
f2 = nt2.nodes.new('ShaderNodeMapRange'); f2.location = (-350, -140)
f2.inputs['To Min'].default_value = 300.0
f2.inputs['To Max'].default_value = 900.0
nt2.links.new(d2.outputs[0], f2.inputs['Value'])
for k, v in (('Metallic', 1.0), ('Roughness', 0.085), ('Coat Weight', 1.0),
             ('Coat Roughness', 0.02), ('Thin Film IOR', 2.0)):
    try:
        b2.inputs[k].default_value = v
    except Exception:
        pass
nt2.links.new(mix2.outputs[2], b2.inputs['Base Color'])
nt2.links.new(f2.outputs['Result'], b2.inputs['Thin Film Thickness'])
nt2.links.new(b2.outputs['BSDF'], out2.inputs['Surface'])


def simple(name, base, metallic, rough, coat=0.3, emis=None, estr=0.0):
    m, n3, o3 = nodemat(name)
    b = n3.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (450, 0)
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    try:
        b.inputs['Coat Weight'].default_value = coat
    except Exception:
        pass
    if emis:
        b.inputs['Emission Color'].default_value = (*emis, 1)
        b.inputs['Emission Strength'].default_value = estr
    n3.links.new(b.outputs['BSDF'], o3.inputs['Surface'])
    return m


M_GOLD = simple("M_Gold", (0.94, 0.74, 0.34), 1.0, 0.17, 0.2)
M_GOLD_D = simple("M_GoldDark", (0.42, 0.31, 0.13), 1.0, 0.34, 0.1)
M_LIGHT = simple("M_Light", (0.88, 0.90, 0.95), 0.55, 0.20, 0.6)
M_DIM = simple("M_Dim", (0.40, 0.43, 0.52), 0.7, 0.30, 0.4)
M_STRIPE = simple("M_Stripe", (0.012, 0.013, 0.018), 0.2, 0.42, 0.1)
M_PANEL = simple("M_Panel", (0.80, 0.82, 0.86), 0.0, 0.48, 0.15)


def mat(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


# ============================================================ the card body
CARD = plate("CARD", CW, CH, CR, THICK, EDGE, C_BODY, seg=26)
mat(CARD, M_BODY)
FZ = THICK + EDGE + 0.001                # sits just proud of the front face

# ============================================================ front art
MARK = logo_obj("MARK", mark_loops, 0.95, C_FRONT, 0.010, 0.008)
MARK.location = (-3.52, 1.62, FZ)
mat(MARK, M_MARK)

WORD = logo_obj("WORD", word_loops, 1.90, C_FRONT, 0.008, 0.005)
WORD.location = (2.52, -2.18, FZ)
mat(WORD, M_LIGHT)

# EMV chip
CHIP = plate("CHIP", 1.06, 0.84, 0.14, 0.010, 0.010, C_FRONT, (-3.05, 0.15, FZ), seg=8)
mat(CHIP, M_GOLD)
for i, (x, y, w, h) in enumerate([
        (-0.30, 0.245, 0.34, 0.030), (-0.30, -0.245, 0.34, 0.030),
        (0.30, 0.245, 0.34, 0.030), (0.30, -0.245, 0.34, 0.030),
        (0.0, 0.0, 0.030, 0.60), (-0.155, 0.0, 0.030, 0.36), (0.155, 0.0, 0.030, 0.36),
        (-0.32, 0.0, 0.30, 0.030), (0.32, 0.0, 0.30, 0.030)]):
    g = plate("CHIPLINE_%d" % i, w, h, min(w, h) * .45, 0.004, 0.003, C_FRONT,
              (-3.05 + x, 0.15 + y, FZ + 0.022), seg=4)
    mat(g, M_GOLD_D)

# contactless waves
for i, rad in enumerate((0.20, 0.33, 0.46)):
    a = L.make_curve("WAVE_%d" % i, [arc(rad, math.radians(-42), math.radians(42), 40)],
                     1.0, (0, 0), extrude=0.0, bevel=0.026, res=4, coll=C_FRONT)
    a.data.dimensions = '3D'
    a.data.splines[0].use_cyclic_u = False
    a = finish(a)
    a.location = (-1.62, 0.15, FZ + 0.010)
    mat(a, M_LIGHT)

# masked account number: three groups of dots, then live digits
for gi in range(3):
    for di in range(4):
        d = plate("DOT_%d_%d" % (gi, di), 0.115, 0.115, 0.057, 0.006, 0.005, C_FRONT,
                  (-3.28 + gi * 1.28 + di * 0.235, -1.05, FZ), seg=8)
        mat(d, M_DIM)
NUM = text("NUM", "4242", 0.46, C_FRONT, (0.62, -1.05, FZ), 'LEFT', 0.010, 1.12)
mat(NUM, M_LIGHT)

LBL = text("LBL", "VALID THRU", 0.155, C_FRONT, (-3.28, -2.02, FZ), 'LEFT', 0.006, 1.2)
mat(LBL, M_DIM)
EXP = text("EXP", "12 / 29", 0.24, C_FRONT, (-3.28, -2.34, FZ), 'LEFT', 0.008, 1.1)
mat(EXP, M_LIGHT)
RAIL = text("RAIL", "PLATFORM ACCOUNT", 0.135, C_FRONT, (3.47, -1.55, FZ), 'RIGHT', 0.005, 1.25)
mat(RAIL, M_DIM)

# ============================================================ back art
STRIPE = plate("STRIPE", CW - 0.02, 1.10, 0.02, 0.008, 0.006, C_BACK, (0, 1.42, FZ), seg=4)
mat(STRIPE, M_STRIPE)
SIGN = plate("SIGN", 5.30, 0.86, 0.10, 0.008, 0.006, C_BACK, (-1.30, -0.30, FZ), seg=8)
mat(SIGN, M_PANEL)
CVV = text("CVV", "•••", 0.36, C_BACK, (2.05, -0.30, FZ), 'CENTER', 0.008, 1.3)
mat(CVV, M_LIGHT)
BWORD = logo_obj("BWORD", word_loops, 1.40, C_BACK, 0.007, 0.005)
BWORD.location = (-2.95, -1.62, FZ)
mat(BWORD, M_DIM)
BTXT = text("BTXT", "Issued by Magengrim  ·  magengrim.com", 0.145, C_BACK,
            (-2.95, -2.20, FZ), 'LEFT', 0.005, 1.1)
mat(BTXT, M_DIM)

# ============================================================ light rig
def area(name, loc, rot, sx, sy, energy, col, shape='ELLIPSE'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size, ld.size_y = sx, sy
    ld.energy, ld.color = energy, col
    o = bpy.data.objects.new(name, ld)
    C_LGT.objects.link(o)
    o.location, o.rotation_euler = loc, Euler(rot)
    return o


area("KEY", (-7.0, 6.5, 14.0), (math.radians(25), math.radians(-22), 0), 14, 10, 9000, (1, .99, .97))
area("FILL", (8.0, -5.5, 12.0), (math.radians(-24), math.radians(26), 0), 14, 10, 4200, (.82, .88, 1.0))
area("RIM_M", (-8.6, -2.0, 1.6), (math.radians(78), 0, math.radians(-64)), 7, 5, 3000, (1.0, .12, .55))
area("RIM_C", (8.8, 2.4, 1.8), (math.radians(80), 0, math.radians(116)), 7, 5, 3000, (.10, .75, 1.0))
area("RIM_V", (0.0, 6.4, 2.4), (math.radians(-66), 0, math.radians(180)), 9, 4, 1800, (.62, .20, 1.0))


def emit(name, col, strength, loc, rot, scale):
    m, n4, o4 = nodemat(name)
    e = n4.nodes.new('ShaderNodeEmission'); e.location = (500, 0)
    e.inputs['Color'].default_value = (*col, 1)
    e.inputs['Strength'].default_value = strength
    n4.links.new(e.outputs['Emission'], o4.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.object
    for c in list(p.users_collection):
        c.objects.unlink(p)
    C_ENV.objects.link(p)
    p.name = name
    p.location, p.rotation_euler, p.scale = loc, Euler(rot), scale
    p.data.materials.append(m)
    return p


# long diagonal softboxes BEHIND the camera (z > 75.7): unseen, but the face
# reflects them as a sweeping highlight
emit("SWEEP", (1.0, 0.98, 0.95), 13.0, (-16.0, 13.0, 84.0),
     (math.radians(26), math.radians(-24), math.radians(30)), (12.0, 46.0, 1))
emit("SWEEP2", (0.55, 0.70, 1.0), 7.0, (19.0, -12.0, 80.0),
     (math.radians(-22), math.radians(26), math.radians(26)), (10.0, 40.0, 1))
emit("SWEEP3", (1.0, 0.35, 0.70), 5.0, (2.0, 22.0, 78.0),
     (math.radians(-30), 0, math.radians(8)), (26.0, 9.0, 1))
# colour strips ringing the card, outside the visible box at the card plane
for i, (col, a, rr, z) in enumerate([((1.0, .10, .45), 18, 10.5, 0.5),
                                     ((.72, .15, 1.0), 78, 10.0, -1.5),
                                     ((.05, .85, 1.0), 162, 10.5, 1.5),
                                     ((.20, 1.0, .75), 236, 11.0, -0.5),
                                     ((1.0, .72, .12), 302, 10.0, 1.0)]):
    ang = math.radians(a)
    emit("RING_%d" % i, col, 16.0, (math.cos(ang) * rr, math.sin(ang) * rr, z),
         (math.pi / 2, 0, ang + math.pi / 2), (2.6, 10.0, 1))

# dark world so nothing washes the black body out
wd = sc.world
wd.use_nodes = True
wnt = wd.node_tree
for n in list(wnt.nodes):
    if n.type != 'OUTPUT_WORLD':
        wnt.nodes.remove(n)
wout = [n for n in wnt.nodes if n.type == 'OUTPUT_WORLD'][0]
wbg = wnt.nodes.new('ShaderNodeBackground')
wbg.inputs['Color'].default_value = (0.02, 0.022, 0.035, 1)
wbg.inputs['Strength'].default_value = 0.9
wnt.links.new(wbg.outputs['Background'], wout.inputs['Surface'])

# ============================================================ camera (orthographic, face-on)
cd = bpy.data.cameras.new("CAM")
cd.type = 'PERSP'
cd.lens = 300.0
cd.sensor_width = 36.0
CAM = bpy.data.objects.new("CAM", cd)
sc.collection.objects.link(CAM)
CAM.location = (0, 0, 75.7)          # visible width at the card plane = 9.08
CAM.rotation_euler = (0, 0, 0)
sc.camera = CAM

# ============================================================ render settings
r = sc.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1712, 1080, 100
r.film_transparent = True
r.image_settings.media_type = 'IMAGE'
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
r.image_settings.compression = 20
ee = sc.eevee
setp(ee, 'taa_render_samples', 192)
setp(ee, 'use_raytracing', True)
setp(ee, 'use_shadows', True)
setp(ee, 'shadow_ray_count', 3)
rto = getattr(ee, 'ray_tracing_options', None)
if rto:
    setp(rto, 'resolution_scale', '1')
    setp(rto, 'screen_trace_quality', 0.6)
    setp(rto, 'use_denoise', True)
vs = sc.view_settings
setp(vs, 'view_transform', 'AgX')
for lk in ('AgX - Punchy', 'Punchy', 'None'):
    if setp(vs, 'look', lk):
        break
vs.exposure = 0.02

# gentle bloom so the dichroic highlights breathe
setp(r, 'use_compositing', True)
CNG = bpy.data.node_groups.new("CARD_Comp", "CompositorNodeTree")
sc.compositing_node_group = CNG
CNG.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
rl = CNG.nodes.new('CompositorNodeRLayers'); rl.location = (-600, 0)
go = CNG.nodes.new('NodeGroupOutput'); go.location = (600, 0)
gl = CNG.nodes.new('CompositorNodeGlare'); gl.location = (-200, 0)


def sk(node, name, val):
    try:
        node.inputs[name].default_value = val
    except Exception:
        pass


sk(gl, 'Type', 'Bloom')
sk(gl, 'Quality', 'High')
sk(gl, 'Threshold', 1.30)
sk(gl, 'Smoothness', 0.30)
sk(gl, 'Size', 5.0)
sk(gl, 'Strength', 0.22)
sk(gl, 'Saturation', 1.25)
CNG.links.new(rl.outputs['Image'], gl.inputs[0])
CNG.links.new(gl.outputs['Image'], go.inputs[0])

# ============================================================ render both faces
bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def render_to(path, show_front):
    C_FRONT.hide_render = not show_front
    C_BACK.hide_render = show_front
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print("CARD_RENDERED", path, os.path.exists(path))


render_to(os.path.join(OUTDIR, "card-front.png"), True)
render_to(os.path.join(OUTDIR, "card-back.png"), False)
print("CARD_OK " + json.dumps({"blend": BLEND, "out": OUTDIR,
                               "res": [r.resolution_x, r.resolution_y]}))

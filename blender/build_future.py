# -*- coding: utf-8 -*-
"""Magengrim — "future of finance" band loop (EEVEE Next / Blender 5.x).

A wide emissive ribbon arcs across a black frame in the brand purples, seen
through a row of glass slats that refract it into soft vertical streaks; a
dark orb with a lit rim sits low in the frame. Everything that moves is
driven by `frame` with a period of F_END, so the clip loops without a seam.

usage:
  blender -b -P build_future.py -- still  <frame> <out.png>   one test frame
  blender -b -P build_future.py -- anim   <out_dir>           full sequence
"""
import bpy, bmesh, math, sys, os, random
from mathutils import Vector

BLEND = r"C:\Users\nick\Desktop\Magengrim Website\blender\magengrim_future.blend"
FPS, F_END = 30, 240          # 8 s loop
random.seed(11)

PURPLE = (0.404, 0.239, 0.902)   # #673de6
INDIGO = (0.239, 0.122, 0.557)   # #3d1f8e
LILAC  = (0.604, 0.486, 0.961)   # #9a7cf5
CORE   = (0.66, 0.54, 1.00)      # bright lavender for the hot centre, kept saturated

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if argv else "still"


def setp(o, n, v):
    try:
        setattr(o, n, v)
        return True
    except Exception:
        return False


def drive(target, path, expr, index=-1):
    """Attach a frame-driven expression. `frame` and `pi` are in the driver namespace."""
    fc = target.driver_add(path, index) if index >= 0 else target.driver_add(path)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = expr
    return fc


# ============================================================ 0. clean slate
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights,
          bpy.data.cameras, bpy.data.node_groups, bpy.data.collections, bpy.data.worlds):
    for d in list(c):
        try:
            c.remove(d)
        except Exception:
            pass
sc = bpy.context.scene
sc.world = bpy.data.worlds.new("W")
sc.world.use_nodes = True
wn = sc.world.node_tree.nodes
wn["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
wn["Background"].inputs["Strength"].default_value = 0.0

sc.frame_start, sc.frame_end = 1, F_END
sc.render.fps, sc.render.fps_base = FPS, 1.0


def emission_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    return m, nt, em


# ============================================================ 1. ribbon
# Built straight in the XZ plane (Y = 0), facing the camera at -Y. Local Z is
# world Z, so the Wave modifier's displacement lifts and drops the ribbon.
RIB_W, RIB_H, NX, NZ = 40.0, 1.7, 240, 10
bm = bmesh.new()
grid = {}
for i in range(NX + 1):
    x = -RIB_W / 2 + RIB_W * i / NX
    # a shallow parabola: low in the middle, rising to both sides
    zc = 0.030 * x * x + 0.11 * x - 0.55
    for j in range(NZ + 1):
        v = j / NZ
        z = zc + (v - 0.5) * RIB_H
        grid[(i, j)] = bm.verts.new((x, 0.0, z))
bm.verts.ensure_lookup_table()
for i in range(NX):
    for j in range(NZ):
        bm.faces.new((grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]))
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        vx, _, _ = l.vert.co
        # u along the length, v across the width (recovered from z relative to centreline)
        i = round((vx + RIB_W / 2) / RIB_W * NX)
        zc = 0.030 * vx * vx + 0.11 * vx - 0.55
        v = (l.vert.co.z - zc) / RIB_H + 0.5
        l[uv].uv = (i / NX, max(0.0, min(1.0, v)))
me = bpy.data.meshes.new("Ribbon")
bm.to_mesh(me)
bm.free()
rib = bpy.data.objects.new("Ribbon", me)
sc.collection.objects.link(rib)
for p in me.polygons:
    p.use_smooth = True

# Undulation is computed per frame from a formula rather than the Wave
# modifier: measured at frame 241 the modifier did not return to its frame-1
# shape (0.42 units off — its full height), so the loop had a visible jump.
# Two travelling sines, each advancing exactly one temporal cycle over F_END
# frames, are periodic by construction whatever their wavelengths.
import numpy as np
_base = np.array([v.co[:] for v in me.vertices], dtype=np.float64)   # (N, 3)
_ribbons = []   # (object, phase offset in frames)


def _undulate(ob, t):
    x = _base[:, 0]
    z = (_base[:, 2]
         + 0.42 * np.sin(2 * np.pi * (x / 22.0 + t / F_END))
         + 0.26 * np.sin(2 * np.pi * (-x / 30.0 + t / F_END) + 1.1))
    co = _base.copy()
    co[:, 2] = z
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


def _on_frame(scene):
    for ob, off in _ribbons:
        _undulate(ob, scene.frame_current + off)


bpy.app.handlers.frame_change_pre.append(_on_frame)
_ribbons.append((rib, 0))

m, nt, em = emission_mat("RibbonGlow")
m.blend_method = 'BLEND'
setp(m, 'surface_render_method', 'BLENDED')
m.use_backface_culling = False
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["UV"], sep.inputs[0])

# colour along the length: indigo -> purple -> hot core -> lilac -> indigo
ramp = nt.nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.interpolation = 'B_SPLINE'
cr.elements[0].position, cr.elements[0].color = 0.00, (*INDIGO, 1)
cr.elements[1].position, cr.elements[1].color = 1.00, (*INDIGO, 1)
for pos, col in ((0.30, INDIGO), (0.38, PURPLE), (0.47, LILAC), (0.53, LILAC), (0.62, PURPLE), (0.70, INDIGO)):
    e = cr.elements.new(pos)
    e.color = (*col, 1)
nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])

# soft edges across the width: a smooth bump on V, peaking at the centreline
vmap = nt.nodes.new("ShaderNodeMapRange")
vmap.data_type = 'FLOAT'
vmap.interpolation_type = 'SMOOTHERSTEP'
vmap.inputs["From Min"].default_value = 0.0
vmap.inputs["From Max"].default_value = 0.5
nt.links.new(sep.outputs["Y"], vmap.inputs["Value"])
# |v-0.5| folded: use a second map for the top half and take the min
fold = nt.nodes.new("ShaderNodeMath")
fold.operation = 'ABSOLUTE'
sub = nt.nodes.new("ShaderNodeMath")
sub.operation = 'SUBTRACT'
sub.inputs[1].default_value = 0.5
nt.links.new(sep.outputs["Y"], sub.inputs[0])
nt.links.new(sub.outputs[0], fold.inputs[0])
edge = nt.nodes.new("ShaderNodeMapRange")
edge.data_type = 'FLOAT'
edge.interpolation_type = 'SMOOTHERSTEP'
edge.inputs["From Min"].default_value = 0.5   # at the edge
edge.inputs["From Max"].default_value = 0.06  # near the centreline
edge.inputs["To Min"].default_value = 0.0
edge.inputs["To Max"].default_value = 1.0
nt.links.new(fold.outputs[0], edge.inputs["Value"])

# fade the ends so the ribbon dissolves before the frame edge
endfade = nt.nodes.new("ShaderNodeMapRange")
endfade.data_type = 'FLOAT'
endfade.interpolation_type = 'SMOOTHERSTEP'
endfade.inputs["From Min"].default_value = 0.0
endfade.inputs["From Max"].default_value = 0.12
efold = nt.nodes.new("ShaderNodeMath")
efold.operation = 'ABSOLUTE'
esub = nt.nodes.new("ShaderNodeMath")
esub.operation = 'SUBTRACT'
esub.inputs[1].default_value = 0.5
nt.links.new(sep.outputs["X"], esub.inputs[0])
nt.links.new(esub.outputs[0], efold.inputs[0])
eflip = nt.nodes.new("ShaderNodeMath")          # 0.5 - |x-0.5|  -> distance from the nearer end
eflip.operation = 'SUBTRACT'
eflip.inputs[0].default_value = 0.5
nt.links.new(efold.outputs[0], eflip.inputs[1])
nt.links.new(eflip.outputs[0], endfade.inputs["Value"])

mask = nt.nodes.new("ShaderNodeMath")
mask.operation = 'MULTIPLY'
nt.links.new(edge.outputs[0], mask.inputs[0])
nt.links.new(endfade.outputs[0], mask.inputs[1])

# strength breathes over the loop
strength = nt.nodes.new("ShaderNodeMath")
strength.operation = 'MULTIPLY'
nt.links.new(mask.outputs[0], strength.inputs[0])
strength.inputs[1].default_value = 3.4
drive(strength.inputs[1], 'default_value', '3.4 + 0.6*sin(frame*2*pi/%d)' % F_END)

# colour across the width: the hue from the ramp at the edges, the hot core
# along the centreline, blended by the edge mask raised to a power so the core
# stays narrow inside a saturated body.
corepow = nt.nodes.new("ShaderNodeMath")
corepow.operation = 'POWER'
corepow.inputs[1].default_value = 2.8
nt.links.new(edge.outputs[0], corepow.inputs[0])
colmix = nt.nodes.new("ShaderNodeMix")
colmix.data_type = 'RGBA'
colmix.blend_type = 'MIX'
nt.links.new(corepow.outputs[0], colmix.inputs["Factor"])
nt.links.new(ramp.outputs["Color"], colmix.inputs[6])
colmix.inputs[7].default_value = (*CORE, 1)
nt.links.new(colmix.outputs[2], em.inputs["Color"])
# intensity also lifts toward the centre, so the edges glow rather than blaze
ilift = nt.nodes.new("ShaderNodeMapRange")
ilift.data_type = 'FLOAT'
ilift.inputs["To Min"].default_value = 0.30
ilift.inputs["To Max"].default_value = 1.0
nt.links.new(edge.outputs[0], ilift.inputs["Value"])
istr = nt.nodes.new("ShaderNodeMath")
istr.operation = 'MULTIPLY'
nt.links.new(strength.outputs[0], istr.inputs[0])
nt.links.new(ilift.outputs[0], istr.inputs[1])
nt.links.new(istr.outputs[0], em.inputs["Strength"])
# alpha follows the mask so the ribbon's edges are truly soft, not just dim
out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
mix = nt.nodes.new("ShaderNodeMixShader")
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
nt.links.new(mask.outputs[0], mix.inputs["Fac"])
nt.links.new(transp.outputs[0], mix.inputs[1])
nt.links.new(em.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs[0])
rib.data.materials.append(m)

# a second, dimmer, wider ribbon behind gives the glow some depth
rib2 = rib.copy()
rib2.data = rib.data.copy()
rib2.name = "RibbonBack"
sc.collection.objects.link(rib2)
rib2.location = (1.5, 3.0, -0.9)
rib2.scale = (1.0, 1.0, 1.9)
m2, nt2, em2 = emission_mat("RibbonBackGlow")
m2.blend_method = 'BLEND'
setp(m2, 'surface_render_method', 'BLENDED')
tc2 = nt2.nodes.new("ShaderNodeTexCoord")
sep2 = nt2.nodes.new("ShaderNodeSeparateXYZ")
nt2.links.new(tc2.outputs["UV"], sep2.inputs[0])
sub2 = nt2.nodes.new("ShaderNodeMath"); sub2.operation = 'SUBTRACT'; sub2.inputs[1].default_value = 0.5
ab2 = nt2.nodes.new("ShaderNodeMath"); ab2.operation = 'ABSOLUTE'
ed2 = nt2.nodes.new("ShaderNodeMapRange"); ed2.interpolation_type = 'SMOOTHERSTEP'
ed2.inputs["From Min"].default_value = 0.5; ed2.inputs["From Max"].default_value = 0.0
nt2.links.new(sep2.outputs["Y"], sub2.inputs[0]); nt2.links.new(sub2.outputs[0], ab2.inputs[0]); nt2.links.new(ab2.outputs[0], ed2.inputs["Value"])
mix2 = nt2.nodes.new("ShaderNodeMixShader"); tr2 = nt2.nodes.new("ShaderNodeBsdfTransparent")
out2 = [n for n in nt2.nodes if n.type == 'OUTPUT_MATERIAL'][0]
em2.inputs["Color"].default_value = (*INDIGO, 1)
em2.inputs["Strength"].default_value = 0.55
nt2.links.new(ed2.outputs[0], mix2.inputs["Fac"]); nt2.links.new(tr2.outputs[0], mix2.inputs[1]); nt2.links.new(em2.outputs[0], mix2.inputs[2]); nt2.links.new(mix2.outputs[0], out2.inputs[0])
rib2.data.materials.clear()
rib2.data.materials.append(m2)
_ribbons.append((rib2, 35))

# ============================================================ 2. (streaks are done in the compositor)

# ============================================================ 3. orb
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.40, segments=96, ring_count=48, location=(-1.2, -9.5, -1.45))
orb = bpy.context.active_object
orb.name = "Orb"
for p in orb.data.polygons:
    p.use_smooth = True
om = bpy.data.materials.new("OrbBody")
om.use_nodes = True
op = om.node_tree.nodes["Principled BSDF"]
op.inputs["Base Color"].default_value = (0.02, 0.018, 0.035, 1.0)
op.inputs["Roughness"].default_value = 0.28
op.inputs["Metallic"].default_value = 0.35
orb.data.materials.append(om)

bpy.ops.mesh.primitive_torus_add(major_radius=0.46, minor_radius=0.032, major_segments=128, minor_segments=24,
                                 location=(-1.2, -9.05, -1.45), rotation=(math.radians(90), 0, 0))
ring = bpy.context.active_object
ring.name = "OrbRing"
for p in ring.data.polygons:
    p.use_smooth = True
rm, rnt, rem = emission_mat("OrbRing")
# a bright crescent on the ring: radial gradient around its own centre
rtc = rnt.nodes.new("ShaderNodeTexCoord")
rmap = rnt.nodes.new("ShaderNodeMapping")
rmap.inputs["Rotation"].default_value = (0, 0, math.radians(-125))
rnt.links.new(rtc.outputs["Object"], rmap.inputs["Vector"])
rgrad = rnt.nodes.new("ShaderNodeTexGradient")
rgrad.gradient_type = 'RADIAL'
rnt.links.new(rmap.outputs["Vector"], rgrad.inputs["Vector"])
rramp = rnt.nodes.new("ShaderNodeValToRGB")
rc = rramp.color_ramp
rc.interpolation = 'EASE'
rc.elements[0].position, rc.elements[0].color = 0.0, (*CORE, 1)
rc.elements[1].position, rc.elements[1].color = 0.55, (0.16, 0.09, 0.40, 1)
e = rc.elements.new(0.22); e.color = (*LILAC, 1)
e = rc.elements.new(0.90); e.color = (*PURPLE, 1)
rnt.links.new(rgrad.outputs["Fac"], rramp.inputs["Fac"])
rnt.links.new(rramp.outputs["Color"], rem.inputs["Color"])
rem.inputs["Strength"].default_value = 7.0
drive(rem.inputs["Strength"], 'default_value', '7.0 + 1.8*sin(frame*2*pi/%d + 1.2)' % F_END)
ring.data.materials.append(rm)
# the crescent slowly turns, one full turn per loop
drive(rmap.inputs["Rotation"], 'default_value', '-2.18 + frame*2*pi/%d' % F_END, 2)

# a faint halo plane behind the orb so its glow has somewhere to land
bpy.ops.mesh.primitive_plane_add(size=2.2, location=(-1.2, -8.75, -1.45), rotation=(math.radians(90), 0, 0))
halo = bpy.context.active_object
halo.name = "OrbHalo"
hm, hnt, hem = emission_mat("OrbHalo")
hm.blend_method = 'BLEND'
setp(hm, 'surface_render_method', 'BLENDED')
htc = hnt.nodes.new("ShaderNodeTexCoord")
hgr = hnt.nodes.new("ShaderNodeTexGradient"); hgr.gradient_type = 'SPHERICAL'
hmp = hnt.nodes.new("ShaderNodeMapping"); hmp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
hnt.links.new(htc.outputs["Object"], hmp.inputs["Vector"]); hnt.links.new(hmp.outputs["Vector"], hgr.inputs["Vector"])
hpow = hnt.nodes.new("ShaderNodeMath"); hpow.operation = 'POWER'; hpow.inputs[1].default_value = 2.6
hnt.links.new(hgr.outputs["Fac"], hpow.inputs[0])
hmix = hnt.nodes.new("ShaderNodeMixShader"); htr = hnt.nodes.new("ShaderNodeBsdfTransparent")
hout = [n for n in hnt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
hem.inputs["Color"].default_value = (*PURPLE, 1)
hem.inputs["Strength"].default_value = 1.4
hnt.links.new(hpow.outputs[0], hmix.inputs["Fac"]); hnt.links.new(htr.outputs[0], hmix.inputs[1]); hnt.links.new(hem.outputs[0], hmix.inputs[2]); hnt.links.new(hmix.outputs[0], hout.inputs[0])
halo.data.materials.append(hm)

# ============================================================ 4. camera
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50
cam_d.sensor_fit = 'HORIZONTAL'
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -22.0, 0.55)
cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam

# ============================================================ 5. render settings
r = sc.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
r.film_transparent = False
setp(r, 'use_motion_blur', False)
ee = sc.eevee
setp(ee, 'taa_render_samples', 40)   # emissive-only scene: bloom hides what fewer samples leave
setp(ee, 'use_raytracing', False)
setp(ee, 'ray_tracing_method', 'SCREEN')
setp(ee, 'use_shadows', False)
rto = getattr(ee, 'ray_tracing_options', None)
if rto:
    setp(rto, 'resolution_scale', '1')
    setp(rto, 'screen_trace_quality', 0.5)
    setp(rto, 'screen_trace_thickness', 0.5)
    setp(rto, 'use_denoise', True)
    setp(rto, 'trace_max_roughness', 0.8)
setp(r, 'dither_intensity', 1.5)   # dark gradients: dither against 8-bit banding
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.image_settings.compression = 15
r.use_overwrite = True
r.use_placeholder = False
vs = sc.view_settings
for vt in ('AgX', 'Filmic', 'Standard'):
    if setp(vs, 'view_transform', vt):
        break
for lk in ('None',):
    if setp(vs, 'look', lk):
        break
vs.exposure = 0.0
vs.gamma = 1.0

# --- compositor: big soft bloom, a whisper of streaks, dispersion, vignette
setp(r, 'use_compositing', True)
CNG = bpy.data.node_groups.new("MG_FutureComp", "CompositorNodeTree")
sc.compositing_node_group = CNG
CNG.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
cn = CNG.nodes


def sock(node, name, value):
    try:
        node.inputs[name].default_value = value
        return True
    except Exception:
        return False


rl = cn.new('CompositorNodeRLayers'); rl.location = (-900, 0)
go = cn.new('NodeGroupOutput');      go.location = (1000, 0)

bloom = cn.new('CompositorNodeGlare'); bloom.location = (-620, 0)
sock(bloom, 'Type', 'Bloom'); sock(bloom, 'Quality', 'High')
sock(bloom, 'Threshold', 0.55); sock(bloom, 'Smoothness', 0.5)
sock(bloom, 'Size', 10.0); sock(bloom, 'Strength', 0.85); sock(bloom, 'Saturation', 1.35)

streak = cn.new('CompositorNodeGlare'); streak.location = (-340, 0)
sock(streak, 'Type', 'Streaks'); sock(streak, 'Quality', 'High')
sock(streak, 'Threshold', 2.2); sock(streak, 'Smoothness', 0.3)
sock(streak, 'Streaks', 2); sock(streak, 'Streaks Angle', math.radians(90))
sock(streak, 'Iterations', 3); sock(streak, 'Fade', 0.92)
sock(streak, 'Color Modulation', 0.2); sock(streak, 'Strength', 0.10); sock(streak, 'Saturation', 1.1)

lensd = cn.new('CompositorNodeLensdist'); lensd.location = (-60, 0)
sock(lensd, 'Type', 'Radial'); sock(lensd, 'Distortion', 0.0); sock(lensd, 'Dispersion', 0.018); sock(lensd, 'Fit', True)

hs = cn.new('CompositorNodeHueSat'); hs.location = (200, 0)
sock(hs, 'Saturation', 1.35); sock(hs, 'Value', 1.0); sock(hs, 'Factor', 1.0)

CNG.links.new(rl.outputs['Image'], bloom.inputs[0])
CNG.links.new(bloom.outputs['Image'], streak.inputs[0])
CNG.links.new(streak.outputs['Image'], lensd.inputs['Image'])

# Vertical panels: a field of soft columns from the image X coordinate, with
# a second slower sine so the column widths are uneven. Multiplied over the
# bloomed image, so the glow, the black and the core are all cut the same
# way — which is what makes it read as glass in front of the light rather
# than as stripes painted on the ribbon.
try:
    pc = cn.new('CompositorNodeImageCoordinates'); pc.location = (-620, 420)
    CNG.links.new(rl.outputs['Image'], pc.inputs['Image'])
    psep = cn.new('ShaderNodeSeparateXYZ'); psep.location = (-440, 420)
    CNG.links.new(pc.outputs['Normalized'], psep.inputs[0])
    # warp the x axis with a slow sine so panels are not evenly spaced
    pw1 = cn.new('ShaderNodeMath'); pw1.operation = 'MULTIPLY'; pw1.inputs[1].default_value = 2 * math.pi * 3.3
    CNG.links.new(psep.outputs['X'], pw1.inputs[0])
    pw2 = cn.new('ShaderNodeMath'); pw2.operation = 'SINE'
    CNG.links.new(pw1.outputs[0], pw2.inputs[0])
    pw3 = cn.new('ShaderNodeMath'); pw3.operation = 'MULTIPLY'; pw3.inputs[1].default_value = 0.018
    CNG.links.new(pw2.outputs[0], pw3.inputs[0])
    pwx = cn.new('ShaderNodeMath'); pwx.operation = 'ADD'
    CNG.links.new(psep.outputs['X'], pwx.inputs[0]); CNG.links.new(pw3.outputs[0], pwx.inputs[1])
    # the panels themselves
    pf = cn.new('ShaderNodeMath'); pf.operation = 'MULTIPLY'; pf.inputs[1].default_value = 2 * math.pi * 27.0
    CNG.links.new(pwx.outputs[0], pf.inputs[0])
    ps = cn.new('ShaderNodeMath'); ps.operation = 'SINE'
    CNG.links.new(pf.outputs[0], ps.inputs[0])
    # sharpen slightly: sign-ish curve, then map into a gentle multiplier range
    pp = cn.new('ShaderNodeMath'); pp.operation = 'MULTIPLY'; pp.inputs[1].default_value = 1.6
    CNG.links.new(ps.outputs[0], pp.inputs[0])
    pcl = cn.new('ShaderNodeClamp'); pcl.inputs['Min'].default_value = -1.0; pcl.inputs['Max'].default_value = 1.0
    CNG.links.new(pp.outputs[0], pcl.inputs['Value'])
    pm = cn.new('ShaderNodeMapRange'); pm.data_type = 'FLOAT'; pm.interpolation_type = 'SMOOTHSTEP'
    pm.inputs[1].default_value = -1.0; pm.inputs[2].default_value = 1.0
    pm.inputs[3].default_value = 0.74; pm.inputs[4].default_value = 1.0
    CNG.links.new(pcl.outputs['Result'], pm.inputs['Value'])
    pmul = cn.new('ShaderNodeMix'); pmul.location = (0, 420)
    pmul.data_type = 'RGBA'; pmul.blend_type = 'MULTIPLY'; pmul.inputs['Factor'].default_value = 1.0
    CNG.links.new(lensd.outputs['Image'], pmul.inputs[6])
    CNG.links.new(pm.outputs['Result'], pmul.inputs[7])
    CNG.links.new(pmul.outputs[2], hs.inputs['Image'])
except Exception as ex:
    print("panels skipped:", ex)
    CNG.links.new(lensd.outputs['Image'], hs.inputs['Image'])

tail = hs
try:
    ic = cn.new('CompositorNodeImageCoordinates'); ic.location = (-620, -520)
    CNG.links.new(rl.outputs['Image'], ic.inputs['Image'])
    vm = cn.new('ShaderNodeVectorMath'); vm.location = (-380, -520); vm.operation = 'DISTANCE'
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    CNG.links.new(ic.outputs['Normalized'], vm.inputs[0])
    mr = cn.new('ShaderNodeMapRange'); mr.location = (-160, -520)
    mr.data_type = 'FLOAT'; mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs[1].default_value = 0.42; mr.inputs[2].default_value = 0.95
    mr.inputs[3].default_value = 1.0;  mr.inputs[4].default_value = 0.55
    CNG.links.new(vm.outputs['Value'], mr.inputs['Value'])
    mul = cn.new('ShaderNodeMix'); mul.location = (620, 0)
    mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    CNG.links.new(hs.outputs['Image'], mul.inputs[6])
    CNG.links.new(mr.outputs['Result'], mul.inputs[7])
    tail = mul
    tail_out = mul.outputs[2]
except Exception as ex:
    print("vignette skipped:", ex)
    tail_out = hs.outputs['Image']
CNG.links.new(tail_out, go.inputs[0])

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED", BLEND)

# ============================================================ 6. go
if MODE == "still":
    fr = int(argv[1]) if len(argv) > 1 else 1
    out = argv[2] if len(argv) > 2 else os.path.join(os.path.dirname(BLEND), "future_test.png")
    sc.frame_set(fr)
    _on_frame(sc)
    r.filepath = out
    bpy.ops.render.render(write_still=True)
    print("STILL_DONE", out)
elif MODE == "anim":
    out_dir = argv[1]
    os.makedirs(out_dir, exist_ok=True)
    r.filepath = os.path.join(out_dir, "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", out_dir)

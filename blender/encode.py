# -*- coding: utf-8 -*-
"""Encode a rendered PNG frame sequence into an H.264 MP4 via Blender's VSE.

usage: blender -b -P encode.py -- <src_dir> <dst.mp4> [fps] [crf: HIGH|MEDIUM|LOW]
"""
import bpy, os, sys, glob

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC, DST = argv[0], argv[1]
FPS = int(argv[2]) if len(argv) > 2 else 30
CRF = argv[3].upper() if len(argv) > 3 else 'HIGH'   # Blender's presets: HIGH~crf20, MEDIUM~23, LOW~26

files = sorted(glob.glob(os.path.join(SRC, "*.png")))
if not files:
    raise SystemExit("no frames found in " + SRC)
print("frames: %d  %s -> %s" % (len(files), os.path.basename(files[0]), os.path.basename(files[-1])))

img = bpy.data.images.load(files[0])
RX, RY = img.size
bpy.data.images.remove(img)

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.render.fps_base = 1.0
sc.frame_start, sc.frame_end = 1, len(files)

se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, 'strips') else se.sequences
st = strips.new_image(name="frames", filepath=files[0], channel=1, frame_start=1)
for f in files[1:]:
    st.elements.append(os.path.basename(f))

# frames are already view-transformed PNGs: pass them through untouched
sc.view_settings.view_transform = 'Standard'
try:
    sc.view_settings.look = 'None'
except Exception:
    pass
sc.view_settings.exposure = 0.0
sc.view_settings.gamma = 1.0
sc.render.use_compositing = False
sc.render.use_sequencer = True

r = sc.render
try:
    r.image_settings.media_type = 'VIDEO'   # Blender 5.x gates video formats behind this
except Exception:
    pass
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'
r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = CRF
r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.gopsize = 15
r.ffmpeg.audio_codec = 'NONE'
try:
    r.ffmpeg.video_bitrate = 24000
    r.ffmpeg.maxrate = 30000
    r.ffmpeg.minrate = 0
    r.ffmpeg.buffersize = 8000
except Exception:
    pass
os.makedirs(os.path.dirname(DST), exist_ok=True)
r.filepath = DST[:-4] if DST.lower().endswith('.mp4') else DST
r.use_file_extension = False
r.filepath = DST

bpy.ops.render.render(animation=True)
print("ENCODE_DONE", DST, os.path.exists(DST), os.path.getsize(DST) if os.path.exists(DST) else 0)

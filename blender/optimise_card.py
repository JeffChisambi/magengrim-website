import bpy, os, sys
SRC = r"C:\Users\nick\Desktop\Magengrim Website\assets\images"
W, H = 1100, 694
sc = bpy.context.scene
st = sc.render.image_settings
st.media_type = 'IMAGE'
st.file_format = 'WEBP'
st.color_mode = 'RGBA'
st.quality = 90
for name in ("card-front", "card-back"):
    src = os.path.join(SRC, name + ".png")
    img = bpy.data.images.load(src)
    img.scale(W, H)
    dst = os.path.join(SRC, name + ".webp")
    img.save_render(filepath=dst, scene=sc)
    bpy.data.images.remove(img)
    print("WEBP", dst, os.path.getsize(dst))

"""Trace a logo PNG's alpha/luma mask into filled, extruded, bevelled Blender curves."""
import bpy, math
import numpy as np
from collections import deque

# ---------------------------------------------------------------- image -> field
def load_field(path):
    """Return (H,W) float array in 0..1 where 1 == inside the logo. Row 0 = bottom."""
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)
    if img.channels >= 4 and px[..., 3].min() < 0.5:
        field = px[..., 3]                       # alpha-keyed logo
    else:
        lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        field = 1.0 - lum                        # dark ink on light ground
        if img.channels >= 4:
            field *= px[..., 3]
    bpy.data.images.remove(img)
    # pad so shapes touching the image border still produce closed contours
    field = np.pad(field, 3, mode='constant', constant_values=0.0)
    return field, field.shape[1], field.shape[0]

# ---------------------------------------------------------------- components
def label_components(mask):
    """4-connected labelling, no scipy. Returns int labels (0 = background)."""
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    cur = 0
    for sy in range(h):
        row = mask[sy]
        for sx in range(w):
            if not row[sx] or lab[sy, sx]:
                continue
            cur += 1
            q = deque([(sy, sx)])
            lab[sy, sx] = cur
            while q:
                y, x = q.popleft()
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        q.append((ny, nx))
    return lab, cur

# ---------------------------------------------------------------- marching squares
_EDGES = {  # edge id -> (cornerA, cornerB) as (dy,dx) offsets
    0: ((0, 0), (0, 1)),   # bottom
    1: ((0, 1), (1, 1)),   # right
    2: ((1, 0), (1, 1)),   # top
    3: ((0, 0), (1, 0)),   # left
}

def _interp(f, y, x, e, t):
    (ay, ax), (by, bx) = _EDGES[e]
    va, vb = f[y + ay, x + ax], f[y + by, x + bx]
    d = vb - va
    m = 0.5 if abs(d) < 1e-9 else (t - va) / d
    m = min(max(m, 0.0), 1.0)
    return (x + ax + (bx - ax) * m, y + ay + (by - ay) * m)

def marching_squares(f, t=0.5):
    """Return closed loops of sub-pixel points at iso-level t."""
    h, w = f.shape
    segs = []
    b = f >= t
    for y in range(h - 1):
        for x in range(w - 1):
            c00, c10, c01, c11 = b[y, x], b[y, x + 1], b[y + 1, x], b[y + 1, x + 1]
            if c00 == c10 == c01 == c11:
                continue
            cross = []
            if c00 != c10: cross.append(0)
            if c10 != c11: cross.append(1)
            if c01 != c11: cross.append(2)
            if c00 != c01: cross.append(3)
            pts = {e: _interp(f, y, x, e, t) for e in cross}
            if len(cross) == 2:
                segs.append((pts[cross[0]], pts[cross[1]]))
            elif len(cross) == 4:                                  # saddle
                centre = (f[y, x] + f[y, x + 1] + f[y + 1, x] + f[y + 1, x + 1]) * 0.25
                if (centre >= t) == bool(c00):
                    segs.append((pts[3], pts[0])); segs.append((pts[1], pts[2]))
                else:
                    segs.append((pts[3], pts[2])); segs.append((pts[0], pts[1]))
    return _stitch(segs)

def _key(p):
    return (round(p[0], 4), round(p[1], 4))

def _stitch(segs):
    adj = {}
    for i, (a, b) in enumerate(segs):
        adj.setdefault(_key(a), []).append((i, 0))
        adj.setdefault(_key(b), []).append((i, 1))
    used = [False] * len(segs)
    loops = []
    for start in range(len(segs)):
        if used[start]:
            continue
        used[start] = True
        a, b = segs[start]
        loop = [a, b]
        cur = b
        while True:
            nxt = None
            for i, end in adj.get(_key(cur), ()):
                if not used[i]:
                    nxt = (i, end); break
            if nxt is None:
                break
            i, end = nxt
            used[i] = True
            cur = segs[i][1 - end]
            if _key(cur) == _key(loop[0]):
                break
            loop.append(cur)
        if len(loop) >= 4:
            loops.append(loop)
    return loops

# ---------------------------------------------------------------- simplify
def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        ax, ay = pts[i]; bx, by = pts[j]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy)
        best, bi = -1.0, -1
        for k in range(i + 1, j):
            px, py = pts[k]
            d = abs(dx * (ay - py) - (ax - px) * dy) / n if n > 1e-12 else math.hypot(px - ax, py - ay)
            if d > best:
                best, bi = d, k
        if best > eps:
            keep[bi] = True
            stack.append((i, bi)); stack.append((bi, j))
    return [p for p, k in zip(pts, keep) if k]

def chaikin(pts, iters=1):
    for _ in range(iters):
        out = []
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]; bx, by = pts[(i + 1) % n]
            out.append((ax * 0.75 + bx * 0.25, ay * 0.75 + by * 0.25))
            out.append((ax * 0.25 + bx * 0.75, ay * 0.25 + by * 0.75))
        pts = out
    return pts

# ---------------------------------------------------------------- build curves
def poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s

def make_curve(name, loops, scale, off, extrude, bevel, res=6, coll=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.resolution_u = 1
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    for loop in loops:
        sp = cu.splines.new('POLY')
        sp.points.add(len(loop) - 1)
        for i, (x, y) in enumerate(loop):
            sp.points[i].co = ((x - off[0]) * scale, (y - off[1]) * scale, 0.0, 1.0)
        sp.use_cyclic_u = True
        sp.use_smooth = True
    ob = bpy.data.objects.new(name, cu)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob

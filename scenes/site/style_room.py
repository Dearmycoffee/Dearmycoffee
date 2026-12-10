"""SaI 방: 미드저니 시안(손 잉크 편집 일러스트) 질감·색 따라 하기.
Blender가 하는 일: 형태, 펜던트 조명 원뿔(직접광), 가림(AO), 나무결 색, 잉크 선(Freestyle 패스).
후처리(style_post.py)가 하는 일: 빛 2단, 빗금 그림자, 종이 결, 선 합성.
카메라는 방 가이드(cameras.json)와 같다. 사용: python style_room.py <out_dir> <shot> [<shot> ...]"""
import sys, os, math, json
import bpy
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
args = [a for a in args if not a.endswith('.py')]
OUT, SHOTS = os.path.abspath(args[0]), args[1:]
os.makedirs(OUT, exist_ok=True)
CAMS_GUIDE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cameras.json'), encoding='utf-8'))['shots']
X, Y, ZH, T = 2.5, 2.1, 2.7, 0.10
H_CAM, BACK = 1.45, 0.45
CAMS = dict(CAMS_GUIDE)
CAMS.update({
 'front_work':  dict(location=[0, -Y + BACK, H_CAM], rotation_euler=[math.pi / 2, 0, 0], type='PERSP', lens_mm=22, shift_y=-0.07, hidden=['Lamp_Cord', 'Lamp_Shade', 'Lamp_Glow']),
 'front_photo': dict(location=[-X + BACK, 0, H_CAM], rotation_euler=[math.pi / 2, 0, -math.pi / 2], type='PERSP', lens_mm=28, shift_y=-0.07, hidden=['Lamp_Cord', 'Lamp_Shade', 'Lamp_Glow']),
 'front_tool':  dict(location=[0, Y - BACK, H_CAM], rotation_euler=[math.pi / 2, 0, math.pi], type='PERSP', lens_mm=22, shift_y=-0.07, hidden=['Lamp_Cord', 'Lamp_Shade', 'Lamp_Glow']),
 'exterior':    dict(location=[-X - 5.2, 0.25, 1.25], rotation_euler=[math.pi / 2, 0, -math.pi / 2], type='PERSP', lens_mm=30, shift_y=-0.02, hidden=[]),
 'front_entry': dict(location=[X - BACK, 0, H_CAM], rotation_euler=[math.pi / 2, 0, math.pi / 2], type='PERSP', lens_mm=28, shift_y=-0.07, hidden=['Lamp_Cord', 'Lamp_Shade', 'Lamp_Glow']),
})
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]
MATS = {}
def mat(name, col, wood=None, emit=None, weave=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    out = N['Material Output']; N.remove(N['Principled BSDF'])
    d = N.new('ShaderNodeBsdfDiffuse'); d.inputs['Roughness'].default_value = 1
    if wood:   # 나무결: 길게 늘인 물결 무늬 → 가는 짙은 줄
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = wood
        wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 4.0; wv.inputs['Distortion'].default_value = 1.2
        wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 1.5
        rp = N.new('ShaderNodeValToRGB'); cr = rp.color_ramp; cr.interpolation = 'LINEAR'
        dark = [c * 0.80 for c in lin(col)[:3]] + [1]
        cr.elements[0].position = 0.0; cr.elements[0].color = dark
        cr.elements[1].position = 0.12; cr.elements[1].color = lin(col)
        e = cr.elements.new(0.9); e.color = lin(col)
        L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], wv.inputs['Vector']); L.new(wv.outputs['Fac'], rp.inputs[0])
        L.new(rp.outputs[0], d.inputs['Color'])
    elif weave:
        tc = N.new('ShaderNodeTexCoord'); ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 60
        ck.inputs['Color1'].default_value = lin(col); ck.inputs['Color2'].default_value = [c * 0.7 for c in lin(col)[:3]] + [1]
        L.new(tc.outputs['Generated'], ck.inputs['Vector']); L.new(ck.outputs['Color'], d.inputs['Color'])
    else:
        d.inputs['Color'].default_value = lin(col)
    if emit:
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = lin(emit); em.inputs['Strength'].default_value = 1.0
        L.new(em.outputs[0], out.inputs[0])
    else:
        L.new(d.outputs[0], out.inputs[0])
    MATS[name] = m; return m

def box(name, size, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); return o
def cyl(name, r, h, loc, m, rot=(0, 0, 0), v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o

# ---------- 색 (시안 1에서 뽑은 값: 빛 안쪽 기준) ----------
WALL, CEIL = mat('wall', '#EFE6D2'), mat('ceil', '#D9CBB2')
FLOOR = mat('floor', '#C9A982', wood=(1, 9, 1))
TRIM = mat('trim', '#5E4637', wood=(1, 1, 30))
CAB = mat('cabinet', '#7A6151', wood=(1, 1, 18))
DOOR = mat('door', '#9F8170', wood=(2, 22, 1))
SHELF = mat('shelf', '#5C4A3E', wood=(1, 1, 30))
BENCH = mat('bench', '#7C6253', wood=(1, 1, 24))
APRON = mat('apron', '#8E7C6C')
PAPER = mat('paper', '#F6EEDD'); NOTE = mat('note', '#F4E6C6')
CLIP = mat('clip', '#3B302A'); METAL = mat('metal', '#6E655C')
BOARD = mat('board', '#8A6E5C', wood=(1, 1, 14))
FRAME = mat('frame', '#6B5242', wood=(1, 1, 20))
BOOK = [mat('book0', '#D9CBB2'), mat('book1', '#BFAE93'), mat('book2', '#CDBFA6')]
RUG = mat('rug', '#E3D6BD', weave=True); SEAT = mat('seat', '#9D8C78', weave=True)
SHADE = mat('shade', '#5A4335', wood=(1, 1, 40)); GLOW = mat('glow', '#000000', emit='#F3C88A')
SW = mat('switch', '#A08672')

# ---------- 방 ----------
box('Wall_N', (2 * X + 2 * T, T, ZH), (0, Y + T / 2, ZH / 2), WALL)
box('Wall_S', (2 * X + 2 * T, T, ZH), (0, -Y - T / 2, ZH / 2), WALL)
box('Wall_E', (T, 2 * Y, ZH), (X + T / 2, 0, ZH / 2), WALL)
box('Wall_W', (T, 2 * Y, ZH), (-X - T / 2, 0, ZH / 2), WALL)
box('Floor', (2 * X + 2 * T, 2 * Y + 2 * T, T), (0, 0, -T / 2), FLOOR)
box('Ceiling', (2 * X + 2 * T, 2 * Y + 2 * T, T), (0, 0, ZH + T / 2), CEIL)
for k, (sz, lc) in {'N': ((2 * X, 0.025, 0.11), (0, Y - 0.0125, 0.055)), 'S': ((2 * X, 0.025, 0.11), (0, -Y + 0.0125, 0.055)),
                    'E': ((0.025, 2 * Y, 0.11), (X - 0.0125, 0, 0.055)), 'W': ((0.025, 2 * Y, 0.11), (-X + 0.0125, 0, 0.055))}.items():
    box('Base_' + k, sz, lc, TRIM)
# 펜던트: 짙은 나무 드럼 갓, 아래가 따뜻하게 빛난다
cyl('Lamp_Cord', 0.007, 0.55, (0, 0, ZH - 0.275), CLIP, v=12)
cyl('Lamp_Shade', 0.24, 0.16, (0, 0, ZH - 0.63), SHADE)
cyl('Lamp_Glow', 0.225, 0.004, (0, 0, ZH - 0.712), GLOW)

# ---------- 북: 작업벽 (긴 작업대, 앞판 빗금, 의자와 러그) ----------
by = Y - 0.34
box('Bench_Top', (3.2, 0.62, 0.07), (0, by, 0.745), BENCH)
box('Bench_Apron', (3.1, 0.02, 0.52), (0, by - 0.24, 0.45), APRON)
for i, x in enumerate((-1.48, 1.48)):
    box(f'Bench_Leg{i}', (0.07, 0.07, 0.71), (x, by - 0.24, 0.355), BENCH)
box('Rug', (0.9, 0.7, 0.012), (-2.0, Y - 0.75, 0.006), RUG)
cx, cy = -2.05, Y - 0.62
box('Chair_Seat', (0.46, 0.44, 0.05), (cx, cy, 0.45), SEAT)
box('Chair_Back', (0.46, 0.04, 0.34), (cx, cy - 0.22, 0.70), SEAT, rot=(math.radians(-8), 0, 0))
for i, (dx, dy) in enumerate([(-0.2, -0.19), (0.2, -0.19), (-0.2, 0.19), (0.2, 0.19)]):
    box(f'Chair_Leg{i}', (0.04, 0.04, 0.43), (cx + dx, cy + dy, 0.215), BENCH)

# ---------- 동: 사진벽 (선반 위 클립보드 2×2) ----------
ex = X - 0.02
PHOTO = mat('photo', '#9C8670'); PAPERW = mat('paperw', '#FBF7EE')
box('Ledge', (0.14, 2.0, 0.04), (X - 0.07, 0.0, 0.80), SHELF)
for r in range(2):
    for c in range(2):
        zc, yc = 1.72 - r * 0.62, -0.45 + c * 0.9
        box(f'Board_{r}{c}', (0.02, 0.78, 0.52), (ex - 0.01, yc, zc), BOARD)
        for j, dy in enumerate((-0.19, 0.19)):
            box(f'Paper_{r}{c}{j}', (0.006, 0.32, 0.42), (ex - 0.025, yc + dy, zc - 0.02), PAPERW)
            box(f'Photo_{r}{c}{j}', (0.004, 0.26, 0.20), (ex - 0.03, yc + dy, zc + 0.04), PHOTO)
            box(f'Clip_{r}{c}{j}', (0.03, 0.06, 0.045), (ex - 0.035, yc + dy, zc + 0.20), CLIP)

# ---------- 남: 도구벽 (선반의 빈 액자·책, 문 여섯 짝 수납장) ----------
sy = -Y + 0.13
box('Shelf', (3.4, 0.24, 0.045), (0, sy, 1.62), SHELF)
for i, (x, w, h) in enumerate([(-1.05, 0.38, 0.30), (-0.25, 0.26, 0.36), (0.12, 0.26, 0.36), (0.49, 0.26, 0.36)]):
    t = 0.028; z0 = 1.6425; tilt = (math.radians(-6), 0, 0)
    box(f'FrameBack{i}', (w - 0.01, 0.01, h - 0.01), (x, sy - 0.005, z0 + h / 2), PAPER, rot=tilt)
    for j, (sz, lc) in enumerate([((w, 0.03, t), (x, sy - 0.02, z0 + t / 2)), ((w, 0.03, t), (x, sy - 0.02, z0 + h - t / 2)),
                                  ((t, 0.03, h), (x - w / 2 + t / 2, sy - 0.02, z0 + h / 2)), ((t, 0.03, h), (x + w / 2 - t / 2, sy - 0.02, z0 + h / 2))]):
        box(f'Frame{i}_{j}', sz, lc, FRAME, rot=tilt)
for i in range(5):
    box(f'Book{i}', (0.36, 0.22, 0.035), (-1.55, sy, 1.66 + i * 0.037), BOOK[i % 3])
cab_h = 0.80
box('Cabinet', (3.0, 0.42, cab_h), (0, -Y + 0.21, 0.06 + cab_h / 2), CAB)
for i in range(6):
    box(f'CabDoor{i}', (0.47, 0.012, cab_h - 0.08), (-1.25 + i * 0.5, -Y + 0.425, 0.06 + cab_h / 2), CAB)

# ---------- 서: 입구 (문, 메모, 스위치, 작은 선반) ----------
dx_ = -X + 0.035
box('Door', (0.05, 1.0, 2.05), (dx_, 0.25, 1.025), DOOR)
cyl('Knob', 0.035, 0.06, (dx_ + 0.06, 0.65, 1.0), METAL, rot=(0, math.pi / 2, 0), v=20)
box('Note', (0.004, 0.20, 0.24), (dx_ + 0.03, 0.15, 1.40), NOTE, rot=(math.radians(4), 0, 0))
box('NotePin', (0.01, 0.025, 0.03), (dx_ + 0.035, 0.15, 1.52), METAL)
box('Switch', (0.02, 0.09, 0.14), (-X + 0.01, 1.05, 1.25), SW)
box('Switch_Lever', (0.025, 0.02, 0.04), (-X + 0.03, 1.05, 1.27), CLIP)


# ================= 물건 (웹에서 누르는 것) =================
# pass_index: 웹 레이어 번호. 0 = 방(배경)
ITEMS = {}
TUBES = []
def tag(key, objs, idx):
    for o in objs: o.pass_index = idx
    ITEMS[key] = dict(index=idx, objects=[o.name for o in objs])
def by_prefix(*pre): return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(pre)]
import random; rnd = random.Random(7)
Zb = 0.78; byy = Y - 0.34
TEA = mat('tea', '#EADBB4'); LEAF = mat('leaf', '#9A7A55'); TAGM = mat('tagm', '#196271'); STR = mat('string', '#F4ECDA')
KRAFT = mat('kraft', '#BC8A66'); KRAFT_D = mat('kraft_d', '#9E6C4E'); GBEAN = mat('gbean', '#A9AE86'); RBEAN = mat('rbean', '#5A321C')
BODY = mat('rbody', '#F1EBDF'); RING = mat('rring', '#BDB5A8'); DIAL = mat('rdial', '#2A211D')
def flat(name, pts, t, loc, m, rot=(math.pi / 2, 0, 0)):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, z, -t / 2)) for x, z in pts]; b = [bm.verts.new((x, z, t / 2)) for x, z in pts]
    bm.faces.new(f); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((f[j], f[i], b[i], b[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); o.data.materials.append(m); return o
def bean(name, loc, size, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (size, size * 0.72, size * 0.6)
    o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.3, .3), rnd.uniform(0, 3.14)); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def grow(key, pivot, f=1.4):
    bpy.context.view_layer.update()
    for n in ITEMS[key]['objects']:
        o = bpy.data.objects[n]; mw = o.matrix_world.copy()
        o.matrix_world = Matrix.Translation(pivot) @ Matrix.Scale(f, 4) @ Matrix.Translation(-Vector(pivot)) @ mw
def jazz_bench():
    # 홍차 티백: 반듯한 종이 봉투, 접힌 윗단과 스테이플, 비치는 작은 찻잎, 끈 끝의 청록 꼬리표
    x = -0.9; bw, bh, bt = 0.22, 0.28, 0.025
    box('Tea_Bag', (bw, bt, bh), (x, byy, Zb + bh / 2), TEA)
    box('Tea_Fold', (bw, bt + 0.004, 0.045), (x, byy, Zb + bh - 0.0225), mat('tea_d', '#D6C39A'))
    box('Tea_Staple', (0.035, bt + 0.01, 0.008), (x, byy, Zb + bh - 0.02), RING)
    for k in range(34):
        a_ = rnd.uniform(0, 3.14); s_ = rnd.uniform(.0025, .0045)
        pts = [(math.cos(a_) * s_ * 2.2 * math.cos(t) - math.sin(a_) * s_ * .5 * math.sin(t), math.sin(a_) * s_ * 2.2 * math.cos(t) + math.cos(a_) * s_ * .5 * math.sin(t)) for t in [i * math.pi / 5 for i in range(10)]]
        flat(f'Tea_Leaf{k}', pts, .0015, (x + rnd.uniform(-bw * .4, bw * .4), byy - bt / 2 - .002, Zb + rnd.uniform(.02, bh * .55)), LEAF)
    box('Tea_Tag', (0.08, 0.006, 0.08), (x + 0.16, byy - 0.02, Zb + 0.04), PAPER)
    box('Tea_TagBand', (0.08, 0.008, 0.02), (x + 0.16, byy - 0.024, Zb + 0.068), TAGM)
    tag('tea', by_prefix('Tea_'), 1); grow('tea', (-0.9, byy, Zb))
    # 생두봉투: 열린 입구 위 생두 더미, 흰 라벨
    x = 0.0; pw, pd, ph = .30, .18, .32
    box('Bag_Body', (pw, pd, ph), (x, byy, Zb + ph / 2), KRAFT)
    box('Bag_Cuff', (pw * 1.04, pd * 1.05, .05), (x, byy, Zb + ph - .025), KRAFT_D)
    box('Bag_Label', (.19, .005, .14), (x, byy - pd / 2 - .003, Zb + ph * .48), PAPER)
    box('Bag_LabelTag', (.035, .006, .018), (x + .06, byy - pd / 2 - .006, Zb + ph * .48 + .05), mat('red', '#711D15'))
    for k in range(40):
        u = rnd.uniform(-1, 1); dome = .06 * (1 - u * u) ** .7
        bean(f'Bag_Bean{k}', (x + u * (pw / 2 - .02), byy + rnd.uniform(-.05, .03), Zb + ph + rnd.uniform(0, max(.005, dome - .01))), .014, GBEAN)
    for k, (dx, dy) in enumerate([(-.2, -.12), (.18, -.14), (.22, -.08)]):
        bean(f'Bag_Spill{k}', (x + dx, byy + dy, Zb + .008), .014, GBEAN)
    tag('beanbag', by_prefix('Bag_'), 2); grow('beanbag', (0.0, byy, Zb))
    # ROASTOA: 실제 형상(원본 장면에서 가져옴). 없으면 단순 형상
    x = 0.9; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'REF_P01.blend'); objs = []
    KEEP = ('body_open', 'plinth_foot', 'tube_outer', 'can_shell', 'can_lid', 'can_tubelid', 'can_footband', 'collar_flare', 'seat_plenum', 'top_metal_ring', 'display_7in', 'display_bezel', 'can_display')
    if os.path.exists(src):
        with bpy.data.libraries.load(src, link=False) as (a, d):
            d.objects = [n for n in a.objects if any(k in n for k in KEEP) and not n.startswith('HIDDEN')]
        parts = [o for o in d.objects if o is not None]
        ref_h = max((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box); k = 0.46 / ref_h
        TUBE = bpy.data.materials.new('tube_glass'); TUBE.use_nodes = True; N_ = TUBE.node_tree.nodes; L_ = TUBE.node_tree.links
        N_.remove(N_['Principled BSDF']); tr_ = N_.new('ShaderNodeBsdfTransparent'); df_ = N_.new('ShaderNodeBsdfDiffuse'); df_.inputs['Color'].default_value = lin('#E4ECEA')
        mx_ = N_.new('ShaderNodeMixShader'); mx_.inputs['Fac'].default_value = 0.12; L_.new(tr_.outputs[0], mx_.inputs[1]); L_.new(df_.outputs[0], mx_.inputs[2]); L_.new(mx_.outputs[0], N_['Material Output'].inputs[0])
        for o in parts:
            sc.collection.objects.link(o); o.data = o.data.copy(); o.data.materials.clear()
            role = 'tube' if 'clear' in o.name else ('dial' if ('display_7in' in o.name or 'can_display' in o.name) else ('ring' if 'silver' in o.name else 'body'))
            o.data.materials.append({'tube': TUBE, 'dial': DIAL, 'ring': RING, 'body': BODY}[role])
            if role == 'tube': o.visible_camera = True; o.hide_render = False; o['tube'] = 1
            o.matrix_world = Matrix.Translation((x, byy, Zb)) @ Matrix.Scale(k, 4) @ o.matrix_world
            for p in o.data.polygons: p.use_smooth = True
            o.name = 'Roaster_' + o.name; objs.append(o)
        for i, tx in enumerate((-.22, 0, .22)):
            for j in range(10):
                a = rnd.uniform(0, 6.28); r = rnd.uniform(0, .02)
                objs.append(bean(f'Roaster_Bean{i}_{j}', Vector((tx + r * math.cos(a), r * math.sin(a), rnd.uniform(.75, 1.0))) * k + Vector((x, byy, Zb)), .010, RBEAN))
    else:
        objs += [box('Roaster_Base', (.36, .22, .2), (x, byy, Zb + .1), BODY)]
        for i, tx in enumerate((-.1, 0, .1)): objs.append(cyl(f'Roaster_Tube{i}', .03, .26, (x + tx, byy, Zb + .33), mat('tube', '#E4ECEA')))
        objs.append(cyl('Roaster_Dial', .05, .01, (x, byy - .115, Zb + .1), DIAL, rot=(math.pi / 2, 0, 0)))
    tag('roaster', objs, 3); grow('roaster', (0.9, byy, Zb))
    bpy.context.view_layer.update()
    for i in range(3):
        bs = [bpy.data.objects[n] for n in ITEMS['roaster']['objects'] if n.startswith(f'Roaster_Bean{i}_')]
        if not bs: continue
        ps = [o.matrix_world.translation.copy() for o in bs]; c_ = sum(ps, Vector()) / len(ps)
        hw = max(abs(p_.x - c_.x) for p_ in ps) + .012; z0_ = min(p_.z for p_ in ps) - .03; z1_ = max(p_.z for p_ in ps) + .015
        TUBES.append((c_.x, c_.y, hw, z0_, z1_))
        for o in bs: ITEMS['roaster']['objects'].remove(o.name); bpy.data.objects.remove(o)

def ux_bench():
    UXB = mat('uxbody', '#E9E6DF'); UXS = mat('uxscreen', '#232833'); UXL = mat('uxline', '#3854FF'); UXA = mat('uxacc', '#E8FF35')
    x = -0.9   # 프로토타입 폰
    box('UXP_Body', (.17, .02, .34), (x, byy, Zb + .05 + .17), UXB); box('UXP_Screen', (.15, .004, .30), (x, byy - .012, Zb + .05 + .17), UXS)
    for j in range(4): box(f'UXP_UI{j}', (.10, .002, .02), (x, byy - .015, Zb + .05 + .28 - j * .06), UXL)
    box('UXP_Stand', (.15, .10, .05), (x, byy + .02, Zb + .025), BENCH); tag('ux_proto', by_prefix('UXP_'), 4); grow('ux_proto', (-0.9, byy, Zb))
    x = 0.0    # 모빌리티: 운전대와 계기 화면
    box('UXM_Screen', (.42, .03, .16), (x, byy + .05, Zb + .36), UXB); box('UXM_Disp', (.38, .004, .12), (x, byy + .033, Zb + .36), UXS)
    for j in range(3): cyl(f'UXM_G{j}', .035, .003, (x - .12 + j * .12, byy + .03, Zb + .36), UXL, rot=(math.pi / 2, 0, 0), v=24)
    box('UXM_Post', (.04, .04, .28), (x, byy + .07, Zb + .14), RING)
    bpy.ops.mesh.primitive_torus_add(major_radius=.12, minor_radius=.014, location=(x, byy - .08, Zb + .2), rotation=(math.pi / 2 - .3, 0, 0))
    w_ = bpy.context.active_object; w_.name = 'UXM_Wheel'; w_.data.materials.append(DIAL)
    box('UXM_Base', (.22, .18, .04), (x, byy, Zb + .02), BENCH); tag('ux_mobility', by_prefix('UXM_'), 5); grow('ux_mobility', (0.0, byy, Zb))
    x = 0.9    # 여정 지도 보드
    box('UXR_Board', (.36, .02, .42), (x, byy + .04, Zb + .05 + .21), PAPER)
    for i_, xx in enumerate((-.14, .14)): box(f'UXR_Leg{i_}', (.02, .02, .06), (x + xx, byy + .05, Zb + .03), BENCH)
    for r in range(3):
        for c in range(3):
            if rnd.random() < .2: continue
            box(f'UXR_Note{r}{c}', (.07, .004, .07), (x - .1 + c * .1, byy + .028, Zb + .05 + .35 - r * .12), [UXL, mat('uxn2', '#9FB0FF'), UXB][r])
    box('UXR_Dot', (.02, .004, .02), (x + .14, byy + .026, Zb + .44), UXA); tag('ux_research', by_prefix('UXR_'), 6); grow('ux_research', (0.9, byy, Zb))

def room_items():
    for r in range(2):
        for c in range(2):
            tag(f'photo_{r * 2 + c + 1}', [bpy.data.objects[n] for n in (f'Board_{r}{c}', f'Paper_{r}{c}0', f'Paper_{r}{c}1', f'Photo_{r}{c}0', f'Photo_{r}{c}1', f'Clip_{r}{c}0', f'Clip_{r}{c}1')], 7 + r * 2 + c)
    # 자격증: 빨간 인장과 리본, 제목 띠
    for i, (x, w, h) in enumerate([(-1.05, 0.38, 0.30), (-0.25, 0.26, 0.36), (0.12, 0.26, 0.36)]):
        z0 = 1.6425; tilt = (math.radians(-6), 0, 0); RED = mat('seal', '#A8322A'); GOLD = mat('gold', '#C99A3B')
        extra = [cyl(f'Cert{i}_Seal', .035, .006, (x + w * .22, sy + .012, z0 + .085), RED, rot=(math.pi / 2 - math.radians(6), 0, 0), v=20),
                 box(f'Cert{i}_RibA', (.018, .004, .06), (x + w * .22 - .012, sy + .014, z0 + .045), RED, rot=(math.radians(-6), math.radians(12), 0)),
                 box(f'Cert{i}_RibB', (.018, .004, .06), (x + w * .22 + .012, sy + .014, z0 + .045), RED, rot=(math.radians(-6), math.radians(-12), 0)),
                 box(f'Cert{i}_Title', (w * .62, .004, .022), (x, sy + .008, z0 + h * .78), GOLD, rot=tilt)]
        for j in range(3): extra.append(box(f'Cert{i}_Line{j}', (w * (.55 - j * .1), .003, .008), (x - .01, sy + .008, z0 + h * (.6 - j * .1)), CLIP, rot=tilt))
        tag(f'cert_{i + 1}', by_prefix(f'Frame{i}_', f'FrameBack{i}') + extra, 11 + i)
    # 페그보드: 툴마다 상징 도구 하나씩
    PEG = mat('pegboard', '#D9C29C'); py_ = -Y + .012
    box('Pegboard', (2.6, .02, .5), (0, py_, 1.17), PEG)
    for k in range(13):
        for r in range(4): cyl(f'PegHole{k}_{r}', .008, .004, (-1.2 + k * .2, py_ + .011, .98 + r * .12), CLIP, rot=(math.pi / 2, 0, 0), v=8)
    yy = py_ + .025; TEAL = mat('teal_tool', '#2F6E6A'); ORNG = mat('orange_tool', '#D0593E'); YEL = mat('yellow_tool', '#E2B04A')
    T = []
    # Rhino: 곡선자
    pts = [(math.cos(t) * .12 * (1 + .35 * math.sin(2 * t)), math.sin(t) * .07 * (1 + .25 * math.cos(3 * t))) for t in [i * 2 * math.pi / 28 for i in range(28)]]
    T.append([flat('Tool1_Curve', pts, .006, (-1.0, yy, 1.18), mat('curve_tool', '#C98F6A'), rot=(math.pi / 2, 0, 0)),
              cyl('Tool1_Hole', .02, .008, (-0.97, yy + .004, 1.19), PEG, rot=(math.pi / 2, 0, 0), v=16)])
    # Creo: 캘리퍼스
    T.append([box('Tool2_Bar', (.03, .008, .3), (-0.6, yy, 1.17), METAL), box('Tool2_JawA', (.09, .008, .02), (-0.56, yy, 1.31), METAL),
              box('Tool2_JawB', (.09, .008, .02), (-0.56, yy, 1.22), METAL), box('Tool2_Slide', (.045, .01, .05), (-0.6, yy + .003, 1.22), CLIP)])
    # Blender: 와이어 큐브
    cube = []; c0 = Vector((-0.2, yy + .08, 1.17)); e = .14
    for a_ in range(3):
        for u in (-1, 1):
            for v in (-1, 1):
                d = [0, 0, 0]; o_ = [0, 0, 0]; d[a_] = e; o_[(a_ + 1) % 3] = u * e / 2; o_[(a_ + 2) % 3] = v * e / 2
                sz = [.008, .008, .008]; sz[a_] = e
                cube.append(box(f'Tool3_E{a_}{u}{v}', tuple(sz), tuple(c0 + Vector(o_)), ORNG, rot=(math.radians(18), math.radians(25), 0)))
    T.append(cube)
    # Figma: 포스트잇 세 장과 펜
    T.append([box('Tool4_Note0', (.1, .006, .1), (0.17, yy, 1.2), YEL), box('Tool4_Note1', (.1, .006, .1), (0.23, yy + .004, 1.15), mat('note_pink', '#E89A8A'), rot=(0, math.radians(8), 0)),
              box('Tool4_Note2', (.1, .006, .1), (0.21, yy + .008, 1.25), mat('note_teal', '#8FC1B5'), rot=(0, math.radians(-6), 0)),
              box('Tool4_Pen', (.016, .012, .22), (0.3, yy + .012, 1.17), CLIP, rot=(0, math.radians(-25), 0))])
    # 3D 프린트: 작은 프린터와 출력물
    T.append([box('Tool5_FrameL', (.02, .06, .22), (0.52, yy + .03, 1.15), CLIP), box('Tool5_FrameR', (.02, .06, .22), (0.68, yy + .03, 1.15), CLIP),
              box('Tool5_Top', (.18, .06, .02), (0.6, yy + .03, 1.26), CLIP), box('Tool5_Bed', (.16, .06, .015), (0.6, yy + .03, 1.06), METAL),
              box('Tool5_Head', (.05, .05, .04), (0.6, yy + .04, 1.2), ORNG), cyl('Tool5_Print', .025, .05, (0.6, yy + .04, 1.09), TEAL, v=12)])
    # AI: 말풍선과 점 세 개
    pts = [(math.cos(t) * .1, math.sin(t) * .065) for t in [i * 2 * math.pi / 24 for i in range(24)]]
    T.append([flat('Tool6_Bubble', pts, .01, (1.0, yy, 1.2), PAPERW, rot=(math.pi / 2, 0, 0)), box('Tool6_Tail', (.04, .01, .04), (0.95, yy, 1.12), PAPERW, rot=(0, math.radians(45), 0))]
             + [cyl(f'Tool6_Dot{k}', .012, .006, (0.96 + k * .04, yy + .008, 1.2), TEAL, rot=(math.pi / 2, 0, 0), v=10) for k in range(3)])
    for o in [bpy.data.objects['Pegboard']] + by_prefix('PegHole') + [o for objs in T for o in objs]: o.location.z += .12
    KR = mat('kraft_tag', '#E9D9B8'); INK_ = mat('tag_ink', '#2A211D')
    def label(nm, txt, loc, size=.03):
        cu = bpy.data.curves.new(nm, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .0015
        fo = bpy.data.objects.new(nm, cu); sc.collection.objects.link(fo); fo.location = loc; fo.rotation_euler = (math.pi / 2, 0, math.pi)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(fo.evaluated_get(dg)); mo = bpy.data.objects.new(nm + '_M', me); sc.collection.objects.link(mo)
        mo.matrix_world = fo.matrix_world.copy(); bpy.data.objects.remove(fo); me.materials.append(INK_); return mo
    for i, (tx_, nm_) in enumerate(zip((-1.0, -0.6, -0.2, 0.22, 0.6, 1.0), ('Rhino', 'Creo', 'Blender', 'Figma', '3D Print', 'AI'))):
        zt = 1.105; w_ = .05 + .022 * len(nm_)
        T[i] += [box(f'Tool{i + 1}_Tag', (w_, .004, .05), (tx_, py_ + .016, zt), KR), cyl(f'Tool{i + 1}_TagPin', .006, .006, (tx_, py_ + .02, zt + .03), CLIP, rot=(math.pi / 2, 0, 0), v=8),
                 label(f'Tool{i + 1}_TagText', nm_, (tx_, py_ + .0195, zt - .002))]
    for i, objs in enumerate(T): tag(f'tool_{i + 1}', objs, 14 + i)
    # 샘플 로스터 (로스팅 역량)
    rx_, rz_ = -1.22, .86
    sr = [box('SR_Base', (.26, .18, .05), (rx_, -Y + .22, rz_ + .025), CLIP), cyl('SR_Drum', .085, .2, (rx_, -Y + .22, rz_ + .14), BODY, rot=(0, math.pi / 2, 0)),
          cyl('SR_Face', .06, .01, (rx_ - .105, -Y + .22, rz_ + .14), DIAL, rot=(0, math.pi / 2, 0)), cyl('SR_Hopper', .04, .08, (rx_ + .03, -Y + .22, rz_ + .26), RING),
          box('SR_Handle', (.012, .012, .1), (rx_ - .13, -Y + .17, rz_ + .1), mat('red', '#711D15'))]
    tag('prop_roaster', sr, 24); grow('prop_roaster', (rx_, -Y + .22, rz_), 1.15)
    tag('skill_log', by_prefix('Book'), 20)
    cups = []
    for j, dx in enumerate((-.12, .12)):
        cups.append(cyl(f'Cup{j}', .07, .07, (.9 + dx, -Y + .21, .86 + .035), BODY))
        cups.append(cyl(f'CupCoffee{j}', .058, .004, (.9 + dx, -Y + .21, .86 + .071), RBEAN))
    tag('prop_cupping', cups, 21)
    tag('intro', [bpy.data.objects['Note'], bpy.data.objects['NotePin']], 22)
    tag('switch', [bpy.data.objects['Switch'], bpy.data.objects['Switch_Lever']], 23)
    tag('door', [bpy.data.objects['Door'], bpy.data.objects['Knob']], 25)
    mx_, my_, mz_ = -X + .02, 1.62, 1.48
    gm = [box('Guide_Frame', (.02, .42, .32), (mx_, my_, mz_), FRAME), box('Guide_Paper', (.004, .36, .26), (mx_ + .013, my_, mz_), PAPER)]
    for k, (oy, oz, wy_, hz_, c_) in enumerate([(-.12, .07, .1, .07, '#C98F6A'), (.04, .07, .18, .07, '#2F6E6A'), (-.06, -.06, .22, .06, '#D9A441'), (.12, -.06, .06, .06, '#8C6E4F')]):
        gm.append(box(f'Guide_Room{k}', (.003, wy_, hz_), (mx_ + .016, my_ + oy, mz_ + oz), mat(f'guide{k}', c_)))
    gm.append(cyl('Guide_Here', .015, .004, (mx_ + .019, my_ + .14, mz_ - .1), mat('seal', '#A8322A'), rot=(0, math.pi / 2, 0), v=12))
    tag('guide', gm, 26)

jazz_bench(); ux_bench(); room_items()


# ================= 포근함: 살림살이 (누르는 물건 아님) =================
GREEN = mat('plant', '#6F7F52', wood=None); GREEN_D = mat('plant_d', '#56663F'); POT = mat('pot', '#B5654A'); POT_D = mat('pot_d', '#8E4B36')
GLASS = mat('jar', '#D9D2C2'); LID = mat('lid', '#5C4A3E'); BEANF = mat('beanfill', '#6B4428'); GBF = mat('gbeanfill', '#9EA27A')
RUG_B = mat('rug_b', '#B5654A', weave=True); RUG_I = mat('rug_i', '#E8DCC4', weave=True); MUG = mat('mug', '#F3EEE4'); COFFEE = mat('coffee', '#3B2416')
APRON = mat('apron', '#7E5A43'); HAT = mat('hat', '#3E5C56'); MATT = mat('doormat', '#8C6E4F', weave=True)
POSTER = [mat('pst_bg', '#E9DCC0'), mat('pst_r', '#B5543C'), mat('pst_t', '#2F5D63'), mat('pst_y', '#D9A441'), mat('pst_k', '#2A211D')]
def plant(name, x, y, z, h=1.0, r=0.17):
    cyl(name + '_Pot', r, r * 1.6, (x, y, z + r * .8), POT)
    cyl(name + '_Rim', r * 1.08, r * .25, (x, y, z + r * 1.6), POT_D)
    for k in range(int(16 * h) + 7):
        a = rnd.uniform(0, 6.28); rr = rnd.uniform(.02, r * 1.3); zz = z + r * 1.6 + rnd.uniform(.05, h * .75)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1, location=(x + rr * math.cos(a), y + rr * math.sin(a), zz))
        o = bpy.context.active_object; o.name = f'{name}_Leaf{k}'
        o.scale = (rnd.uniform(.035, .06) * h, rnd.uniform(.008, .012), rnd.uniform(.1, .17) * h); o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.7, .7), a)
        o.data.materials.append(GREEN if k % 3 else GREEN_D)
        for p_ in o.data.polygons: p_.use_smooth = True
# 바닥 가운데 큰 러그 (테두리 + 안쪽)
box('RugBig_Border', (2.4, 1.6, 0.01), (0, -0.1, 0.005), RUG_B)
box('RugBig_In', (2.1, 1.3, 0.012), (0, -0.1, 0.007), RUG_I)
# 북(작업벽): 탁상 스탠드, 컵, 노트 더미, 위 선반의 원두 병과 작은 화분
lx = -1.38
cyl('DeskLamp_Base', .07, .02, (lx, byy + .1, Zb + .01), LID)
box('DeskLamp_Arm', (.015, .015, .38), (lx + .05, byy + .1, Zb + .2), METAL, rot=(0, math.radians(-12), 0))
cyl('DeskLamp_Shade', .085, .11, (lx + .12, byy + .05, Zb + .40), mat('shade2', '#3E5C56'), rot=(math.radians(-25), 0, 0))
cyl('DeskLamp_Glow', .075, .004, (lx + .12, byy + .025, Zb + .345), GLOW, rot=(math.radians(-25), 0, 0))
cx_ = 0.45
cyl('Cup_Saucer', .075, .012, (cx_, byy - .16, Zb + .006), MUG); cyl('Cup_Body', .042, .085, (cx_, byy - .16, Zb + .055), MUG)
cyl('Cup_Coffee', .036, .004, (cx_, byy - .16, Zb + .096), COFFEE); box('Cup_Handle', (.025, .012, .04), (cx_ + .05, byy - .16, Zb + .06), MUG)
for i_ in range(3): box(f'Notes{i_}', (.22, .16, .02), (1.42, byy - .05, Zb + .01 + i_ * .021), [PAPER, mat('note_c', '#C9B79A'), PAPER][i_], rot=(0, 0, math.radians(rnd.uniform(-6, 6))))
box('JarShelf', (2.2, .2, .035), (0, Y - .1, 1.62), SHELF)
for i_, jx in enumerate((-0.85, -0.55, -0.25, 0.25, 0.55)):
    cyl(f'Jar{i_}', .055, .17, (jx, Y - .11, 1.64 + .085), GLASS); cyl(f'JarFill{i_}', .05, .11, (jx, Y - .17, 1.64 + .06), [BEANF, GBF, BEANF, mat('teaf', '#7A6248'), GBF][i_])
    cyl(f'JarLid{i_}', .058, .03, (jx, Y - .11, 1.64 + .185), LID)
plant('ShelfPlant', 0.85, Y - .11, 1.64, h=.35, r=.07)
# 동(사진벽): 구석의 큰 화분
plant('CornerPlant', X - .35, Y - .4, 0, h=1.25, r=.2)
# 남(도구벽): 수납장 위 작은 화분, 벽시계
plant('CabPlant', 1.38, -Y + .22, .86, h=.4, r=.08)
cyl('Clock', .16, .03, (1.75, -Y + .02, 2.05), MUG, rot=(math.pi / 2, 0, 0)); cyl('ClockRim', .17, .02, (1.75, -Y + .012, 2.05), LID, rot=(math.pi / 2, 0, 0))
cyl('ClockPin', .012, .01, (1.75, -Y + .04, 2.05), CLIP, rot=(math.pi / 2, 0, 0), v=10)
# 서(입구): 앞치마 걸이, 문 앞 매트, 바우하우스 포스터
box('HookRail', (.04, .7, .05), (-X + .02, -1.25, 1.75), SHELF)
for i_, hy in enumerate((-1.45, -1.25, -1.05)): cyl(f'Peg{i_}', .012, .06, (-X + .06, hy, 1.73), METAL, rot=(0, math.pi / 2, 0))
flat('Apron', [(-.2, 0), (.2, 0), (.18, .55), (.1, .7), (-.1, .7), (-.18, .55)], .015, (-X + .05, -1.42, 1.02), APRON, rot=(math.pi / 2, 0, math.pi / 2))
cyl('Hat', .13, .07, (-X + .09, -1.05, 1.62), HAT, rot=(0, math.pi / 2, 0))
box('DoorMat', (.55, .8, .012), (-X + .45, .25, .006), MATT)
px_, pz_ = -0.6, 1.45
box('Poster_Frame', (.02, .52, .72), (-X + .01, px_, pz_), FRAME); box('Poster_BG', (.004, .46, .66), (-X + .025, px_, pz_), POSTER[0])
cyl('Poster_Circle', .13, .004, (-X + .03, px_ + .06, pz_ + .12), POSTER[1], rot=(0, math.pi / 2, 0))
box('Poster_Bar', (.004, .36, .06), (-X + .031, px_, pz_ - .12), POSTER[2]); box('Poster_Tri', (.004, .12, .12), (-X + .031, px_ - .12, pz_ - .22), POSTER[3])
box('Poster_Line', (.004, .30, .012), (-X + .031, px_ + .02, pz_ + .27), POSTER[4])


# ---- 창문과 노을, 커튼 (사진벽 오른쪽) ----
def emissive(name, stops, axis='Z'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    N.remove(N['Principled BSDF']); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); rp = N.new('ShaderNodeValToRGB')
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    L.new(tc.outputs['Generated'], sp.inputs[0]); L.new(sp.outputs[axis], rp.inputs[0]); L.new(rp.outputs[0], em.inputs['Color']); L.new(em.outputs[0], N['Material Output'].inputs[0])
    cr = rp.color_ramp
    for i_, (pos, col) in enumerate(stops):
        e = cr.elements[i_] if i_ < 2 else cr.elements.new(pos); e.position = pos; e.color = lin(col)
    return m
SUNSET = emissive('sunset', [(0.0, '#E58A4E'), (0.45, '#F2B46E'), (1.0, '#F6DDB0')])
wy, wz, ww, wh = -1.52, 1.55, 0.66, 0.92
box('Window_Glass', (0.01, ww, wh), (X - 0.012, wy, wz), SUNSET)
for j, (sz, lc) in enumerate([((0.06, ww + .08, .05), (X - .03, wy, wz + wh / 2)), ((0.06, ww + .08, .07), (X - .04, wy, wz - wh / 2)),
                             ((0.06, .05, wh), (X - .03, wy - ww / 2, wz)), ((0.06, .05, wh), (X - .03, wy + ww / 2, wz)),
                             ((0.04, .03, wh), (X - .03, wy, wz)), ((0.04, ww, .03), (X - .03, wy, wz + .08))]):
    box(f'Window_Frame{j}', sz, lc, SHELF)
box('Window_Sill', (0.16, ww + .16, .035), (X - .08, wy, wz - wh / 2 - .045), SHELF)
CURT = mat('curtain', '#C98F6A', weave=True); ROD = METAL
cyl('Curtain_Rod', .012, ww + .7, (X - .09, wy, wz + wh / 2 + .12), ROD, rot=(math.pi / 2, 0, 0), v=12)
for side, cy_ in ((-1, wy - ww / 2 - .14), (1, wy + ww / 2 + .14)):
    pts = [(-.13 + .26 * t / 16, .018 * math.sin(t * 1.4)) for t in range(17)] + [(.13 - .26 * t / 16, .018 * math.sin((16 - t) * 1.4) + .02) for t in range(17)]
    o = flat(f'Curtain_{side}', pts, wh + .32, (X - .07, cy_, wz - .07), CURT, rot=(0, 0, math.pi / 2))
plant('SillPlant', X - .08, wy - .2, wz - wh / 2 - .03, h=.28, r=.055)
tag('curtain_l', [bpy.data.objects['Curtain_-1']], 30); tag('curtain_r', [bpy.data.objects['Curtain_1']], 31)
# ---- 줄 전구 (작업벽 위) ----
BULB = emissive('bulb', [(0.0, '#FFB024'), (1.0, '#FFD66A')]); BULB.node_tree.nodes['Emission'].inputs['Strength'].default_value = 6.0
WIRE = CLIP
n_ = 17
for i_ in range(n_):
    t = i_ / (n_ - 1); x_ = -1.85 + 3.7 * t; z_ = 2.46 - .22 * math.sin(math.pi * t)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.032, location=(x_, Y - .06, z_ - .04)); bb_ = bpy.context.active_object; bb_.name = f'Bulb{i_}'; bb_.data.materials.append(BULB)
    if i_ < n_ - 1:
        t2 = (i_ + 1) / (n_ - 1); x2 = -1.85 + 3.7 * t2; z2 = 2.46 - .22 * math.sin(math.pi * t2)
        L_ = math.hypot(x2 - x_, z2 - z_); ang = math.atan2(z2 - z_, x2 - x_)
        box(f'Wire{i_}', (L_, .006, .006), ((x_ + x2) / 2, Y - .06, (z_ + z2) / 2), WIRE, rot=(0, -ang, 0))


# ================= 집 바깥: 첫 화면 현관 (입구벽 바깥쪽) =================
EXT = []
def ext(o): EXT.append(o); return o
EXTW = mat('ext_wall', '#D8C3A0'); EXTD = mat('ext_trim', '#5C4A3E', wood=(1, 1, 24)); GROUND = mat('ground', '#B7A486')
DOORX = mat('door_ext', '#7A5644', wood=(2, 22, 1)); STEP = mat('step', '#CDBB9C')
ex_x, dy_, dw_, dh_ = -X - 0.16, 0.25, 1.0, 2.05
# 바깥벽: 문 자리를 뚫는다
ewall = ext(box('Ext_Wall', (0.1, 7.0, 3.8), (ex_x, dy_, 1.7), EXTW))
cut = box('Ext_Cut', (0.4, dw_, dh_), (ex_x, dy_, dh_ / 2), EXTW)
bm_ = ewall.modifiers.new('door', 'BOOLEAN'); bm_.object = cut; bm_.operation = 'DIFFERENCE'
bpy.context.view_layer.objects.active = ewall; bpy.ops.object.modifier_apply(modifier='door'); bpy.data.objects.remove(cut)
ext(box('Ext_Ground', (3.0, 7.0, 0.1), (ex_x - 1.5, dy_, -0.05), GROUND))
ext(box('Ext_Step', (0.45, 1.5, 0.08), (ex_x - 0.27, dy_, 0.04), STEP))
for j, (sz, lc) in enumerate([((0.08, dw_ + .2, .1), (ex_x - .08, dy_, dh_ + .05)), ((0.08, .1, dh_), (ex_x - .08, dy_ - dw_ / 2 - .05, dh_ / 2)),
                             ((0.08, .1, dh_), (ex_x - .08, dy_ + dw_ / 2 + .05, dh_ / 2))]):
    ext(box(f'Ext_Trim{j}', sz, lc, EXTD))
ext(box('Ext_Canopy', (0.55, 1.6, 0.07), (ex_x - .28, dy_, dh_ + .35), EXTD))
for j, yy in enumerate((dy_ - .7, dy_ + .7)): ext(box(f'Ext_Bracket{j}', (0.4, .04, .04), (ex_x - .2, yy, dh_ + .25), EXTD, rot=(0, math.radians(35), 0)))
ext(box('Ext_Lamp', (0.1, .14, .22), (ex_x - .1, dy_ + .85, 1.75), EXTD)); ext(box('Ext_LampGlow', (0.02, .1, .16), (ex_x - .155, dy_ + .85, 1.75), GLOW))
ext(box('Ext_Plate', (0.03, .36, .17), (ex_x - .07, dy_ - .95, 1.62), EXTD))
for nm_, body_, size_, zz_ in (('Ext_PlateText', 'SaI', .1, 1.585),):
    bpy.ops.object.text_add(location=(ex_x - .09, dy_ - .95 + .1, zz_), rotation=(math.pi / 2, 0, -math.pi / 2))
    tx_ = bpy.context.active_object; tx_.name = nm_; tx_.data.body = body_; tx_.data.size = size_; tx_.data.materials.append(mat('cream_t', '#F0D29F')); ext(tx_)
ext(box('Ext_Mat', (0.45, .8, .015), (ex_x - .3, dy_, .09), MATT))
pot_before = set(o.name for o in bpy.data.objects); plant('Ext_Plant', ex_x - .35, dy_ - 1.1, 0, h=.75, r=.16)
for o in bpy.data.objects:
    if o.name not in pot_before: ext(o)
door_leaf = ext(box('Ext_Door', (0.05, dw_ - .01, dh_ - .01), (ex_x, dy_, dh_ / 2), DOORX))
for j, zz in enumerate((1.45, .55)): ext(box(f'Ext_DoorPanel{j}', (0.01, dw_ - .26, .75), (ex_x - .03, dy_, zz), mat('door_ext_d', '#6A4A3A')))
ext(cyl('Ext_Knob', .035, .05, (ex_x - .05, dy_ + .38, 1.0), METAL, rot=(0, math.pi / 2, 0), v=20))
EXT_DOOR = {'Ext_Door', 'Ext_DoorPanel0', 'Ext_DoorPanel1', 'Ext_Knob'}

# ---------- 빛: 펜던트 아래로 넓은 원뿔 ----------
for nm, shadow in (('lit_sh', True), ('lit_nosh', False)):
    ld = bpy.data.lights.new(nm, 'SPOT'); ld.energy = 900; ld.spot_size = math.radians(146); ld.spot_blend = 0.06; ld.color = (1.0, .8, .58)
    ld.shadow_soft_size = 0.02; ld.use_shadow = shadow; ld.color = (1.0, .8, .58)
    lo = bpy.data.objects.new(nm, ld); lo.location = (0, 0, ZH - 0.75); sc.collection.objects.link(lo)
    if not sc.view_layers[0].lightgroups.get(nm): sc.view_layers[0].lightgroups.add(name=nm)
    lo.lightgroup = nm

for nm, shadow in (('lit_sh', True), ('lit_nosh', False)):
    ld = bpy.data.lights.new(nm + '_desk', 'SPOT'); ld.energy = 220; ld.spot_size = math.radians(85); ld.spot_blend = .25
    ld.shadow_soft_size = .02; ld.use_shadow = shadow; ld.color = (1.0, .82, .6)
    lo = bpy.data.objects.new(nm + '_desk', ld); lo.location = (-1.38 + .12, Y - .34 + .0, .78 + .33); lo.rotation_euler = (math.radians(-25), 0, 0)
    sc.collection.objects.link(lo); lo.lightgroup = nm
for nm, shadow in (('lit_sh', True), ('lit_nosh', False)):
    ld = bpy.data.lights.new(nm + '_win', 'AREA'); ld.energy = 260; ld.size = .6; ld.size_y = .85; ld.shape = 'RECTANGLE'
    ld.use_shadow = False; ld.color = (1.0, .72, .45)   # 창빛은 그림자 없이: 옆벽에 흐린 얼룩이 생기지 않게
    lo = bpy.data.objects.new(nm + '_win', ld); lo.location = (X - .05, -1.52, 1.55); lo.rotation_euler = (0, math.radians(55), 0)
    sc.collection.objects.link(lo); lo.lightgroup = nm
for nm, shadow in (('lit_sh', True), ('lit_nosh', False)):
    ld = bpy.data.lights.new(nm + '_porch', 'SPOT'); ld.energy = 500; ld.spot_size = math.radians(120); ld.spot_blend = .5
    ld.use_shadow = False; ld.color = (1.0, .82, .6)
    lo = bpy.data.objects.new(nm + '_porch', ld); lo.location = (-X - .7, .25, 2.6); lo.rotation_euler = (0, math.radians(-15), 0)
    sc.collection.objects.link(lo); lo.lightgroup = nm
# 빗금용 빛: 천장 가까이 높은 점광원(그림자 있음/없음). 선반·물건 아래로 짧은 그림자를 만든다.
for nm, shadow in (('hatch_sh', True), ('hatch_nosh', False)):
    ld = bpy.data.lights.new(nm, 'POINT'); ld.energy = 300; ld.shadow_soft_size = 0.12; ld.use_shadow = shadow
    lo = bpy.data.objects.new(nm, ld); lo.location = (0, 0, ZH - 0.12); sc.collection.objects.link(lo)
    sc.view_layers[0].lightgroups.add(name=nm); lo.lightgroup = nm
# 빛줄기: 램프에서 아래로 퍼지는 얇은 원뿔 껍질(투명 + 아주 약한 발광) → 쐐기 모양 빛
bm = bpy.data.materials.new('beam'); bm.use_nodes = True; nt = bm.node_tree; N, L = nt.nodes, nt.links
N.remove(N['Principled BSDF']); tr = N.new('ShaderNodeBsdfTransparent'); em = N.new('ShaderNodeEmission')
em.inputs['Color'].default_value = lin('#FFF4DE'); em.inputs['Strength'].default_value = 0.02
ad = N.new('ShaderNodeAddShader'); L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], N['Material Output'].inputs[0])
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.95 * math.tan(math.radians(58)), radius2=0.20, depth=1.95, end_fill_type='NOTHING', location=(0, 0, 1.95 / 2))
beam = bpy.context.active_object; beam.name = 'Beam'; beam.data.materials.append(bm)
beam.visible_shadow = False; beam.visible_diffuse = False; beam.visible_glossy = False
noline = bpy.data.collections.new('NoLine'); sc.collection.children.link(noline)
room_c = bpy.data.collections.new('Room'); sc.collection.children.link(room_c)
for o in list(sc.collection.objects):
    if o.type == 'MESH':
        sc.collection.objects.unlink(o); (noline if o is beam else room_c).objects.link(o)
for n in ('Lamp_Cord', 'Lamp_Shade', 'Lamp_Glow'): bpy.data.objects[n].visible_shadow = False

# ---------- 렌더 설정 ----------
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.25, 0.23, 0.2, 1)
w.light_settings.distance = 0.25                    # AO 거리: 물건 둘레 그늘 → 빗금 자리
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48;
# 그래픽카드 쓰기: OPTIX(RTX) → CUDA → HIP(AMD) → ONEAPI(Intel) 순서로 시도, 없으면 CPU
sc.cycles.device = 'CPU'
try:
    cp = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            cp.compute_device_type = kind; cp.get_devices()
            gpus = [d for d in cp.devices if d.type == kind]
            if gpus:
                for d in cp.devices: d.use = d.type == kind
                sc.cycles.device = 'GPU'; print('GPU:', kind, [d.name for d in gpus]); break
        except Exception: pass
except Exception as e: print('GPU setup failed', e)
print('render device', sc.cycles.device, flush=True)
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
if os.environ.get('SAI_TEST'): sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 384, 256, 4
sc.view_settings.view_transform = 'Standard'
vl = sc.view_layers[0]
vl.use_pass_diffuse_color = vl.use_pass_diffuse_direct = vl.use_pass_ambient_occlusion = vl.use_pass_emit = True
vl.use_pass_object_index = True
sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'
fs = vl.freestyle_settings; fs.as_render_pass = True; fs.crease_angle = math.radians(135)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new('ink')
ls.select_silhouette = ls.select_border = ls.select_crease = True; ls.select_contour = True
st = ls.linestyle or bpy.data.linestyles.new('ink'); ls.linestyle = st
st.color = (0.012, 0.008, 0.006); st.thickness = 2.4
nz = st.thickness_modifiers.new('wobble', 'NOISE'); nz.amplitude = 1.2; nz.period = 60
gn = st.geometry_modifiers.new('hand', 'PERLIN_NOISE_1D'); gn.amplitude = 0.7; gn.frequency = 12
if hasattr(sc.render.image_settings, 'media_type'): sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth = '16'

vl.layer_collection.children['NoLine'].exclude = True
vb = sc.view_layers.new('Beam'); vb.use_freestyle = False; vb.use_pass_emit = True
vb.layer_collection.children['Room'].holdout = True
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
JAZZ_BENCH = {'tea', 'beanbag', 'roaster'}; UX_BENCH = {'ux_proto', 'ux_mobility', 'ux_research'}
ALL_ITEM = {n for v in ITEMS.values() for n in v['objects']}
def item_objs(keys): return {n for k in keys for n in ITEMS[k]['objects']}
VARIANTS = {'base': set(), 'jazz': set(ITEMS) - UX_BENCH, 'ux': set(ITEMS) - JAZZ_BENCH}
BENCH_SHOTS = {'corner_work-photo', 'corner_entry-work', 'dollhouse_NE', 'front_work', 'front_photo', 'front_entry', 'front_tool'}
EXT_NAMES = {o.name for o in EXT}
from bpy_extras.object_utils import world_to_camera_view
for name in SHOTS:
    s_ = CAMS[name]
    if name == 'exterior':
        cam.location = s_['location']; cam.rotation_euler = s_['rotation_euler']; cd.type = 'PERSP'; cd.lens = s_['lens_mm']; cd.shift_y = s_['shift_y']
        sc.render.film_transparent = True
        for part, keep in (('wall', EXT_NAMES - EXT_DOOR), ('door', EXT_DOOR)):
            for o in sc.objects:
                if o.type in ('MESH', 'FONT'): o.hide_render = o.name not in keep
            sc.render.filepath = f'{OUT}/exterior__{part}.exr'; bpy.ops.render.render(write_still=True)
        bpy.context.view_layer.update()
        corners = [Vector((ex_x - .03, dy_ + sy_ * dw_ / 2, sz_ * dh_)) for sy_ in (-1, 1) for sz_ in (0, 1)]
        pts = [world_to_camera_view(sc, cam, c) for c in corners]
        W_, H_ = sc.render.resolution_x, sc.render.resolution_y
        json.dump({'doorway': [min(p.x for p in pts) * W_, (1 - max(p.y for p in pts)) * H_, max(p.x for p in pts) * W_, (1 - min(p.y for p in pts)) * H_],
                   'hinge': 'right'}, open(f'{OUT}/exterior.json', 'w'))
        sc.render.film_transparent = False
        continue
    cam.location = s_['location']; cam.rotation_euler = s_['rotation_euler']
    cd.type = s_['type']; cd.sensor_width = 36
    cd.shift_y = s_.get('shift_y', 0.0)
    if s_['type'] == 'PERSP': cd.lens = s_['lens_mm']
    else: cd.ortho_scale = s_['ortho_scale']
    for var, keys in VARIANTS.items():
        if var == 'ux' and name not in BENCH_SHOTS: continue
        show = item_objs(keys)
        for o in sc.objects:
            if o.type == 'FONT': o.hide_render = True
            if o.type != 'MESH': continue
            hidden = o.name in s_['hidden'] or ((o.name.startswith('Lamp') or o.name == 'Beam') and 'Ceiling' in s_['hidden'])
            if o.name in ALL_ITEM: hidden = hidden or o.name not in show
            if o.name in EXT_NAMES: hidden = True
            o.hide_render = hidden
        sc.render.filepath = f'{OUT}/{name}__{var}.exr'; bpy.ops.render.render(write_still=True)
json.dump({k: v['index'] for k, v in ITEMS.items()}, open(f'{OUT}/items.json', 'w'), indent=1)
anim = {}
for name in SHOTS:
    if name not in CAMS or name == 'exterior': continue
    s_ = CAMS[name]; cam.location = s_['location']; cam.rotation_euler = s_['rotation_euler']; cd.type = 'PERSP'; cd.lens = s_['lens_mm']; cd.shift_y = s_.get('shift_y', 0)
    bpy.context.view_layer.update()
    c_ = world_to_camera_view(sc, cam, Vector((1.75, -Y + .04, 2.05))); e_ = world_to_camera_view(sc, cam, Vector((1.75 + .15, -Y + .04, 2.05)))
    W_, H_ = sc.render.resolution_x, sc.render.resolution_y
    if 0 < c_.x < 1 and 0 < c_.y < 1 and c_.z > 0:
        anim.setdefault(name, {})['clock'] = [c_.x * W_, (1 - c_.y) * H_, abs(e_.x - c_.x) * W_, abs(e_.y - c_.y) * H_ + 0.0]
    tl = []
    for (tx, ty, hw, z0_, z1_) in TUBES:
        q = [world_to_camera_view(sc, cam, Vector((tx + dx, ty, zz))) for dx in (-hw, hw) for zz in (z0_, z1_)]
        if all(0 < v.x < 1 and 0 < v.y < 1 and v.z > 0 for v in q):
            tl.append([min(v.x for v in q) * W_, (1 - max(v.y for v in q)) * H_, max(v.x for v in q) * W_, (1 - min(v.y for v in q)) * H_])
    if tl: anim.setdefault(name, {})['tubes'] = tl
json.dump(anim, open(f'{OUT}/anim.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/sai_room_styled.blend')
print('done')

"""SaI 재즈 작업벽 · 3차 (Blender 5.x)

2차에서 유지: 정사영 정면 카메라, 12단 그리드(여백 96px, 1m = 400px), Project 제목, 작업대, 세 물건의 중심 위치
3차에서 바뀐 것
- 로스터기: ROASTOA 실제 형상(제품 사진 장면의 앞에서 보이는 외장). 형상은 고치지 않고 크기·색만 맞춘다
- 세 물건 윗선을 한 줄에 맞춤 (비례 금지대 1.00 ≤ r < 1.25 회피: 높이 r = 1.00)
- 정보: 티백 안 찻잎과 꼬리표 글자, 열린 생두봉투 위 생두 더미와 흘린 생두, 로스터 관 속 원두
- 선: 바깥선 2.4px / 접힘·연결부 내부선 1.2px / 거친 선은 종이 물건(티백·생두봉투)에만
- 명암: 면 방향에 따라 2~3단으로 끊어 칠함
- 재질: 티백 종이 섬유, 생두봉투 접힌 면 고운 점, 로스터 관은 옅게 비침 + 짧은 흰 반사선, 다이얼 얇은 크림 링
- SaI 명판: 반듯한 짙은 판 두 장 사이 #732210 층이 왼쪽은 판과 맞고 오른쪽만 불룩하게 밀려 나옴
사용: python build_jazz_wall_v3.py <out_dir>   (ROASTOA_BLEND 환경변수로 원본 장면 경로 지정)
"""
import bpy, bmesh, math, sys, os, random, json
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else '.'
os.makedirs(OUT, exist_ok=True)
SRC = os.environ.get('ROASTOA_BLEND', '/home/claude/blender/src/REF_P01.blend')
FONT_TITLE = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
FONT_SMALL = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
rnd = random.Random(11)

SW = dict(ink='#1A1110', brown='#341D1C', red='#711D15', orange='#D0593E', cream='#F0D29F', terra='#BC795C', teal='#196271')
import sys as _s; _s.path.insert(0,'/home/claude/site_build/blender')
import sai_lib
MODE=os.environ.get('SAI_MODE','jazz')
PAL = dict(sai_lib.JAZZ if MODE=='jazz' else sai_lib.UX)
def hex2lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]

# ---------- 그리드 ----------
W_PX, H_PX, PPM = 1600, 1000, 400.0
MARGIN, COLS, GUT = 96, 12, 24
COL_W = (W_PX - 2 * MARGIN - (COLS - 1) * GUT) / COLS
BENCH_H, DESK_Y = 0.78, 700
CAM_Z = BENCH_H + (DESK_Y - H_PX / 2) / PPM
def wx(px): return (px - W_PX / 2) / PPM
def wz(py): return CAM_Z + (H_PX / 2 - py) / PPM
def col_x(i, frac=0.0): return MARGIN + i * (COL_W + GUT) + frac * COL_W
CENTERS_PX = [col_x(3, 0.5), col_x(6, 0.5), col_x(9, 0.5)]
TOP_H = 0.54 * 1.93                        # 세 물건 공통 윗선 (작업대 위 높이, 약 1.04m)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; root = scene.collection
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or root).children.link(c); return c
C_room, C_bench = coll('Room'), coll('Workbench')
C_tea, C_bean, C_roast = coll('Obj_Teabag'), coll('Obj_BeanBag'), coll('Obj_Roaster')
C_gfx, C_cam = coll('Graphics'), coll('Camera')
C_lines = coll('LINES (선 그리기 대상)')
L_CLEAN, L_ROUGH, L_INNER, L_SMALL, L_ROASTER = (coll(n, C_lines) for n in ('L_clean', 'L_rough', 'L_inner', 'L_small', 'L_roaster'))
C_shadow = coll('NoOutline')

# ---------- 재질: 색면 + 면 방향 2~3단 명암 + 선택 질감 ----------
LIGHT = Vector((-0.40, -0.75, 0.55)).normalized()
def mat(name, hexcol, alpha=1.0, tone=True, tex=None, tex_amt=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission')
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = hex2lin(hexcol)
    col = rgb.outputs[0]
    if tone:
        geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = LIGHT
        ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
        cr.elements[0].position = 0.0; cr.elements[0].color = (0.80, 0.80, 0.80, 1)
        cr.elements[1].position = 0.30; cr.elements[1].color = (0.91, 0.91, 0.91, 1)
        e = cr.elements.new(0.62); e.color = (1, 1, 1, 1)
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        L.new(geo.outputs['Normal'], dot.inputs[0]); L.new(dot.outputs['Value'], ramp.inputs[0])
        L.new(col, mul.inputs['A']); L.new(ramp.outputs[0], mul.inputs['B']); col = mul.outputs['Result']
    if tex:
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
        L.new(tc.outputs['Object'], mp.inputs[0])
        if tex == 'fiber':                     # 길게 늘린 노이즈 = 종이 섬유
            mp.inputs['Scale'].default_value = (14, 14, 220)
            t = N.new('ShaderNodeTexNoise'); t.inputs['Detail'].default_value = 6
            L.new(mp.outputs[0], t.inputs['Vector']); val = t.outputs['Fac']
            thr = N.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.55; thr.inputs['From Max'].default_value = 0.75
            L.new(val, thr.inputs['Value']); val = thr.outputs['Result']
        else:                                  # 'dots': 보로노이 거리 → 고운 점
            mp.inputs['Scale'].default_value = (150, 150, 150)
            t = N.new('ShaderNodeTexVoronoi'); L.new(mp.outputs[0], t.inputs['Vector'])
            thr = N.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.22; thr.inputs['From Max'].default_value = 0.16
            L.new(t.outputs['Distance'], thr.inputs['Value']); val = thr.outputs['Result']
        dark = N.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'
        mamt = N.new('ShaderNodeMath'); mamt.operation = 'MULTIPLY'; mamt.inputs[1].default_value = tex_amt
        L.new(val, mamt.inputs[0]); L.new(mamt.outputs[0], dark.inputs['Factor'])
        L.new(col, dark.inputs['A']); dark.inputs['B'].default_value = (0.55, 0.45, 0.38, 1); col = dark.outputs['Result']
    L.new(col, em.inputs['Color'])
    if alpha < 1:
        tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
        L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
    else:
        L.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = hex2lin(hexcol)[:3] + [alpha]
    return m

def put(o, c, *lines):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    c.objects.link(o)
    for lc in lines: lc.objects.link(o)
    return o
def box(name, c, size, loc, m, bevel=0.0, segs=3, lines=()):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = segs
    o.data.materials.append(m); return put(o, c, *lines)
def cyl(name, c, r, depth, loc, m, rot=(0, 0, 0), verts=48, lines=()):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return put(o, c, *lines)
def flat_shape(name, c, pts, t, loc, m, lines=()):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, -t / 2, z)) for x, z in pts]; b = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    bm.faces.new(f); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((f[j], f[i], b[i], b[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; c.objects.link(o); o.data.materials.append(m)
    return put(o, c, *lines)
def bean(name, c, loc, size, m, lines=()):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (size, size * 0.72, size * 0.62)
    o.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(0, math.pi))
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return put(o, c, *lines)
def contact_shadow(name, w, d, loc):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.001, location=loc, vertices=48)
    o = bpy.context.active_object; o.name = name; o.scale = (w, d, 1)
    o.data.materials.append(mat('M_shadow', PAL['shadow'], alpha=0.25, tone=False)); return put(o, C_shadow)
def label_text(name, c, body, size, loc, m, font=FONT_SMALL):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.name = name; t.data.body = body; t.data.size = size
    if os.path.exists(font): t.data.font = bpy.data.fonts.load(font)
    t.data.materials.append(m); return put(t, c, C_shadow)

# ---------- 방 · 작업대 ----------
box('Wall', C_room, (6.0, 0.05, 4.0), (0, 0.6, 2.0), mat('M_wall', PAL['wall'], tone=False))
box('Wall_Low', C_room, (6.0, 0.051, 1.02), (0, 0.598, 0.51), mat('M_wall_low', PAL['wall_low'], tone=False), lines=(L_CLEAN,))
box('Baseboard', C_room, (6.0, 0.07, 0.10), (0, 0.57, 0.05), mat('M_base', PAL['base']), lines=(L_CLEAN,))
box('Floor', C_room, (6.0, 3.0, 0.02), (0, -0.9, -0.01), mat('M_floor', PAL['floor'], tone=False))
TOP_T = 0.07
box('Bench_Top', C_bench, (4.6, 0.62, TOP_T), (0, 0.25, BENCH_H - TOP_T / 2), mat('M_bench', PAL['bench']), lines=(L_CLEAN,))
box('Bench_Apron', C_bench, (4.6, 0.02, 0.12), (0, -0.05, BENCH_H - TOP_T - 0.06), mat('M_bench_dark', PAL['bench_dark']), lines=(L_CLEAN,))
for i, x in enumerate((-1.55, 1.55)):
    box(f'Bench_Leg_{i}', C_bench, (0.08, 0.08, BENCH_H - TOP_T), (x, 0.0, (BENCH_H - TOP_T) / 2), mat('M_bench', PAL['bench']), lines=(L_CLEAN,))
Z = BENCH_H

# ---------- 1) 티백 · 홍차 브랜딩: 비치는 종이 속 찻잎, 꼬리표 글자, 흘린 잎 ----------
tx = wx(CENTERS_PX[0])
bw, bh, bt = 0.50, 0.66, 0.06
hw, sh = bw / 2, bh * 0.74
flat_shape('Teabag_Bag', C_tea, [(-hw, 0), (hw, 0), (hw, sh), (hw * 0.5, bh * 0.9), (-hw * 0.5, bh * 0.9), (-hw, sh)], bt, (tx, 0.22, Z),
           mat('M_tea', PAL['tea'], alpha=0.62, tex='fiber', tex_amt=0.35), lines=(L_ROUGH,))
flat_shape('Teabag_Fold', C_tea, [(-hw * 0.5, 0), (hw * 0.5, 0), (hw * 0.38, bh * 0.1), (-hw * 0.38, bh * 0.1)], bt * 1.1, (tx, 0.22, Z + bh * 0.9),
           mat('M_tea_dark', PAL['tea_dark'], tex='fiber', tex_amt=0.5), lines=(L_ROUGH, L_INNER))
box('Teabag_Seam', C_tea, (bw * 0.92, 0.004, 0.010), (tx, 0.22 - bt / 2 - 0.003, Z + bh * 0.10), mat('M_tea_dark', PAL['tea_dark']), lines=(L_INNER,))
M_leaf = mat('M_leaf', PAL['leaf'])
for k in range(70):                          # 아래쪽 6할에 모인 찻잎 조각이 종이 너머로 비친다
    lx = tx + rnd.uniform(-hw * 0.82, hw * 0.82); lz = Z + rnd.uniform(0.03, bh * 0.50)
    s = rnd.uniform(0.014, 0.028); a = rnd.uniform(0, math.pi)
    pts = [(math.cos(a) * s * 1.9 * math.cos(t) - math.sin(a) * s * 0.55 * math.sin(t), math.sin(a) * s * 1.9 * math.cos(t) + math.cos(a) * s * 0.55 * math.sin(t)) for t in [i * math.pi / 5 for i in range(10)]]   # 가늘고 긴 잎 조각
    flat_shape(f'Teabag_LeafIn_{k}', C_tea, pts, 0.004, (lx, 0.22 + rnd.uniform(-0.012, 0.012), lz), M_leaf, lines=())
    put(bpy.data.objects[f'Teabag_LeafIn_{k}'], C_tea, C_shadow)
box('Teabag_Staple', C_tea, (0.05, 0.07, 0.016), (tx, 0.21, Z + bh * 0.975), mat('M_ring', PAL['ring']), lines=(L_INNER,))
apex = Z + TOP_H
cu = bpy.data.curves.new('Teabag_String', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
for bp, (x, z) in zip(sp.bezier_points, [(0, Z + bh), (0.15, apex - 0.004), (hw + 0.12, Z + bh * 0.80)]):
    bp.co = (tx + x, 0.19, z); bp.handle_left_type = bp.handle_right_type = 'AUTO'
so = bpy.data.objects.new('Teabag_String', cu); C_tea.objects.link(so); so.data.materials.append(mat('M_string', PAL['string'], tone=False))
put(so, C_tea, L_SMALL)
lx, lz = tx + hw + 0.12, Z + bh * 0.80 - 0.11
box('Teabag_Label', C_tea, (0.20, 0.01, 0.19), (lx, 0.185, lz), mat('M_label', PAL['label'], tex='fiber', tex_amt=0.2), lines=(L_ROUGH,))
box('Teabag_LabelBand', C_tea, (0.20, 0.012, 0.05), (lx, 0.182, lz + 0.07), mat('M_teal', PAL['teal']), lines=(L_INNER,))
label_text('Teabag_Label_Text', C_tea, 'BLACK\nTEA', 0.050, (lx - 0.085, 0.176, lz - 0.005), mat('M_ink_flat', PAL['ink'], tone=False))
label_text('Teabag_Band_Text', C_tea, 'SaI tea', 0.030, (lx - 0.085, 0.174, lz + 0.060), mat('M_cream_flat', PAL['cream'], tone=False))
for k, (dx, dy) in enumerate([(-0.20, -0.12), (-0.08, -0.16), (0.30, -0.14)]):   # 상판에 흘린 마른 잎
    a = rnd.uniform(0, math.pi); s = 0.03
    pts = [(math.cos(a + t * math.pi / 3) * s * (1.7 if t % 3 == 0 else 0.8), math.sin(a + t * math.pi / 3) * s * 0.7) for t in range(6)]
    o = flat_shape(f'Teabag_LeafOut_{k}', C_tea, pts, 0.004, (tx + dx, 0.22 + dy, Z + 0.004), M_leaf, lines=(L_SMALL,))
    o.rotation_euler = (math.radians(90), 0, 0)
contact_shadow('Teabag_Shadow', 0.62, 0.14, (tx, 0.22, Z + 0.001))

# ---------- 2) 생두봉투 · 공동구매 캡스톤: 열린 입구 위 생두 더미, 흘린 생두 ----------
bx = wx(CENTERS_PX[1])
pw, pd = 0.56, 0.26
heap_h = 0.11
ph = TOP_H - heap_h                        # 봉투 높이 + 생두 더미 = 공통 윗선
box('BeanBag_Body', C_bean, (pw, pd, ph), (bx, 0.24, Z + ph / 2), mat('M_kraft', PAL['kraft'], tex='dots', tex_amt=0.10), bevel=0.04, lines=(L_ROUGH,))
box('BeanBag_Cuff', C_bean, (pw * 1.03, pd * 1.04, 0.09), (bx, 0.24, Z + ph - 0.045), mat('M_kraft_dark', PAL['kraft_dark'], tex='dots', tex_amt=0.35), bevel=0.02, lines=(L_ROUGH, L_INNER))
box('BeanBag_Label', C_bean, (0.36, 0.01, 0.30), (bx, 0.105, Z + ph * 0.48), mat('M_label', PAL['label']), lines=(L_INNER,))
label_text('BeanBag_Label_Text', C_bean, 'GREEN\nBEANS', 0.052, (bx - 0.15, 0.098, Z + ph * 0.48 + 0.035), mat('M_ink_flat', PAL['ink'], tone=False))
label_text('BeanBag_Label_Sub', C_bean, 'co-buy  ·  lot 01', 0.026, (bx - 0.15, 0.098, Z + ph * 0.48 - 0.115), mat('M_ink_flat', PAL['ink'], tone=False))
box('BeanBag_Tag', C_bean, (0.06, 0.012, 0.03), (bx + 0.13, 0.096, Z + ph * 0.48 + 0.115), mat('M_tag', PAL['tag']))
M_gb = mat('M_green_bean', PAL['green_bean'])
for k in range(70):                          # 입구 위로 볼록한 생두 더미 (앞쪽이 보이도록 앞쪽에 촘촘히)
    u = rnd.uniform(-1, 1); v = rnd.uniform(-1, 1)
    hx = u * (pw / 2 - 0.035); dome = heap_h * (1 - u * u) ** 0.7
    hz = Z + ph + rnd.uniform(0.0, max(0.01, dome - 0.018))
    bean(f'BeanBag_Bean_{k}', C_bean, (bx + hx, 0.24 + v * 0.07 - 0.03, hz), 0.026, M_gb, lines=(L_SMALL,))
for k, (dx, dy) in enumerate([(-0.33, -0.13), (-0.24, -0.18), (0.31, -0.16), (0.36, -0.10), (0.25, -0.20)]):
    bean(f'BeanBag_Spill_{k}', C_bean, (bx + dx, 0.24 + dy, Z + 0.014), 0.026, M_gb, lines=(L_SMALL,))
contact_shadow('BeanBag_Shadow', 0.72, 0.28, (bx, 0.24, Z + 0.001))

# ---------- 3) 로스터기 · ROASTOA 실제 형상 ----------
rx = wx(CENTERS_PX[2])
KEEP = ('body_open', 'plinth_foot', 'tube_outer', 'can_shell', 'can_lid', 'can_tubelid', 'can_footband',
        'collar_flare', 'seat_plenum', 'top_metal_ring', 'display_7in', 'display_bezel', 'can_display')
OUTLINE_PARTS = ('body_open', 'plinth_foot', 'tube_outer', 'can_shell', 'display_7in')
INNER_PARTS = ('collar_flare', 'can_footband')   # 관과 본체·캡이 만나는 금속 연결부: 내부선만 얇게
def role(n):
    if 'clear' in n: return 'tube'
    if 'display_7in' in n or 'can_display' in n: return 'dial'
    if 'silver' in n: return 'ring'
    return 'body'
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if any(k in n for k in KEEP) and not n.startswith('HIDDEN')]
parts = [o for o in dst.objects if o is not None]
ref_h = max((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
k = TOP_H / ref_h
M = {'body': mat('M_body', PAL['body']), 'ring': mat('M_ring', PAL['ring']),
     'tube': mat('M_tube', PAL['tube'], alpha=0.08, tone=False), 'dial': mat('M_dial', PAL['dial'], tone=False)}
for o in parts:
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(M[role(o.name)])
    o.matrix_world = Matrix.Translation((rx, 0.26, Z)) @ Matrix.Scale(k, 4) @ o.matrix_world
    if len(o.data.vertices) > 40000:
        d = o.modifiers.new('decimate', 'DECIMATE'); d.ratio = 30000 / len(o.data.vertices)
    for p in o.data.polygons: p.use_smooth = True
    lines = (L_ROASTER,) if any(t in o.name for t in OUTLINE_PARTS) else ((L_INNER,) if any(t in o.name for t in INNER_PARTS) else ())
    put(o, C_roast, *lines)
# 관 속 원두 (웹에서는 이 원두가 관 안에서 돈다 → 별도 그룹으로 둔다)
C_rbeans = coll('Roaster_Beans (web: 회전 애니메이션)', C_roast)
M_rb = mat('M_roast_bean', PAL['roast_bean'])
tube_x = [-0.22, 0.0, 0.22]; tz0, tz1 = 0.621, 1.361
for i, txr in enumerate(tube_x):
    for j in range(22):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 0.024)
        zz = rnd.uniform(tz0 + (tz1 - tz0) * 0.18, tz0 + (tz1 - tz0) * 0.55)
        p = Vector((txr + r * math.cos(a), r * math.sin(a), zz)) * k + Vector((rx, 0.26, Z))
        bean(f'Roaster_Bean_{i}_{j}', C_rbeans, p, 0.022, M_rb, lines=(L_SMALL,))
    # 관 앞면의 짧은 흰 반사선
    hx = rx + (txr - 0.030) * k
    box(f'Roaster_Highlight_{i}', C_roast, (0.007, 0.002, 0.17), (hx, 0.26 - 0.062 * k, Z + (tz0 + (tz1 - tz0) * 0.72) * k), mat('M_hl', PAL['highlight'], tone=False))
    put(bpy.data.objects[f'Roaster_Highlight_{i}'], C_roast, C_shadow)
# 다이얼의 얇은 크림 링
cc = bpy.data.curves.new('Roaster_DialRing', 'CURVE'); cc.dimensions = '3D'; cc.bevel_depth = 0.0035
spc = cc.splines.new('NURBS'); n = 48; spc.points.add(n - 1)
for t in range(n):
    a = 2 * math.pi * t / n; spc.points[t].co = (0.083 * k * math.cos(a), 0, 0.083 * k * math.sin(a), 1)
spc.use_cyclic_u = True; spc.order_u = 4
ring = bpy.data.objects.new('Roaster_DialRing', cc); C_roast.objects.link(ring); ring.data.materials.append(mat('M_cream_flat', PAL['cream'], tone=False))
ring.location = (rx, 0.26 - 0.153 * k, Z + 0.52 * k); put(ring, C_roast, C_shadow)
contact_shadow('Roaster_Shadow', 0.70, 0.28, (rx, 0.26, Z + 0.001))

# ---------- 그래픽: Project, 밑줄, SaI 명판 ----------
TITLE_SIZE, CAP = 0.55, 0.53
bpy.ops.object.text_add(location=(wx(MARGIN) - 0.012, 0.565, wz(MARGIN) - TITLE_SIZE * CAP), rotation=(math.pi / 2, 0, 0))
title = bpy.context.active_object; title.name = 'Title_Project'; title.data.body = 'Project'; title.data.size = TITLE_SIZE; title.data.extrude = 0.001
if os.path.exists(FONT_TITLE): title.data.font = bpy.data.fonts.load(FONT_TITLE)
title.data.materials.append(mat('M_ink', PAL['ink'], tone=False)); put(title, C_gfx, L_CLEAN)
rule_w = (col_x(4) - GUT - MARGIN) / PPM
box('Title_Rule', C_gfx, (rule_w, 0.004, 6 / PPM), (wx(MARGIN) + rule_w / 2, 0.57, wz(MARGIN + 117 + 40)), mat('M_ink', PAL['ink'], tone=False), lines=(L_CLEAN,))
# 명판: 판 두 장은 반듯하게, 가운데 층은 왼쪽을 판과 맞추고 오른쪽만 불룩하게
pl_l, pl_r = wx(col_x(10)), wx(col_x(11, 1.0)); pl_w = pl_r - pl_l; pl_top = wz(MARGIN)
P_H, S_H, BULGE = 0.075, 0.048, 0.058
M_plate = mat('M_plate', PAL['plate'])
box('SaI_Plate_Top', C_gfx, (pl_w, 0.03, P_H), ((pl_l + pl_r) / 2, 0.55, pl_top - P_H / 2), M_plate, lines=(L_CLEAN,))
zc = pl_top - P_H - S_H / 2
# 판 안쪽은 판 사이 높이 그대로, 판을 빠져나오는 곳에서 살짝 좁아졌다가(목) 끝이 통통하게 불어난다.
# 전체 돌출 길이는 이전(0.058m)을 넘지 않는다.
NECK_L, NECK_K = 0.010, 0.72               # 목 길이, 목 높이 = 판 사이 높이 × 0.72
BULB_RX, BULB_RZ = 0.024, 0.033             # 끝 덩어리 반지름 (세로가 판 사이 높이보다 크다 = 눌려 나와 부푼 모양)
neck_z = S_H / 2 * NECK_K
a0 = math.pi - math.asin(neck_z / BULB_RZ)
bulb_cx = pl_w / 2 + NECK_L - BULB_RX * math.cos(a0)
pts = [(-pl_w / 2, -S_H / 2), (pl_w / 2, -S_H / 2), (pl_w / 2 + NECK_L * 0.45, -S_H / 2 * 0.80), (pl_w / 2 + NECK_L, -neck_z)]
for t in range(1, 40):
    a = -a0 + 2 * a0 * t / 40
    pts.append((bulb_cx + BULB_RX * math.cos(a), BULB_RZ * math.sin(a)))
pts += [(pl_w / 2 + NECK_L, neck_z), (pl_w / 2 + NECK_L * 0.45, S_H / 2 * 0.80), (pl_w / 2, S_H / 2), (-pl_w / 2, S_H / 2)]
print('squeeze reach', round(bulb_cx + BULB_RX - pl_w / 2, 4), 'm')
flat_shape('SaI_Squeeze', C_gfx, pts, 0.026, ((pl_l + pl_r) / 2, 0.556, zc), mat('M_squeeze', PAL['squeeze']), lines=(L_CLEAN,))
box('SaI_Plate_Bottom', C_gfx, (pl_w, 0.03, P_H), ((pl_l + pl_r) / 2, 0.55, pl_top - P_H - S_H - P_H / 2), M_plate, lines=(L_CLEAN,))
label_text('SaI_Name', C_gfx, 'SaI', 0.055, (pl_l + 0.03, 0.532, pl_top - P_H + 0.018), mat('M_cream_flat', PAL['cream'], tone=False), font=FONT_TITLE)

# ---------- 카메라 ----------
cd = bpy.data.cameras.new('Cam_Front'); cd.type = 'ORTHO'; cd.ortho_scale = W_PX / PPM
cam = bpy.data.objects.new('Cam_Front', cd); C_cam.objects.link(cam)
TILT = math.radians(3.0)
cam.rotation_euler = (math.pi / 2 - TILT, 0, 0); cam.location = (0, -6.0, CAM_Z + 6.25 * math.tan(TILT))
scene.camera = cam

# ---------- 렌더와 선 ----------
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 24; scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = hex2lin(PAL['wall'])
scene.render.resolution_x, scene.render.resolution_y = W_PX, H_PX
scene.render.use_freestyle = True; scene.render.line_thickness_mode = 'ABSOLUTE'; scene.render.line_thickness = 1.6
fs = scene.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(140)
for l in list(fs.linesets): fs.linesets.remove(l)
def lineset(name, c, thick, sil=True, border=True, contour=False, crease=False, rough=False):
    ls = fs.linesets.new(name); ls.select_by_collection = True; ls.collection = c; ls.collection_negation = 'INCLUSIVE'
    ls.select_by_visibility = True; ls.select_silhouette = sil; ls.select_border = border; ls.select_contour = contour; ls.select_crease = crease
    st = bpy.data.linestyles.new('LS_' + name); st.color = hex2lin(PAL['ink'])[:3]; st.thickness = thick
    if rough:
        nz = st.geometry_modifiers.new('rough', 'PERLIN_NOISE_1D'); nz.amplitude = 1.3; nz.frequency = 6
    ls.linestyle = st; return ls
lineset('outline_clean', L_CLEAN, 3.6)
lineset('outline_rough_paper', L_ROUGH, 3.6, rough=True)
lineset('outline_roaster', L_ROASTER, 3.6, sil=False, border=False, contour=True)
lineset('inner_half', L_INNER, 1.8, sil=False, border=False, crease=True)
lineset('small_parts', L_SMALL, 1.6)


# ---------- 웹 레이어 렌더 ----------
from bpy_extras.object_utils import world_to_camera_view
sai_lib.MODE = MODE
scene.cycles.samples = 16
beans_c = bpy.data.collections['Roaster_Beans (web: 회전 애니메이션)']
beans = list(beans_c.objects)
base_loc = {o.name: o.location.copy() for o in beans}
base_rot = {o.name: o.rotation_euler.copy() for o in beans}
axes = [rx + t * k for t in tube_x]
pts = [world_to_camera_view(scene, scene.camera, o.location) for o in beans]
xs = [p.x * sai_lib.W_PX for p in pts]; ys = [(1 - p.y) * sai_lib.H_PX for p in pts]
crop = (min(xs) - 30, max(xs) + 30, min(ys) - 60, max(ys) + 40)
NF = 12
def spin(f):
    a = 2 * math.pi * f / NF
    for i, o in enumerate(beans):
        b = base_loc[o.name]; ax = min(axes, key=lambda x: abs(x - b.x))
        dx, dy = b.x - ax, b.y - 0.26
        r = math.hypot(dx, dy) + 0.004; t0 = math.atan2(dy, dx)
        o.location = (ax + r * math.cos(t0 + a), 0.26 + r * math.sin(t0 + a), b.z + 0.012 * math.sin(a * 2 + i))
        o.rotation_euler = (base_rot[o.name].x + a, base_rot[o.name].y, base_rot[o.name].z + a * 2)
items = {'tea': C_tea, 'beanbag': C_bean, 'roaster': C_roast, 'roaster_beans': beans_c}
sai_lib.render_wall(OUT, 'work', items, anim={'key': 'roaster_beans', 'frames': NF, 'setup': spin, 'crop': crop})
json.dump({'crop': crop}, open(f'{OUT}/work_{MODE}_anim.json', 'w'))

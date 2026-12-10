"""SaI 재즈 작업벽 한 면 · 2차 (Blender 5.x)

사조: 바우하우스 + 스위스 그리드, 앤틱 재즈 포스터의 인쇄 질감
- 정사영(orthographic) 정면 카메라: 1600×1000 화면의 픽셀 그리드에 물건과 제목을 정확히 맞춘다
- 그리드: 바깥 여백 96px, 12단, 단 사이 24px. 1m = 400px
- 팔레트: 무드보드 스와치에서 추출
- 컬렉션: Room / Workbench / Obj_Teabag / Obj_BeanBag / Obj_Roaster / Graphics / NoOutline / Camera
사용: python build_jazz_wall.py <out_dir>   (bpy 모듈)
      blender --background --python build_jazz_wall.py -- <out_dir>
렌더 뒤 print_finish.py로 종이 결과 판 어긋남을 입힌다.
"""
import bpy, bmesh, math, sys, os

OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else '.'
os.makedirs(OUT, exist_ok=True)
FONT_TITLE = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'   # 없으면 Blender 기본 글꼴

# ---------- 무드보드 팔레트 ----------
SW = dict(ink='#1A1110', brown='#341D1C', red='#711D15', orange='#D0593E',
          cream='#F0D29F', terra='#BC795C', teal='#196271')
PAL = dict(
    wall='#EFE6D1', wall_low='#E6D8B9', base='#C9B48D', floor='#D9C7A2',
    bench=SW['brown'], bench_dark='#24130F', ink=SW['ink'],
    tea='#E9D9B0', tea_dark='#D6C08E', string='#F7EFDD',
    kraft=SW['terra'], kraft_dark='#9E5F45', label='#F7EFDD',
    body='#F4EFE4', body_shade='#E2D9C7', tube='#D5DEDB', cap='#FBF7EE', ring='#9B948A', dial=SW['ink'],
    tag=SW['red'], teal=SW['teal'], orange=SW['orange'], cream=SW['cream'], shadow='#3A2418',
)

def hex2lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]

# ---------- 그리드 ↔ 월드 ----------
W_PX, H_PX, PPM = 1600, 1000, 400.0        # 1m = 400px
MARGIN, COLS, GUT = 96, 12, 24
COL_W = (W_PX - 2 * MARGIN - (COLS - 1) * GUT) / COLS
BENCH_H = 0.78
DESK_Y = 700                                # 상판 기준선이 놓이는 화면 y(px)
CAM_Z = BENCH_H + (DESK_Y - H_PX / 2) / PPM
def wx(px): return (px - W_PX / 2) / PPM
def wz(py): return CAM_Z + (H_PX / 2 - py) / PPM
def col_x(i, frac=0.0): return MARGIN + i * (COL_W + GUT) + frac * COL_W

# 세 물건의 중심: 4·7·10번째 단의 가운데 → 간격이 정확히 3단씩 같다
CENTERS_PX = [col_x(3, 0.5), col_x(6, 0.5), col_x(9, 0.5)]

# ---------- 초기화 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; root = scene.collection
def coll(name):
    c = bpy.data.collections.new(name); root.children.link(c); return c
C_room, C_bench = coll('Room'), coll('Workbench')
C_tea, C_bean, C_roast = coll('Obj_Teabag'), coll('Obj_BeanBag'), coll('Obj_Roaster')
C_gfx, C_shadow, C_cam = coll('Graphics'), coll('NoOutline'), coll('Camera')   # NoOutline: 그림자·명패 글자처럼 외곽선을 그리지 않는 것

def mat(name, hexcol, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hex2lin(hexcol)
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = hex2lin(hexcol)[:3] + [alpha]
    return m

def link(o, c):
    for uc in o.users_collection: uc.objects.unlink(o)
    c.objects.link(o); return o

def box(name, c, size, loc, m, bevel=0.0, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = segs
    o.data.materials.append(m); return link(o, c)

def cyl(name, c, r, depth, loc, m, rot=(0, 0, 0), verts=48, smooth=False):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return link(o, c)

def flat_shape(name, c, pts, t, loc, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, -t / 2, z)) for x, z in pts]; b = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    bm.faces.new(f); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((f[j], f[i], b[i], b[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; c.objects.link(o); o.data.materials.append(m); return o

def stadium_prism(name, c, w, d, h, loc, m, seg=16):
    r = d / 2; cx = w / 2 - r; pts = []
    for k in range(seg + 1):
        a = -math.pi / 2 + math.pi * k / seg; pts.append((cx + r * math.cos(a), r * math.sin(a)))
    for k in range(seg + 1):
        a = math.pi / 2 + math.pi * k / seg; pts.append((-cx + r * math.cos(a), r * math.sin(a)))
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, h)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; c.objects.link(o); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o

def contact_shadow(name, w, d, loc):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.001, location=loc, vertices=48)
    o = bpy.context.active_object; o.name = name; o.scale = (w, d, 1)
    o.data.materials.append(mat('M_shadow', PAL['shadow'], alpha=0.25)); return link(o, C_shadow)

# ---------- 방 ----------
WALL_W = 6.0
box('Wall', C_room, (WALL_W, 0.05, 4.0), (0, 0.6, 2.0), mat('M_wall', PAL['wall']))
box('Wall_Low', C_room, (WALL_W, 0.051, 1.02), (0, 0.598, 0.51), mat('M_wall_low', PAL['wall_low']))
box('Baseboard', C_room, (WALL_W, 0.07, 0.10), (0, 0.57, 0.05), mat('M_base', PAL['base']))
box('Floor', C_room, (WALL_W, 3.0, 0.02), (0, -0.9, -0.01), mat('M_floor', PAL['floor']))

# ---------- 작업대: 화면 양끝을 넘는 낮고 긴 상판 ----------
TOP_T, BENCH_L, BENCH_D = 0.07, 4.6, 0.62
box('Bench_Top', C_bench, (BENCH_L, BENCH_D, TOP_T), (0, 0.25, BENCH_H - TOP_T / 2), mat('M_bench', PAL['bench']))
box('Bench_Apron', C_bench, (BENCH_L, 0.02, 0.12), (0, -0.05, BENCH_H - TOP_T - 0.06), mat('M_bench_dark', PAL['bench_dark']))
for i, x in enumerate((-1.55, 1.55)):
    box(f'Bench_Leg_{i}', C_bench, (0.08, 0.08, BENCH_H - TOP_T), (x, 0.0, (BENCH_H - TOP_T) / 2), mat('M_bench', PAL['bench']))
Z = BENCH_H

# ---------- 1) 티백 · 홍차 브랜딩 ----------
tx = wx(CENTERS_PX[0])
bw, bh, bt = 0.50, 0.66, 0.05
hw, sh = bw / 2, bh * 0.74
flat_shape('Teabag_Bag', C_tea, [(-hw, 0), (hw, 0), (hw, sh), (hw * 0.5, bh * 0.9), (-hw * 0.5, bh * 0.9), (-hw, sh)], bt, (tx, 0.22, Z), mat('M_tea', PAL['tea']))
flat_shape('Teabag_Fold', C_tea, [(-hw * 0.5, 0), (hw * 0.5, 0), (hw * 0.38, bh * 0.1), (-hw * 0.38, bh * 0.1)], bt * 1.1, (tx, 0.22, Z + bh * 0.9), mat('M_tea_dark', PAL['tea_dark']))
box('Teabag_Seam', C_tea, (bw * 0.9, 0.004, 0.008), (tx, 0.22 - bt / 2 - 0.003, Z + bh * 0.12), mat('M_tea_dark', PAL['tea_dark']))
box('Teabag_Staple', C_tea, (0.05, 0.06, 0.016), (tx, 0.21, Z + bh * 0.975), mat('M_ring', PAL['ring']))
cu = bpy.data.curves.new('Teabag_String', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
for bp, (x, z) in zip(sp.bezier_points, [(0, Z + bh), (0.16, Z + bh + 0.24), (hw + 0.10, Z + bh * 0.80)]):
    bp.co = (tx + x, 0.19, z); bp.handle_left_type = bp.handle_right_type = 'AUTO'
so = bpy.data.objects.new('Teabag_String', cu); C_tea.objects.link(so); so.data.materials.append(mat('M_string', PAL['string']))
lx, lz = tx + hw + 0.10, Z + bh * 0.80 - 0.10
box('Teabag_Label', C_tea, (0.17, 0.01, 0.17), (lx, 0.185, lz), mat('M_label', PAL['label']))
box('Teabag_LabelBand', C_tea, (0.17, 0.012, 0.045), (lx, 0.182, lz + 0.0625), mat('M_teal', PAL['teal']))
contact_shadow('Teabag_Shadow', 0.62, 0.14, (tx, 0.22, Z + 0.001))

# ---------- 2) 생두봉투 · 공동구매 캡스톤 ----------
bx = wx(CENTERS_PX[1])
pw, ph, pd = 0.56, 0.86, 0.24
box('BeanBag_Body', C_bean, (pw, pd, ph), (bx, 0.24, Z + ph / 2), mat('M_kraft', PAL['kraft']), bevel=0.04)
box('BeanBag_Roll', C_bean, (pw * 1.02, pd * 0.55, 0.10), (bx, 0.24, Z + ph + 0.03), mat('M_kraft_dark', PAL['kraft_dark']), bevel=0.03)
box('BeanBag_Label', C_bean, (0.36, 0.01, 0.28), (bx, 0.115, Z + ph * 0.50), mat('M_label', PAL['label']))
cyl('BeanBag_Seal', C_bean, 0.07, 0.006, (bx - 0.08, 0.106, Z + ph * 0.50 + 0.04), mat('M_kraft', PAL['kraft']), rot=(math.pi / 2, 0, 0), verts=48)
box('BeanBag_Tag', C_bean, (0.09, 0.012, 0.035), (bx + 0.115, 0.104, Z + ph * 0.50 + 0.10), mat('M_tag', PAL['tag']))
for k in range(3):
    box(f'BeanBag_Line_{k}', C_bean, (0.20 - k * 0.05, 0.012, 0.012), (bx + 0.03 - k * 0.025, 0.104, Z + ph * 0.50 - 0.05 - k * 0.04), mat('M_ink', PAL['ink']))
contact_shadow('BeanBag_Shadow', 0.72, 0.26, (bx, 0.24, Z + 0.001))

# ---------- 3) 로스터기 · ROASTOA (정면 렌더 기준 가로:세로 ≈ 1:1.93) ----------
rx = wx(CENTERS_PX[2])
RW = 0.54; RH = RW * 1.93
body_h, body_d = RH * 0.49, 0.26
body = stadium_prism('Roaster_Body', C_roast, RW, body_d, body_h, (rx, 0.26, Z), mat('M_body', PAL['body']))
arch_w, arch_h = RW * 0.78, RH * 0.095
arch_r = (arch_w ** 2 / 4 + arch_h ** 2) / (2 * arch_h)
cutter = cyl('Roaster_ArchCutter', C_roast, arch_r, body_d * 3, (rx, 0.26, Z + arch_h - arch_r), mat('M_body', PAL['body']), rot=(math.pi / 2, 0, 0), verts=128)
bo = body.modifiers.new('arch', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cutter
cutter.hide_render = True; cutter.display_type = 'WIRE'
box('Roaster_TopRim', C_roast, (RW * 0.97, body_d * 0.9, 0.016), (rx, 0.26, Z + body_h + 0.006), mat('M_body_shade', PAL['body_shade']))
dial_r = RW * 0.135
cyl('Roaster_Dial', C_roast, dial_r, 0.014, (rx, 0.26 - body_d / 2 - 0.004, Z + RH * 0.355), mat('M_dial', PAL['dial']), rot=(math.pi / 2, 0, 0), verts=64)
cyl('Roaster_DialRing', C_roast, dial_r * 1.1, 0.006, (rx, 0.26 - body_d / 2 + 0.001, Z + RH * 0.355), mat('M_ring', PAL['ring']), rot=(math.pi / 2, 0, 0), verts=64)
tube_r, tube_gap, tube_len = RW * 0.095, RW * 0.33, RH * 0.42
cap_w, cap_h = RW * 0.25, RH * 0.04
for i, dx in enumerate((-tube_gap, 0, tube_gap)):
    cx = rx + dx; zb = Z + body_h + 0.02
    cyl(f'Roaster_Socket_{i}', C_roast, tube_r * 1.08, 0.04, (cx, 0.26, zb + 0.02), mat('M_ring', PAL['ring']))
    cyl(f'Roaster_Tube_{i}', C_roast, tube_r, tube_len, (cx, 0.26, zb + 0.04 + tube_len / 2), mat('M_tube', PAL['tube'], alpha=0.6), smooth=True)
    cyl(f'Roaster_CapCollar_{i}', C_roast, tube_r * 1.14, 0.024, (cx, 0.26, zb + 0.04 + tube_len + 0.012), mat('M_body_shade', PAL['body_shade']))
    box(f'Roaster_Cap_{i}', C_roast, (cap_w, cap_w * 0.85, cap_h), (cx, 0.26, zb + 0.064 + tube_len + cap_h / 2), mat('M_cap', PAL['cap']), bevel=0.015)
contact_shadow('Roaster_Shadow', 0.70, 0.28, (rx, 0.26, Z + 0.001))

# ---------- 그래픽: 좌상단 Project, 밑줄, SaI 명패 ----------
TITLE_SIZE = 0.55                          # Inter Display Bold 대문자 높이 ≈ 0.53 × 크기 → 약 117px
CAP = 0.53
bpy.ops.object.text_add(location=(wx(MARGIN) - 0.012, 0.565, wz(MARGIN) - TITLE_SIZE * CAP), rotation=(math.pi / 2, 0, 0))
title = bpy.context.active_object; title.name = 'Title_Project'
title.data.body = 'Project'; title.data.size = TITLE_SIZE; title.data.extrude = 0.001
if os.path.exists(FONT_TITLE): title.data.font = bpy.data.fonts.load(FONT_TITLE)
title.data.materials.append(mat('M_ink', PAL['ink'])); link(title, C_gfx)
rule_y = MARGIN + 117 + 40
rule_w = (col_x(4) - GUT - MARGIN) / PPM
box('Title_Rule', C_gfx, (rule_w, 0.004, 6 / PPM), (wx(MARGIN) + rule_w / 2, 0.57, wz(rule_y)), mat('M_ink', PAL['ink']))
# SaI 명패: 두 판 사이에서 부드러운 가운데 층이 눌려 옆으로 살짝 나온다 (오른쪽 위, 11~12단)
pl_w = (col_x(11, 1.0) - col_x(10)) / PPM; pl_x = wx(col_x(10)) + pl_w / 2; pl_top = wz(MARGIN)
box('SaI_Plate_Top', C_gfx, (pl_w, 0.03, 0.11), (pl_x, 0.55, pl_top - 0.055), mat('M_bench', PAL['bench']))
box('SaI_Soft', C_gfx, (pl_w * 1.12, 0.025, 0.08), (pl_x, 0.565, pl_top - 0.15), mat('M_orange', PAL['orange']), bevel=0.039, segs=8)
box('SaI_Plate_Bottom', C_gfx, (pl_w, 0.03, 0.05), (pl_x, 0.55, pl_top - 0.215), mat('M_bench', PAL['bench']))
bpy.ops.object.text_add(location=(pl_x - pl_w / 2 + 0.04, 0.52, pl_top - 0.085), rotation=(math.pi / 2, 0, 0))
nm = bpy.context.active_object; nm.name = 'SaI_Name'; nm.data.body = 'SaI'; nm.data.size = 0.075
if os.path.exists(FONT_TITLE): nm.data.font = bpy.data.fonts.load(FONT_TITLE)
nm.data.materials.append(mat('M_cream', PAL['cream'])); link(nm, C_shadow)

# ---------- 카메라: 정사영 정면, 상판이 보이도록 아주 조금 내려다봄 ----------
cd = bpy.data.cameras.new('Cam_Front'); cd.type = 'ORTHO'; cd.ortho_scale = W_PX / PPM
cam = bpy.data.objects.new('Cam_Front', cd); C_cam.objects.link(cam)
TILT = math.radians(3.0)                    # 상판 윗면이 보일 만큼만 내려다봄
cam.rotation_euler = (math.pi / 2 - TILT, 0, 0)
cam.location = (0, -6.0, CAM_Z + (6.0 + 0.25) * math.tan(TILT))   # 기울인 만큼 올려서 그리드 위치 유지
scene.camera = cam

# ---------- 렌더 ----------
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 24; scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = hex2lin(PAL['wall'])
scene.render.resolution_x, scene.render.resolution_y = W_PX, H_PX
scene.render.use_freestyle = True; scene.render.line_thickness_mode = 'ABSOLUTE'; scene.render.line_thickness = 2.0
fs = scene.view_layers[0].freestyle_settings; ls = fs.linesets[0]
ls.select_by_collection = True; ls.collection = C_shadow; ls.collection_negation = 'EXCLUSIVE'
ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('LS_ink')
ls.linestyle.color = hex2lin(PAL['ink'])[:3]
fs.crease_angle = math.radians(140)

blend = os.path.join(OUT, 'sai_jazz_workwall.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
scene.render.filepath = os.path.join(OUT, 'sai_jazz_workwall_raw.png')
bpy.ops.render.render(write_still=True)
print('saved', blend, 'centers_px', [round(c) for c in CENTERS_PX])

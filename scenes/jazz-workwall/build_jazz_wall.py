"""SaI 재즈 작업벽 한 면 (Blender 5.x)
- 컬렉션: Room / Workbench / Obj_Teabag / Obj_BeanBag / Obj_Roaster / Graphics / Camera
- 단위: 미터. 작업대 상판 기준선 z = BENCH_H
- 스타일: 단색 발광 재질(색면) + Freestyle 외곽선 → 2D 일러스트처럼
사용: python build_jazz_wall.py <out_dir>
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector

OUT = sys.argv[-1] if len(sys.argv) > 1 else '.'
os.makedirs(OUT, exist_ok=True)

# ---------- 팔레트 (brief: 종이색 · 짙은 갈색 · 차콜, 적갈색 #732210은 태그만) ----------
def hex2lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]
PAL = dict(
    wall='#EEE5D3', wall_low='#E6DAC4', floor='#C9B596', base='#BFA987',
    bench='#4A3428', bench_dark='#3A281E', bench_leg='#33241B',
    ink='#2A2622', paper='#F7F2E8',
    tea='#D9C9A6', tea_dark='#BFAA80', string='#F3EEE2',
    kraft='#B98E5C', kraft_dark='#9C7447', label='#F4EEE1',
    body='#F3F0EA', body_shade='#E2DDD3', tube='#D8E0E0', cap='#FBFAF6', ring='#A8A6A2', dial='#1F1D1B',
    tag='#732210', shadow='#3A2A1E',
)

# ---------- 초기화 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
root = scene.collection

def coll(name):
    c = bpy.data.collections.new(name); root.children.link(c); return c

def mat(name, hexcol, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hex2lin(hexcol); em.inputs['Strength'].default_value = 1.0
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = hex2lin(hexcol)[:3] + [alpha]
    return m

def link(obj, c):
    for uc in obj.users_collection: uc.objects.unlink(obj)
    c.objects.link(obj); return obj

def box(name, c, size, loc, m, bevel=0.0, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = segs
    o.data.materials.append(m); return link(o, c)

def cyl(name, c, r, depth, loc, m, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return link(o, c)

def shade_smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def contact_shadow(name, c, w, d, loc):
    """물건이 상판에 닿는 자리를 보여 주는 납작한 그림자"""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.001, location=loc, vertices=48)
    o = bpy.context.active_object; o.name = name; o.scale = (w, d, 1)
    o.data.materials.append(mat('M_shadow', PAL['shadow'], alpha=0.22)); return link(o, C_shadow)

# ---------- 치수 ----------
WALL_W, WALL_H = 4.6, 2.9           # 정면 벽
BENCH_H, BENCH_L, BENCH_D = 0.78, 3.0, 0.55
SLOTS = [-1.0, 0.0, 1.0]            # 티백 · 생두봉투 · 로스터기 중심 x (같은 간격)

C_room = coll('Room'); C_bench = coll('Workbench')
C_tea = coll('Obj_Teabag'); C_bean = coll('Obj_BeanBag'); C_roast = coll('Obj_Roaster')
C_gfx = coll('Graphics'); C_cam = coll('Camera'); C_shadow = coll('Shadows')

# ---------- 방 ----------
box('Wall', C_room, (WALL_W, 0.05, WALL_H), (0, 0.6, WALL_H / 2), mat('M_wall', PAL['wall']))
box('Wainscot', C_room, (WALL_W, 0.051, 0.9), (0, 0.598, 0.45), mat('M_wall_low', PAL['wall_low']))
box('Baseboard', C_room, (WALL_W, 0.07, 0.09), (0, 0.57, 0.045), mat('M_base', PAL['base']))
box('Floor', C_room, (WALL_W, 3.0, 0.02), (0, -0.9, -0.01), mat('M_floor', PAL['floor']))

# ---------- 작업대 (낮고 긴) ----------
TOP_T = 0.06
box('Bench_Top', C_bench, (BENCH_L, BENCH_D, TOP_T), (0, 0.22, BENCH_H - TOP_T / 2), mat('M_bench', PAL['bench']), bevel=0.008)
box('Bench_Apron', C_bench, (BENCH_L - 0.12, 0.02, 0.10), (0, -0.04, BENCH_H - TOP_T - 0.05), mat('M_bench_dark', PAL['bench_dark']))
for i, x in enumerate((-BENCH_L / 2 + 0.1, BENCH_L / 2 - 0.1)):
    for j, y in enumerate((0.0, 0.42)):
        box(f'Bench_Leg_{i}{j}', C_bench, (0.06, 0.06, BENCH_H - TOP_T), (x, y, (BENCH_H - TOP_T) / 2), mat('M_bench_leg', PAL['bench_leg']))
box('Bench_Stretcher', C_bench, (BENCH_L - 0.2, 0.04, 0.04), (0, 0.42, 0.16), mat('M_bench_leg', PAL['bench_leg']))

Z = BENCH_H  # 상판 기준선

# ---------- 1) 티백 (홍차 브랜딩) ----------
tx = SLOTS[0]
bag_w, bag_h, bag_t = 0.30, 0.38, 0.035
def flat_shape(name, c, pts, t, loc, m):
    """정면(x,z) 윤곽을 두께 t로 세운 납작한 판"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, -t / 2, z)) for x, z in pts]; b2 = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    bm.faces.new(f); bm.faces.new(list(reversed(b2)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((f[j], f[i], b2[i], b2[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; c.objects.link(o); o.data.materials.append(m); return o
hw = bag_w / 2; shoulder = bag_h * 0.72
flat_shape('Teabag_Bag', C_tea, [(-hw, 0), (hw, 0), (hw, shoulder), (hw * 0.55, bag_h * 0.9), (-hw * 0.55, bag_h * 0.9), (-hw, shoulder)], bag_t, (tx, 0.18, Z), mat('M_tea', PAL['tea']))
flat_shape('Teabag_Fold', C_tea, [(-hw * 0.55, 0), (hw * 0.55, 0), (hw * 0.4, bag_h * 0.1), (-hw * 0.4, bag_h * 0.1)], bag_t * 1.1, (tx, 0.18, Z + bag_h * 0.9), mat('M_tea_dark', PAL['tea_dark']))
box('Teabag_Staple', C_tea, (0.035, 0.05, 0.012), (tx, 0.17, Z + bag_h * 0.97), mat('M_ring', PAL['ring']))
# 실: 위로 솟았다가 오른쪽 아래로 늘어진다
cu = bpy.data.curves.new('Teabag_String', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0035
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
P = [(0, Z + bag_h), (0.10, Z + bag_h + 0.17), (hw + 0.07, Z + bag_h * 0.78)]
for bp, (x, z) in zip(sp.bezier_points, P):
    bp.co = (tx + x, 0.15, z); bp.handle_left_type = bp.handle_right_type = 'AUTO'
so = bpy.data.objects.new('Teabag_String', cu); C_tea.objects.link(so); so.data.materials.append(mat('M_string', PAL['string']))
lx, lz = tx + hw + 0.07, Z + bag_h * 0.78 - 0.07
box('Teabag_Label', C_tea, (0.12, 0.01, 0.12), (lx, 0.145, lz), mat('M_label', PAL['label']), bevel=0.004)
box('Teabag_Tag', C_tea, (0.12, 0.012, 0.028), (lx, 0.142, lz + 0.046), mat('M_tag', PAL['tag']))
contact_shadow('Teabag_Shadow', C_tea, 0.40, 0.12, (tx, 0.18, Z + 0.001))

# ---------- 2) 생두봉투 (공동구매 캡스톤) ----------
bx = SLOTS[1]
pw, ph, pd = 0.34, 0.50, 0.16
pouch = box('BeanBag_Body', C_bean, (pw, pd, ph), (bx, 0.20, Z + ph / 2), mat('M_kraft', PAL['kraft']), bevel=0.03)
box('BeanBag_Roll', C_bean, (pw * 1.02, pd * 0.6, 0.07), (bx, 0.20, Z + ph + 0.02), mat('M_kraft_dark', PAL['kraft_dark']), bevel=0.02)
box('BeanBag_Label', C_bean, (0.22, 0.01, 0.16), (bx, 0.115, Z + ph * 0.52), mat('M_label', PAL['label']), bevel=0.004)
box('BeanBag_Tag', C_bean, (0.06, 0.012, 0.025), (bx + 0.07, 0.110, Z + ph * 0.52 + 0.06), mat('M_tag', PAL['tag']))
for k in range(3):
    box(f'BeanBag_Line_{k}', C_bean, (0.14 - k * 0.03, 0.012, 0.008), (bx - 0.02, 0.108, Z + ph * 0.52 - 0.02 - k * 0.03), mat('M_ink', PAL['ink']))
contact_shadow('BeanBag_Shadow', C_bean, 0.46, 0.20, (bx, 0.20, Z + 0.001))

# ---------- 3) 로스터기 (ROASTOA 정면 렌더 기준, 가로:세로 ≈ 1:1.93) ----------
rx = SLOTS[2]
RW = 0.37                 # 전체 폭(본체)
RH = RW * 1.93            # 전체 높이(캡 위까지) ≈ 0.62
body_h = RH * 0.49        # 본체 높이
body_d = 0.17
# 본체: 양끝이 둥근 판 → 세로 모서리를 크게 깎는다
def stadium_prism(name, c, w, d, h, loc, m, seg=16):
    r = d / 2; cx = w / 2 - r; pts = []
    for k in range(seg + 1):
        a = -math.pi / 2 + math.pi * k / seg; pts.append((cx + r * math.cos(a), r * math.sin(a)))
    for k in range(seg + 1):
        a = math.pi / 2 + math.pi * k / seg; pts.append((-cx + r * math.cos(a), r * math.sin(a)))
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, h)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; c.objects.link(o); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
body = stadium_prism('Roaster_Body', C_roast, RW, body_d, body_h, (rx, 0.22, Z), mat('M_body', PAL['body']))
# 하단의 넓고 얕은 아치: 정면 기준 폭 ≈ 0.78RW, 높이 ≈ 0.09RH
arch_w, arch_h = RW * 0.78, RH * 0.095
arch_r = (arch_w ** 2 / 4 + arch_h ** 2) / (2 * arch_h)
cutter = cyl('Roaster_ArchCutter', C_roast, arch_r, body_d * 3, (rx, 0.22, Z + arch_h - arch_r), mat('M_body', PAL['body']), rot=(math.pi / 2, 0, 0), verts=96)
bo = body.modifiers.new('arch', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cutter
cutter.hide_render = True; cutter.display_type = 'WIRE'
# 윗면 띠(밝은 테두리)
box('Roaster_TopRim', C_roast, (RW * 0.96, body_d * 0.9, 0.012), (rx, 0.22, Z + body_h + 0.004), mat('M_body_shade', PAL['body_shade']), bevel=0.005)
# 둥근 조작부
dial_r = RW * 0.135
cyl('Roaster_Dial', C_roast, dial_r, 0.012, (rx, 0.22 - body_d / 2 - 0.002, Z + RH * 0.355), mat('M_dial', PAL['dial']), rot=(math.pi / 2, 0, 0), verts=64)
cyl('Roaster_DialRing', C_roast, dial_r * 1.08, 0.006, (rx, 0.22 - body_d / 2 + 0.002, Z + RH * 0.355), mat('M_ring', PAL['ring']), rot=(math.pi / 2, 0, 0), verts=64)
# 투명한 수직 관 세 개 + 관마다 납작한 캡
tube_r = RW * 0.095
tube_gap = RW * 0.33
tube_len = RH * 0.42
cap_w, cap_h = RW * 0.25, RH * 0.04
for i, dx in enumerate((-tube_gap, 0, tube_gap)):
    cx = rx + dx
    cyl(f'Roaster_Socket_{i}', C_roast, tube_r * 1.05, 0.03, (cx, 0.22, Z + body_h + 0.02), mat('M_ring', PAL['ring']))
    t = cyl(f'Roaster_Tube_{i}', C_roast, tube_r, tube_len, (cx, 0.22, Z + body_h + 0.035 + tube_len / 2), mat('M_tube', PAL['tube'], alpha=0.55))
    shade_smooth(t)
    cyl(f'Roaster_CapCollar_{i}', C_roast, tube_r * 1.12, 0.018, (cx, 0.22, Z + body_h + 0.035 + tube_len + 0.009), mat('M_body_shade', PAL['body_shade']))
    box(f'Roaster_Cap_{i}', C_roast, (cap_w, cap_w * 0.85, cap_h), (cx, 0.22, Z + body_h + 0.035 + tube_len + 0.018 + cap_h / 2), mat('M_cap', PAL['cap']), bevel=0.012)
contact_shadow('Roaster_Shadow', C_roast, 0.44, 0.20, (rx, 0.22, Z + 0.001))

# ---------- 그래픽: 좌상단 Project 제목 ----------
bpy.ops.object.text_add(location=(-1.62, 0.57, 1.80), rotation=(math.pi / 2, 0, 0))
title = bpy.context.active_object; title.name = 'Title_Project'
title.data.body = 'Project'; title.data.size = 0.30; title.data.extrude = 0.002
title.data.materials.append(mat('M_ink', PAL['ink'])); link(title, C_gfx)
box('Title_Rule', C_gfx, (0.95, 0.004, 0.008), (-1.62 + 0.47, 0.575, 1.72), mat('M_ink', PAL['ink']))

# ---------- 카메라: 정면에 가깝게 ----------
cam_data = bpy.data.cameras.new('Cam_Front'); cam_data.lens = 50
cam = bpy.data.objects.new('Cam_Front', cam_data); C_cam.objects.link(cam)
cam.location = (0, -4.7, 1.22); cam.rotation_euler = (math.radians(88.0), 0, 0)
scene.camera = cam

# ---------- 렌더: 색면 + 외곽선 ----------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'; scene.cycles.samples = 24; scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = hex2lin(PAL['wall'])
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.use_freestyle = True
scene.render.line_thickness_mode = 'ABSOLUTE'; scene.render.line_thickness = 1.6
ls = scene.view_layers[0].freestyle_settings.linesets[0]
ls.select_by_collection = True; ls.collection = C_shadow; ls.collection_negation = 'EXCLUSIVE'
ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('LS_ink')
ls.linestyle.color = hex2lin(PAL['ink'])[:3]
scene.view_layers[0].freestyle_settings.crease_angle = math.radians(140)

blend = os.path.join(OUT, 'sai_jazz_workwall.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
scene.render.filepath = os.path.join(OUT, 'sai_jazz_workwall_front.png')
bpy.ops.render.render(write_still=True)
print('saved', blend)

"""SaI 공통 Blender 모듈: 팔레트(재즈/하이퍼팝), 그리드, 재질, 도형, 선, 카메라, 레이어 렌더.
각 벽 스크립트는 reset(mode) → 장면 만들기 → finish_scene() → render_wall() 순서로 쓴다."""
import bpy, bmesh, math, os, random, json
from mathutils import Vector, Matrix

FONT_TITLE = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
FONT_SMALL = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'

JAZZ = dict(
    wall='#EFE6D1', wall_low='#E6D8B9', base='#C9B48D', floor='#D9C7A2',
    bench='#341D1C', bench_dark='#24130F', ink='#1A1110', title='#1A1110',
    tea='#EADBB4', tea_dark='#D3BD8C', leaf='#3E2A1B', string='#F7EFDD',
    kraft='#BC795C', kraft_dark='#9E5F45', label='#F7EFDD', green_bean='#A9AE86', roast_bean='#5A321C',
    body='#F4EFE4', ring='#CFC8BB', tube='#E4ECEA', dial='#1A1110', highlight='#FFFDF6',
    plate='#341D1C', squeeze='#732210', cream='#F0D29F', teal='#196271', tag='#711D15', shadow='#3A2418',
    frame='#341D1C', mat_paper='#F7EFDD', photo_a='#D0593E', photo_b='#196271', photo_c='#F0D29F', photo_d='#BC795C',
    door='#9E5F45', door_dark='#7E4A34', metal='#9B948A', book_a='#196271', book_b='#732210', book_c='#BC795C', book_d='#341D1C',
    accent='#732210', line_shadow='#711D15',
)
# 하이퍼팝/UX: 거의 검은 배경, 전기 파랑 선, 형광 노랑은 작은 표시 하나에만
UX = dict(JAZZ)
UX.update(
    wall='#0B0C0F', wall_low='#0E1014', base='#15171C', floor='#070809',
    bench='#14161B', bench_dark='#0A0B0E', ink='#3854FF', title='#E9ECF5',
    tea='#171A21', tea_dark='#20242D', leaf='#3854FF', string='#3854FF',
    kraft='#181B22', kraft_dark='#22262F', label='#E9ECF5', green_bean='#5B6BCC', roast_bean='#3854FF',
    body='#1B1E25', ring='#2A2E38', tube='#3854FF', dial='#070809', highlight='#E9ECF5',
    plate='#1F222A', squeeze='#3854FF', cream='#E9ECF5', teal='#3854FF', tag='#E8FF35', shadow='#000000',
    frame='#1F222A', mat_paper='#12141A', photo_a='#3854FF', photo_b='#1E2B8F', photo_c='#E9ECF5', photo_d='#2A3BB5',
    door='#14161B', door_dark='#0E1014', metal='#2A2E38', book_a='#3854FF', book_b='#1E2B8F', book_c='#2A3BB5', book_d='#E9ECF5',
    accent='#E8FF35', line_shadow='#3854FF',
)
MODE = 'jazz'; PAL = JAZZ
def pal(k): return PAL[k]

W_PX, H_PX, PPM = 1600, 1000, 400.0
MARGIN, COLS, GUT = 96, 12, 24
COL_W = (W_PX - 2 * MARGIN - (COLS - 1) * GUT) / COLS
BENCH_H, DESK_Y = 0.78, 700
CAM_Z = BENCH_H + (DESK_Y - H_PX / 2) / PPM
def wx(px): return (px - W_PX / 2) / PPM
def wz(py): return CAM_Z + (H_PX / 2 - py) / PPM
def col_x(i, frac=0.0): return MARGIN + i * (COL_W + GUT) + frac * COL_W

def hex2lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]

rnd = random.Random(11)
C = {}
def reset(mode):
    global MODE, PAL, rnd
    MODE = mode; PAL = JAZZ if mode == 'jazz' else UX; rnd = random.Random(11)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.context.scene.collection
    def coll(name, parent=None):
        c = bpy.data.collections.new(name); (parent or root).children.link(c); return c
    C.clear()
    for n in ('Room', 'Workbench', 'Graphics', 'Camera'): C[n] = coll(n)
    lines = coll('LINES')
    for n in ('L_clean', 'L_rough', 'L_inner', 'L_small', 'L_roaster'): C[n] = coll(n, lines)
    C['NoOutline'] = coll('NoOutline')
    C['_coll'] = coll
    return C

LIGHT = Vector((-0.40, -0.75, 0.55)).normalized()
def mat(name, key_or_hex, alpha=1.0, tone=True, tex=None, tex_amt=0.0):
    hexcol = key_or_hex if key_or_hex.startswith('#') else pal(key_or_hex)
    name = f'{name}_{MODE}'
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission')
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = hex2lin(hexcol); col = rgb.outputs[0]
    if tone:
        geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = LIGHT
        ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
        lo, mid = (0.80, 0.91) if MODE == 'jazz' else (0.70, 0.85)
        cr.elements[0].position = 0.0; cr.elements[0].color = (lo, lo, lo, 1)
        cr.elements[1].position = 0.30; cr.elements[1].color = (mid, mid, mid, 1)
        e = cr.elements.new(0.62); e.color = (1, 1, 1, 1)
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        L.new(geo.outputs['Normal'], dot.inputs[0]); L.new(dot.outputs['Value'], ramp.inputs[0])
        L.new(col, mul.inputs['A']); L.new(ramp.outputs[0], mul.inputs['B']); col = mul.outputs['Result']
    if tex:
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs[0])
        if tex == 'fiber':
            mp.inputs['Scale'].default_value = (14, 14, 220)
            t = N.new('ShaderNodeTexNoise'); t.inputs['Detail'].default_value = 6; L.new(mp.outputs[0], t.inputs['Vector'])
            thr = N.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.55; thr.inputs['From Max'].default_value = 0.75
            L.new(t.outputs['Fac'], thr.inputs['Value'])
        else:
            mp.inputs['Scale'].default_value = (150, 150, 150)
            t = N.new('ShaderNodeTexVoronoi'); L.new(mp.outputs[0], t.inputs['Vector'])
            thr = N.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.22; thr.inputs['From Max'].default_value = 0.16
            L.new(t.outputs['Distance'], thr.inputs['Value'])
        dark = N.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'
        mamt = N.new('ShaderNodeMath'); mamt.operation = 'MULTIPLY'; mamt.inputs[1].default_value = tex_amt
        L.new(thr.outputs['Result'], mamt.inputs[0]); L.new(mamt.outputs[0], dark.inputs['Factor'])
        L.new(col, dark.inputs['A']); dark.inputs['B'].default_value = (0.55, 0.45, 0.38, 1) if MODE == 'jazz' else (2.0, 2.0, 2.4, 1)
        col = dark.outputs['Result']
    L.new(col, em.inputs['Color'])
    if alpha < 1:
        tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
        L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
    else:
        L.new(em.outputs[0], out.inputs[0])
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
def cyl(name, c, r, depth, loc, m, rot=(0, 0, 0), verts=48, lines=(), smooth=False):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return put(o, c, *lines)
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
def contact_shadow(name, w, d, loc, c=None):
    c = c or C['Workbench']
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.001, location=loc, vertices=48)
    o = bpy.context.active_object; o.name = name; o.scale = (w, d, 1)
    o.data.materials.append(mat('M_shadow', 'shadow', alpha=0.25 if MODE == 'jazz' else 0.5, tone=False)); return put(o, c, C['NoOutline'])
def text(name, c, body, size, loc, key, font=FONT_SMALL, lines=()):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.name = name; t.data.body = body; t.data.size = size
    if os.path.exists(font): t.data.font = bpy.data.fonts.load(font)
    t.data.materials.append(mat('M_txt_' + key, key, tone=False))
    return put(t, c, *(lines or (C['NoOutline'],)))

def room(low=True):
    box('Wall', C['Room'], (6.0, 0.05, 4.0), (0, 0.6, 2.0), mat('M_wall', 'wall', tone=False))
    if low: box('Wall_Low', C['Room'], (6.0, 0.051, 1.02), (0, 0.598, 0.51), mat('M_wall_low', 'wall_low', tone=False), lines=(C['L_clean'],))
    box('Baseboard', C['Room'], (6.0, 0.07, 0.10), (0, 0.57, 0.05), mat('M_base', 'base'), lines=(C['L_clean'],))
    box('Floor', C['Room'], (6.0, 3.0, 0.02), (0, -0.9, -0.01), mat('M_floor', 'floor', tone=False))

def title(word):
    TS, CAP = 0.55, 0.53
    bpy.ops.object.text_add(location=(wx(MARGIN) - 0.012, 0.565, wz(MARGIN) - TS * CAP), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.name = 'Title_' + word; t.data.body = word; t.data.size = TS; t.data.extrude = 0.001
    if os.path.exists(FONT_TITLE): t.data.font = bpy.data.fonts.load(FONT_TITLE)
    t.data.materials.append(mat('M_title', 'title', tone=False)); put(t, C['Graphics'], C['L_clean'])
    rw = (col_x(4) - GUT - MARGIN) / PPM
    box('Title_Rule', C['Graphics'], (rw, 0.004, 6 / PPM), (wx(MARGIN) + rw / 2, 0.57, wz(MARGIN + 117 + 40)), mat('M_title', 'title', tone=False), lines=(C['L_clean'],))

def finish_scene():
    scene = bpy.context.scene
    cd = bpy.data.cameras.new('Cam_Front'); cd.type = 'ORTHO'; cd.ortho_scale = W_PX / PPM
    cam = bpy.data.objects.new('Cam_Front', cd); C['Camera'].objects.link(cam)
    tilt = math.radians(3.0)
    cam.rotation_euler = (math.pi / 2 - tilt, 0, 0); cam.location = (0, -6.0, CAM_Z + 6.25 * math.tan(tilt)); scene.camera = cam
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 12; scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
    w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = hex2lin(pal('wall'))
    scene.render.resolution_x, scene.render.resolution_y = W_PX, H_PX
    scene.render.use_freestyle = True; scene.render.line_thickness_mode = 'ABSOLUTE'; scene.render.line_thickness = 1.6
    fs = scene.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(140)
    for l in list(fs.linesets): fs.linesets.remove(l)
    def lineset(name, c, thick, sil=True, border=True, contour=False, crease=False, rough=False):
        ls = fs.linesets.new(name); ls.select_by_collection = True; ls.collection = c; ls.collection_negation = 'INCLUSIVE'
        ls.select_by_visibility = True; ls.select_silhouette = sil; ls.select_border = border; ls.select_contour = contour; ls.select_crease = crease
        st = bpy.data.linestyles.new('LS_' + name); st.color = hex2lin(pal('ink'))[:3]; st.thickness = thick
        if rough:
            nz = st.geometry_modifiers.new('rough', 'PERLIN_NOISE_1D'); nz.amplitude = 1.3; nz.frequency = 6
        ls.linestyle = st
    lineset('outline_clean', C['L_clean'], 3.6)
    lineset('outline_rough_paper', C['L_rough'], 3.6, rough=MODE == 'jazz')
    lineset('outline_roaster', C['L_roaster'], 3.6, sil=False, border=False, contour=True)
    lineset('inner_half', C['L_inner'], 1.8, sil=False, border=False, crease=True)
    lineset('small_parts', C['L_small'], 1.6)

def tag_items(items):
    """items: {키: 컬렉션}. 그 컬렉션의 물체에 item 표시를 단다(레이어 렌더용)."""
    for key, c in items.items():
        for o in c.all_objects: o['item'] = key

def _render(path, transparent):
    sc = bpy.context.scene; sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def render_wall(out_dir, wall, items, anim=None):
    """배경(물건 제외) + 물건별 투명 레이어를 렌더한다. anim: {'key': 키, 'frames': n, 'setup': 함수(frame)}"""
    os.makedirs(out_dir, exist_ok=True)
    tag_items(items)
    objs = [o for o in bpy.context.scene.objects if o.type != 'CAMERA']
    pre = f'{out_dir}/{wall}_{MODE}'
    bpy.ops.wm.save_as_mainfile(filepath=pre + '.blend')
    for o in objs: o.hide_render = 'item' in o
    _render(pre + '_base.png', False)
    for key in items:
        if anim and key == anim['key']: continue
        for o in objs: o.hide_render = o.get('item') != key
        _render(f'{pre}_{key}.png', True)
    if anim:
        sc = bpy.context.scene
        for o in objs: o.hide_render = o.get('item') != anim['key']
        x0, x1, y0, y1 = anim['crop']
        sc.render.use_border = True; sc.render.use_crop_to_border = False
        sc.render.border_min_x, sc.render.border_max_x = x0 / W_PX, x1 / W_PX
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H_PX, 1 - y0 / H_PX
        for f in range(anim['frames']):
            anim['setup'](f); _render(f'{pre}_{anim["key"]}_f{f:02d}.png', True)
        sc.render.use_border = False
    for o in objs: o.hide_render = False
    print('rendered', pre)

TOP_H = 0.54 * 1.93
def bench():
    TOP_T = 0.07
    box('Bench_Top', C['Workbench'], (4.6, 0.62, TOP_T), (0, 0.25, BENCH_H - TOP_T / 2), mat('M_bench', 'bench'), lines=(C['L_clean'],))
    box('Bench_Apron', C['Workbench'], (4.6, 0.02, 0.12), (0, -0.05, BENCH_H - TOP_T - 0.06), mat('M_bench_dark', 'bench_dark'), lines=(C['L_clean'],))
    for i, x in enumerate((-1.55, 1.55)):
        box(f'Bench_Leg_{i}', C['Workbench'], (0.08, 0.08, BENCH_H - TOP_T), (x, 0.0, (BENCH_H - TOP_T) / 2), mat('M_bench', 'bench'), lines=(C['L_clean'],))

def sai_plate():
    pl_l, pl_r = wx(col_x(10)), wx(col_x(11, 1.0)); pl_w = pl_r - pl_l; pl_top = wz(MARGIN)
    P_H, S_H = 0.075, 0.048
    Mp = mat('M_plate', 'plate'); g = C['Graphics']
    box('SaI_Plate_Top', g, (pl_w, 0.03, P_H), ((pl_l + pl_r) / 2, 0.55, pl_top - P_H / 2), Mp, lines=(C['L_clean'],))
    zc = pl_top - P_H - S_H / 2
    NECK_L, NECK_K, BRX, BRZ = 0.010, 0.72, 0.024, 0.033
    nz = S_H / 2 * NECK_K; a0 = math.pi - math.asin(nz / BRZ); bcx = pl_w / 2 + NECK_L - BRX * math.cos(a0)
    pts = [(-pl_w / 2, -S_H / 2), (pl_w / 2, -S_H / 2), (pl_w / 2 + NECK_L * 0.45, -S_H / 2 * 0.80), (pl_w / 2 + NECK_L, -nz)]
    for t in range(1, 40):
        a = -a0 + 2 * a0 * t / 40; pts.append((bcx + BRX * math.cos(a), BRZ * math.sin(a)))
    pts += [(pl_w / 2 + NECK_L, nz), (pl_w / 2 + NECK_L * 0.45, S_H / 2 * 0.80), (pl_w / 2, S_H / 2), (-pl_w / 2, S_H / 2)]
    flat_shape('SaI_Squeeze', g, pts, 0.026, ((pl_l + pl_r) / 2, 0.556, zc), mat('M_squeeze', 'squeeze'), lines=(C['L_clean'],))
    box('SaI_Plate_Bottom', g, (pl_w, 0.03, P_H), ((pl_l + pl_r) / 2, 0.55, pl_top - P_H - S_H - P_H / 2), Mp, lines=(C['L_clean'],))
    text('SaI_Name', g, 'SaI', 0.055, (pl_l + 0.03, 0.532, pl_top - P_H + 0.018), 'cream', font=FONT_TITLE)

def item_coll(name):
    return C['_coll']('Obj_' + name)

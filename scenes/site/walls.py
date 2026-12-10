"""SaI 벽 3면(사진·도구·입구) + UX 작업벽. 사용: python walls.py <wall> <mode> <out_dir>"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from sai_lib import *
import sai_lib as S
WALL, MODE_, OUT = sys.argv[-3], sys.argv[-2], sys.argv[-1]
reset(MODE_)
P = S.PAL; Z = BENCH_H
LC, LR, LI, LS = C['L_clean'], C['L_rough'], C['L_inner'], C['L_small']
def py2z(py): return wz(py)
ux = MODE_ == 'ux'
items = {}

def frame_box(name, c, cx, cz, w, h, depth=0.035, border=0.035, inner='mat_paper'):
    box(name + '_Frame', c, (w, depth, h), (cx, 0.56, cz), mat('M_frame', 'frame'), lines=(LC,))
    box(name + '_Mat', c, (w - 2 * border, 0.004, h - 2 * border), (cx, 0.56 - depth / 2 - 0.002, cz), mat('M_mat', inner, tone=False), lines=(LI,))
    return 0.56 - depth / 2 - 0.006

if WALL == 'photo':
    room(low=False); title('Photo')
    # 2×2 액자: 자리는 같고 내용(사진·연도·캡션)은 데이터에서 바뀐다
    fw, fh, gap = 360 / PPM, 260 / PPM, 48 / PPM
    cx0 = wx(800) - (fw + gap) / 2; cz0 = py2z(372)
    scenes = [('photo_a', 'photo_c'), ('photo_b', 'photo_c'), ('photo_d', 'photo_a'), ('photo_c', 'photo_b')]
    for i in range(4):
        r, cidx = divmod(i, 2)
        cx = cx0 + cidx * (fw + gap); cz = cz0 - r * (fh + gap)
        c = item_coll(f'photo_{i+1}'); items[f'photo_{i+1}'] = c
        y = frame_box(f'Photo{i}', c, cx, cz, fw, fh)
        iw, ih = fw - 0.13, fh - 0.13
        sky, land = scenes[i]
        box(f'Photo{i}_Sky', c, (iw, 0.003, ih * 0.62), (cx, y, cz + ih * 0.19), mat(f'M_ph_{sky}', sky, tone=False))
        box(f'Photo{i}_Land', c, (iw, 0.003, ih * 0.38), (cx, y, cz - ih * 0.31), mat(f'M_ph_{land}', land, tone=False), lines=(LI,))
        cyl(f'Photo{i}_Sun', c, 0.05 + 0.01 * i, 0.004, (cx - iw * 0.22 + i * 0.05, y - 0.003, cz + ih * 0.22), mat('M_ph_sun', 'cream' if not ux else 'photo_c', tone=False), rot=(math.pi / 2, 0, 0))
        # 캡션 꼬리표 (글자는 웹에서)
        box(f'Photo{i}_Tag', c, (0.16, 0.006, 0.05), (cx - fw / 2 + 0.08, 0.555, cz - fh / 2 - 0.05), mat('M_tag', 'tag', tone=False), lines=(LS,))
    # 작은 선반과 여행 소품(장식)
    box('Ledge', C['Workbench'], (3.0, 0.16, 0.04), (0, 0.48, py2z(905)), mat('M_bench', 'bench'), lines=(LC,))
    box('Ledge_Book', C['Workbench'], (0.10, 0.12, 0.26), (wx(1240), 0.48, py2z(905) + 0.15), mat('M_book_a', 'book_a'), lines=(LC,))
    box('Ledge_Book2', C['Workbench'], (0.07, 0.12, 0.22), (wx(1240) + 0.09, 0.48, py2z(905) + 0.13), mat('M_book_b', 'book_b'), lines=(LC,))
    cyl('Ledge_Cup', C['Workbench'], 0.06, 0.10, (wx(420), 0.48, py2z(905) + 0.07), mat('M_body', 'body'), lines=(LC,))
    contact_shadow('Ledge_Shadow', 3.0, 0.08, (0, 0.47, py2z(905) - 0.03))

elif WALL == 'tool':
    room(); title('Tool')
    sh_z = py2z(470)
    box('Shelf', C['Workbench'], (3.6, 0.26, 0.05), (wx(800), 0.45, sh_z), mat('M_bench', 'bench'), lines=(LC,))
    for i, x in enumerate((col_x(1, .3), col_x(10, .7))):
        box(f'Shelf_Bracket_{i}', C['Workbench'], (0.03, 0.18, 0.14), (wx(x), 0.5, sh_z - 0.09), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    top = sh_z + 0.025
    # 자격증 액자 3개 (글자 없음, 내용은 데이터)
    for i, (px, h) in enumerate([(col_x(1, .9), 0.40), (col_x(3, .5), 0.46), (col_x(5, .1), 0.40)]):
        c = item_coll(f'cert_{i+1}'); items[f'cert_{i+1}'] = c
        w = 0.32
        box(f'Cert{i}_Frame', c, (w, 0.03, h), (wx(px), 0.42, top + h / 2), mat('M_frame', 'frame'), lines=(LC,))
        box(f'Cert{i}_Paper', c, (w - 0.06, 0.004, h - 0.06), (wx(px), 0.403, top + h / 2), mat('M_mat', 'mat_paper', tone=False, tex='fiber', tex_amt=0.15), lines=(LI,))
        box(f'Cert{i}_Seal', c, (0.05, 0.004, 0.05), (wx(px) + w * 0.22, 0.399, top + 0.09), mat('M_tag', 'tag', tone=False))
        for j in range(3):
            box(f'Cert{i}_Line{j}', c, (w * (0.55 - j * 0.1), 0.003, 0.008), (wx(px) - 0.02, 0.399, top + h * (0.72 - j * 0.13)), mat('M_ink_flat', 'ink', tone=False))
    # 소품 A: 작은 샘플 로스터
    ax = wx(col_x(7, .5)); c = item_coll('prop_roaster'); items['prop_roaster'] = c
    box('PropR_Base', c, (0.30, 0.20, 0.06), (ax, 0.42, top + 0.03), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    cyl('PropR_Drum', c, 0.11, 0.24, (ax, 0.42, top + 0.18), mat('M_body', 'body'), rot=(0, math.pi / 2, 0), lines=(LC,), smooth=True)
    cyl('PropR_Face', c, 0.07, 0.01, (ax - 0.125, 0.42, top + 0.18), mat('M_dial', 'dial', tone=False), rot=(0, math.pi / 2, 0), lines=(LI,))
    cyl('PropR_Hopper', c, 0.05, 0.10, (ax + 0.03, 0.42, top + 0.33), mat('M_ring', 'ring'), lines=(LC,))
    box('PropR_Handle', c, (0.012, 0.012, 0.12), (ax - 0.15, 0.36, top + 0.12), mat('M_tag', 'tag', tone=False), lines=(LS,))
    contact_shadow('PropR_Shadow', 0.34, 0.12, (ax, 0.42, top + 0.002)); put(bpy.data.objects['PropR_Shadow'], c, C['NoOutline'])
    # 소품 B: 커핑 볼 + 스푼
    bxp = wx(col_x(9, .5)); c = item_coll('prop_cupping'); items['prop_cupping'] = c
    for j, dx in enumerate((-0.11, 0.11)):
        cyl(f'Cup{j}_Bowl', c, 0.085, 0.09, (bxp + dx, 0.42, top + 0.045), mat('M_body', 'body'), lines=(LC,), smooth=True)
        cyl(f'Cup{j}_Coffee', c, 0.07, 0.004, (bxp + dx, 0.42, top + 0.092), mat('M_roast_bean', 'roast_bean', tone=False))
    box('Cup_Spoon', c, (0.24, 0.012, 0.012), (bxp, 0.36, top + 0.11), mat('M_ring', 'ring'), lines=(LS,))
    cyl('Cup_SpoonHead', c, 0.025, 0.012, (bxp + 0.13, 0.36, top + 0.11), mat('M_ring', 'ring'), rot=(math.pi / 2, 0, 0), lines=(LS,))
    contact_shadow('Cup_Shadow', 0.44, 0.12, (bxp, 0.42, top + 0.002)); put(bpy.data.objects['Cup_Shadow'], c, C['NoOutline'])
    # 아래 수납장: 책등 = 사용 가능한 툴 (이름은 데이터)
    cab_top = py2z(640); cab_h = cab_top - 0.10
    box('Cabinet', C['Workbench'], (3.0, 0.40, cab_h), (wx(800), 0.36, 0.10 + cab_h / 2), mat('M_bench', 'bench'), lines=(LC,))
    box('Cabinet_Inside', C['Workbench'], (2.8, 0.01, cab_h - 0.14), (wx(800), 0.30, 0.10 + cab_h / 2), mat('M_bench_dark', 'bench_dark', tone=False))
    bx0 = wx(800) - 1.30; keys = ['book_a', 'book_b', 'book_c', 'book_d', 'book_c', 'book_a', 'book_d', 'book_b']
    hs = [0.48, 0.42, 0.52, 0.40, 0.46, 0.50, 0.38, 0.44]; ws = [0.11, 0.09, 0.13, 0.10, 0.08, 0.12, 0.10, 0.11]
    xcur = bx0
    for i in range(8):
        c = item_coll(f'tool_{i+1}'); items[f'tool_{i+1}'] = c
        h = hs[i]; w = ws[i]; xcur += w / 2
        box(f'Spine{i}', c, (w, 0.24, h), (xcur, 0.20, 0.17 + h / 2), mat(f'M_{keys[i]}', keys[i]), lines=(LC,))
        box(f'Spine{i}_Band', c, (w, 0.004, 0.035), (xcur, 0.078, 0.17 + h * 0.78), mat('M_cream_flat', 'cream', tone=False), lines=(LI,))
        xcur += w / 2 + 0.035
    # 경험 노트 묶음(로스팅·센서리 역량) — 수납장 오른쪽
    c = item_coll('skill_log'); items['skill_log'] = c
    sx = wx(col_x(8, .9))
    for j in range(3):
        box(f'Log{j}', c, (0.42, 0.30, 0.035), (sx, 0.22, 0.17 + 0.0175 + j * 0.037), mat('M_label' if j != 1 else 'M_kraft', 'label' if j != 1 else 'kraft', tex='fiber', tex_amt=0.2), lines=(LR,))
    box('Log_Tab', c, (0.05, 0.004, 0.05), (sx + 0.12, 0.069, 0.17 + 0.09), mat('M_tag', 'tag', tone=False))
    box('Floor_Cabinet_Shadow', C['Workbench'], (3.0, 0.01, 0.01), (wx(800), 0.15, 0.09), mat('M_bench_dark', 'bench_dark'))

elif WALL == 'entry':
    room(); title('Hello')
    dw, dh = 1.05, 2.02; dx = wx(col_x(4, .2)) + dw / 2
    box('Door_Casing', C['Room'], (dw + 0.14, 0.05, dh + 0.07), (dx, 0.57, (dh + 0.07) / 2), mat('M_base', 'base'), lines=(LC,))
    box('Door', C['Room'], (dw, 0.05, dh), (dx, 0.545, dh / 2), mat('M_door', 'door'), lines=(LC,))
    for j, (zz, hh) in enumerate([(1.45, 0.75), (0.55, 0.75)]):
        box(f'Door_Panel{j}', C['Room'], (dw - 0.26, 0.01, hh), (dx, 0.518, zz), mat('M_door_dark', 'door_dark'), lines=(LI,))
    cyl('Door_Knob', C['Room'], 0.035, 0.05, (dx + dw / 2 - 0.10, 0.50, 1.00), mat('M_metal', 'metal'), rot=(math.pi / 2, 0, 0), lines=(LS,))
    # 소개 종이 (문장은 소유자)
    c = item_coll('intro'); items['intro'] = c
    pw, ph = 0.46, 0.60
    box('Intro_Paper', c, (pw, 0.004, ph), (dx, 0.508, 1.48), mat('M_label', 'label', tex='fiber', tex_amt=0.25), lines=(LR,))
    box('Intro_Tape', c, (0.12, 0.003, 0.04), (dx, 0.504, 1.48 + ph / 2), mat('M_tag', 'tag', tone=False, alpha=0.85))
    box('Intro_Head', c, (pw * 0.6, 0.002, 0.035), (dx - pw * 0.12, 0.504, 1.48 + ph * 0.32), mat('M_ink_flat', 'ink', tone=False))
    for j in range(5):
        box(f'Intro_Line{j}', c, (pw * (0.76 - (j % 2) * 0.14), 0.002, 0.010), (dx - pw * 0.04 - (j % 2) * 0.07, 0.504, 1.48 + ph * (0.16 - j * 0.11)), mat('M_ink_flat', 'ink', tone=False))
    # 전등 스위치 = 모드 전환
    c = item_coll('switch'); items['switch'] = c
    sx = wx(col_x(7, .55)); sz = 1.20
    box('Switch_Plate', c, (0.17, 0.02, 0.26), (sx, 0.565, sz), mat('M_body', 'body'), bevel=0.01, lines=(LC,))
    lev = box('Switch_Lever', c, (0.045, 0.045, 0.09), (sx, 0.54, sz + (0.035 if not ux else -0.035)), mat('M_tag', 'tag', tone=False), lines=(LS,))
    lev.rotation_euler = (math.radians(-25 if not ux else 25), 0, 0)
    # 장식: 걸이와 앞치마
    hx = wx(col_x(9, .6))
    box('Hook_Rail', C['Room'], (0.62, 0.04, 0.05), (hx, 0.56, 1.72), mat('M_bench', 'bench'), lines=(LC,))
    flat_shape('Apron', C['Room'], [(-0.20, 0), (0.20, 0), (0.18, 0.55), (0.10, 0.70), (-0.10, 0.70), (-0.18, 0.55)], 0.02, (hx - 0.12, 0.54, 1.00), mat('M_kraft', 'kraft', tex='dots', tex_amt=0.1), lines=(LR,))
    box('Apron_Pocket', C['Room'], (0.22, 0.006, 0.14), (hx - 0.12, 0.528, 1.22), mat('M_kraft_dark', 'kraft_dark'), lines=(LI,))
    cyl('Hook_Hat', C['Room'], 0.12, 0.06, (hx + 0.17, 0.52, 1.62), mat('M_teal', 'teal'), rot=(math.pi / 2, 0, 0), lines=(LC,))

elif WALL == 'work':   # UX 모드 작업벽: 같은 작업대·위치, 물건만 모빌리티 UX 쪽으로
    room(); title('Project'); bench(); sai_plate()
    cx = [wx(p) for p in (col_x(3, .5), col_x(6, .5), col_x(9, .5))]
    # 왼쪽: 프로토타입 폰과 스탠드
    c = item_coll('ux_proto'); items['ux_proto'] = c
    ph, pw = 0.74, 0.36
    box('Phone_Body', c, (pw, 0.04, ph), (cx[0], 0.24, Z + 0.10 + ph / 2), mat('M_body', 'body'), bevel=0.04, lines=(LC,))
    box('Phone_Screen', c, (pw - 0.05, 0.004, ph - 0.10), (cx[0], 0.218, Z + 0.10 + ph / 2), mat('M_dial', 'dial', tone=False), lines=(LI,))
    for j in range(5):
        box(f'Phone_UI{j}', c, (pw * (0.6 if j else 0.7), 0.002, 0.045 if j else 0.12), (cx[0] - (0.0 if not j else 0.03), 0.214, Z + 0.10 + ph * (0.78 - j * 0.14)), mat('M_ui', 'ink', tone=False))
    cyl('Phone_Btn', c, 0.035, 0.004, (cx[0], 0.214, Z + 0.10 + ph * 0.12), mat('M_accent', 'accent', tone=False), rot=(math.pi / 2, 0, 0))
    box('Phone_Stand', c, (0.30, 0.20, 0.10), (cx[0], 0.26, Z + 0.05), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    contact_shadow('Phone_Shadow', 0.40, 0.18, (cx[0], 0.26, Z + 0.001)); put(bpy.data.objects['Phone_Shadow'], c, C['NoOutline'])
    # 가운데: 모빌리티 UX — 운전대와 계기 화면
    c = item_coll('ux_mobility'); items['ux_mobility'] = c
    sw = 0.80; scr_z = Z + TOP_H - 0.16
    box('Dash_Screen', c, (sw, 0.05, 0.30), (cx[1], 0.30, scr_z), mat('M_body', 'body'), bevel=0.02, lines=(LC,))
    box('Dash_Display', c, (sw - 0.06, 0.004, 0.24), (cx[1], 0.272, scr_z), mat('M_dial', 'dial', tone=False), lines=(LI,))
    for j in range(3):
        cyl(f'Dash_Gauge{j}', c, 0.07, 0.003, (cx[1] - 0.24 + j * 0.24, 0.268, scr_z), mat('M_ui', 'ink', tone=False), rot=(math.pi / 2, 0, 0), verts=32)
        cyl(f'Dash_GaugeIn{j}', c, 0.055, 0.003, (cx[1] - 0.24 + j * 0.24, 0.266, scr_z), mat('M_dial', 'dial', tone=False), rot=(math.pi / 2, 0, 0), verts=32)
    box('Dash_Post', c, (0.06, 0.06, scr_z - 0.15 - Z), (cx[1], 0.32, Z + (scr_z - 0.15 - Z) / 2), mat('M_ring', 'ring'), lines=(LC,))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.025, location=(cx[1], 0.12, Z + 0.36), rotation=(math.pi / 2 - 0.25, 0, 0))
    wh = bpy.context.active_object; wh.name = 'Wheel'; wh.data.materials.append(mat('M_bench_dark', 'bench_dark')); put(wh, c, LC)
    box('Wheel_Spoke', c, (0.40, 0.02, 0.04), (cx[1], 0.115, Z + 0.36), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    box('Wheel_Col', c, (0.06, 0.18, 0.06), (cx[1], 0.20, Z + 0.30), mat('M_ring', 'ring'), lines=(LC,))
    box('Wheel_Base', c, (0.36, 0.30, 0.08), (cx[1], 0.26, Z + 0.04), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    contact_shadow('Dash_Shadow', 0.70, 0.28, (cx[1], 0.26, Z + 0.001)); put(bpy.data.objects['Dash_Shadow'], c, C['NoOutline'])
    # 오른쪽: 여정 지도 포스트잇 보드
    c = item_coll('ux_research'); items['ux_research'] = c
    bw2, bh2 = 0.62, 0.78
    box('Board', c, (bw2, 0.03, bh2), (cx[2], 0.30, Z + TOP_H - bh2 / 2), mat('M_label', 'label'), lines=(LC,))
    for i, x in enumerate((-0.24, 0.24)):
        box(f'Board_Leg{i}', c, (0.03, 0.03, TOP_H - bh2 + 0.05), (cx[2] + x, 0.32, Z + (TOP_H - bh2) / 2), mat('M_bench_dark', 'bench_dark'), lines=(LC,))
    import random as _r; rr = _r.Random(5)
    for r_ in range(3):
        for k_ in range(4):
            if rr.random() < 0.2: continue
            nx = cx[2] - 0.21 + k_ * 0.14; nz_ = Z + TOP_H - 0.13 - r_ * 0.22
            o = box(f'Note{r_}{k_}', c, (0.11, 0.004, 0.11), (nx, 0.282, nz_), mat(f'M_note{r_}', ['photo_a', 'photo_c', 'photo_d'][r_], tone=False), lines=(LS,))
            o.rotation_euler = (0, rr.uniform(-0.12, 0.12), 0)
    box('Board_Path', c, (0.46, 0.002, 0.008), (cx[2], 0.279, Z + TOP_H - 0.24), mat('M_ui', 'ink', tone=False))
    contact_shadow('Board_Shadow', 0.70, 0.20, (cx[2], 0.30, Z + 0.001)); put(bpy.data.objects['Board_Shadow'], c, C['NoOutline'])

finish_scene()
bpy.context.scene.cycles.samples = 16
render_wall(OUT, WALL, items)

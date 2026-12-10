"""SaI 방 가이드 렌더: 미드저니 리텍스처용 구조 이미지 + 카메라 기록.
방: 북 = 작업벽, 동 = 사진벽, 남 = 도구벽, 서 = 입구 (시계 방향 = 웹 이동 순서)
판본: empty(빈 방) / blocks(가구 자리 회색 덩어리)
사용: python room_guides.py <out_dir>"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import sai_lib as S
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
S.reset('jazz'); C = S.C
X, Y, ZH, T = 2.5, 2.1, 2.7, 0.10          # 방 안쪽 반폭·반깊이·높이, 벽 두께
WALL, FLOOR, CEIL, BLOCK, TRIM = '#EEEAE2', '#D9D3C7', '#F4F2EC', '#BDB8AE', '#CFC8BB'
LN = C['L_clean']
def m(n, h, tone=True): return S.mat(n, h, tone=tone)
def box(n, c, size, loc, h, lines=(LN,)): return S.box(n, c, size, loc, m('M_' + n.split('_')[0], h), lines=lines)

room = C['Room']; blocks = C['_coll']('Blocks')
walls = {
 'N': box('Wall_N', room, (2 * X + 2 * T, T, ZH), (0, Y + T / 2, ZH / 2), WALL),
 'S': box('Wall_S', room, (2 * X + 2 * T, T, ZH), (0, -Y - T / 2, ZH / 2), WALL),
 'E': box('Wall_E', room, (T, 2 * Y, ZH), (X + T / 2, 0, ZH / 2), WALL),
 'W': box('Wall_W', room, (T, 2 * Y, ZH), (-X - T / 2, 0, ZH / 2), WALL),
}
floor = box('Floor', room, (2 * X + 2 * T, 2 * Y + 2 * T, T), (0, 0, -T / 2), FLOOR)
ceil = box('Ceiling', room, (2 * X + 2 * T, 2 * Y + 2 * T, T), (0, 0, ZH + T / 2), CEIL)
base = {}
for k, (sz, lc) in {'N': ((2 * X, 0.02, 0.10), (0, Y - 0.01, 0.05)), 'S': ((2 * X, 0.02, 0.10), (0, -Y + 0.01, 0.05)),
                    'E': ((0.02, 2 * Y, 0.10), (X - 0.01, 0, 0.05)), 'W': ((0.02, 2 * Y, 0.10), (-X + 0.01, 0, 0.05))}.items():
    base[k] = box(f'Base_{k}', room, sz, lc, TRIM)
S.cyl('Lamp_Cord', room, 0.006, 0.5, (0, 0, ZH - 0.25), m('M_trim', TRIM), lines=(LN,))
S.cyl('Lamp_Shade', room, 0.22, 0.14, (0, 0, ZH - 0.57), m('M_trim', TRIM), lines=(LN,))

# 가구 자리 (blocks 판본에만): 미드저니가 그 자리에 가구를 그리도록 크기와 위치만 잡는다
B = BLOCK
box('Bench', blocks, (3.2, 0.62, 0.07), (0, Y - 0.34, 0.745), B)                       # 작업벽 작업대 (상판 0.78m)
for i, x in enumerate((-1.45, 1.45)): box(f'Bench_leg{i}', blocks, (0.07, 0.07, 0.71), (x, Y - 0.34, 0.355), B)
for i, x in enumerate((-0.9, 0.0, 0.9)): box(f'Obj_work{i}', blocks, (0.36, 0.26, 0.5), (x, Y - 0.34, 1.03), '#D3CEC4')  # 물건 세 개 자리
box('Plate', blocks, (0.42, 0.03, 0.16), (1.8, Y - 0.02, 2.25), B)
for r in range(2):
    for c in range(2): box(f'Frame_{r}{c}', blocks, (0.03, 0.70, 0.52), (X - 0.02, -0.40 + c * 0.82, 1.85 - r * 0.64), B)  # 사진벽 액자 2×2
box('Ledge', blocks, (0.18, 2.2, 0.04), (X - 0.09, 0, 0.92), B)
box('Shelf', blocks, (3.4, 0.26, 0.05), (0, -Y + 0.13, 1.62), B)                          # 도구벽 선반
for i, x in enumerate((-1.2, -0.75, -0.3)): box(f'Cert{i}', blocks, (0.30, 0.03, 0.40), (x, -Y + 0.16, 1.85), '#D3CEC4')
box('Prop_a', blocks, (0.30, 0.20, 0.30), (0.5, -Y + 0.14, 1.80), '#D3CEC4'); box('Prop_b', blocks, (0.40, 0.20, 0.10), (1.1, -Y + 0.14, 1.70), '#D3CEC4')
box('Cabinet', blocks, (3.0, 0.42, 0.82), (0, -Y + 0.21, 0.51), B)
box('Door', blocks, (0.05, 1.0, 2.05), (-X + 0.03, 0.2, 1.025), B)                         # 입구 문
box('Switch', blocks, (0.03, 0.12, 0.18), (-X + 0.02, 1.0, 1.25), '#D3CEC4')
box('Hook', blocks, (0.05, 0.6, 0.05), (-X + 0.03, -1.3, 1.72), B)

S.finish_scene()
sc = bpy.context.scene; sc.cycles.samples = 10
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = S.hex2lin('#FFFFFF')
for st in bpy.data.linestyles: st.color = S.hex2lin('#2A2522')[:3]
cam = sc.camera; cd = cam.data

def look(loc, target, lens=None, ortho=None):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.type = 'PERSP'; cd.lens = lens; cd.sensor_width = 36
# 이름: 무엇이 보이는지 + 시점
H = 1.55                                       # 사람 눈보다 조금 높은 위치
SHOTS = {
 # 모서리: 두 벽이 만나는 곳을 사선 위에서 (보내 주신 시안과 같은 구도)
 'corner_work-photo':  dict(loc=(-1.7, -1.2, H + 0.35), tgt=(1.4, 1.3, 1.15), lens=20, hide=[]),
 'corner_photo-tool':  dict(loc=(-1.7, 1.2, H + 0.35), tgt=(1.4, -1.3, 1.15), lens=20, hide=[]),
 'corner_tool-entry':  dict(loc=(1.7, 1.2, H + 0.35), tgt=(-1.4, -1.3, 1.15), lens=20, hide=[]),
 'corner_entry-work':  dict(loc=(1.7, -1.2, H + 0.35), tgt=(-1.4, 1.3, 1.15), lens=20, hide=[]),
 # 정면: 맞은편 벽에 붙어서, 천장·바닥 띠와 옆벽 모서리까지 보이게
 'front_work':  dict(loc=(0, -Y + 0.6, H), tgt=(0, Y, 1.30), lens=17, hide=[]),
 'front_photo': dict(loc=(-X + 0.6, 0, H), tgt=(X, 0, 1.30), lens=17, hide=[]),
 'front_tool':  dict(loc=(0, Y - 0.6, H), tgt=(0, -Y, 1.30), lens=17, hide=[]),
 'front_entry': dict(loc=(X - 0.6, 0, H), tgt=(-X, 0, 1.30), lens=17, hide=[]),
 # 인형의 집: 천장과 앞쪽 두 벽을 걷어 내고 대각선 위에서
 'dollhouse_NE': dict(loc=(-7.5, -7.0, 7.5), tgt=(0.3, 0.3, 0.7), lens=38, hide=['Ceiling', 'Wall_S', 'Wall_W', 'Base_S', 'Base_W', 'Lamp_Cord', 'Lamp_Shade']),
 'dollhouse_SE': dict(loc=(-7.5, 7.0, 7.5), tgt=(0.3, -0.3, 0.7), lens=38, hide=['Ceiling', 'Wall_N', 'Wall_W', 'Base_N', 'Base_W', 'Lamp_Cord', 'Lamp_Shade']),
 'dollhouse_SW': dict(loc=(7.5, 7.0, 7.5), tgt=(-0.3, -0.3, 0.7), lens=38, hide=['Ceiling', 'Wall_N', 'Wall_E', 'Base_N', 'Base_E', 'Lamp_Cord', 'Lamp_Shade']),
 'dollhouse_NW': dict(loc=(7.5, -7.0, 7.5), tgt=(-0.3, 0.3, 0.7), lens=38, hide=['Ceiling', 'Wall_S', 'Wall_E', 'Base_S', 'Base_E', 'Lamp_Cord', 'Lamp_Shade']),
 # 위에서 내려다본 평면, 아래에서 올려다본 천장
 'top_plan':   dict(loc=(0, 0, 12), tgt=(0, 0.0001, 0), ortho=6.6, hide=['Ceiling', 'Lamp_Cord', 'Lamp_Shade']),
 'up_ceiling': dict(loc=(0, -1.6, 1.3), tgt=(0, 0.9, 2.7), lens=16, hide=[]),
}
rec = {}
for ver in ('empty', 'blocks'):
    for o in blocks.objects: o.hide_render = ver == 'empty'
    for name, s in SHOTS.items():
        for o in room.objects: o.hide_render = o.name in s['hide']
        look(s['loc'], s['tgt'], s.get('lens'), s.get('ortho'))
        sc.render.film_transparent = False; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
        sc.render.filepath = f'{OUT}/{name}_{ver}.png'; bpy.ops.render.render(write_still=True)
        rec[name] = dict(location=list(cam.location), rotation_euler=list(cam.rotation_euler), type=cd.type,
                         lens_mm=cd.lens if cd.type == 'PERSP' else None, sensor_mm=36, ortho_scale=cd.ortho_scale if cd.type == 'ORTHO' else None,
                         resolution=[1536, 1024], hidden=s['hide'])
json.dump({'units': 'm, 방 안쪽 5.0 × 4.2 × 2.7, 바닥 중앙 = 원점, 북 = +Y = 작업벽', 'shots': rec}, open(f'{OUT}/cameras.json', 'w'), ensure_ascii=False, indent=1)
for o in list(room.objects) + list(blocks.objects): o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/sai_room_guides.blend')
print('done')

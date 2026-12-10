"""스타일 렌더(EXR) → 웹 자산. 시점마다 배경(물건 없음) + 물건 레이어(물건 있음 판에서 오려 냄) + 클릭 다각형."""
import sys, os, json, cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_lib import stylize, LAST
SRC = os.environ.get('SAI_OUT', 'out'); DST = sys.argv[1]
ITEMS = json.load(open(f'{SRC}/items.json')); NAME = {v: k for k, v in ITEMS.items()}
VIEWS = ['front_work', 'front_photo', 'front_tool', 'front_entry']
def webp(arr, path, q=84): Image.fromarray(arr).save(path, 'WEBP', quality=q, method=4)
man = {'size': [1536, 1024], 'views': {}}
for mode in ('jazz', 'ux'):
    od = f'{DST}/assets/room/{mode}'; os.makedirs(od, exist_ok=True)
    for v in VIEWS:
        full_src = f'{SRC}/{v}__{mode}.exr' if os.path.exists(f'{SRC}/{v}__{mode}.exr') else f'{SRC}/{v}__jazz.exr'
        base, _ = stylize(f'{SRC}/{v}__base.exr', mode, hatch_on=(mode != 'jazz'))
        if mode == 'jazz':   # 조명 일렁임용: 빗금(그림자)과 빛 마스크를 따로
            hm, lit = LAST['hm'], LAST['lit']
            ink = np.zeros(base.shape, np.uint8); ink[:] = (28, 20, 18)
            webp(np.dstack([ink, (np.clip(hm * .72, 0, 1) * 255).astype(np.uint8)]), f'{od}/{v}_hatch.webp', 80)
            warm = np.zeros(base.shape, np.uint8); warm[:] = (255, 168, 78)
            webp(np.dstack([warm, (np.clip(cv2.GaussianBlur(lit, (0, 0), 6), 0, 1) * 255).astype(np.uint8)]), f'{od}/{v}_light.webp', 70)
        full, idx = stylize(full_src, mode)
        webp(base, f'{od}/{v}_base.webp')
        items = {}
        for i in sorted(set(np.unique(idx).tolist()) - {0}):
            key = NAME.get(i)
            if not key: continue
            m = (idx == i).astype(np.uint8)
            if m.sum() < 400: continue
            m = cv2.dilate(m, np.ones((5, 5), np.uint8))          # 바깥 잉크 선까지
            ys, xs = np.where(m > 0)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7)[y0:y1, x0:x1]
            rgba = np.dstack([full[y0:y1, x0:x1], (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
            webp(rgba, f'{od}/{v}_{key}.webp', 90)
            cs, _ = cv2.findContours(cv2.dilate(m, np.ones((9, 9), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            polys = [[[int(x), int(y)] for x, y in cv2.approxPolyDP(c, 2.5, True)[:, 0, :]] for c in cs if cv2.contourArea(c) > 300]
            items[key] = ({'anim': 'curtain'} if key.startswith('curtain') else {}) | {'box': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'poly': polys}
        man['views'].setdefault(mode, {})[v] = items
        print(mode, v, list(items))

an = json.load(open(f'{SRC}/anim.json')) if os.path.exists(f'{SRC}/anim.json') else {}
R = max((a['clock'][2] for a in an.values() if a.get('clock')), default=38)
man['clock'] = {v: a['clock'][:4] + [R] for v, a in an.items() if v in VIEWS and a.get('clock') and a['clock'][2] > 8}
man['tubes'] = {v: a['tubes'] for v, a in an.items() if v in VIEWS and a.get('tubes')}
json.dump(man, open(f'{DST}/data/layers.json', 'w'), separators=(',', ':'))

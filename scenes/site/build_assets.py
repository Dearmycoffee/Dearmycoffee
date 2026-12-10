"""스타일 렌더(EXR) → 웹 자산. 시점마다 배경(물건 없음) + 물건 레이어(물건 있음 판에서 오려 냄) + 클릭 다각형."""
import sys, os, json, cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_lib import stylize
SRC, DST = sys.argv[1], sys.argv[2]   # 렌더 결과(out) 폴더, 사이트 폴더
ITEMS = json.load(open(f'{SRC}/items.json')); NAME = {v: k for k, v in ITEMS.items()}
VIEWS = ['corner_work-photo', 'corner_photo-tool', 'corner_tool-entry', 'corner_entry-work']
def webp(arr, path, q=84): Image.fromarray(arr).save(path, 'WEBP', quality=q, method=4)
man = {'size': [1536, 1024], 'views': {}}
for mode in ('jazz', 'ux'):
    od = f'{DST}/assets/room/{mode}'; os.makedirs(od, exist_ok=True)
    for v in VIEWS:
        full_src = f'{SRC}/{v}__{mode}.exr' if os.path.exists(f'{SRC}/{v}__{mode}.exr') else f'{SRC}/{v}__jazz.exr'
        base, _ = stylize(f'{SRC}/{v}__base.exr', mode)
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
            items[key] = {'box': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'poly': polys}
        man['views'].setdefault(mode, {})[v] = items
        print(mode, v, list(items))
    ov, _ = stylize(f'{SRC}/dollhouse_NE__{mode}.exr', mode); webp(ov, f'{od}/overview.webp')
json.dump(man, open(f'{DST}/data/layers.json', 'w'), separators=(',', ':'))

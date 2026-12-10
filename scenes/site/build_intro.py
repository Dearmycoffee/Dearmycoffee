"""현관 인트로 자산: 바깥벽(문 자리 투명) + 문짝(잘라 냄) + 위치 정보."""
import sys, os, json, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_lib import stylize_rgba
SRC, DST = sys.argv[1], sys.argv[2]
od = f'{DST}/assets/intro'; os.makedirs(od, exist_ok=True)
wall = stylize_rgba(f'{SRC}/exterior__wall.exr'); door = stylize_rgba(f'{SRC}/exterior__door.exr')
H, W = wall.shape[:2]
Image.fromarray(wall).save(f'{od}/exterior_wall.webp', 'WEBP', quality=86)
ys, xs = np.where(door[..., 3] > 8); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
Image.fromarray(door[y0:y1, x0:x1]).save(f'{od}/exterior_door.webp', 'WEBP', quality=90)
meta = json.load(open(f'{SRC}/exterior.json'))
s = W / 1536
json.dump({'size': [W, H], 'doorway': meta['doorway'], 'door': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'hinge': meta['hinge']}, open(f'{DST}/data/intro.json', 'w'))
print('intro', W, H, meta['doorway'], [x0, y0, x1 - x0, y1 - y0])

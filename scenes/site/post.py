"""Blender 레이어 → 웹 자산. 인쇄 질감(모드별), 물건 잘라내기, 클릭 다각형, 원두 애니메이션 WebP.
사용: python post.py out/ site/"""
import sys, os, glob, json, cv2, numpy as np
from PIL import Image
SRC, DST = sys.argv[1], sys.argv[2]
W, H = 1600, 1000
rng = np.random.default_rng(7)
GRAIN = {'jazz': rng.normal(0, 2.5, (H, W)).astype(np.float32), 'ux': rng.normal(0, 1.6, (H, W)).astype(np.float32)}
blot = cv2.resize((rng.random((H // 40, W // 40)) * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
blot = cv2.GaussianBlur(blot, (0, 0), 30).astype(np.float32); blot = (blot - blot.mean()) / 255 * 6
yy, xx = np.mgrid[0:H, 0:W]; rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = (1 - 0.05 * np.clip(rr - 0.75, 0, 1)).astype(np.float32)
INK = {'jazz': np.array([0x1A, 0x11, 0x10], np.float32), 'ux': np.array([0x38, 0x54, 0xFF], np.float32)}
UNDER = {'jazz': (np.array([0x71, 0x1D, 0x15], np.float32), 0.32, 2, 60), 'ux': (np.array([0x1E, 0x2B, 0x8F], np.float32), 0.55, 3, 70)}

def finish(rgb, mode, alpha=None, x0=0, y0=0):
    im = rgb.astype(np.float32); h, w, _ = im.shape
    col, amt, off, thr = UNDER[mode]
    m = (np.linalg.norm(im - INK[mode], axis=2) < thr).astype(np.float32)
    if alpha is not None: m *= (alpha > 128)
    sh = np.zeros_like(m); sh[off:, off:] = m[:-off, :-off]
    under = (sh * (1 - m))[..., None] * amt
    im = im * (1 - under) + col * under
    g = GRAIN[mode][y0:y0 + h, x0:x0 + w]
    if mode == 'jazz': g = g + blot[y0:y0 + h, x0:x0 + w]
    im = (im + g[..., None]) * VIG[y0:y0 + h, x0:x0 + w, None]
    out = np.clip(im, 0, 255).astype(np.uint8)
    if alpha is not None:   # 어긋난 판이 물건 밖으로 2~3px 비치도록 알파도 넓힌다
        a2 = np.maximum(alpha, (sh * 255 * amt * 1.6).clip(0, 255).astype(np.uint8))
        return np.dstack([out, a2])
    return out

def save_webp(arr, path, q=84):
    Image.fromarray(arr).save(path, 'WEBP', quality=q, method=4)

def polys(alpha, x0, y0):
    m = (alpha > 40).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < 400: continue
        a = cv2.approxPolyDP(c, 3, True)[:, 0, :]
        out.append([[int(x + x0), int(y + y0)] for x, y in a])
    return out

manifest = {}
for mode in ('jazz', 'ux'):
    od = f'{DST}/assets/walls/{mode}'; os.makedirs(od, exist_ok=True)
    for base in sorted(glob.glob(f'{SRC}/{mode}/*_{mode}_base.png')):
        wall = os.path.basename(base).split('_')[0]
        rgb = cv2.cvtColor(cv2.imread(base, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        save_webp(finish(rgb, mode), f'{od}/{wall}_base.webp')
        items = {}
        for f in sorted(glob.glob(f'{SRC}/{mode}/{wall}_{mode}_*.png')):
            key = os.path.basename(f)[len(f'{wall}_{mode}_'):-4]
            if key == 'base' or '_f' in key and key.rsplit('_f', 1)[1].isdigit(): continue
            rgba = cv2.cvtColor(cv2.imread(f, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
            a = rgba[..., 3]; ys, xs = np.where(a > 8)
            x0, x1 = max(0, xs.min() - 4), min(W, xs.max() + 8); y0, y1 = max(0, ys.min() - 4), min(H, ys.max() + 8)
            crop = rgba[y0:y1, x0:x1]
            save_webp(finish(crop[..., :3], mode, crop[..., 3], x0, y0), f'{od}/{wall}_{key}.webp', 88)
            items[key] = {'box': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'poly': polys(crop[..., 3], x0, y0)}
        frames = sorted(glob.glob(f'{SRC}/{mode}/{wall}_{mode}_*_f[0-9][0-9].png'))
        if frames:
            key = os.path.basename(frames[0])[len(f'{wall}_{mode}_'):-8]
            cx0, cx1, cy0, cy1 = [int(round(v)) for v in json.load(open(f'{SRC}/{mode}/{wall}_{mode}_anim.json'))['crop']]
            seq = []
            for fr in frames:
                rgba = cv2.cvtColor(cv2.imread(fr, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)[cy0:cy1, cx0:cx1]
                seq.append(Image.fromarray(finish(rgba[..., :3], mode, rgba[..., 3], cx0, cy0)))
            seq[0].save(f'{od}/{wall}_{key}_still.webp', 'WEBP', quality=86)
            seq[0].save(f'{od}/{wall}_{key}.webp', 'WEBP', save_all=True, append_images=seq[1:], duration=80, loop=0, quality=86)
            items[key] = {'box': [cx0, cy0, cx1 - cx0, cy1 - cy0], 'poly': [], 'anim': True}
        manifest.setdefault(mode, {})[wall] = items
        print(mode, wall, list(items))
json.dump(manifest, open(f'{DST}/data/layers.json', 'w'), ensure_ascii=False, separators=(',', ':'))

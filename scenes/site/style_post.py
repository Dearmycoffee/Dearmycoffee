"""SaI 방 후처리: Blender 패스 → 손 잉크 편집 일러스트.
빛 2단(원뿔 안/밖), 물건 둘레 그늘에 세로 빗금, 종이 결, 잉크 선.
사용: python style_post.py in.exr out.png"""
import sys, numpy as np, cv2, OpenEXR
src, dst = sys.argv[1], sys.argv[2]
f = OpenEXR.File(src)
P = {k.split('.', 1)[1]: np.asarray(c.pixels, np.float32) for part in f.parts for k, c in part.channels.items() if k.startswith('ViewLayer.')}
BEAM = next((np.asarray(c.pixels, np.float32)[..., :3] for part in f.parts for k, c in part.channels.items() if k == 'Beam.Emission'), None)
col, dirl, emit = P['Diffuse Color'][..., :3], P['Diffuse Direct'][..., :3], P['Emission'][..., :3]
ao = P['Ambient Occlusion'][..., 0]; line_a = P['Freestyle'][..., 3]
H, W = ao.shape
# 1) 빛: 원뿔 안(빛이 닿는 곳)은 밝게, 밖은 한 단 어둡고 따뜻하게. 램버트 명암은 쓰지 않는다(평면 색).
sh = cv2.GaussianBlur(P['Combined_lit_sh'][..., :3].mean(2), (0, 0), 3); ns = cv2.GaussianBlur(P['Combined_lit_nosh'][..., :3].mean(2), (0, 0), 3)
ref = np.percentile(ns[ns > 0], 50) + 1e-6
cone = cv2.GaussianBlur((ns > 0.30 * ref).astype(np.float32), (0, 0), 1.6)
lit_raw = (np.clip(sh / (ns + 1e-6), 0, 1) > 0.45) * (ns > 0.08 * ref)
lit = cv2.GaussianBlur(lit_raw.astype(np.float32), (0, 0), 1.6)
UNLIT = np.array([0.875, 0.855, 0.82], np.float32)
shade = UNLIT + (1 - UNLIT) * lit[..., None]
shade *= (1 - 0.07 * np.clip((0.85 - cv2.GaussianBlur(ao, (0, 0), 2)) / 0.4, 0, 1))[..., None]   # 접점만 살짝
img = col * shade
empty = (col.sum(2) < 1e-5) & (emit.sum(2) < 1e-5)
# 2) 선형 → sRGB
img = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(np.clip(img, 0, None), 1 / 2.4) - 0.055)
glow = cv2.GaussianBlur(emit, (0, 0), 6) * 0.8 + emit
img = np.clip(img + glow + (BEAM * 1.0 if BEAM is not None else 0), 0, 1)
img[empty] = np.array([0.945, 0.925, 0.885], np.float32)
# 3) 빗금: 원뿔 안인데 물건에 가려 빛이 안 닿는 곳(드리운 그림자)에만
m = np.clip(cone - cv2.GaussianBlur(((np.clip(sh / (ns + 1e-6), 0, 1) > 0.45)).astype(np.float32), (0, 0), 1.6), 0, 1)
hs = cv2.GaussianBlur(P['Combined_hatch_sh'][..., :3].mean(2), (0, 0), 2); hn = cv2.GaussianBlur(P['Combined_hatch_nosh'][..., :3].mean(2), (0, 0), 2)
href = np.percentile(hn[hn > 0], 50) + 1e-6
m2 = np.clip((0.6 - hs / (hn + 1e-6)) / 0.3, 0, 1) * (hn > 0.05 * href)
m = cv2.GaussianBlur(np.maximum(m, m2), (0, 0), 1.2)
rng = np.random.default_rng(3)
hatch = np.zeros((H, W), np.float32)
for x in range(0, W, 3):
    y = int(rng.integers(-20, 0))
    while y < H:
        ln = int(rng.integers(8, 26)); xx = x + rng.uniform(-0.6, 0.6)
        cv2.line(hatch, (int(xx * 16), y * 16), (int((xx + rng.uniform(-0.8, 0.8)) * 16), (y + ln) * 16), float(rng.uniform(0.55, 1.0)), 1, cv2.LINE_AA, shift=4)
        y += ln + int(rng.integers(2, 9))
thr = rng.random((H, W)).astype(np.float32) * 0.35
hm = np.clip((m - thr) * 2.2, 0, 1) * hatch
ink = np.array([0.11, 0.08, 0.07], np.float32)
img = img * (1 - 0.10 * m[..., None])
img = img * (1 - 0.72 * hm[..., None]) + ink * 0.72 * hm[..., None]
# 4) 잉크 선
a = np.clip(line_a * 1.1, 0, 1)[..., None]
img = img * (1 - a) + ink * a
# 5) 종이: 고운 입자 + 큰 얼룩 + 가는 섬유
g = rng.normal(0, 1, (H, W)).astype(np.float32)
fine = cv2.GaussianBlur(g, (0, 0), 0.7) * 0.022
mott = cv2.resize(rng.normal(0, 1, (H // 48, W // 48)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
mott = cv2.GaussianBlur(mott, (0, 0), 30) * 0.018
fib = cv2.GaussianBlur(g, (0, 0), sigmaX=5, sigmaY=0.6) * 0.035
paper = 1 + fine + mott + fib
img = np.clip(img * paper[..., None], 0, 1)
img[..., 2] *= 0.985                      # 살짝 따뜻하게
out = (img * 255 + 0.5).astype(np.uint8)
cv2.imwrite(dst, cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
print('ok', dst)

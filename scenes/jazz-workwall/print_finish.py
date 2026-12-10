"""앤틱 재즈 포스터 인쇄 질감: 판 어긋남(먹 선 아래 적갈색이 살짝 비침) + 종이 결 + 미세한 얼룩.
사용: python print_finish.py raw.png out.png [grain=2.5] [blot=6]"""
import sys, numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
GRAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5   # 3차: 벽 전면 그레인을 2차(5.0)의 절반으로
BLOT = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0
im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
h, w, _ = im.shape
rng = np.random.default_rng(7)
ink = np.array([0x1A, 0x11, 0x10], np.float32); red = np.array([0x71, 0x1D, 0x15], np.float32)
# 1) 먹 선 마스크 → 오른쪽 아래로 2px 어긋난 적갈색 판을 먹 아래에 깐다
d = np.linalg.norm(im - ink, axis=2); m = (d < 60).astype(np.float32)
sh = np.zeros_like(m); sh[2:, 2:] = m[:-2, :-2]
under = (sh * (1 - m))[..., None] * 0.32
im = im * (1 - under) + red * under
# 2) 종이 결: 고운 입자 + 큰 얼룩
grain = rng.normal(0, GRAIN, (h, w))
blot = np.asarray(Image.fromarray((rng.random((h // 40, w // 40)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30)), np.float32)
blot = (blot - blot.mean()) / 255 * BLOT
im = im + (grain + blot)[..., None]
# 3) 바깥 테두리가 살짝 바랜 종이
yy, xx = np.mgrid[0:h, 0:w]; r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
im = im * (1 - 0.05 * np.clip(r - 0.75, 0, 1))[..., None]
Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(dst)
print('ok', dst)

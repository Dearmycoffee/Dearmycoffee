"""SaI 방 후처리 라이브러리: stylize(exr, 'jazz'|'ux') → (RGB, 물건 번호 지도)"""
import numpy as np, cv2, OpenEXR
def to_ux(img, col, P, m, hm, a, empty):
    """불 끈 방(UX/하이퍼팝): 거의 검은 바탕, 전기 파랑 선과 빗금, 형광 노랑은 작은 표시만."""
    H, W = col.shape[:2]
    alb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, None), 1 / 2.4) - 0.055)
    lum = (alb @ np.array([.3, .59, .11], np.float32))
    lo, hi = np.array([0x0B, 0x0C, 0x0F], np.float32) / 255, np.array([0x1E, 0x22, 0x2C], np.float32) / 255
    out = lo + (hi - lo) * np.clip(lum, 0, 1)[..., None] ** 1.3
    blue = np.array([0x38, 0x54, 0xFF], np.float32) / 255; yel = np.array([0xE8, 0xFF, 0x35], np.float32) / 255
    keep_b = (np.linalg.norm(alb - blue, axis=2) < .18); keep_y = (np.linalg.norm(alb - yel, axis=2) < .2)
    out[keep_b] = blue; out[keep_y] = yel
    out[empty] = lo
    dblue = np.array([0x1E, 0x2B, 0x8F], np.float32) / 255
    out = out * (1 - .6 * hm[..., None]) + dblue * .6 * hm[..., None]
    a2 = a[..., 0]; sh = np.zeros_like(a2); sh[3:, 3:] = a2[:-3, :-3]
    out = out * (1 - .55 * sh[..., None]) + dblue * .55 * sh[..., None]
    out = out * (1 - a) + blue * a
    g = np.random.default_rng(5).normal(0, .012, (H, W)).astype(np.float32)
    return np.clip(out + g[..., None], 0, 1)
LAST = {}
def stylize(src, mode='jazz', hatch_on=True):
    f = OpenEXR.File(src)
    P = {k.split('.', 1)[1]: np.asarray(c.pixels, np.float32) for part in f.parts for k, c in part.channels.items() if k.startswith('ViewLayer.')}
    BEAM = next((np.asarray(c.pixels, np.float32)[..., :3] for part in f.parts for k, c in part.channels.items() if k == 'Beam.Emission'), None)
    col, dirl, emit = P['Diffuse Color'][..., :3], P['Diffuse Direct'][..., :3], P['Emission'][..., :3]
    ao = P['Ambient Occlusion'][..., 0]; line_a = P['Freestyle'][..., 3]
    H, W = ao.shape
    # 1) 빛: 원뿔 안(빛이 닿는 곳)은 밝게, 밖은 한 단 어둡고 따뜻하게. 램버트 명암은 쓰지 않는다(평면 색).
    sh = cv2.GaussianBlur(P['Combined_lit_sh'][..., :3].mean(2), (0, 0), 3); ns = cv2.GaussianBlur(P['Combined_lit_nosh'][..., :3].mean(2), (0, 0), 3)
    ref = (np.percentile(ns[ns > 0], 50) if (ns > 0).any() else 1.0) + 1e-6
    cone = cv2.GaussianBlur((ns > 0.60 * ref).astype(np.float32), (0, 0), 1.6)
    lit_raw = (np.clip(sh / (ns + 1e-6), 0, 1) > 0.45) * (ns > 0.08 * ref)
    lit = cv2.GaussianBlur(lit_raw.astype(np.float32), (0, 0), 1.6)
    if mode == 'jazz':   # 백열등 밤 카페 조도: 빛 밖은 어두운 호박색, 빛 안은 크림빛 주황
        UNLIT = np.array([0.42, 0.27, 0.14], np.float32); LIT = np.array([1.06, 0.82, 0.50], np.float32)
    else:
        UNLIT = np.array([0.84, 0.79, 0.71], np.float32); LIT = np.ones(3, np.float32)
    shade = UNLIT + (LIT - UNLIT) * lit[..., None]
    if mode == 'jazz':   # 램프에서 멀어질수록 어두운 호박색으로 (부드러운 감쇠)
        hi = np.percentile(ns[ns > 0], 92) if (ns > 0).any() else 1.0
        g = np.clip(cv2.GaussianBlur(ns, (0, 0), 25) / (hi + 1e-6), 0, 1) ** .8
        shade = UNLIT + (LIT - UNLIT) * (g * (.45 + .55 * lit))[..., None]
    shade *= (1 - 0.07 * np.clip((0.85 - cv2.GaussianBlur(ao, (0, 0), 2)) / 0.4, 0, 1))[..., None]   # 접점만 살짝
    img = col * shade
    empty = (col.sum(2) < 1e-5) & (emit.sum(2) < 1e-5)
    # 2) 선형 → sRGB
    img = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(np.clip(img, 0, None), 1 / 2.4) - 0.055)
    glow = (cv2.GaussianBlur(emit, (0, 0), 6) * 0.5 + emit) * 0.6
    img = np.clip(img + glow + (BEAM * 1.0 if BEAM is not None else 0), 0, 1)
    img[empty] = np.array([0.945, 0.925, 0.885], np.float32)
    # 3) 빗금: 원뿔 안인데 물건에 가려 빛이 안 닿는 곳(드리운 그림자)에만
    m = np.clip(cone - cv2.GaussianBlur(((np.clip(sh / (ns + 1e-6), 0, 1) > 0.45)).astype(np.float32), (0, 0), 1.6), 0, 1)
    hs = cv2.GaussianBlur(P['Combined_hatch_sh'][..., :3].mean(2), (0, 0), 2); hn = cv2.GaussianBlur(P['Combined_hatch_nosh'][..., :3].mean(2), (0, 0), 2)
    href = (np.percentile(hn[hn > 0], 50) if (hn > 0).any() else 1.0) + 1e-6
    m2 = np.clip((0.35 - hs / (hn + 1e-6)) / 0.2, 0, 1) * (hn > 0.05 * href)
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
    hm_all = np.clip((m - thr) * 2.2, 0, 1) * hatch; LAST.update(hm=hm_all, lit=lit * cone)
    hm = hm_all * (1.0 if hatch_on else 0.0)
    ink = np.array([0.11, 0.08, 0.07], np.float32)
    img = img * (1 - 0.0 * m[..., None])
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
    if mode == 'jazz':
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H * .42) / (H * .7)) ** 2)
        vig = np.clip(1 - .5 * np.clip(r - .4, 0, 1) ** 1.3, 0, 1)
        img = img * (vig[..., None] * np.array([1.0, .97, .92], np.float32))
        bloom = cv2.GaussianBlur(emit, (0, 0), 22) * np.array([1.0, .72, .32], np.float32)
        img = np.clip(img + bloom * .9, 0, 1)
        img = np.power(np.clip(img, 0, 1), np.array([.96, 1.05, 1.22], np.float32))   # 백열 색온도

    if mode == 'ux': img = to_ux(img, col, P, m, hm, a, empty)
    idx = P['Object Index'][..., 0] if 'Object Index' in P else (P['Object Index.X'] if 'Object Index.X' in P else None)
    if idx is not None and idx.ndim == 3: idx = idx[..., 0]
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), (np.rint(idx).astype(np.int32) if idx is not None else None)

def stylize_rgba(src, mode='jazz'):
    """투명 배경 렌더(film_transparent)용: 스타일 RGB + Combined 알파."""
    import OpenEXR
    rgb, _ = stylize(src, mode, hatch_on=False)
    f = OpenEXR.File(src)
    a = next(np.asarray(c.pixels, np.float32)[..., 3] for part in f.parts for k, c in part.channels.items() if k == 'ViewLayer.Combined')
    line = next(np.asarray(c.pixels, np.float32)[..., 3] for part in f.parts for k, c in part.channels.items() if k == 'ViewLayer.Freestyle')
    a = np.clip(np.maximum(a, line), 0, 1)
    return np.dstack([rgb, (a * 255 + .5).astype(np.uint8)])

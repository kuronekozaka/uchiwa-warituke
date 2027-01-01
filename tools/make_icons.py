"""アプリのアイコン（180/192/512px）を描き出す。"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "icons"


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((
            u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
        ))
    return pts


def uchiwa_poly(cx, cy, W, H):
    X = lambda f: cx + f * W
    Y = lambda f: cy - H / 2 + f * H
    segs = [
        [(0, 1), (.16, 1), (.30, .97), (.38, .90)],
        [(.38, .90), (.47, .80), (.5, .68), (.5, .5)],
        [(.5, .5), (.5, .224), (.276, 0), (0, 0)],
        [(0, 0), (-.276, 0), (-.5, .224), (-.5, .5)],
        [(-.5, .5), (-.5, .68), (-.47, .80), (-.38, .90)],
        [(-.38, .90), (-.30, .97), (-.16, 1), (0, 1)],
    ]
    pts = []
    for s in segs:
        pts += bez(*[(X(a), Y(b)) for a, b in s])
    return pts


def draw(size):
    S = 4  # 高品質化のため拡大して描いて縮小
    N = size * S
    im = Image.new("RGB", (N, N), (179, 18, 76))
    d = ImageDraw.Draw(im)
    W, H = N * 0.62, N * 0.52
    cx, cy = N / 2, N * 0.40
    # 柄
    hw = N * 0.07
    d.rounded_rectangle([cx - hw / 2, cy + H / 2 - N * 0.02, cx + hw / 2, N * 0.93], radius=hw / 2, fill=(250, 248, 245))
    # 面
    d.polygon(uchiwa_poly(cx, cy, W, H), fill=(250, 248, 245))
    # 紙を示す点線の四角
    r = [cx - W * 0.30, cy - H * 0.26, cx + W * 0.30, cy + H * 0.22]
    dash, gap, lw = N * 0.045, N * 0.03, max(2, int(N * 0.018))
    col = (179, 18, 76)
    for (x0, y0, x1, y1) in [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]:
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        t = 0
        while t < L:
            e = min(L, t + dash)
            d.line([(x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L), (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)], fill=col, width=lw)
            t += dash + gap
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for s in (180, 192, 512):
        draw(s).save(OUT / f"icon-{s}.png")
    print("ok", OUT)

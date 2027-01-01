"""写真から測る：遠近のついた合成写真（A4・カード）と、目盛り付き定規の写真で精度を確かめる。"""
import sys, threading, functools, http.server, socketserver
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
PX = 8  # 場面の解像度 px/mm
TRUE = {"w": 243, "h": 215, "ph": 184, "handle": 130}
U = [(40, 150), (283, 150), (161.5, 40), (161.5, 224), (161.5, 255), (161.5, 385)]  # うちわの6点（mm）
A4 = [(330, 60), (540, 60), (540, 357), (330, 357)]                                  # 右に置いたA4（縦）

def homog(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(A, float)); h = vt[-1]; return (h / h[-1]).reshape(3, 3)

def project(Hm, p):
    q = Hm @ np.array([p[0], p[1], 1.0]); return (float(q[0] / q[2]), float(q[1] / q[2]))

# 場面を描いて、カメラを斜めにした相当の台形に写す
W, H = 600 * PX, 440 * PX
sc = Image.new("RGB", (W, H), (70, 56, 45)); d = ImageDraw.Draw(sc)
d.polygon([(x * PX, y * PX) for x, y in A4], fill=(250, 250, 248))
d.ellipse([40 * PX, 40 * PX, 283 * PX, 250 * PX], fill=(235, 240, 245))
d.rectangle([155 * PX, 250 * PX, 168 * PX, 385 * PX], fill=(235, 235, 235))
sc = sc.filter(ImageFilter.GaussianBlur(1.5))
OW, OH = 3000, 2250
Hf = homog([(0, 0), (W, 0), (W, H), (0, H)], [(260, 180), (2760, 60), (2920, 2190), (120, 2080)])
Hi = np.linalg.inv(Hf); Hi /= Hi[2, 2]
sc.transform((OW, OH), Image.PERSPECTIVE, tuple(Hi.flatten()[:8]), Image.BICUBIC, fillcolor=(70, 56, 45)).save(OUT / "persp.jpg", quality=92)
tp = lambda p: project(Hf, (p[0] * PX, p[1] * PX))

# 定規の写真（真上、10px/mm、0〜100mm の所をわざと 0.8mm ずらしてタップする）
R = Image.new("RGB", (2400, 800), (60, 60, 60)); d = ImageDraw.Draw(R)
d.rectangle([100, 300, 2300, 420], fill=(240, 235, 210))
for mm in range(0, 211):
    x = 150 + mm * 10; L = 40 if mm % 10 == 0 else 28 if mm % 5 == 0 else 18
    d.rectangle([x - 1, 300, x + 1, 300 + L], fill=(20, 20, 20))
# うちわ相当の6点（定規と同じ縮尺：10px/mm）
R.filter(ImageFilter.GaussianBlur(0.8)).save(OUT / "ruler.jpg", quality=92)
RU = [(150 + x * 10, 500 + y * 0) for x, y in [(0, 0), (243, 0)]]

httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
TAP = """async ([x,y]) => { const c=document.getElementById('phCanvas'), r=c.getBoundingClientRect(), v=__uchiwa.ph.view;
  const px=r.left+v.ox+x*v.s, py=r.top+v.oy+y*v.s;
  const ev=t=>c.dispatchEvent(new PointerEvent(t,{pointerId:4,clientX:px,clientY:py,bubbles:true,pointerType:'touch'}));
  ev('pointerdown'); ev('pointerup'); await new Promise(r=>setTimeout(r,20)); }"""
FORM = "(() => { const f=document.getElementById('addForm').elements; return {w:+f.w.value,h:+f.h.value,ph:+f.ph.value,handle:+f.handle.value}; })()"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: print("PAGEERROR", e))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html")
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(400)
    if pg.is_visible("#newProject"): pg.click("#newProject")
    pg.click("#uchiwaPicker"); pg.click("#addBox summary"); pg.wait_for_timeout(200)
    pg.locator("#addBox .guide").scroll_into_view_if_needed(); pg.screenshot(path=str(OUT / "g2_measure_guide.png"))

    # A4・遠近あり：角は画面で ±3px（画像で約±25px）ずらしてタップ
    pg.set_input_files("#photoInput", str(OUT / "persp.jpg")); pg.wait_for_timeout(800)
    k = 1 / pg.evaluate("__uchiwa.ph.view.s"); rng = np.random.default_rng(3)
    for c in A4:
        x, y = tp(c); pg.evaluate(TAP, [x + rng.uniform(-3, 3) * k, y + rng.uniform(-3, 3) * k])
    st = pg.text_content("#phStatus")
    ref = [tp(c) for c in A4]; got = pg.evaluate("__uchiwa.ph.pts.slice(0,4)")
    err = max(min(np.hypot(g['x'] - r[0], g['y'] - r[1]) for g in got) for r in ref)
    for i, u in enumerate(U):
        if i == 3:
            pg.evaluate("""() => { const c=document.getElementById('phCanvas'), r=c.getBoundingClientRect();
              c.dispatchEvent(new PointerEvent('pointerdown',{pointerId:9,clientX:r.left+r.width*0.3,clientY:r.top+r.height*0.45,bubbles:true,pointerType:'touch'})); }""")
            pg.screenshot(path=str(OUT / "m_loupe.png"))
            pg.evaluate("() => document.getElementById('phCanvas').dispatchEvent(new PointerEvent('pointercancel',{pointerId:9,bubbles:true}))")
        pg.evaluate(TAP, list(tp(u)))
    pg.wait_for_timeout(500)
    print("A4遠近:", st, "| 角の誤差(画像px) %.2f" % err, "| 結果", pg.evaluate(FORM), "正解", TRUE)

    # 定規：0 と 100mm の目盛りを 8px（0.8mm）ずつ外してタップ
    pg.set_input_files("#photoInput", str(OUT / "ruler.jpg")); pg.wait_for_timeout(800)
    pg.click("#phRef [data-ref='ruler']"); pg.fill("#phRulerMm", "100")
    pg.evaluate(TAP, [150 - 8, 310]); pg.evaluate(TAP, [150 + 1000 + 8, 310])
    st = pg.text_content("#phStatus"); cal = pg.evaluate("__uchiwa.ph.cal")
    print("定規:", st, "| 1px =", round(cal['k'], 5), "mm（正解 0.1）")
    b.close()
httpd.shutdown()

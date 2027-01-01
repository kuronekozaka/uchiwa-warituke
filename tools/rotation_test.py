"""回転した配置が PDF でも同じ位置・向きになるか、画面の見た目を確かめる。"""
import json, sys, threading, functools, http.server, socketserver, math
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); IMG = sys.argv[2]
OUT.mkdir(parents=True, exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.goto(url)
    pg.evaluate("localStorage.clear()"); pg.reload()
    pg.click("#newProject")
    pg.set_input_files("#fileInput", IMG)
    pg.wait_for_function("window.__uchiwa.st.img !== null")
    # A4横のまま、画像を30度・ずらす
    pg.evaluate("""() => { const it = __uchiwa.st.it; it.rot = 30; it.x = 120; it.y = 90; it.w = 180; }""")
    pg.click("[data-rot='1']"); pg.click("[data-rot='-1']")  # 再描画と表示更新
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / "r1_rotated.png"))
    pg.click("#pdfBtn")
    pg.wait_for_function("window.__uchiwa.st.pdf", timeout=15000)
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(OUT / "r2_export.png"))
    st = pg.evaluate("({it:{...__uchiwa.st.it}, px:[__uchiwa.st.img.pxW,__uchiwa.st.img.pxH]})")
    data = pg.evaluate("__uchiwa.st.pdf.blob.arrayBuffer().then(b=>Array.from(new Uint8Array(b)))")
    (OUT / "rot.pdf").write_bytes(bytes(data))
    b.close()
httpd.shutdown()

k = 72 / 25.4
it = st["it"]; h = it["w"] * st["px"][1] / st["px"][0]
r = math.radians(it["rot"]); c, s = math.cos(r), math.sin(r)
def T(x, y): return (it["x"] + x * c - y * s, it["y"] + x * s + y * c)
# 画像の左上・右上・左下の期待位置（mm, y下向き）
exp = {"TL": T(-it["w"]/2, -h/2), "TR": T(it["w"]/2, -h/2), "BL": T(-it["w"]/2, h/2)}
d = fitz.open(OUT / "rot.pdf"); pgf = d[0]
m = fitz.Matrix(pgf.get_image_info()[0]["transform"])
# fitz の transform は単位正方形→ページ（y下向き）。画像の左上は (0,0)
got = {"TL": fitz.Point(0, 0) * m, "TR": fitz.Point(1, 0) * m, "BL": fitz.Point(0, 1) * m}
ok = True
for key in exp:
    gx, gy = got[key].x / k, got[key].y / k
    ex, ey = exp[key]
    err = math.hypot(gx - ex, gy - ey)
    ok &= err < 0.05
    print(key, "expected", (round(ex, 2), round(ey, 2)), "pdf", (round(gx, 2), round(gy, 2)), "err mm", round(err, 4))
pgf.get_pixmap(dpi=50).save(OUT / "rot_pdf.png")
print("ROTATION", "PASS" if ok else "FAIL")

"""用紙を斜めにしたときの PDF 位置と、タップでの対象切替を確かめる。"""
import sys, threading, functools, http.server, socketserver, math
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); IMG = sys.argv[2]; OUT.mkdir(parents=True, exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"
TAP = """([x,y]) => { const c=document.getElementById('view'), r=c.getBoundingClientRect(), v=__uchiwa.st.view;
  const px=r.left+v.ox+x*v.s, py=r.top+v.oy+y*v.s;
  const ev=t=>c.dispatchEvent(new PointerEvent(t,{pointerId:9,clientX:px,clientY:py,bubbles:true,pointerType:'touch'}));
  ev('pointerdown'); ev('pointerup'); return __uchiwa.st.target; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: print("PAGEERROR", e))
    pg.goto(url); pg.evaluate("localStorage.clear()"); pg.reload()
    pg.click("#newProject")
    pg.set_input_files("#fileInput", IMG); pg.wait_for_function("window.__uchiwa.st.img !== null")
    pg.evaluate("() => { const s=__uchiwa.st; s.it.w=150; s.it.x=150; s.it.y=105; s.it.rot=35; }")
    print("tap paper corner ->", pg.evaluate(TAP, [15, 15]))
    pg.click("[data-rot='-1']")  # 用紙を -1 度
    pg.evaluate("() => { const s=__uchiwa.st; s.pt.rot=20; s.pt.x+=10; }")
    pg.click("[data-rot='1']")
    pg.wait_for_timeout(300); pg.screenshot(path=str(OUT / "p1_paper_tilted.png"))
    print("tap image center ->", pg.evaluate(TAP, [150, 105]))
    pg.click("#pdfBtn"); pg.wait_for_function("window.__uchiwa.st.pdf", timeout=15000)
    st = pg.evaluate("({it:{...__uchiwa.st.it}, pt:{...__uchiwa.st.pt}, P:__uchiwa.paperDims(), px:[__uchiwa.st.img.pxW,__uchiwa.st.img.pxH]})")
    data = pg.evaluate("__uchiwa.st.pdf.blob.arrayBuffer().then(b=>Array.from(new Uint8Array(b)))")
    (OUT / "tilt.pdf").write_bytes(bytes(data)); b.close()
httpd.shutdown()
k = 72 / 25.4; it, pt, P = st["it"], st["pt"], st["P"]; h = it["w"] * st["px"][1] / st["px"][0]
def rot(cx, cy, r, x, y):
    c, s = math.cos(math.radians(r)), math.sin(math.radians(r)); return (cx + x * c - y * s, cy + x * s + y * c)
def to_paper(x, y):
    c, s = math.cos(math.radians(-pt["rot"])), math.sin(math.radians(-pt["rot"])); dx, dy = x - pt["x"], y - pt["y"]
    return (dx * c - dy * s + P["w"] / 2, dx * s + dy * c + P["h"] / 2)
exp = {"TL": to_paper(*rot(it["x"], it["y"], it["rot"], -it["w"]/2, -h/2)), "TR": to_paper(*rot(it["x"], it["y"], it["rot"], it["w"]/2, -h/2)), "BL": to_paper(*rot(it["x"], it["y"], it["rot"], -it["w"]/2, h/2))}
pgf = fitz.open(OUT / "tilt.pdf")[0]; m = fitz.Matrix(pgf.get_image_info()[0]["transform"])
got = {"TL": fitz.Point(0, 0) * m, "TR": fitz.Point(1, 0) * m, "BL": fitz.Point(0, 1) * m}
err = max(math.hypot(got[q].x / k - exp[q][0], got[q].y / k - exp[q][1]) for q in exp)
pgf.get_pixmap(dpi=40).save(OUT / "tilt_pdf.png")
print("max err mm", round(err, 4), "PASS" if err < 0.05 else "FAIL")

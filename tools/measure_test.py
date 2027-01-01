"""写真から測る機能：既知の点をタップして、寸法が入るか確かめる。"""
import sys, threading, functools, http.server, socketserver
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
# 1px = 0.5mm の仮写真（定規 0〜100mm が 200px）
im = Image.new("RGB", (800, 1000), "white"); dr = ImageDraw.Draw(im)
pts = [(100, 950), (300, 950), (150, 300), (640, 300), (395, 100), (395, 500), (395, 560), (395, 830)]
for x, y in pts: dr.ellipse([x - 6, y - 6, x + 6, y + 6], fill="red")
photo = OUT / "fake_photo.png"; im.save(photo)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: print("PAGEERROR", e))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html")
    pg.click("#newProject")
    pg.click("#uchiwaPicker"); pg.click("#addBox summary"); pg.wait_for_timeout(200)
    pg.locator("#addBox").scroll_into_view_if_needed(); pg.screenshot(path=str(OUT / "m1_form.png"))
    pg.set_input_files("#photoInput", str(photo)); pg.wait_for_timeout(400)
    pg.screenshot(path=str(OUT / "m2_photo.png"))
    for x, y in pts:
        pg.evaluate("""([x,y]) => { const c=document.getElementById('phCanvas'), r=c.getBoundingClientRect();
          const s=Math.min(r.width/800, r.height/1000), ox=(r.width-800*s)/2, oy=(r.height-1000*s)/2;
          c.dispatchEvent(new MouseEvent('click',{clientX:r.left+ox+x*s, clientY:r.top+oy+y*s, bubbles:true})); }""", [x, y])
    pg.wait_for_timeout(500)
    print(pg.evaluate("(() => { const f=document.getElementById('addForm').elements; return [f.w.value,f.h.value,f.ph.value,f.handle.value,f.name.value]; })()"),
          "expected ~ [245, 230, 200, 135]")
    b.close()
httpd.shutdown()

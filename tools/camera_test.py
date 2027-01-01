"""使い方の表示と、カメラ画面（偽カメラ）→撮影→測る画面 まで通るか確かめる。"""
import sys, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, permissions=["camera"])
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html")
    pg.wait_for_timeout(400)
    if pg.is_visible("#newProject"): pg.click("#newProject")
    pg.click("#howto summary"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('.deck').scrollTop = 0; document.getElementById('howto').scrollIntoView()")
    pg.screenshot(path=str(OUT / "g1_howto.png"))
    pg.click("#howto summary")
    pg.click("#uchiwaPicker"); pg.click("#addBox summary"); pg.click("#cameraMeasureBtn")
    pg.wait_for_timeout(1500)
    pg.evaluate("window.dispatchEvent(Object.assign(new Event('deviceorientation'), {beta: 1.0, gamma: -0.8}))")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / "c1_camera.png"))
    print("shutter level:", pg.get_attribute("#camShot", "data-level"))
    pg.click("#camShot"); pg.wait_for_timeout(2500)
    print("measure open:", pg.evaluate("document.getElementById('photoSheet').open"), "note:", pg.text_content("#phStatus"),
          "img:", pg.evaluate("__uchiwa.ph.cv && [__uchiwa.ph.cv.width, __uchiwa.ph.cv.height]"),
          "camera stopped:", pg.evaluate("!document.getElementById('camVideo').srcObject"))
    print("errors", errs)
    b.close()
httpd.shutdown()

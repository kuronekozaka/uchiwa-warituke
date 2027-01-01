"""インク節約：うちわの線から外側を印刷しないPDFを作って画像で確かめる。"""
import sys, threading, functools, http.server, socketserver
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); IMG = sys.argv[2]; OUT.mkdir(parents=True, exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: print("PAGEERROR", e))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html")
    pg.evaluate("localStorage.clear()"); pg.reload()
    pg.click("#newProject")
    pg.set_input_files("#fileInput", IMG); pg.wait_for_function("window.__uchiwa.st.img !== null")
    pg.click("#uchiwaPicker"); pg.click("#pickList .item:has-text('レギュラー') .item-main")
    pg.click("#pdfBtn"); pg.wait_for_function("window.__uchiwa.st.pdf", timeout=15000)
    pg.fill("#inkMm", "10"); pg.press("#inkMm", "Tab"); pg.check("#inkChk")
    pg.wait_for_timeout(300)
    pg.wait_for_function("document.getElementById('exStatus').textContent.startsWith('準備') && window.__uchiwa.st.pdf", timeout=15000)
    pg.screenshot(path=str(OUT / "i1_sheet.png"))
    data = pg.evaluate("__uchiwa.st.pdf.blob.arrayBuffer().then(b=>Array.from(new Uint8Array(b)))")
    (OUT / "ink.pdf").write_bytes(bytes(data))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200); pg.screenshot(path=str(OUT / "i2_view.png"))
    b.close()
httpd.shutdown()
fitz.open(OUT / "ink.pdf")[0].get_pixmap(dpi=40).save(OUT / "ink_pdf.png")
print("ok")

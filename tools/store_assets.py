"""Google Play 用の画像（スクリーンショット・フィーチャーグラフィック）を作る。"""
import sys, threading, functools, http.server, socketserver, base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "store"; OUT.mkdir(exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"

# 見本の推し文字（実在の人名を使わない）
SAMPLE = """<html><body style="margin:0;background:#000;width:1500px;height:1060px;display:flex;align-items:center;justify-content:center;font-family:'Hiragino Maru Gothic ProN','Yu Gothic UI','Meiryo',sans-serif">
<div style="text-align:center;line-height:1.05">
<div style="font-size:300px;font-weight:900;color:#ff3d8b;-webkit-text-stroke:0;text-shadow:0 0 0 #fff;paint-order:stroke;filter:drop-shadow(0 0 0 #fff)">
<span style="-webkit-text-stroke:34px #fff;position:absolute;color:transparent">推しくん</span><span style="position:relative;-webkit-text-stroke:12px #b3124c">推しくん</span></div>
<div style="font-size:230px;font-weight:900;color:#ffe600;position:relative">
<span style="-webkit-text-stroke:34px #fff;position:absolute;color:transparent">手をふって</span><span style="position:relative;-webkit-text-stroke:12px #b3124c">手をふって</span></div>
<div style="font-size:120px;color:#ff3d8b">♥ ★ ♥</div></div></body></html>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    s = b.new_page(viewport={"width": 1500, "height": 1060}); s.set_content(SAMPLE); s.wait_for_timeout(300)
    s.screenshot(path=str(OUT / "sample_oshi.png")); s.close()

    ctx = b.new_context(viewport={"width": 400, "height": 800}, device_scale_factor=2.7, is_mobile=True, has_touch=True, locale="ja-JP")
    pg = ctx.new_page(); pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(500)
    pg.click("#newProject")
    pg.click("#uchiwaPicker"); pg.click("#pickList .item:has-text('ジャンボ') .item-main")
    pg.click("#paperPicker"); pg.click("#pickList .item:has-text('A3') .item-main"); pg.click("#orientP")
    pg.set_input_files("#fileInput", str(OUT / "sample_oshi.png")); pg.wait_for_function("window.__uchiwa.st.img !== null")
    pg.click("#fitUchiwaBtn"); pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / "screen2_edit.png"))
    # 保存して一覧
    for nm in ["ライブ用 ファンサして", "推しくん バーンして", "推しくん 手をふって"]:
        pg.click("#projBtn"); pg.fill("#projName", nm); pg.click("#projSave"); pg.wait_for_timeout(400); pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    pg.click("#uchiwaPicker"); pg.wait_for_timeout(300); pg.screenshot(path=str(OUT / "screen3_size.png")); pg.keyboard.press("Escape")
    pg.click("#pdfBtn"); pg.wait_for_function("window.__uchiwa.st.pdf", timeout=15000); pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT / "screen4_pdf.png")); pg.keyboard.press("Escape")
    pg.click("#uchiwaPicker"); pg.click("#addBox summary"); pg.wait_for_timeout(200)
    pg.locator("#addBox .guide").scroll_into_view_if_needed(); pg.screenshot(path=str(OUT / "screen5_measure.png")); pg.keyboard.press("Escape")
    pg.reload(); pg.wait_for_timeout(800); pg.screenshot(path=str(OUT / "screen1_home.png"))

    icon = base64.b64encode((ROOT / "icons" / "icon-512.png").read_bytes()).decode()
    edit = base64.b64encode((OUT / "screen2_edit.png").read_bytes()).decode()
    FG = f"""<html><body style="margin:0;width:1024px;height:500px;overflow:hidden;background:linear-gradient(135deg,#b3124c,#e0246b);font-family:'Hiragino Sans','Yu Gothic UI','Meiryo',sans-serif;color:#fff">
<img src="data:image/png;base64,{icon}" style="position:absolute;left:64px;top:64px;width:132px;height:132px;border-radius:28px;box-shadow:0 6px 18px rgba(0,0,0,.25)">
<div style="position:absolute;left:64px;top:230px;font-size:64px;font-weight:800;letter-spacing:.02em">推しうちわメーカー</div>
<div style="position:absolute;left:68px;top:330px;font-size:30px;font-weight:600;opacity:.95">推し文字をうちわサイズで、コンビニ印刷</div>
<img src="data:image/png;base64,{edit}" style="position:absolute;right:56px;top:40px;width:236px;border-radius:22px;border:6px solid #1e1c19;box-shadow:0 10px 30px rgba(0,0,0,.35)">
</body></html>"""
    f = b.new_page(viewport={"width": 1024, "height": 500}); f.set_content(FG); f.wait_for_timeout(300)
    f.screenshot(path=str(OUT / "feature_graphic.png"))
    b.close()
httpd.shutdown()
print("ok", OUT)

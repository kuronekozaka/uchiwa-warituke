"""外側タッチで用紙を動かす・青い点線・作ったうちわの保存と呼び出しを確かめる。"""
import sys, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); IMG = sys.argv[2]; OUT.mkdir(parents=True, exist_ok=True)
httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
DRAG = """([x,y,dx,dy]) => { const c=document.getElementById('view'), r=c.getBoundingClientRect(), v=__uchiwa.st.view;
  const px=r.left+v.ox+x*v.s, py=r.top+v.oy+y*v.s;
  const ev=(t,a,b)=>c.dispatchEvent(new PointerEvent(t,{pointerId:5,clientX:a,clientY:b,bubbles:true,pointerType:'touch'}));
  ev('pointerdown',px,py); ev('pointermove',px+dx,py+dy); ev('pointerup',px+dx,py+dy);
  return {target:__uchiwa.st.target, pt:{...__uchiwa.st.pt}, it:{...__uchiwa.st.it}}; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: print("PAGEERROR", e))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html")
    pg.set_input_files("#fileInput", IMG); pg.wait_for_function("window.__uchiwa.st.img !== null")
    # 画像を用紙より大きくする
    pg.evaluate("() => { __uchiwa.st.it.w = 420; }"); pg.click("[data-rot='1']"); pg.click("[data-rot='-1']")
    r = pg.evaluate(DRAG, [-75, 100, 0, 30])   # 画像の外（左の空き）から下へドラッグ
    print("outside drag:", r["target"], "paper y", round(r["pt"]["y"], 1), "image y", round(r["it"]["y"], 1))
    pg.wait_for_timeout(200); pg.screenshot(path=str(OUT / "s1_paper_selected.png"))
    r = pg.evaluate(DRAG, [148, 105, 20, 0])   # 画像の上をドラッグ
    print("image drag:", r["target"], "image x", round(r["it"]["x"], 1))
    pg.wait_for_timeout(200); pg.screenshot(path=str(OUT / "s2_image_selected.png"))
    # 保存
    pg.click("#projBtn"); pg.fill("#projName", "テスト保存"); pg.click("#projSave")
    pg.wait_for_function("document.getElementById('projMsg').textContent.includes('保存しました')")
    pg.wait_for_timeout(200); pg.screenshot(path=str(OUT / "s3_saved.png"))
    before = pg.evaluate("({it:{...__uchiwa.st.it}, pt:{...__uchiwa.st.pt}})")
    pg.keyboard.press("Escape")
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#projBtn"); pg.wait_for_selector("#projList .item-main"); pg.click("#projList .item-main")
    pg.wait_for_function("window.__uchiwa.st.img !== null"); pg.wait_for_timeout(300)
    after = pg.evaluate("({it:{...__uchiwa.st.it}, pt:{...__uchiwa.st.pt}})")
    print("restored equal:", json.dumps(before) == json.dumps(after))
    pg.screenshot(path=str(OUT / "s4_loaded.png"))
    b.close()
httpd.shutdown()

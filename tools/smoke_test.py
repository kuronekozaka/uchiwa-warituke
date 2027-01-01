"""スマホ幅での表示・操作・PDF出力をまとめて確かめる。"""
import json, sys, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1])
IMG = sys.argv[2]
OUT.mkdir(parents=True, exist_ok=True)

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
port = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{port}/index.html"

errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ja-JP")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(url)
    pg.click("#newProject")
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT / "01_empty.png"))

    pg.set_input_files("#fileInput", IMG)
    pg.wait_for_function("window.__uchiwa.st.img !== null")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / "02_loaded.png"))
    info = pg.evaluate("({it:{...__uchiwa.st.it}, ut:{...__uchiwa.st.ut}, paper:__uchiwa.paperDims(), status:document.getElementById('status').textContent})")
    print("loaded", json.dumps(info, ensure_ascii=False))

    # 1本指ドラッグ（画像）: 合成 PointerEvent
    drag = """([dx,dy]) => { const c=document.getElementById('view'); const r=c.getBoundingClientRect();
      const x=r.left+r.width/2, y=r.top+r.height/2;
      const ev=(t,px,py)=>c.dispatchEvent(new PointerEvent(t,{pointerId:7,clientX:px,clientY:py,bubbles:true,isPrimary:true,pointerType:'touch'}));
      ev('pointerdown',x,y); ev('pointermove',x+dx/2,y+dy/2); ev('pointermove',x+dx,y+dy); ev('pointerup',x+dx,y+dy);
      return {...__uchiwa.st.it, s: __uchiwa.st.view.s}; }"""
    r1 = pg.evaluate(drag, [40, 20])
    print("after drag", r1)

    # 2本指ピンチ（1.5倍・回転約10度 → 10度のまま。88度なら90へ吸着）
    pinch = """([scale,deg]) => { const c=document.getElementById('view'); const r=c.getBoundingClientRect();
      const cx=r.left+r.width/2, cy=r.top+r.height/2, d0=60;
      const ev=(t,id,px,py)=>c.dispatchEvent(new PointerEvent(t,{pointerId:id,clientX:px,clientY:py,bubbles:true,pointerType:'touch'}));
      ev('pointerdown',1,cx-d0,cy); ev('pointerdown',2,cx+d0,cy);
      const a=deg*Math.PI/180, d=d0*scale;
      ev('pointermove',1,cx-d*Math.cos(a),cy-d*Math.sin(a)); ev('pointermove',2,cx+d*Math.cos(a),cy+d*Math.sin(a));
      ev('pointerup',1,0,0); ev('pointerup',2,0,0);
      return {...__uchiwa.st.it}; }"""
    w0 = pg.evaluate("__uchiwa.st.it.w")
    r2 = pg.evaluate(pinch, [1.5, 10])
    print("pinch 1.5x/10deg: w ratio", round(r2["w"] / w0, 3), "rot", r2["rot"])
    r3 = pg.evaluate(pinch, [1.0, 78])
    print("pinch +78deg (10+78=88 -> snap 90):", r3["rot"])
    pg.screenshot(path=str(OUT / "03_pinched.png"))

    # うちわを動かす → 回転ボタン
    pg.click("#tgtUchiwa")
    pg.click("[data-rot='90']")
    ut = pg.evaluate("({...__uchiwa.st.ut})")
    print("uchiwa rot", ut)
    pg.click("[data-rot='-90']")
    pg.click("#tgtImg")
    pg.click("#fitPaperBtn")
    pg.screenshot(path=str(OUT / "04_fitpaper.png"))

    # うちわ選択シート・お気に入り
    pg.click("#uchiwaPicker")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / "05_picker.png"))
    pg.click("#pickList .item:has-text('レギュラー') .icon-btn")
    pg.wait_for_timeout(100)
    favs = pg.evaluate("__uchiwa.prefs().fav")
    print("favs", favs)
    pg.click("#pickList .item:has-text('レギュラー') .item-main")
    pg.wait_for_timeout(200)
    pg.click("#fitUchiwaBtn")
    pg.screenshot(path=str(OUT / "06_regular.png"))

    # 用紙A3・縦
    pg.click("#paperPicker")
    pg.click("#pickList .item:has-text('A3') .item-main")
    pg.click("#orientP")
    pg.click("#uchiwaPicker")
    pg.click("#pickList .item:has-text('ジャンボ') .item-main")
    pg.click("#fitUchiwaBtn")
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(OUT / "07_a3_jumbo.png"))

    # 出力シート
    pg.click("#pdfBtn")
    pg.wait_for_function("document.getElementById('exStatus').textContent.startsWith('準備')", timeout=15000)
    pg.screenshot(path=str(OUT / "08_export.png"))
    pg.click("#guideChk")
    pg.wait_for_function("document.getElementById('exStatus').textContent.startsWith('準備') && window.__uchiwa.st.pdf", timeout=15000)
    state = pg.evaluate("({it:{...__uchiwa.st.it}, ut:{...__uchiwa.st.ut}, paper:__uchiwa.paperDims(), U:__uchiwa.curUchiwa(), px:[__uchiwa.st.img.pxW,__uchiwa.st.img.pxH]})")
    data = pg.evaluate("__uchiwa.st.pdf.blob.arrayBuffer().then(b=>Array.from(new Uint8Array(b)))")
    (OUT / "out.pdf").write_bytes(bytes(data))
    (OUT / "state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    print("pdf bytes", len(data), "state", json.dumps(state, ensure_ascii=False))
    pg.keyboard.press("Escape")

    # 再読込で設定が残るか
    pg.reload(); pg.wait_for_timeout(400)
    print("after reload prefs", json.dumps(pg.evaluate("__uchiwa.prefs()"), ensure_ascii=False))

    # 広画面
    pg2 = b.new_page(viewport={"width": 1280, "height": 800})
    pg2.on("pageerror", lambda e: errors.append(str(e)))
    pg2.goto(url); pg2.set_input_files("#fileInput", IMG); pg2.wait_for_timeout(500)
    pg2.screenshot(path=str(OUT / "09_desktop.png"))
    b.close()
httpd.shutdown()
print("errors", errors)

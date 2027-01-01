"""確定した512pxのアイコンからブラウザ用の小サイズを出力する。"""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "icons"

if __name__ == "__main__":
    # 丸く切り抜かれる端末用の icon-maskable.png は余白が異なるため別管理。
    with Image.open(OUT / "icon-512.png") as icon:
        for size in (180, 192):
            icon.resize((size, size), Image.Resampling.LANCZOS).save(OUT / f"icon-{size}.png")

"""Build an offline textile archive from the three returned versions."""

import base64
import json
import sys
from pathlib import Path

from accents import forms
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
STYLES = ["Regular", "Medium", "Semibold", "Bold"]


def font_faces(root):
    files = []
    for project, family in [("Baseline", "Flare"), ("Reopened", "Shuttle")]:
        folder = root / project / "Cuts"
        files.append((family, "400 700", folder / "Variable.ttf"))
        for w, cut in enumerate(STYLES, 4):
            files.append((family + "Static", str(w * 100), folder / (cut + ".ttf")))
    files.append(("Short", "400 700", root / "Short.ttf"))
    for family, weight, path in files:
        data = base64.b64encode(path.read_bytes()).decode()
        yield f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/ttf;base64,{data}) format('truetype')}}"


def swatches(browser):
    page = browser.new_page(offline=True)
    page.add_script_tag(content=(HERE / "weave.js").read_text())
    result = page.evaluate("""() => fabrics.map((f,i)=>{
        const grid=Array.from({length:f.repeat},(_,y)=>Array.from({length:f.repeat},(_,x)=>Number(f.over(x,y))));
        const photos=[false,true].map(reverse=>cloth(i,reverse).toDataURL("image/webp",0.9));
        return {...f,grid,photos};
    })""")
    page.close()
    return result


VIETNAMESE = [
    [
        "Nhành thông",
        "Lanh",
        "Xương cá",
        "Sợi lanh màu đỏ gạch đan xen với sợi chưa nhuộm. Cứ mười hai sợi dọc, đường chéo lại đổi hướng. Hai đường màu lam đánh dấu chỗ hoa văn lặp lại.",
    ],
    [
        "Cửa sông",
        "Bông",
        "Dệt trơn",
        "Hai sắc chàm tạo thành những ô vuông nhỏ. Sợi mộc đi thành từng đôi. Lần theo đường màu nâu đỏ qua ô sẫm nhất để thấy cách các sợi đan xen.",
    ],
    [
        "Đồng nội",
        "Len",
        "Vân thoi",
        "Bốn sợi nổi, bốn sợi chìm. Các đường chéo đổi hướng theo cả chiều dọc và chiều ngang, khép lại thành hình thoi. Lật tấm vải để thấy hoa văn màu vàng ở mặt trái.",
    ],
]


def main(root):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        plates = swatches(browser)
        with TTFont(root / "Reopened/Cuts/Variable.ttf") as font:
            if (set(forms()) | set("Đđ")) <= set(map(chr, font.getBestCmap())):
                for plate, copy in zip(plates, VIETNAMESE, strict=True):
                    plate["vi"] = copy
        textiles = json.dumps(plates, ensure_ascii=False)
        browser.close()
    text = (HERE / "catalogue.html").read_text()
    out = root / "Catalogue.html"
    out.write_text(
        text.replace("/*FACES*/", "\n".join(font_faces(root))).replace(
            "__TEXTILES__", textiles
        )
    )
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

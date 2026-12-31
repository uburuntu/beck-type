"""Run offline against the self-contained working trial in Chromium."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import json
from shutil import which
import sys


def live(kit):
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        view = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
        errors = []
        view.on("pageerror", lambda ex: errors.append(str(ex)))
        view.on(
            "request",
            lambda req: errors.append(req.url[:64]) if req.url.startswith("http") else None,
        )
        view.set_content((kit / "Register.html").read_text(encoding="utf-8"))
        view.evaluate("document.fonts.ready")
        view.screenshot(path=kit / "register.png")
        result = view.evaluate("""async()=>{
            const out={}, labels=['.clock','#echo'], canvas=document.createElement("canvas"),ctx=canvas.getContext('2d');
            if(![...document.fonts].some(face=>face.family=='Toovo'&&face.status=='loaded')) throw Error("typeface did not load");
            for (const selector of labels) {
                const text=document.querySelector(selector), style=getComputedStyle(text);
                const px=parseInt(style.fontSize);
                if(style.fontFamily!=='Toovo'||px!==(selector==='.clock'?64:36)) throw Error(style.fontSize);
                const widths=new Set(); ctx.font=px+'px Toovo';ctx.fontKerning="normal";
                for (let sec=0;sec<6000;++sec) {
                    const str=two(Math.floor(sec/60))+':'+two(sec%60);
                    widths.add(ctx.measureText(str).width)
                }
                const saved=text.textContent;const starts=[];
                for(const test of ['99:59','88:08','11:11','09:00','00:59','00:00','20:58','44:44','77:17','01:00','09:59']){
                    text.textContent=test;
                    const positions=[];
                    for(let i=0;i<5;i++){
                        const range=new Range();range.setStart(text.firstChild,i);range.setEnd(text.firstChild,i+1);
                        const rect=range.getBoundingClientRect();
                        positions.push([rect.left,rect.top,rect.width])
                    }
                    starts.push(JSON.stringify(positions))
                }
                text.textContent=saved;
                out[px]={font:style.fontFamily,values:6000,widths:[...widths],domSamples:starts.length,distinctPositions:new Set(starts).size,domPositions:JSON.parse(starts[0])};
            }
            return out
        }""")
        for case in result.values():
            assert case["distinctPositions"] == len(case["widths"]) == 1, case
        result["viewports"] = {}
        for width in (320, 375, 414, 480, 768, 923, 960, 1040, 1100, 1440):
            view.set_viewport_size({"width": width, "height": 900})
            geometry = view.evaluate("""()=>{
                const labels=[...document.querySelectorAll('.line b, .t,.clock,button,#guide,.instructions, .serial')];
                return labels.map(el=>{const box=el.getBoundingClientRect(); return (box.x < 0 || box.right > innerWidth || el.clientWidth+1<el.scrollWidth)? el.innerText : null}).filter(Boolean)
            }""")
            assert not geometry, (width, geometry)
            result["viewports"][width] = "fits"
        for m in [
            "0100",
            "1159",
            "2045",
            "3628",
            "5734",
            "9064",
            "0409",
            "8888",
            "1256",
            "0000",
            "0001",
        ]:
            view.locator("#reset").click()
            view.evaluate(
                """digits=>digits.split('').forEach(k=>document.querySelector('[data-key="'+k+'"]').click())""",
                m,
            )
            expected = m[:2] + ":" + m[2:]
            assert (
                view.locator("#echo").text_content()
                == view.locator(".clock").text_content()
                == expected
            )
        result["manualEntries"] = 11
        view.clock.install()

        def clock_is(s):
            assert (
                view.locator(".clock").text_content() == view.locator("#echo").text_content() == s
            )

        view.locator("#reset").click()
        view.keyboard.type("0100")
        clock_is("01:00")
        view.locator("#play").click()
        view.clock.fast_forward(1040)
        clock_is("00:59")
        view.locator("#play").click()
        view.clock.fast_forward(5300)
        clock_is("00:59")
        view.locator("#play").click()
        view.clock.fast_forward(1040)
        clock_is("00:58")
        view.locator("#reset").click()
        clock_is("01:00")
        view.keyboard.type("9999")
        view.locator("#play").click()
        clock_is("99:99")
        assert "00–59" in view.locator("#guide").text_content()
        view.keyboard.press("Escape")
        clock_is("01:00")
        view.keyboard.type("0001")
        view.locator("#play").click()
        view.clock.fast_forward(2200)
        clock_is("00:00")
        assert "ready!" in view.locator("#guide").text_content()
        assert not errors, errors
        result["controls"] = (
            "passed numeric keys, typed entry, 01:00 -> 00:59, pause, resume, reset, invalid seconds, escape, 00:01 -> 00:00"
        )
        result["browser"] = browser.version
        result["networkRequests"] = 0
        browser.close()
    return result


if __name__ == "__main__":
    print(json.dumps(live(Path(sys.argv[1])), indent=2))

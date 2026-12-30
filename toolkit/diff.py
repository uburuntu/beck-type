"""Compare two local TrueType runs at their default axes. Stage an offline proof.

Each line is a single HarfBuzz run (language und). Compare groups bounded by
shared cluster starts so a ligature does not shift every subsequent comparison.
The JSON keeps raw font units and zero-based code-point indices within each line.
The HTML includes both original fonts. Both artifacts retain the sample text.
"""
import base64
from bisect import bisect_right
from html import escape
import json
from pathlib import Path
import re
import struct

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTLibError
import uharfbuzz as hb

from .fonts import Fault, read_font, sha256
from .outputs import Outputs
from .overlay import overlay


SAMPLE = """I1l O0 · AV To fi
A --> B ----> C
East <--> West
(+) [#######---]
(-) [1235786421]
(!) 09:15  a-b  ->"""
FIELDS = ("glyph", "outline", "cluster", "advance", "offset")


def _outline(glyphs, name, upem):
    # Include composite components but ignore glyph order, metadata and hint programs.
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    commands = [(op, [None if p is None else [round(v * 1_000_000 / upem) for v in p]
                      for p in points]) for op, points in pen.value]
    return sha256(json.dumps(commands, separators=(",", ":")).encode())


def _measure(raw, lines, feature, enabled):
    with read_font(raw) as font:
        if font.flavor or "glyf" not in font:
            raise TTLibError("Expected uncompressed TrueType outlines")
        upem = font["head"].unitsPerEm
        face = hb.Font(hb.Face(raw))
        hhea = font["hhea"]
        descriptor = {
            "name": font["name"].getBestFullName() or "Untitled",
            "sha256": sha256(raw), "upem": upem,
            "metrics": {"ascent": hhea.ascent, "descent": hhea.descent, "line_gap": hhea.lineGap},
            "feature_present": None if not feature else any(
                r.FeatureTag == feature for table in ("GSUB", "GPOS") if table in font
                for r in font[table].table.FeatureList.FeatureRecord
            ),
        }
        outlines, runs = {}, []
        glyphs = font.getGlyphSet()
        for text in lines:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.language = "und"
            buf.guess_segment_properties()
            hb.shape(face, buf, {feature: enabled} if feature else {})
            run = []
            for info, pos in zip(buf.glyph_infos or (), buf.glyph_positions or (), strict=True):
                name = font.getGlyphName(info.codepoint)
                if name not in outlines:
                    outlines[name] = _outline(glyphs, name, upem)
                run.append({"glyph": name, "gid": info.codepoint, "cluster": info.cluster,
                            "outline": outlines[name], "advance": [pos.x_advance, pos.y_advance],
                            "offset": [pos.x_offset, pos.y_offset]})
            runs.append(run)
    return descriptor, runs


def _compare(text, left, right, a, b):
    starts = {g["cluster"] for g in left} & {g["cluster"] for g in right}
    bounds = sorted(starts | {0, len(text)})
    groups = [dict(start=i, end=j, before=[], after=[]) for i, j in zip(bounds, bounds[1:])]
    for key, run in (("before", left), ("after", right)):
        for glyph in run:
            groups[bisect_right(bounds, glyph["cluster"]) - 1][key].append(glyph)

    def values(run, key, scale):
        if key in ("advance", "offset"):
            return [(x * scale, y * scale) for x, y in (g[key] for g in run)]
        return [g[key] for g in run]

    for group in groups:
        # Cross-multiply so fonts with different units per em compare exactly.
        group["changes"] = [k for k in FIELDS if values(group["before"], k, b)
                            != values(group["after"], k, a)]
    x1, x2 = (sum(g["advance"][0] for g in run) for run in (left, right))
    return {"text": text, "clusters": groups, "before_width": x1, "after_width": x2,
            "width_changed": x1 * b != x2 * a}


def diff_fonts(before: Path | bytes, after: Path | bytes, out: Outputs, *, text: str | None = None,
               feature: str | None = None, both_on: bool = False):
    """Compare defaults, a feature toggle or a feature enabled in both versions."""
    if both_on and feature is None:
        raise Fault("DIFF_FEATURE_REQUIRED", option="--both-on")
    if feature is not None and (not re.fullmatch(r"[A-Za-z0-9 ]{4}", feature) or not feature.strip()):
        raise Fault("DIFF_FEATURE", expected="A four-character OpenType tag")
    sample = SAMPLE if text is None else text
    lines = sample.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
    inputs, measured = [], []
    for role, path, enabled in (("before", before, both_on), ("after", after, True)):
        raw = path if isinstance(path, bytes) else path.read_bytes()
        inputs.append(raw)
        try:
            measured.append(_measure(raw, lines, feature, enabled))
        except (TTLibError, KeyError, IndexError, ValueError, struct.error, AssertionError) as exc:
            raise Fault("DIFF_FONT", input=role, sha256=sha256(raw), expected="A readable TrueType font") from exc
    (left, starts), (right, ends) = measured
    a, b = left["upem"], right["upem"]
    rows = [_compare(line, l, r, a, b) for line, l, r in zip(lines, starts, ends, strict=True)]
    groups = [c for line in rows for c in line["clusters"]]
    changed = [c["changes"] for c in groups if c["changes"]]
    summary = {
        "lines": len(rows), "clusters": len(groups), "changed_clusters": len(changed),
        **{k + "_changes": sum(k in fields for fields in changed) for k in FIELDS},
        "position_changes": sum("advance" in v or "offset" in v for v in changed),
        "width_changes": sum(row["width_changed"] for row in rows),
        "metrics_changed": [k for k in left["metrics"] if left["metrics"][k] * b != right["metrics"][k] * a],
        "missing_before": sum(g["gid"] == 0 for run in starts for g in run),
        "missing_after": sum(g["gid"] == 0 for run in ends for g in run),
    }
    result = {"before": left, "after": right, "feature": feature, "both_on": both_on, "summary": summary}
    report = {"version": 1, "harfbuzz": hb.version_string(), **result, "lines": rows}
    html = _proof(report, inputs)
    return {**result, "files": [
        out.add("diff.html", html.encode()),
        out.add("diff.json", json.dumps(report, indent=2).encode()),
    ]}


def _details(report):
    items = []
    for i, line in enumerate(report["lines"], 1):
        for group in line["clusters"]:
            if not group["changes"]:
                continue
            label = escape(line["text"][group["start"]:group["end"]])
            values = []
            for role in ("before", "after"):
                run = []
                for g in group[role]:
                    x, y = g["advance"]
                    dx, dy = g["offset"]
                    run.append(f'{escape(g["glyph"])} <small>{x},{y} / {dx},{dy}</small>')
                values.append("<td>" + ("<br>".join(run) or "—") + "</td>")
            items.append(f'<tr><th scope="row">{i} · {group["start"]} <code>{label}</code></th>'
                         + "".join(values) + f'<td>{", ".join(group["changes"])}</td></tr>')
    if not items:
        return "<p>All sampled clusters match.</p>"
    return """<p>Line numbers start at 1. Character indices start at 0. Values show each glyph’s
    advance and offset as x,y pairs in its font’s units.</p>
    <div class="scroll" tabindex="0" role="region" aria-label="Changed clusters">
    <table><thead><tr><th>Line · index</th><th>Before</th><th>After</th><th>Changes</th></tr></thead>
    <tbody>""" + "".join(items) + "</tbody></table></div>"


def _wrap_points(report):
    """Keep paired previews aligned by budgeting the wider advance at each shared cluster."""
    def advance(group, role):
        units = sum(g["advance"][0] for g in group[role])
        return abs(units) / report[role]["upem"]

    return [
        [[group["end"], max(advance(group, "before"), advance(group, "after"))]
         for group in line["clusters"]]
        for line in report["lines"]
    ]


def _proof(report, inputs):
    feature, summary = report["feature"], report["summary"]
    rules, headers, metrics = [], [], []
    same = inputs[0] == inputs[1]
    for i, role in enumerate(("before", "after")):
        info = report[role]
        face = "Sample0" if same else f"Sample{i}"
        if i == 0 or not same:
            encoded = base64.b64encode(inputs[i]).decode()
            rules.append(f"@font-face{{font-family:{face};src:url(data:font/ttf;base64,{encoded})}}")
        enabled = bool(i or report["both_on"])
        setting = f'font-feature-settings:"{feature}" {int(enabled)};' if feature else ""
        rules.append(f".{role} pre{{font-family:{face},monospace;{setting}}}")
        tag = f' · {feature} {"on" if enabled else "off"}' if feature else ""
        headers.append(f'<div class="{role}"><strong>{role.title()}{tag}</strong>'
                       f'<span>{escape(info["name"])}</span></div>')
        h = info["metrics"]
        metrics.append(f'<p><b>{role.title()}</b> · {info["upem"]} units per em · Ascent {h["ascent"]}'
                       f' · Descent {h["descent"]} · Line gap {h["line_gap"]}<br>'
                       f'<small>SHA-256 {info["sha256"]}</small></p>')
    sample = escape("\n".join(line["text"] for line in report["lines"]))
    # Stack a pair when the wider measured run would be clipped in two columns.
    widest = max(abs(line[role + "_width"]) / report[role]["upem"]
                 for line in report["lines"] for role in ("before", "after"))
    plots = []
    for size in (48, 24, 16, 14, 12):
        sides = "".join(
            f'<div class="{role}"><small aria-hidden="true">{role.title()} · {size} px</small>'
            f'<span class="hint" hidden>↔ Scroll horizontally</span>'
            f'<pre class="scroll" role="region" aria-label="{role.title()} at {size} pixels" '
            f'lang="und" dir="auto" tabindex="0" style="font-size:{size}px"><span>{sample}</span></pre></div>'
            for role in ("before", "after")
        )
        plots.append(f'<div class="pair plot" style="--sample:{int(widest * size) + 2}px">{sides}</div>')
    warnings = ""
    if summary["metrics_changed"]:
        fields = ", ".join(summary["metrics_changed"]).replace("_", " ")
        warnings += f'<p>Font metrics changed · {fields}</p>'
    if report["both_on"] and not report["before"]["feature_present"]:
        warnings += f'<p class="alert">The first font has no {feature} feature.</p>'
    if report["after"]["feature_present"] is False:
        warnings += f'<p class="alert">The second font has no {feature} feature.</p>'
    if summary["missing_before"] or summary["missing_after"]:
        warnings += (f'<p class="alert">Missing glyphs · Before {summary["missing_before"]} · '
                     f'After {summary["missing_after"]}. The browser may display fallback glyphs.</p>')
    counts = f'{summary["changed_clusters"]} of {summary["clusters"]} clusters changed'
    if summary["clusters"] == 1:
        counts = "One cluster changed" if summary["changed_clusters"] else "The cluster matches"
    widths = "Line widths unchanged"
    if summary["width_changes"]:
        widths = ("Line width changed" if summary["lines"] == 1 else
                  f'Width changed on {summary["width_changes"]} of {summary["lines"]} lines')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Font comparison · Beck Type</title>
<style>{_STYLE}{"".join(rules)}</style>
<body>
<header><strong><svg viewBox="0 0 44 32" aria-hidden="true"><circle cx="15" cy="16" r="13"/>
<circle cx="29" cy="16" r="13"/></svg>Beck Type</strong><a href="#changes">Changes ↓</a></header>
<main>
<h1>Font comparison</h1>
<p class="summary"><b>{counts}</b> · {summary["outline_changes"]} with new outlines
 · {summary["position_changes"]} with new positions · {widths}</p>
{warnings}<p class="alert" id="error" hidden>Some proof fonts failed to load. Displayed shapes may be substitutes.</p>
<nav aria-label="Comparison view" hidden><button aria-pressed="true">Both</button>
<button aria-pressed="false">Before</button><button aria-pressed="false">After</button>
<label><input id="wrap" type="checkbox" aria-describedby="wrap-note"> Wrap long lines</label>
<span id="wrap-note" hidden>Wrapping can change shaping. Measurements use the original lines.</span></nav>
<div class="pair names">{"".join(headers)}</div>
{"".join(plots)}
{overlay(report, inputs)}
<h2 id="changes">Changed clusters</h2>
{_details(report)}
<details><summary>Font metrics and method</summary>
{"".join(metrics)}
<p>HarfBuzz {report["harfbuzz"]} shapes each line as one run at the default axes. Tabs expand to four-column stops.
A comparison spans adjacent cluster boundaries shared by both runs. Counts can overlap.
Positions and widths are compared in em units. Outlines compare decomposed contours rounded to a millionth of an em.
Changes to point order can register even when the shapes look alike. The browser provides an independent visual proof.</p>
</details></main>
<script>const breaks={json.dumps(_wrap_points(report), separators=(",", ":"))};
{_SCRIPT}</script></body></html>"""


_STYLE = """
:root{color:#1c201e;background:#fafaf7;--hot:#b13113;--line:#c9ceca;font:16px/1.5 Arial,sans-serif}
body{margin:auto;width:min(1200px,91vw);padding-bottom:40px}
header,nav{display:flex;align-items:center}
header{border-bottom:1px solid;justify-content:space-between;padding:18px 0}
header strong{display:flex;align-items:center;gap:10px;font-size:23px;letter-spacing:-.055em}
header svg{width:40px;fill:none;stroke:var(--hot);stroke-width:3.8}
a,button,summary{color:inherit;font:inherit;cursor:pointer;text-underline-offset:4px}
h1,h2{font-weight:normal;line-height:1.15;letter-spacing:-.045em;margin:32px 0 12px}
h1{font-size:clamp(33px,4.7vw,64px)}
h2{font-size:28px}
.summary{margin:0 0 22px}
.summary b,a:hover,.alert{color:var(--hot)}
nav{margin-bottom:22px;flex-wrap:wrap;row-gap:8px}
nav label{display:flex;align-items:center;gap:8px;margin-left:22px;min-height:42px;cursor:pointer}
nav input{width:18px;height:18px;margin:0;accent-color:var(--hot)}
#wrap-note{flex-basis:100%;color:#545955}
.hint{margin-left:16px;color:var(--hot);font-size:14px}
button{min-height:42px;background:none;border:1px solid;padding:6px 18px}
button+button{margin-left:-1px}
button[aria-pressed=true]{background:#1c201e;color:white;border-color:#1c201e}
:focus-visible{outline:2px solid var(--hot);outline-offset:2px}
[hidden]{display:none}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4%;border-top:1px solid var(--line)}
.names{border-color:currentColor;padding:14px 0}
.names span{display:block;overflow-wrap:anywhere}
.plot{grid-template-columns:repeat(auto-fit,minmax(min(100%,var(--sample)),1fr));row-gap:0}
.plot>div{min-width:0;padding:12px 0}
small{font:14px/1.4 monospace;color:#545955;overflow-wrap:anywhere}
.scroll{overflow:auto}
pre{margin:5px 0;line-height:1.34;font-synthesis:none;font-optical-sizing:none;font-kerning:normal;unicode-bidi:plaintext}
main.wrapped pre{white-space:break-spaces;overflow-wrap:anywhere}
main[data-view=before] .after,main[data-view=after] .before{display:none}
main[data-view=before] .pair,main[data-view=after] .pair{grid-template-columns:minmax(0,1fr)}
table{border-collapse:collapse;width:100%;min-width:650px;text-align:left}
td,th{border-block:1px solid var(--line);padding:9px 12px 9px 0;vertical-align:top}
td{font:15px/1.5 monospace}
code{white-space:pre}
details{border-top:1px solid;margin-top:24px;padding:14px 0}
summary{min-height:36px}
@media(max-width:720px){.pair,.plot{grid-template-columns:minmax(0,1fr);gap:0}.names{gap:10px}.plot>div{padding:8px 0}}
@media(max-width:490px){nav label{margin-left:0;flex-basis:100%}}
"""


_SCRIPT = r"""
const nav=document.querySelector('nav'), buttons=nav.querySelectorAll('button');
const main=document.querySelector('main'), wrap=document.querySelector('#wrap');
const plots=document.querySelectorAll('.plot');
const sample=plots[0].querySelector('pre').textContent;
const lines=sample.split('\n').map(line=>Array.from(line));

// Break on whitespace where possible, otherwise between shared clusters.
// Keep the source text intact. Only the preview gets visual line breaks.
function wrapped(limit){
  const result=document.createDocumentFragment();
  breaks.forEach((clusters,i)=>{
    if(i) result.append('\n');
    const text=lines[i];
    let start=0;
    while(start<clusters.length){
      let next=start, gap=start, width=0;
      while(next<clusters.length && (next===start || width+clusters[next][1]<=limit)){
        const [end,advance]=clusters[next++];
        width+=advance;
        if(/\s/.test(text[end-1])) gap=next;
      }
      if(next<clusters.length && gap>start) next=gap;
      if(start) result.append(document.createElement('br'));
      result.append(text.slice(start?clusters[start-1][0]:0,clusters[next-1][0]).join(''));
      start=next;
    }
  });
  return result;
}
function layout(){
  const restore=main.classList.contains('wrapped') && !wrap.checked;
  main.classList.toggle('wrapped',wrap.checked);
  document.querySelector('#wrap-note').hidden=!wrap.checked;
  for(const row of plots){
    const pair=row.querySelectorAll('pre');
    const width=pair[0].clientWidth || pair[1].clientWidth;
    if(wrap.checked){
      const preview=wrapped((width-1)/parseFloat(pair[0].style.fontSize));
      for(const pre of pair) pre.firstChild.replaceChildren(preview.cloneNode(true));
    }else if(restore){
      for(const pre of pair) pre.firstChild.textContent=sample;
    }
    for(const pre of pair) pre.previousElementSibling.hidden=pre.scrollWidth<=pre.clientWidth;
  }
}
nav.hidden=false;
wrap.onchange=layout;
window.addEventListener('resize',layout);
for(const button of buttons) button.onclick=()=>{
  main.dataset.view=button.textContent.toLowerCase();
  for(const el of buttons) el.setAttribute('aria-pressed',String(el===button));
  layout();
};
for(const row of plots){
  const [a,b]=row.querySelectorAll('pre');
  for(const [source,target] of [[a,b],[b,a]]) source.onscroll=()=>{
    if(target.scrollWidth===source.scrollWidth && target.scrollLeft!==source.scrollLeft)
      target.scrollLeft=source.scrollLeft;
  };
}
document.fonts.ready.then(()=>{
  document.querySelector('#error').hidden=![...document.fonts].some(f=>f.status==='error');
  layout();
});
"""

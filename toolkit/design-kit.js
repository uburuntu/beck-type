// Match toolkit.outputs.archive(stored=True) for the kit's short ASCII filenames.
// ZIP32, no compression, extra fields or data descriptors.
function designArchive(files) {
  const table = Uint32Array.from({length:256}, (_, n) => {
    for (let i = 0; i < 8; i++) n = (n >>> 1) ^ ((n & 1) ? 0xedb88320 : 0);
    return n;
  });
  const encoder = new TextEncoder();
  const entries = Object.keys(files).sort().map(key => {
    const value = files[key];
    const data = typeof value === 'string' ? encoder.encode(value) : value;
    let crc = -1;
    for (const byte of data) crc = (crc >>> 8) ^ table[(crc ^ byte) & 255];
    return {name:encoder.encode(key), data, crc:~crc};
  });
  const size = entries.reduce((sum, file) => sum + 30 + 46 + 2 * file.name.length + file.data.length, 22);
  const zip = new Uint8Array(size);
  const view = new DataView(zip.buffer);
  let pos = 0;
  function u16(n) { view.setUint16(pos, n, true); pos += 2; }
  function u32(n) { view.setUint32(pos, n, true); pos += 4; }
  function write(data) { zip.set(data, pos); pos += data.length; }
  function header({data, crc, name}) {
    u16(20);
    u16(0); u16(0); // Flags, method
    u16(0); u16(33); // 1980-01-01, midnight
    u32(crc); u32(data.length); u32(data.length);
    u16(name.length); u16(0);
  }
  for (const file of entries) {
    file.offset = pos;
    u32(0x04034b50); header(file);
    write(file.name); write(file.data);
  }
  const central = pos;
  for (const file of entries) {
    u32(0x02014b50); u16(0x0314); header(file);
    u16(0); u16(0); u16(0);
    u32(0o100644 << 16); u32(file.offset);
    write(file.name);
  }
  const length = pos - central;
  u32(0x06054b50); u16(0); u16(0);
  u16(entries.length); u16(entries.length); u32(length); u32(central); u16(0);
  return zip;
}

function designProof({name, filename, original, ttf, changed, license, brief}) {
  function base64(bytes) {
    let str = '';
    for (let i = 0; i < bytes.length; i += 8192) str += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(str);
  }
  function escape(text) {
    return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  }
  const phrase = changed.includes('ß') ? 'Bergstraße 01' : 'Hangar 01';
  const extra = changed.filter(c => !phrase.includes(c)).join('');
  const sample = escape(brief ? brief.log + '\n' + brief.control : extra ? phrase + ' / ' + extra : phrase);
  const pairs = changed.map(char => {
    const c = escape(char);
    return `<li><span>${c}</span><i aria-hidden="true"></i><span class="design">${c}</span></li>`;
  }).join('');
  return `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>${name} · Type proof</title>
<style>
:root{--ink:#191b1f;--paper:#f8f7f2;--accent:#ff512c;--rule:#c7c6bd;
  color:var(--ink);background:var(--paper);font:400 16px/1.4 Original,monospace;font-synthesis:none}
*{box-sizing:border-box}
body{margin:auto;max-width:1460px;padding:0 clamp(16px,5vw,88px);overflow-wrap:anywhere}
h1,h2,ul,p{margin:0;font-weight:400}
header,.line,.title,.tools,ul,footer,.scale{display:flex;align-items:center;flex-wrap:wrap;gap:8px 24px}
header,.title,.tools,footer{justify-content:space-between}
header{padding:20px 0;border-bottom:2px solid;gap:10px}
.brand{font:700 22px/1 Arial,sans-serif;letter-spacing:-.055em}
small,h2,footer,.changes,label,button,output,a{font-size:14px}
small,.changes{letter-spacing:.09em;text-transform:uppercase;font-size:12px}
a{background:var(--ink);color:var(--paper);text-decoration:none;padding:12px 20px;border-radius:50px}
a:hover{background:var(--accent);color:var(--ink)}
.design{font-family:Design,monospace}
.title{padding:clamp(20px,3vw,42px) 0;gap:20px}
h1{font-size:clamp(34px,5.8vw,84px);line-height:1.15;letter-spacing:-.07em}
ul{text-transform:none;letter-spacing:normal;list-style:none;padding:0;font-size:clamp(32px,3.4vw,50px);
  line-height:1.2;max-height:4.2em;overflow:auto}
li{display:flex;align-items:center;gap:.18em}
li i{position:relative;width:.54em;height:2px;background:var(--accent)}
li i:after{content:'';position:absolute;right:0;top:50%;width:.17em;height:.17em;
  transform:translateY(-50%) rotate(45deg);border:solid var(--accent);border-width:2px 2px 0 0}
${brief ? 'textarea,' : ''}input,button{color:inherit;font-family:inherit;margin:0}
button,summary{background:none;border:0;padding:0;cursor:pointer;text-decoration:underline;text-underline-offset:4px}
button:hover,summary:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid;outline-offset:3px}
a:focus-visible{outline-color:var(--ink)}
.tools{border-block:1px solid;gap:8px 16px;padding:12px 0}
#sample{min-width:0;flex:1;min-height:44px;background:transparent;border:0;border-bottom:1px solid;
  border-radius:0;padding:4px;font-size:18px}
.scale{gap:12px;margin-left:18px}
#size{accent-color:var(--ink);width:clamp(108px,14vw,190px);cursor:pointer}
output{width:6ch;text-align:right}
button,#size,summary{min-height:44px}
section{padding:clamp(18px,2vw,30px) 0}
section+section{border-top:1px solid var(--rule)}
h2{padding-left:24px;position:relative}
h2:before{content:'';position:absolute;top:.28em;left:0;width:.8em;height:.8em;border:1px solid;border-radius:50%}
section+section h2:before{background:var(--accent);border-color:var(--accent)}
.text{margin-top:12px;white-space:break-spaces;font-size:var(--size);line-height:1.3;min-height:1.3em}
footer{border-top:1px solid;padding:12px 0;align-items:baseline}
pre{font:inherit;white-space:pre-wrap}
details{min-width:0}
@media(min-width:741px) and (max-height:840px){
  header{padding:12px 0}
  .title{padding:20px 0}
  section{padding:16px 0}
}
@media(max-width:740px){
  header{padding:12px 0}
  .line{display:grid;gap:5px}
  .tools{display:grid;grid-template-columns:1fr auto}
  #sample,.scale{width:100%;grid-column:1/-1}
  button{grid-column:2;grid-row:1}
  .scale{margin:0}
  #size{flex:1}
  footer{display:block}
  summary{padding-top:10px}
}
@media print{header,.tools,footer{display:none}.text{font-size:min(var(--size),44pt)}}
</style>
<noscript>Enable JavaScript to compare the embedded fonts.</noscript>
<p id="status" role="status">Loading both fonts…</p>
<main hidden>
  <header>
    <div class="line"><span class="brand">Beck Type</span><small>Offline proof</small></div>
    <a id="save" download="${filename}">Save TTF ↓</a>
  </header>
  <div class="title">
    <h1 class="design">${name}</h1>
    <div class="changes">${pairs ? 'Edited glyphs · ' + changed.length : 'Original drawings'}
      <ul id="changes" aria-label="Original and edited drawings">${pairs}</ul>
    </div>
  </div>
  <div class="tools">
    <label for="sample">Try your text</label>
    ${brief ? `<textarea id="sample" rows="2" autocomplete="off" spellcheck="false" maxlength="512">${sample}</textarea>` :
    `<input id="sample" value="${sample}" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" maxlength="512">` }
    <button id="reset">Reset</button>
    <div class="scale">
      <label for="size">Size</label>
      <input id="size" type="range" min="12" max="160">
      <output id="px" for="size"></output>
    </div>
  </div>
  <section aria-labelledby="source">
    <h2 id="source">Original · IBM Plex Mono</h2>
    <p class="text" id="original"></p>
  </section>
  <section aria-labelledby="result">
    <h2 id="result">Design · ${name}</h2>
    <p class="text design" id="design"></p>
  </section>
  <footer>
    <p>Your text stays in this tab.</p>
    <details><summary>Font license</summary><pre>${escape(license)}</pre></details>
  </footer>
</main>
<script>
const get = id => document.getElementById(id);
const main = document.querySelector('main'), sample = get('sample'), size = get('size');
const selected = '${base64(ttf)}';
let auto = true;
function render() {
  get('original').textContent = get('design').textContent = sample.value;
  const changes = get('changes');
  changes.tabIndex = changes.scrollHeight > changes.clientHeight ? 0 : -1;
  if (auto) {
    const cells = Math.max(8, Array.from(sample.value).length);
    // Each Plex Mono cell advances by 600 units on a 1000-unit em.
    const width = (main.clientWidth - 4) / (.6 * cells);
    size.value = ${brief ? '16' : 'Math.floor(Math.min(width, Math.max(76, innerHeight * .15)))'};
  }
  get('px').value = size.value + ' px';
  main.style.setProperty('--size', size.value + 'px');
}
function load(name, encoded) {
  const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
  return new FontFace(name, bytes).load();
}
Promise.all([load('Original', '${base64(original)}'), load('Design', selected)]).then(faces => {
  faces.forEach(face => document.fonts.add(face));
  get('save').href = 'data:font/ttf;base64,' + selected;
  sample.oninput = render;
  size.oninput = () => { auto = false; render(); };
  window.onresize = render;
  get('reset').onclick = () => { sample.value = sample.defaultValue; auto = true; render(); };
  get('status').hidden = true;
  main.hidden = false;
  render();
}).catch(() => {
  get('status').textContent = 'Unable to load both fonts. Open a fresh copy of this proof.';
});
<\/script>
</html>
`;
}

// The optional brief comes from a fixed build input. No access to private editor text.
function designFiles({name, original, ttf, woff2, project, license, brief}) {
  if (!/^[A-Za-z0-9][A-Za-z0-9 ]*$/.test(name)) throw new TypeError('Invalid family name');
  const stem = name.replaceAll(' ', '');
  const filename = stem + '-Regular.ttf';
  const web = stem + '-Regular.woff2';
  const changed = Object.keys(project.edits).sort();
  const files = {
    [filename]:ttf,
    [stem + '.beck']:JSON.stringify(project, null, 2) + '\n',
    'OFL.txt':license,
    'proof.html':designProof({name, filename, original, ttf, changed, license, brief}),
    'README.txt':[
      name + ' Regular', '',
      ...(brief ? brief.instructions : []),
      'Open proof.html offline to compare the drawings and try your own text.',
      'Open ' + filename + ' and choose Install, then select ' + name + ' in your app.',
      'Restart the app if the family is missing. Compare a changed word with the proof.',
      'Save and reopen the document to check the font selection.',
      ...(woff2 ? [
        '', 'Website', '',
        'Place the web font beside your stylesheet and paste these rules into it.',
        'Apply class="specimen" to a sample. Check Rendered Fonts in the browser inspector.', '',
        '@font-face {',
        '  font-family: "' + name + '";',
        '  src: url("./' + web + '") format("woff2");',
        '  font-display: swap;',
        '}',
        '.specimen { font-family: "' + name + '", monospace; }', ''
      ] : []),
      'Open ' + stem + '.beck in the Beck Type workbench to continue editing.',
      'Keep OFL.txt with the font when sharing it.', '',
    ].join('\n'),
  };
  if (brief) files[brief.filename] = brief.card.replaceAll('{{name}}', name);
  if (woff2) files[web] = woff2;
  return files;
}

function designKit(input) {
  return designArchive(designFiles(input));
}

if (typeof module !== 'undefined' && module.exports) module.exports = {designKit};

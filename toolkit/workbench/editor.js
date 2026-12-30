(() => {
'use strict';
const $ = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
const S = sourceData, glyphs = S.glyphs, G = Geometry;
const canvas = $('canvas'), draft = $('draft'), popup = $('popup');
const alphabet = 'abcdefghijklmnopqrstuvwxyzßABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
const symbols = Object.keys(glyphs).filter(c => !alphabet.includes(c)).join('');
const chars = alphabet + symbols;
const groups = [['Lowercase',chars.slice(0,27)],['Uppercase',chars.slice(27,53)],
                ['Numbers',chars.slice(53,63)],['Symbols',symbols]];
const alternates = [...chars].filter(c => glyphs[c].length > 1);
const coordinates = drawing => drawing.points.map(([x,y]) => [x,y]);
const clean = (c,variant=0) => ({variant, points:coordinates(glyphs[c][variant])});
const blank = () => ({version:1,source:S.sha256,name:'Beck Grove',edits:{}});
let project = {...blank(),edits:{g:clean('g',1)}}, preset;
let saved = JSON.stringify(project), active = 'g', point = 0;
let filter = 'all', custom = false, view = {zoom:1,x:0,y:0}, placement, drag, slide;
let original, previousFace, lastBytes, revision = 0, frame, toast, pendingProject;
const past = [], future = [];
const current = () => project.edits[active] || clean(active);
const selected = () => glyphs[active][current().variant];
const push = (id,value) => $(id).setAttribute('aria-pressed',String(value));
const pressed = id => $(id).getAttribute('aria-pressed') === 'true';
const stem = (design=project) => design.name.replaceAll(' ','');
const snapshot = () => ({project,active,point});

const handoff = typeof createHandoff === 'function' ?
  createHandoff({$,source:S,modal,pick,deliver,download,read:() => project,...fieldExamples}) : null;

function message(text) {
  clearTimeout(toast);
  $('notice').textContent = text;
  $('notice').hidden = false;
  toast = setTimeout(() => { $('notice').hidden = true; }, 4500);
}
function record(before) {
  if (JSON.stringify(before.project) === JSON.stringify(project)) return;
  past.push(before);
  if (past.length > 80) past.shift();
  future.length = 0;
  buttons();
}
function buttons() {
  $('undo').disabled = !past.length;
  $('redo').disabled = !future.length;
  $('reset').disabled = !project.edits[active];
}
function history(from, to) {
  if (!from.length || drag) return;
  to.push(snapshot());
  ({project,active,point} = from.pop());
  refit();
  list();
  refresh();
}
$('undo').onclick = () => history(past,future);
$('redo').onclick = () => history(future,past);

function sample() {
  if (custom) return;
  const examples = {
    g:'A good day to go exploring.', a:'A small atlas of faraway places.',
    '0':'Room 07 opens at 09:00.', 'ß':'Zu Fuß über die große Straße.'
  };
  draft.value = handoff?.sample || (preset?.sample.includes(active) ? preset.sample :
    examples[active] || (active+'   '+active+'n'+active+'   '+active+'o'+active+'   '+active+'H'+active+'   '+active.repeat(3)));
  sizeProof();
}
function sizeProof() {
  $('reference').textContent = draft.value;
  draft.style.height = 'auto';
  draft.style.height = draft.scrollHeight + 'px';
}
draft.oninput = () => { custom = true; sizeProof(); };
$('example').onclick = () => { custom = false; sample(); };
$('size').oninput = () => {
  $('size-label').value = $('size').value+' px';
  $('proof').style.setProperty('--size',$('size').value+'px');
  sizeProof();
};
for (const button of all('[data-mode]')) button.onclick = () => {
  for (const b of all('[data-mode]')) b.setAttribute('aria-pressed', String(b === button));
  $('proof').dataset.mode = button.dataset.mode;
  sizeProof();
};

// A late FontFace must not replace a newer edit. Export only a loaded face.
function scheduleFont() {
  const id = ++revision;
  $('export').disabled = true;
  lastBytes = null;
  handoff?.loading();
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(async () => {
    try {
      const bytes = compileOutlines(S, project);
      const face = await new FontFace('Grove'+id, bytes).load();
      if (id !== revision) return;
      document.fonts.add(face);
      document.documentElement.style.setProperty('--design',face.family);
      if (previousFace) document.fonts.delete(previousFace);
      previousFace = face;
      lastBytes = bytes;
      $('export').disabled = false;
      handoff?.ready();
      sizeProof();
    } catch (error) {
      if (id === revision) message('Unable to preview this edit. Undo it or reset the glyph.');
    }
  });
}

function glyphButton(c) {
  const b = document.createElement('button');
  b.className = 'char' + (glyphs[c].length > 1 ? ' alt' : '');
  b.textContent = c;
  b.dataset.char = c;
  b.title = c + (glyphs[c].length > 1 ? ' · Alternate drawings' : '');
  b.onclick = () => { pick(c); if ($('palette').classList.contains('open')) $('browse').click(); };
  return b;
}
function markGlyphs() {
  for (const b of all('.char')) {
    const c = b.dataset.char;
    b.classList.toggle('changed',Boolean(project.edits[c]));
    b.setAttribute('aria-pressed',String(c === active));
    b.tabIndex = b.closest('#quick') || c === active ? 0 : -1;
  }
  const first = $('grid').querySelector('.char');
  if (first && !$('grid').querySelector('[tabindex="0"]')) first.tabIndex = 0;
  $('total').textContent = Object.keys(project.edits).length+' edited';
}
function list() {
  $('grid').replaceChildren();
  const rows = filter === 'all' ? groups : filter === 'alts' ? [['Alternate drawings',alternates]] :
    [['Your edits',[...chars].filter(c => project.edits[c])]];
  for (const [label,letters] of rows) {
    const h = document.createElement('h3');
    h.textContent = label;
    const grid = document.createElement('div');
    grid.className = 'letters';
    grid.append(...[...letters].map(glyphButton));
    $('grid').append(h, grid);
    if (!letters.length) {
      const note = document.createElement('p');
      note.textContent = 'Choose an alternate or move a point to start.';
      $('grid').append(note);
    }
  }
  markGlyphs();
}
$('browse').onclick = () => {
  const open = $('palette').classList.toggle('open');
  $('browse').setAttribute('aria-expanded', String(open));
};
for (const b of all('[data-filter]')) b.onclick = () => {
  filter = b.dataset.filter;
  for (const button of all('[data-filter]')) button.setAttribute('aria-pressed',String(b === button));
  list();
  $('grid').scrollTop = 0;
};
$('quick').append(...alternates.map(glyphButton));
$('grid').onkeydown = e => {
  if (!e.key.startsWith('Arrow')) return;
  e.preventDefault();
  const cells = all('#grid .char');
  const columns = getComputedStyle(e.target.parentNode).gridTemplateColumns.split(' ').length;
  const step = {ArrowUp:-columns,ArrowDown:columns,ArrowLeft:-1,ArrowRight:1}[e.key];
  const next = cells[G.clamp(cells.indexOf(e.target)+step,0,cells.length-1)];
  next.focus();
  pick(next.dataset.char);
};

function pick(c) {
  if (drag) return;
  active = c;
  point = 0;
  refit();
  refresh(false);
  revealGlyph();
}
function revealGlyph() {
  const cell = $('grid').querySelector('[aria-pressed=true]');
  if (cell) {
    const container = $('grid').getBoundingClientRect(), box = cell.getBoundingClientRect();
    if (box.top < container.top || box.bottom > container.bottom) {
      $('grid').scrollTop += box.top-container.top - container.height/2;
    }
  }
}
const cycle = dir => pick(chars[(chars.indexOf(active)+dir+chars.length)%chars.length]);
$('prev').onclick = () => cycle(-1);
$('next').onclick = () => cycle(1);

function update(edit) {
  const edits = {...project.edits};
  if (!edit.variant && edit.points.every(([x,y],i) => {
    const p = glyphs[active][0].points[i];
    return x === p[0] && y === p[1];
  })) delete edits[active];
  else edits[active] = edit;
  const candidate = {...project,edits};
  try { validateOutlineProject(S,candidate); }
  catch (error) { message(error.message); return false; }
  const changed = Boolean(project.edits[active]) !== Boolean(edits[active]);
  project = candidate;
  if (changed && filter === 'changed') list();
  if (changed) markGlyphs();
  controls();
  draw();
  buttons();
  scheduleFont();
  return true;
}
function changeVariant(variant) {
  const before = snapshot();
  point = 0;
  refit();
  update(clean(active,variant));
  record(before);
  variantState();
}
$('reset').onclick = () => changeVariant(0);
function variantState() {
  for (const [index,button] of all('#variants button').entries()) {
    button.setAttribute('aria-pressed',String(current().variant === index));
  }
}
function variants() {
  $('variants').replaceChildren();
  glyphs[active].forEach((drawing,i) => {
    const button = document.createElement('button');
    button.title = 'Use '+drawing.label+' drawing';
    const icon = document.createElementNS(canvas.namespaceURI,'svg');
    icon.setAttribute('viewBox','0 -760 600 1020');
    icon.setAttribute('aria-hidden','true');
    const path = document.createElementNS(canvas.namespaceURI,'path');
    path.setAttribute('d',G.outline(drawing));
    path.setAttribute('transform','scale(1 -1)');
    icon.append(path);
    button.append(icon,drawing.label);
    button.onclick = () => { if (current().variant !== i) changeVariant(i); };
    $('variants').append(button);
  });
  variantState();
}
function refresh(compile = true) {
  $('project-name').querySelector('span').textContent = project.name;
  $('unicode').textContent = 'U+'+active.codePointAt(0).toString(16).toUpperCase().padStart(4,'0');
  variants();
  markGlyphs();
  buttons();
  controls();
  sample();
  draw();
  if (compile) scheduleFont();
}

for (const [key,label,title] of [['width','Width','Drawing width'],['height','Height','Drawing height'],['left','Left','Left side bearing']]) {
  const wrapper = document.createElement('label');
  const input = document.createElement('input');
  input.type = 'range';
  input.id = key;
  input.setAttribute('aria-label',title);
  wrapper.title = title+' in font units';
  const output = document.createElement('output');
  output.setAttribute('for',key);
  output.id = key+'-value';
  wrapper.append(label,input,output);
  $('transforms').append(wrapper);
  input.oninput = () => {
    if (!slide) slide = {before:snapshot(),edit:current()};
    const edit = slide.edit;
    update({...edit,points:G.transform(edit.points,key,Number(input.value))});
  };
  input.onchange = input.onblur = () => {
    if (slide) record(slide.before);
    slide = null;
    controls();
    if (view.zoom === 1 && !view.x && !view.y) { refit(); draw(); }
  };
}
function controls() {
  const {points} = current(), b = G.bounds(points);
  for (const [key,max] of [['width',600],['height',1150],['left',600-b.width]]) {
    $(key).min = key === 'left' ? 0 : Math.min(20,b[key]);
    $(key).max = max;
    $(key).value = b[key];
    $(key+'-value').value = b[key];
  }
  $('px').value = points[point][0];
  $('py').value = points[point][1];
  $('kind').textContent = (selected().points[point][2] ? 'Anchor ' : 'Control ')+(point+1);
  $('coords').textContent = S.cell+' advance · '+S.units+' UPM';
}
function movePoint(dx,dy,edit=current()) {
  const points = edit.points.slice();
  const [x,y] = points[point];
  points[point] = [G.clamp(x+dx,0,600),G.clamp(y+dy,-250,900)];
  update({...edit,points});
}
function stepPoint(dir) {
  const n = selected().points.length;
  point = (point+dir+n)%n;
  canvas.focus({preventScroll:true});
  push('nodes',true);
  controls();
  draw();
}
$('point-prev').onclick = () => stepPoint(-1);
$('point-next').onclick = () => stepPoint(1);
for (const [axis,id] of ['px','py'].entries()) {
  $(id).onchange = () => {
    if (!$(id).value || !$(id).validity.valid) {
      message('Enter a whole number from '+$(id).min+' to '+$(id).max+'.');
      controls();
      return;
    }
    const before = snapshot();
    const delta = Number($(id).value)-current().points[point][axis];
    movePoint(axis ? 0 : delta,axis ? delta : 0);
    record(before);
    controls();
  };
  $(id).onkeydown = e => { if(e.key === 'Enter') e.target.blur(); };
}

function refit() {
  view = {zoom:1,x:0,y:0};
}
function draw() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  const edit = current(), drawing = selected();
  // Keep the frame still while dragging. Fit includes tall controls, even
  // outside the usual cap and descender guides, with room for the handles.
  if (!view.top) {
    const ys = [...edit.points, ...glyphs[active][0].points].map(p => p[1]);
    view.top = Math.max(750,...ys);
    view.bottom = Math.min(-260,...ys);
  }
  const scale = Math.min((h-24)/(view.top-view.bottom),(w-36)/S.cell) * view.zoom;
  view.x = G.clamp(view.x,-(300*scale+w*.32),300*scale+w*.32);
  view.y = G.clamp(view.y,-(480*scale+h*.32),480*scale+h*.32);
  const u = w/2 + view.x - 300*scale;
  const v = h/2 + view.y + (view.top+view.bottom)*scale/2;
  const xy = ([x,y]) => [u+x*scale, v-y*scale];
  const points = edit.points.map(xy);
  placement = {scale,points};
  const transform = 'translate('+u+' '+v+') scale('+scale+' '+(-scale)+')';
  $('silhouette').setAttribute('d',G.outline(drawing,edit.points));
  $('silhouette').setAttribute('transform',transform);
  $('ghost').setAttribute('transform',transform);
  $('ghost').setAttribute('d',G.outline(glyphs[active][0]));
  $('ghost').toggleAttribute('hidden',!pressed('overlay'));
  $('fit').textContent = Math.round(view.zoom*100)+'%';
  $('less').disabled = view.zoom <= .6;
  $('more').disabled = view.zoom >= 5;
  const step = scale*50;
  for (const key of ['width','height']) $('dots').setAttribute(key,step);
  $('dots').setAttribute('x',u-1);
  $('dots').setAttribute('y',v-1);
  // Only trusted numeric coordinates and fixed strings enter these SVG layers.
  const lines = ['<rect width="100%" height="100%" fill="url(#dots)"/>'];
  for (const x of [u,u+600*scale]) {
    lines.push('<line x1="'+x+'" x2="'+x+'" y2="'+h+'" stroke-dasharray="4 4"/>');
  }
  for (const [pos,label] of [[S.capHeight,'Cap height'],[S.xHeight,'x-height'],[0,'Baseline'],[-212,'Descender']]) {
    const y = v-pos*scale;
    lines.push('<line y1="'+y+'" y2="'+y+'" x2="'+w+'" class="'+(pos?'':'base')+'"/>');
    if (u > 92) lines.push('<text x="15" y="'+(y-6)+'">'+label+'</text>');
    if (u+600*scale < w-58) lines.push('<text x="'+(w-15)+'" text-anchor="end" y="'+(y-6)+'">'+pos+'</text>');
  }
  $('lines').innerHTML = pressed('guides') ? lines.join('') : '';
  const handles = [];
  if (pressed('nodes')) {
    G.contours(drawing, (i,prev,next) => {
      if (drawing.points[i][2] && drawing.points[next][2]) return;
      const [x,y] = points[i], [a,b] = points[next];
      handles.push('<path class="link" d="M'+x+' '+y+'L'+a+' '+b+'"/>');
    });
    for (const [i,[x,y]] of points.entries()) {
      const on = drawing.points[i][2];
      const marker = 'data-index="'+i+'" class="'+(on?'anchor':'control')+(i===point?' picked':'')+'"';
      handles.push(on ?
        '<rect '+marker+' x="'+(x-3.5)+'" y="'+(y-3.5)+'" width="7" height="7"/>' :
        '<circle '+marker+' cx="'+x+'" cy="'+y+'" r="2.9"/>');
    }
    const [x,y] = points[point];
    handles.push('<circle class="halo" cx="'+x+'" cy="'+y+'" r="8"/>');
  }
  $('handles').innerHTML = handles.join('');
}
function tool(pan) {
  push('pointer',!pan);
  push('hand',pan);
  canvas.classList.toggle('pan',pan);
  canvas.style.cursor = '';
  $('hint').textContent = pan ? 'Drag to pan. Click the zoom value to fit.' : 'Drag a point to reshape the glyph.';
}
$('pointer').onclick = () => { tool(false); push('nodes',true); draw(); };
$('hand').onclick = () => tool(true);
for (const id of ['nodes','overlay','guides']) $(id).onclick = () => {
  push(id,!pressed(id));
  draw();
};
function zoom(factor) {
  const old = view.zoom;
  view.zoom = G.clamp(old*factor,.6,5);
  view.x *= view.zoom/old;
  view.y *= view.zoom/old;
  draw();
}
$('more').onclick = () => zoom(1.25);
$('less').onclick = () => zoom(.8);
$('fit').onclick = () => { refit(); draw(); };
function closest(e) {
  if (pressed('hand') || !pressed('nodes')) return -1;
  const r = canvas.getBoundingClientRect();
  let best = -1, distance = e.pointerType === 'touch' ? 19 : 10;
  placement.points.forEach(([x,y],i) => {
    const d = Math.hypot(e.clientX-r.left-x,e.clientY-r.top-y);
    if (d < distance) { best = i; distance = d; }
  });
  return best;
}
canvas.onpointerdown = e => {
  if (drag || e.button !== 0) return;
  e.preventDefault();
  canvas.focus({preventScroll:true});
  const hit = closest(e);
  if (hit !== -1) {
    point = hit;
    controls();
    draw();
  }
  drag = {id:e.pointerId,x:e.clientX,y:e.clientY,pan:hit === -1,
          origin:{...view},edit:current(),before:snapshot()};
  canvas.setPointerCapture(e.pointerId);
  canvas.style.cursor = drag.pan ? 'grabbing' : 'move';
};
canvas.onpointermove = e => {
  if (!drag) {
    canvas.style.cursor = closest(e) !== -1 ? 'move' : 'grab';
    return;
  }
  if (e.pointerId !== drag.id) return;
  const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
  if (drag.pan) {
    view.x = drag.origin.x+dx;
    view.y = drag.origin.y+dy;
    draw();
  } else {
    movePoint(Math.round(dx/placement.scale),Math.round(-dy/placement.scale),drag.edit);
    $('coords').textContent = 'X '+$('px').value+'   Y '+$('py').value;
  }
};
function endDrag(e) {
  if (!drag || drag.id !== e.pointerId) return;
  const before = drag.before;
  drag = null;
  canvas.style.cursor = '';
  if (e.type === 'pointercancel') {
    project = before.project;
    list();
    refresh();
  } else record(before);
}
canvas.onlostpointercapture = canvas.onpointercancel = canvas.onpointerup = endDrag;
new ResizeObserver(() => { draw(); sizeProof(); }).observe($('paper'));

function modal(view,title) {
  for (const el of all('#popup > div[id]')) el.hidden = el.id !== view+'-fields';
  $('dialog-title').textContent = title;
  $('error').textContent = '';
  popup.showModal();
}
$('close').onclick = () => popup.close();
$('help').onclick = () => modal('help','Using the workbench');
$('source').onclick = () => modal('source','Source and license');
$('license').textContent = S.license;
$('project-name').onclick = () => {
  $('name').value = project.name;
  modal('rename','Rename font');
  $('name').select();
};
$('rename').onclick = () => {
  const before = snapshot(), candidate = {...project,name:$('name').value.trim()};
  try { validateOutlineProject(S,candidate); }
  catch(error) { $('error').textContent = error.message; return; }
  project = candidate;
  record(before);
  refresh();
  popup.close();
};
$('name').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); $('rename').click(); } };

// Picker previews and ZIPs always use the published drawings, independently
// of the current project, undo history and any text in the private proof.
async function buildPicker() {
  for (const [slug, item] of Object.entries(presets)) {
    const bytes = compileOutlines(S,item.project);
    const face = await new FontFace('Preview-'+slug,bytes).load();
    document.fonts.add(face);
    const row = $('font-entry').content.firstElementChild.cloneNode(true);
    row.dataset.font = slug;
    const name = item.project.name;
    row.querySelector('h3').textContent = name;
    const preview = row.querySelector('.preview');
    preview.style.fontFamily = face.family;
    preview.textContent = item.sample;
    row.querySelector('p').textContent = item.description;
    const customize = row.querySelector('.customize');
    customize.setAttribute('aria-label','Customize '+name);
    customize.onclick = () => {
      popup.close();
      requestProject(item.project,slug);
    };
    const zip = row.querySelector('.get-kit');
    zip.setAttribute('aria-label','Download '+name+' ZIP');
    zip.onclick = () => deliver('zip',item.project,bytes);
    $('font-list').append(row);
  }
  $('try-fonts').disabled = false;
}
$('try-fonts').onclick = () => modal('fonts','Try a font');

function replace({candidate,slug}) {
  project = candidate;
  preset = slug ? presets[slug] : undefined;
  document.title = handoff?.challenge ? 'Tide log · Beck Type workbench' : (preset ? preset.project.name+' · ' : '')+'Font workbench · Beck Type';
  active = handoff?.challenge ? '0' : preset?.focus || Object.keys(project.edits)[0] || 'g';
  point = 0;
  past.length = future.length = 0;
  saved = JSON.stringify(candidate);
  refit();
  $('pointer').click();
  $('filters').querySelector('[data-filter=all]').click();
  custom = false;
  if ($('palette').classList.contains('open')) $('browse').click();
  if ($('proof').dataset.mode === 'original') $('modes').querySelector('[data-mode=design]').click();
  refresh();
  revealGlyph();
  // Only public preset identifiers enter the URL. Offline files and embedded
  // copies can be used without a writable browser history.
  if (/^https?:$/.test(location.protocol)) {
    const url = new URL(location.href);
    if (slug) url.searchParams.set('font',slug);
    else url.searchParams.delete('font');
    if (url.href !== location.href) {
      try { window.history.replaceState(null,'',url); }
      catch { /* Some embedded pages restrict history changes. */ }
    }
  }
}
window.addEventListener('beforeunload', e => {
  if (JSON.stringify(project) !== saved) {
    e.preventDefault();
    e.returnValue = true;
  }
});
function requestProject(candidate,slug) {
  const next = {candidate,slug};
  if (JSON.stringify(project) === saved) replace(next);
  else {
    pendingProject = next;
    modal('replace','Switch project');
  }
}
$('replace').onclick = () => { popup.close(); replace(pendingProject); };
$('new').onclick = () => requestProject(blank());
$('open').onclick = () => $('file').click();
$('file').onchange = async () => {
  const file = $('file').files[0];
  if (!file) return;
  $('file').value = '';
  try {
    if (file.size > 1024*1024) throw Error('Choose a .beck project under 1 MB.');
    const loaded = JSON.parse(await file.text());
    validateOutlineProject(S,loaded);
    requestProject(loaded);
  } catch(error) {
    message(error instanceof SyntaxError ? 'Choose a valid .beck project file.' : error.message);
  }
};

function download(bytes,name,type) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([bytes],{type}));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),30000);
}
function save() {
  download(JSON.stringify(project,null,2)+'\n',stem()+'.beck','application/octet-stream');
  saved = JSON.stringify(project);
  if (!popup.open) message('Saved '+stem()+'.beck');
}
$('save-first').onclick = $('save').onclick = save;
$('license-download').onclick = () => download(S.license,'OFL.txt','text/plain');
$('export').onclick = () => {
  const count = Object.keys(project.edits).length;
  $('summary').textContent = 'Regular · '+count+' edited glyph'+(count === 1 ? '' : 's')+' · 600-unit advance';
  modal('export',project.name);
};
let exporting = false;
async function deliver(format, design=project, ttf=lastBytes) {
  if (exporting || !ttf) return;
  exporting = true;
  const name = stem(design), fromPicker = !$('fonts-fields').hidden;
  const sharing = !!$('handoff-fields') && !$('handoff-fields').hidden;
  const status = $(sharing ? 'handoff-note' : fromPicker ? 'kit-note' : 'summary'), before = status.textContent;
  const busyButtons = all('#downloads button, #font-list button, #close, #handoff-fields button, #share-export');
  busyButtons.forEach(b => b.disabled = true);
  $('error').textContent = '';
  status.textContent = 'Preparing '+format.toUpperCase()+'…';
  try {
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    if (format === 'ttf') download(ttf,name+'-Regular.ttf','font/ttf');
    else {
      const woff2 = await encodeWoff2(ttf);
      await new FontFace('WebExport',woff2).load();
      if (format === 'woff2') download(woff2,name+'-Regular.woff2','font/woff2');
      else {
        const bytes = designKit({name:design.name,original,ttf,woff2,project:design,license:S.license,
          brief:handoff?.challenge ? fieldExamples : undefined});
        download(bytes,name+'.zip','application/zip');
        if (!fromPicker) {
          saved = JSON.stringify(design);
          handoff?.exported();
        }
      }
    }
    if (sharing) status.textContent = name+'.zip is ready to share.';
    else {
      popup.close();
      message(design.name+' · '+format.toUpperCase()+' ready');
    }
  } catch(error) {
    if (sharing) status.textContent = before;
    $('error').textContent = error.message + (fromPicker ?
      ' Choose Customize and export the desktop TTF.' : ' Try the desktop TTF.');
  } finally {
    exporting = false;
    if (!sharing) status.textContent = before;
    busyButtons.forEach(b => b.disabled = false);
  }
}
popup.oncancel = e => { if (exporting) e.preventDefault(); };
$('kit').onclick = () => deliver('zip');
$('ttf').onclick = () => deliver('ttf');
$('woff').onclick = () => deliver('woff2');

document.onkeydown = e => {
  if (popup.open || drag || $('studio').hidden || e.target.matches('input,textarea')) return;
  const k = e.key.toLowerCase();
  if (e.ctrlKey || e.metaKey) {
    if (k === 'z') {
      e.preventDefault();
      $(e.shiftKey?'redo':'undo').click();
    }
    if (k === 's') { e.preventDefault(); save(); }
    return;
  }
  if (e.altKey || e.defaultPrevented) return;
  if (e.target === canvas) {
    if (e.key === '[' || e.key === ']') {
      stepPoint(e.key === '[' ? -1 : 1);
      return;
    }
    if (e.key.startsWith('Arrow')) {
      e.preventDefault();
      const d = e.shiftKey ? 10 : 1;
      const before = snapshot();
      movePoint(k === 'arrowleft' ? -d : k === 'arrowright' ? d : 0,
                k === 'arrowdown' ? -d : k === 'arrowup' ? d : 0);
      record(before);
      return;
    }
    const tool = {v:'pointer',h:'hand',p:'nodes',o:'overlay',f:'fit','+':'more','-':'less'}[k];
    if (tool) { $(tool).click(); return; }
  }
  if (k === '?') $('help').click();
  else if (e.key.length === 1 && chars.includes(e.key)) pick(e.key);
};
async function start() {
  try {
    original = Uint8Array.from(atob(S.font),c => c.charCodeAt(0));
    if (globalThis.crypto?.subtle) {
      const hash = new Uint8Array(await crypto.subtle.digest('SHA-256',original));
      if (Array.from(hash,v=>v.toString(16).padStart(2,'0')).join('') !== S.templateSha256) {
        throw Error('Font template mismatch. Obtain a fresh workbench.');
      }
    }
    document.fonts.add(await new FontFace('Base',original).load());
    await buildPicker();
    const initial = handoff?.init(blank());
    $('studio').hidden = false;
    $('loading').hidden = true;
    if (!handoff?.challenge && innerWidth < 650) $('size').value = 25;
    $('size').oninput();
    const ids = new URLSearchParams(location.search).getAll('font');
    const slug = !initial && ids.length === 1 && Object.hasOwn(presets,ids[0]) ? ids[0] : null;
    replace({candidate:initial || (slug ? presets[slug].project : project),slug});
    for (const bar of all('header,footer')) bar.inert = false;
    if (!initial && ids.length && !slug) message('Unknown font. Choose Try fonts to see the available designs.');
  } catch(error) {
    $('loading').hidden = false;
    $('loading').textContent = 'Unable to start the workbench. '+error.message;
  }
}
start();
})();

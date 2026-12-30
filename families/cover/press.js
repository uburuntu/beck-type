const $ = id => document.getElementById(id);
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const posters = [...document.querySelectorAll('article')];
const blocks = [...$('paper').children];
let current = 0;
function show(index) {
  current = (index + posters.length) % posters.length;
  posters.forEach((el,i) => {el.hidden = current !== i; blocks[i].toggleAttribute("hidden",el.hidden);});
  $('press').dataset.poster = current;
  $('page').textContent = String(current + 1).padStart(2,'0');
  document.querySelector('.track i').style.transform = 'translateX(' + current * 100 + '%)';
  point(0,0);
}
$('previous').onclick = () => show(current-1);
$('next').onclick = () => show(current+1);
$('press').onkeydown = e => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    const action = e.target.closest('.action');
    show(current + (e.key === 'ArrowLeft' ? -1 : 1));
    if (action) posters[current].querySelector('.action').focus();
  }
};

// Each print starts as one shape. Changing the spacing, angle and offset
// between successive impressions gives it depth without images or a GPU.
function stamp(parent, tag, attrs) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
  parent.append(node);
  return node;
}
const print = 'var(--print)', ground = 'var(--sheet)', black = 'var(--black)';
function lens(cx,cy) {
  const group = stamp($('eyes'),'g',{transform:'translate('+cx+' '+cy+') rotate(19)'});
  for (let i=18; i>=0; i--) {
    const t = i/18;
    stamp(group,'ellipse',{cx:8*t,cy:-182*t,rx:148,ry:180,
      fill:i===0?print:ground, stroke:print,'stroke-width':5.5});
  }
  const iris = stamp(group,'g',{});
  stamp(iris,'ellipse',{cx:-24,cy:18,rx:78,ry:109,fill:black});
  stamp(iris,'ellipse',{cx:2,cy:-31,rx:19,ry:23,fill:print});
  return iris;
}
const pupils = [lens(516,353),lens(170,412)];
const shafts = [];
for (let i=15; i>=0; i--) {
  const t = i/15;
  const slab = stamp($('turn'),'path',{
    d:'M34 300H355V164L598 365 355 566V430H34Z',
    stroke:print,'stroke-width':4,'stroke-linejoin':'round',fill:i?ground:print
  });
  shafts.push([slab,t]);
}
const traces = Array.from({length:29},()=>stamp($('waves'),'path',{
  stroke:print, 'stroke-width':5, fill:'none','stroke-linecap':'round','stroke-linejoin':'round'
}));
function point(x,y) {
  if (current === 0) {
    for (const pupil of pupils)
      pupil.setAttribute('transform','translate('+(24*x+10*y)+' '+(26*y-10*x)+')');
  } else if (current === 1) {
    for (const [slab,t] of shafts) slab.setAttribute('transform',
      'translate('+(126+40*x)*t+' '+(-163+40*y)*t+') rotate('+(-14+5*t*y)+' 315 366)');
  } else {
    traces.forEach((tr,i)=>{
      const t = i/(traces.length-1);
      let d = '';
      for (let j=0;j<=80;j++) {
        const p = j/80, u = p*6.28 + t*2.1 + x;
        const v = 180+t*258 - (110+34*y)*Math.sin(u*1.96) + 46*Math.cos(u*3);
        d += (j?'L':'M')+(30+700*p)+' '+v.toFixed(1);
      }
      tr.setAttribute('d',d);
    });
  }
}
let frame, start;
function follow(event) {
  if (reduced.matches) return;
  cancelAnimationFrame(frame);
  frame=requestAnimationFrame(()=>{
    const b = $('paper').getBoundingClientRect();
    const x = (event.clientX-b.left)/b.width, y=(event.clientY-b.top)/b.height;
    point(Math.tanh(3*x-1.5), Math.tanh(3*y-1.5));
  });
}
$('press').onpointermove=follow;
$('press').onpointerleave=()=>{cancelAnimationFrame(frame);point(0,0)};
$('paper').onpointerdown=e=>{start = [e.clientX,e.clientY];follow(e)};
$('paper').onpointercancel=()=>{start=null};
$('paper').onpointerup=e=>{
  if (!start) return;
  const dx = e.clientX-start[0], dy = e.clientY-start[1];
  if (Math.abs(dx) > Math.max(48,Math.abs(dy)*1.5)) show(current + (dx<0 ? 1:-1));
  else if (!current && !reduced.matches) {
    for (const eye of pupils) {
      eye.style.transformBox='fill-box';
      eye.style.transformOrigin='center';
      eye.animate([{scale:'1 1'},{scale:'1 .05'},{scale:'1 1'}],{duration:225});
    }
  }
  start=null;
};
show(0);

const samples = [...document.querySelectorAll('.preview')];
const captions = [...document.querySelectorAll('.role')];
const roles = captions.map(el=>el.textContent);
const names = samples.map(el=>el.textContent);
const size = $('size'), sample = $('sample');
function setText() {
  $('typefaces').classList.toggle('testing',Boolean(sample.value));
  samples.forEach((el,i)=>{
    el.textContent = sample.value || names[i];
    captions[i].textContent = sample.value ? names[i] : roles[i];
  });
}
function resize() {
  const value = size.value + 'px';
  document.querySelector('output').value = size.value + ' px';
  $('typefaces').style.setProperty('--size',value);
}
function reset() {
  sample.value='';
  size.value=Math.min(72,Math.floor(innerWidth*.13));
  setText();
  resize();
}
size.oninput=resize;
sample.oninput=setText;
$('reset').onclick=reset;
reset();

for (const button of document.querySelectorAll('.probe button')) {
  button.onclick = () => button.setAttribute('aria-pressed', String(button.getAttribute('aria-pressed') !== 'true'));
}
function openNote() {
  const note = document.getElementById(location.hash.slice(1));
  if (note instanceof HTMLDetailsElement) note.open=true;
}
openNote();
addEventListener('hashchange',openNote);


$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('curl').textContent);
    $('copy').textContent = 'Copied';
    setTimeout(() => { $('copy').textContent = 'Copy command'; }, 2500);
  } catch {
    const selection = getSelection();
    selection.selectAllChildren($('curl'));
    $('copy').textContent = 'Copy selected text';
  }
};

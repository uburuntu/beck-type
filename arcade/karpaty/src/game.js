'use strict';

// Each station changes the timing target and the paint of the waiting house.
const friends = [
  {name:'Квітка',  centre:.63, width:.25, cycle:1360, roof:'#b63d32'},
  {name:'Ґудзик',  centre:.45, width:.23, cycle:1350, roof:'#195e67'},
  {name:'Єва',     centre:.74, width:.21, cycle:1310, roof:'#b14f30'},
  {name:'Їжачок',  centre:.55, width:.20, cycle:1290, roof:'#913643'},
  {name:'Мар’ян',  centre:.31, width:.19, cycle:1280, roof:'#19695b'},
  {name:'Іскра',   centre:.78, width:.17, cycle:1250, roof:'#ba5036'},
  {name:'Ґава',    centre:.49, width:.15, cycle:1230, roof:'#634c83'},
];
// The sun crosses the valley over the course of one delivery run.
const skyColors = [
  ['#81d2df','#fff1c3'], ['#75c6dc','#ffefba'], ['#7fcbdc','#f3f7d3'],
  ['#93cbdf','#faedb6'], ['#abcbd8','#ffe298'], ['#b6b7d5','#ffd596'],
  ['#b999c4','#ffbb92'],
];
const $ = id => document.getElementById(id);
const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const matrix = (id,x,y,s=1,a=0) =>
  $(id).setAttribute('transform', 'translate('+x+' '+y+') rotate('+a+') scale('+s+')');
const drawing = (id,part) => $(id).setAttribute('href','#'+part);
const delivered = new Set();
const clamp = (x,min,max) => Math.max(min,Math.min(max,x));
const fire = $('fire');
const labels = $('hint');
const action = $('action');

let width, height, floor, engineX, stopX, scale, sceneScale;
let current = 0, mode = 'ready', power = 0, pointer = null, t0;
let frame = 0, shot = null;

function positionScene() {
  const bounds = $('stage').getBoundingClientRect();
  if (!bounds.width || !bounds.height) return;
  width = clamp(685*bounds.width/bounds.height,720,1630);
  height = width*bounds.height/bounds.width;
  $('scene').setAttribute('viewBox','0 0 '+width+' '+height);
  const tall = height/width > .89;
  floor = height*(tall ? .855 : .823);
  sceneScale = Math.max(width/1400,Math.min(1.24,floor/490));
  scale = Math.min(1.08,width/922,height/516);
  engineX = width*(tall ? .357 : .338);
  stopX = Math.min(width*.743,width-249*scale);
  matrix('world',width/2-700*sceneScale,floor,sceneScale);
  const ridgeHeight = Math.min(1.17,height * (tall ? .49 : .52) / (471*sceneScale));
  $('ridge').setAttribute('transform','scale(1 '+ridgeHeight+')');
  matrix('garden',width/2-700*sceneScale,floor,sceneScale);
  matrix('engine',engineX,floor-236*scale,scale);
  matrix('stop',stopX,floor,scale);
  const part = Math.min(delivered.size,6) / 6;
  const sunSize = tall ? Math.min(.7,height/1510) : Math.min(.67,width/2160,height/840);
  const sunnyX = width * (tall ? .80-.06*part : .756-.017*part);
  const sunnyY = height * ((tall ? .349 : .215) + .09*part);
  matrix('sunshine',sunnyX,sunnyY,sunSize);
  matrix('cloud1',width*.098,height*(tall ? .42 : .30),tall ? .64 : .99);
  matrix('cloud2',width*.942,height*(tall ? .495 : .366),.88);
  matrix('cloud3',width*.306,height*(tall ? .33 : .247),tall ? .4 : .56);
  matrix('birds',width*.552,height*(tall ? .402 : .268),tall ? .56 : .76);
  if (mode==='ready' || mode==='aim') positionLetter();
}

function geometry() {
  const startX=engineX, startY=floor-302*scale;
  const x=stopX-19*scale, y=floor-163*scale;
  return {startX,startY,x,y,range:x-startX};
}

function curve(power) {
  const a=geometry();
  const diff=power-friends[current].centre;
  const ex=a.x+diff*a.range*1.04;
  const ey=a.y;
  const mx=(a.startX+ex)/2;
  const my=a.startY-Math.min(height*.25, a.range*.33)*(1.05+power*.62);
  return {...a,ex,ey,mx,my};
}

function positionLetter() {
  const {startX,startY,ex,ey,mx,my} = curve(power);
  matrix('letter',startX,startY,scale,-14);
  const d=mode==='aim' ? 'M'+startX+' '+startY+'Q'+mx+' '+my+' '+ex+' '+ey : '';
  $('arc').setAttribute('d',d);
  $('trail').setAttribute('d',d);
}

function sample(value) {
  power = clamp(value,0,1);
  $('pin').style.left=(100*power)+'%';
  $('charge').style.width=(100*power)+'%';
  if (mode==='aim') positionLetter();
}

function renderBook() {
  $('routes').replaceChildren();
  friends.forEach((friend,i) => {
    const btn=document.createElement('button');
    btn.className='route';
    btn.type='button';
    btn.innerHTML='<svg aria-hidden="true" viewBox="-86 -95 172 195"><use href="#friend'+i+'"/></svg>'+friend.name;
    if (delivered.has(i)) {
      btn.disabled=true;
      btn.setAttribute('aria-label',friend.name+' • доставлено');
    } else if (i===current) btn.setAttribute('aria-current','true');
    btn.onclick=()=>{$('ledger').close();station(i);fire.focus({preventScroll:true})};
    $('routes').appendChild(btn);
  });
}

function tally() {
  $('count').textContent=String(delivered.size).padStart(2,'0')+'/07';
  renderBook();
}

function station(i) {
  cancelAnimationFrame(frame);
  current=i;
  const f=friends[i];
  const shades=skyColors[Math.min(delivered.size,6)];
  document.documentElement.style.setProperty('--high',shades[0]);
  document.documentElement.style.setProperty('--low',shades[1]);
  positionScene();
  drawing('animal','friend'+i);
  $('name').textContent=f.name;
  $('cabin').setAttribute('color',f.roof);
  $('target').style.left=(f.centre-f.width/2)*100+'%';
  $('target').style.width=f.width*100+'%';
  $('burst').replaceChildren();
  $('ledger').querySelector('p').textContent='Обери, кому надіслати листа.';
  tally();
  ready();
}

function ready(message='Відпусти на зеленому!') {
  mode='ready';
  fire.disabled=false;
  fire.classList.remove('down','good');
  action.textContent='Тримай';
  labels.textContent=message;
  $('letter').style.opacity='1';
  $('shine').style.opacity='1';
  $('float').style.animation='';
  sample(0);
  positionLetter();
}

function progress(now) {
  const dt = Math.max(0,now-t0);
  const cycle = friends[current].cycle * ($('slow').checked?2:1);
  return 1-Math.abs(1-(dt/cycle)%2);
}

function wind(now) {
  if (mode!=='aim') return;
  sample(progress(now));
  frame=requestAnimationFrame(wind);
}

function press(key) {
  if ($('ledger').open || $('guide').open || pointer!==null) return;
  if (mode==='next') {
    const next=friends.findIndex((_,i)=>!delivered.has(i) && i>current);
    visit(next<0 ? friends.findIndex((_,i)=>!delivered.has(i)) : next);
    return;
  }
  if (mode==='done') {
    delivered.clear();
    station(0);
    return;
  }
  if (mode!=='ready') return;
  pointer=key;
  mode='aim';
  t0=performance.now();
  action.textContent='Відпусти';
  labels.textContent='Цілься в зірку!';
  fire.classList.add('down');
  $('float').style.animation='none';
  $('shine').style.opacity='0';
  wind(t0);
}

function release(key) {
  if (mode!=='aim' || key!==pointer) return;
  pointer=null;
  cancelAnimationFrame(frame);
  const now=performance.now();
  sample(progress(now));
  fire.classList.remove('down');
  fire.disabled=true;
  mode='flight';
  action.textContent='Летить!';
  const delta=power-friends[current].centre;
  const hit=Math.abs(delta)<=friends[current].width/2;
  $('arc').setAttribute('d','');
  $('trail').setAttribute('d','');
  shot={hit,delta,start:now,duration:reduce.matches?160:650};
  animateShot(now);
}

function cancel() {
  if (mode!=='aim') return;
  cancelAnimationFrame(frame);
  pointer=null;
  ready();
}

function animateShot(now) {
  const t=clamp((now-shot.start)/shot.duration,0,1);
  const f=curve(shot.hit ? friends[current].centre : power);
  const q=1-t;
  const x=f.startX*q*q+2*q*t*f.mx+t*t*f.ex;
  const y=f.startY*q*q+2*q*t*f.my+t*t*f.ey+(shot.hit?0:t*t*t*128*scale);
  const size=scale*(1-t*t*(shot.hit?.79:.25));
  matrix('letter',x,y,size,-12+36*t+(shot.hit?0:158*t*t));
  if (t<1) {
    frame=requestAnimationFrame(animateShot);
    return;
  }
  $('letter').style.opacity='0';
  if (!shot.hit) {
    ready(shot.delta<0 ? 'Закоротко! Тримай довше.' : 'Задалеко! Відпусти раніше.');
    return;
  }
  delivered.add(current);
  tally();
  mode=delivered.size===friends.length ? 'done' : 'next';
  labels.textContent=mode==='done' ? 'Усі листи доставлено!' : 'Влучно! Лист доставлено.';
  action.textContent=mode==='done' ? 'Ще раз' : 'Далі';
  if (mode==='done') $('ledger').querySelector('p').textContent='Усі друзі отримали листи!';
  fire.classList.add('good');
  fire.disabled=false;
  confetti();
}

function confetti() {
  if (reduce.matches) return;
  const {x,y}=geometry();
  const ns='http://www.w3.org/2000/svg';
  const palette=['#ffbc32','#fff7dc','#e53e2a','#24745c'];
  const pieces=[];
  for(let j=0;j<23;j++) {
    const piece=document.createElementNS(ns,'rect');
    piece.setAttribute('fill',palette[j%4]);
    piece.setAttribute('width',11);
    piece.setAttribute('height',17);
    piece.setAttribute('rx',3);
    $('burst').appendChild(piece);
    pieces.push(piece);
  }
  let start=performance.now();
  function fall(now) {
    const t=clamp((now-start)/1150,0,1);
    pieces.forEach((p,i)=>{
      const dx=Math.sin(i*13.83)*190*t;
      const dy=t*(500*t-330-240*Math.cos(i*1.44));
      p.setAttribute('transform','translate('+(x+dx*scale)+' '+(y+dy*scale)+') rotate('+(i*34+540*t)+')');
      p.style.opacity=String(Math.min(1,4*(1-t)));
    });
    if (t<1 && pieces[0].isConnected) requestAnimationFrame(fall);
    else pieces.forEach(p=>p.remove());
  }
  requestAnimationFrame(fall);
}

function visit(i) {
  if (reduce.matches) { station(i); return }
  mode='travel';
  fire.disabled=true;
  action.textContent='Їдемо!';
  labels.textContent='Наступна зупинка';
  const start=performance.now();
  let swapped=false;
  function move(now) {
    const t=clamp((now-start)/1000,0,1);
    if (t>=.5 && !swapped) {
      swapped=true;
      drawing('animal','friend'+i);
      $('name').textContent=friends[i].name;
      $('cabin').setAttribute('color',friends[i].roof);
    }
    const dx=t<.5 ? -((t*2)**2) : ((1-t)*2)**2;
    matrix('stop',stopX+dx*width*1.7,floor,scale);
    matrix('engine',engineX+width*.045*Math.sin(Math.PI*t),floor-236*scale-3*Math.sin(7*Math.PI*t),scale);
    matrix('world',width/2-700*sceneScale-width*.035*Math.sin(Math.PI*t),floor,sceneScale);
    if (t<1) frame=requestAnimationFrame(move);
    else { positionScene(); station(i) }
  }
  frame=requestAnimationFrame(move);
}

function openDialog(id) {
  if (mode==='flight'||mode==='travel') return;
  cancel();
  $(id).showModal();
}
$('book').onclick=()=>openDialog('ledger');
$('help').onclick=()=>openDialog('guide');
fire.addEventListener('pointerdown',e=>{
  if (!e.isPrimary || e.button!==0) return;
  e.preventDefault();
  fire.setPointerCapture(e.pointerId);
  press(e.pointerId);
});
fire.addEventListener('pointerup',e=>release(e.pointerId));
fire.addEventListener('pointercancel',cancel);
fire.addEventListener('lostpointercapture',e=>{if(pointer===e.pointerId)cancel()});
fire.addEventListener('contextmenu',e=>e.preventDefault());
document.addEventListener('keydown',e=>{
  if ($('ledger').open || $('guide').open) return;
  if (e.code==='Escape') cancel();
  const hotkey=e.code==='Space' || e.code==='Enter';
  if (!hotkey || (e.target instanceof HTMLButtonElement && e.target!==fire)) return;
  e.preventDefault();
  if (!e.repeat) press('keyboard');
});
document.addEventListener('keyup',e=>{
  if (e.code==='Space'||e.code==='Enter') release('keyboard');
});
window.addEventListener('blur',cancel);
document.addEventListener('visibilitychange',cancel);
new ResizeObserver(positionScene).observe($('stage'));
positionScene();
station(0);

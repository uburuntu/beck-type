"use strict";
const $=id=>document.getElementById(id);
const emblem=key=>{
  if(!(key in ICONS)) throw Error('Unknown Nightline icon '+key);
  return '<span class="icon" data-icon="'+key+'" aria-hidden="true">'+ICONS[key]+'</span>';
};
const LABELS={
  "ticket":["Ticket","Billet"], "departure":["Pier","Jetée"],
  "change-platforms":["Change platforms","Correspondance"],
  "night-tram":["Night tram","Tramway"], "cable-car":["Cable car","Téléphérique"],
  "stargazing":["Stargazing","Télescope"], "observatory":["Observatory","Observatoire"],
  "teahouse":["Teahouse","Salon de thé"], "greenhouse":["Glasshouse","Serre"],
  "planetarium":["Planetarium","Planétarium"], "north-star":["North Star","Étoile polaire"],
  "moon-ferry":["Moon ferry","Bateau"], "harbor-light":["Lighthouse","Phare"]
};
let fr=false,level=0,path='S',hint='',modal='',toastTimer;
const word=(en,french)=>fr?french:en;
const title=()=>word('The Last Ferry','Le dernier bateau');
const trip=()=>TRIPS[level];
const itinerary=()=>trip().stamps+'T';
const checkpoint=route=>Array.from(route).filter(s=>itinerary().includes(s)).length;
const next=route=>itinerary()[checkpoint(route)];
const upright=matchMedia('(max-aspect-ratio: 1/1)');
const landscape=id=>({S:['departure',159,516],T:['moon-ferry',1042,493]})[id]||trip().stops[id];
function position(id) {
  const [symbol,x,y]=landscape(id);
  if(!upright.matches) return [symbol,x,y];
  if(id==='S') return [symbol,306,616];
  if(id==='T') return [symbol,620,202];
  // Rotate the board while keeping the symbols and Pip upright.
  if(Object.keys(trip().stops).length===8)
    return [symbol, y<480?370:910, 534-Math.round((x-332)/181)*85];
  return [symbol, 239+Math.round((y-350)/131)*400, 530-Math.round((x-350)/244)*118];
}
const key=id=>position(id)[0];
const label=id=>LABELS[key(id)][+fr];
function links() { return trip().links.split(' ') }
function neighbors(route) {
  const here=route.at(-1);
  return links().filter(e=>e.includes(here)).map(e=>e.replace(here,''));
}
function reason(id,route=path) {
  if(route.at(-1)===id) return word('Pip is here.','Pip est ici.');
  if(route.includes(id)) return word('One visit per stop. Try Undo.','Une visite par arrêt. Essaie « Annuler ».');
  if(!neighbors(route).includes(id)) return word('Choose a connected stop in gold.','Choisis un arrêt doré relié à Pip.');
  if(itinerary().includes(id)&&id!==next(route)) return word('First, stamp ','Il faut d’abord visiter ')+label(next(route))+'.';
  return '';
}
function options(route) {
  return neighbors(route).filter(id=>!reason(id,route));
}
// Search from the route actually drawn. Queuing short paths first makes a hint repeatable.
function solution() {
  const queue=[path];
  for(let i=0;i<queue.length;++i) {
    const route=queue[i];
    if(route.endsWith('T')) return route;
    for(const id of options(route)) queue.push(route+id);
  }
  return '';
}
function say(message='') {
  clearTimeout(toastTimer);
  $('toast').textContent=message;
  $('toast').hidden=!message;
  if(message) toastTimer=setTimeout(()=>say(),3800);
}
function renderTracks() {
  const yScale=upright.matches?2560/820:1;
  $('tracks').setAttribute('viewBox',upright.matches?'0 0 1280 2560':'0 0 1280 820');
  const legal=options(path);
  const here=path.at(-1);
  $('tracks').innerHTML=links().map(edge=>{
    const [a,b]=edge, [,x,y]=position(a), [,u,v]=position(b);
    const used=path.includes(edge)||path.includes(b+a);
    const active=edge.includes(here)&&legal.includes(edge.replace(here,''));
    const closed=(path.includes(a)&&a!==here)||(path.includes(b)&&b!==here);
    const cls=used?'sailed':active?'live':closed?'closed':'';
    const line='<line x1="'+x+'" y1="'+(y*yScale)+'" x2="'+u+'" y2="'+(v*yScale)+'" class="';
    return line+cls+' shadow"/>'+line+cls+'"/>';
  }).join('');
}
function renderStops() {
  const focused=document.activeElement?.dataset.stop;
  const here=path.at(-1);
  $('stops').innerHTML='';
  $('stops').setAttribute('aria-label',word('Harbor stops','Arrêts du port'));
  for(const id of ['S',...Object.keys(trip().stops),'T']) {
    const [,x,y]=position(id);
    const btn=document.createElement('button');
    const unavailable=reason(id);
    btn.className=['stop',id==='S'?'start':'',id==='T'?'finish':'',path.includes(id)?'visited':'',here===id?'here':'',unavailable?'':'ready',hint===id?'suggest':''].join(' ');
    btn.dataset.stop=id;
    btn.style.left=x/12.8+'%';
    btn.style.top=y/8.2+'%';
    btn.tabIndex=unavailable?-1:0;
    btn.setAttribute('aria-disabled',!!unavailable);
    btn.setAttribute('aria-label',label(id)+(hint===id?word(', suggested',', suggéré'):''));
    btn.innerHTML='<span class="disc">'+emblem(key(id))+'</span><span class="tip">'+label(id)+'</span>';
    btn.addEventListener('click',event=>go(id,event.detail===0));
    $('stops').append(btn);
    if(focused===id&&!unavailable) btn.focus({preventScroll:true});
  }
  const [,x,y]=position(here);
  const previous=path.at(-2);
  const crowded=level>0 && y>430 && here!=='T';
  const narrow=upright.matches;
  const aside=narrow && level===0 && here!=='T';
  const px=here==='S'?(narrow?162:103):x+(aside? (x>640?136:-136):crowded&&!narrow?-72:0);
  const py=here==='S'?(narrow?608:504):y-(aside?5:narrow?23:crowded?8:34);
  $('mouse').style.left=px/12.8+'%';
  $('mouse').style.top=py/8.2+'%';
  $('mouse').classList.toggle('small',here!=='S');
  $('mouse').classList.toggle('facing-left',aside&&here!=='S'?x>640:!!previous&&(!crowded||narrow)&&position(previous)[1]>x);
}
function renderTicket() {
  $('trip').innerHTML=emblem('ticket')+'<div><strong>'+word('Trip','Trajet')+'</strong><b>0'+(level+1)+'<small> / 0'+TRIPS.length+'</small></b></div>';
  $('goals').setAttribute('aria-label',word('Collect in order','À visiter dans l’ordre'));
  $('goals').innerHTML=Array.from(itinerary()).map((id,i)=>{
    const stamped=path.includes(id), wanted=next(path)===id;
    return '<li>'+(i?'<span class="separator">'+emblem('departure')+'</span>':'')+
      '<div class="stamp '+(stamped?'stamped':wanted?'next':'')+'"'+(wanted?' aria-current="step"':'')+'>'+
      (stamped?'<span class="readers">'+word('Collected','Visité')+'</span>':'')+
      emblem(key(id))+'<span>'+label(id)+'</span></div></li>';
  }).join('');
  $('undo').innerHTML=emblem('change-platforms')+word('Undo','Annuler');
  $('undo').disabled=path.length===1;
  $('hint').innerHTML=emblem('north-star')+word('Hint','Indice');
}
function render() {
  say();
  document.documentElement.lang=fr?'fr':'en';
  document.title=$('title').textContent=title();
  $('guide').textContent=word('Tap gold stops. Stamp your ticket in order.','Suis les arrêts dorés dans l’ordre du billet.');
  $('en').setAttribute('aria-pressed',!fr);
  $('fr').setAttribute('aria-pressed',fr);
  for(const [id,en,frText] of [['reset','Restart this trip','Rejouer ce trajet'],['help','How to play','Règles du jeu']]) {
    $(id).title=word(en,frText);
    $(id).setAttribute('aria-label',$(id).title);
  }
  renderTicket();
  renderTracks();
  renderStops();
  const target=next(path);
  $('status').textContent=word('Pip at ','Pip à ')+label(path.at(-1))+
    (target?word('. Next stamp is ','. Prochain arrêt requis, ')+label(target):'');
}
function go(id,keyboard) {
  if(modal||path.endsWith('T')) return;
  if(reason(id)) { say(label(id)+' · '+reason(id)); return }
  path+=id;
  hint='';
  render();
  if(id==='T') {
    showModal('arrived');
  } else if(!options(path).length) {
    say(word('No way through. Undo a stop.','Impasse. Annule le dernier arrêt.'));
    if(keyboard) $('undo').focus();
  } else if(keyboard) document.querySelector('.stop.ready').focus({preventScroll:true});
}
function reset() { path='S'; hint=''; render() }
function showModal(type) {
  modal=type;
  const last=level===TRIPS.length-1;
  const help=type==='help';
  $('rights').hidden=!help;
  $('medal').innerHTML=emblem(help?'ticket':last?'north-star':'moon-ferry');
  $('dlgtitle').textContent=help?word('Catch the ferry','Attrape le bateau'):
    last?word('Home by moonlight','Retour au clair de lune'):word('All aboard!','Tous à bord !');
  const instructions=word([
    'Tap a gold stop connected to Pip. Follow the dotted lines across the harbor.',
    'Visit the three symbols on the ticket from left to right. You may pass through other stops along the way.',
    'Visit each stop only once. Use Undo to back up or Hint to find a way through. Then board the ferry.'
  ],[
    'Touche un arrêt doré relié à Pip. Suis les pointillés pour traverser le port.',
    'Visite les trois symboles du billet de gauche à droite. Tu peux passer par d’autres arrêts en chemin.',
    'Un seul passage par arrêt. Choisis « Annuler » pour reculer ou « Indice » pour trouver le chemin. Puis monte à bord.'
  ]);
  const note=last?word('Three tickets stamped. Pip is tucked up by the cabin window, watching the lights drift by.','Trois billets compostés. Bien au chaud dans la cabine, Pip regarde défiler les lumières du port.'):
    word('Pip made the ferry. A fresh ticket is waiting at the next pier.','Pip a pris le bateau. Un nouveau billet attend à la prochaine jetée.');
  $('body').innerHTML=help?'<ol><li>'+instructions.join('</li><li>')+'</li></ol>':'<p>'+note+'</p>';
  $('proceed').textContent=help?word('Back to the pier','Retour à la jetée'):last?word('Play again','Rejouer'):word('Next trip','Trajet suivant');
  $('dialog').showModal();
  $('proceed').focus();
}
$('proceed').onclick=()=>{
  const arrived=modal==='arrived';
  modal='';
  $('dialog').close();
  if(arrived) { level=(level+1)%TRIPS.length; reset() }
};
$('dialog').addEventListener('cancel',event=>{
  if(modal==='arrived') {event.preventDefault();return}
  modal='';
});
$('en').onclick=()=>{fr=false; render()};
$('fr').onclick=()=>{fr=true; render()};
$('reset').onclick=reset;
$('undo').onclick=()=>{if(path.length>1) {path=path.slice(0,-1);hint='';render()}};
$('help').onclick=()=>showModal('help');
$('hint').onclick=()=>{
  const route=solution();
  hint=route[path.length]||'';
  render();
  if(!hint) say(word('This path is blocked. Undo a stop and ask again.','Chemin bloqué. Annule un arrêt et réessaie.'));
  else say(word('Try ','Essaie ')+label(hint)+'.');
};
render();
upright.addEventListener('change',()=>{renderTracks();renderStops()});

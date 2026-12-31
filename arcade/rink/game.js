// Choreograph the crossings once, then mirror the course on alternating runs.
// The last 59 gaps shorten from .96 to .58 seconds.
const ROUTE = "CCLC RRCL LCCR CLCL RCCR RLCR CLRL LCRC LLRC RRLC LCRR LCLC RRLC RCLL CRLR";
const GOAL=7777, LIMIT=47, SCORE_KEY="sunwheel.rollerdaze.best.1";
const stage=$("rink"), meter=$("meter");
let mode="title", game, run=0, best=0, lastFrame, held, loaded=false;
try{best=Number(localStorage.getItem(SCORE_KEY)) || 0}catch{ /* Private/file URLs can be opaque. */ }

function course(sign) {
  const lanes=[...ROUTE.replaceAll(" ","")].map(c=>("LCR".indexOf(c)-1)*sign);
  return lanes.map((star,n)=>{
    const rest=[-1,0,1].filter(i=>i!==star);
    const trap=rest.includes(lanes[n-1]) ? lanes[n-1] : rest[(n>>1)%2];
    const cones=n<2 ? [] : (n>17 && n%4===1 ? rest : [trap]);
    return {at:1.22+.96*n-.00327*n*n,star,cones};
  });
}

function display(next) {
  stage.dataset.mode=mode=next;
  const cover=next==="title" || next==="won" || next==="lost";
  $("poster").hidden=$("guide").hidden=!cover;
  $("hud").hidden=cover;
  $("hud").inert=next==="paused";
  $("break").hidden=next!=="paused";
  $("title").toggleAttribute("hidden",next!=="title");
  $("result").hidden=next==="title";
  if(cover) $("poster").setAttribute("aria-label",next==="title"?"Start":"Results");
  held=null;
}

function showScore() {
  const paying=game.time-game.bonus<.49;
  const fill=paying?7:game.lights;
  if(game.displayed!==fill) {
    game.displayed=fill;
    meter.setAttribute("aria-valuenow",fill);
    meter.classList.toggle("paying",paying);
    [...meter.children].forEach((lamp,k)=>lamp.classList.toggle("on",k<fill));
  }
  if(game.visibleScore!==game.score) {
    game.visibleScore=game.score;
    $("score").textContent=String(game.score).padStart(5,"0");
    $("target").textContent=game.score>=GOAL ? "GOAL HIT!" : "GOAL 7777";
  }
  const left=Math.ceil(LIMIT-game.time);
  if(game.visibleTime!==left) {
    game.visibleTime=left;
    $("clock").textContent="00:"+String(left).padStart(2,"0");
    $("clock").classList.toggle("urgent",left<=7);
  }
}
function steer(lane) {
  if(mode!=="playing") return;
  game.lane=clamp(lane,-1,1);
  for(const button of $("steer").children)
    button.setAttribute("aria-pressed",Number(button.dataset.lane)===game.lane);
}
function start() {
  if(!loaded || !["won","lost","title"].includes(mode)) return;
  game={rows:course(run++%2 ? -1 : 1),time:0,score:0,stars:0,lights:0,wins:0,lane:0,x:0,speed:0,
    history:Array(19).fill(0),hop:-1,bump:-1,bonus:-1,bursts:[],row:0};
  display("playing");
  steer(0);
  showScore();
  lastFrame=performance.now();
  $("live").textContent="Go! Use left or right, or tap a lane.";
  paint(lastFrame);
}
function pause() {
  if(mode!=="playing") return;
  advance(performance.now());
  if(mode==="playing") {
    display("paused");
    $("resume").focus({preventScroll:true});
  }
}
function resume() {
  if(mode!=="paused") return;
  display("playing");
  lastFrame=performance.now();
}
function finish() {
  const won=game.score>=GOAL, record=game.score>best;
  if(record) {
    best=game.score;
    try{localStorage.setItem(SCORE_KEY,String(best))}catch{}
  }
  $("outcome").textContent=won?"YOU WIN!":"TIME UP!";
  $("total").textContent=String(game.score).padStart(5,"0");
  $("stats").textContent=game.stars+(game.stars===1?" STAR / ":" STARS / ")+game.wins+(game.wins===1?" JACKPOT":" JACKPOTS");
  $("objective").textContent=(record?"NEW BEST ":"BEST ")+String(best).padStart(5,"0");
  $("action").textContent="REPLAY";
  $("tip").textContent="GOAL 7777 IN 47 SECONDS";
  display(won?"won":"lost");
  $("live").textContent=(won?"You win! ":"Time up! ")+game.score+" points. Best "+best+".";
}

function hit(row,lane) {
  const effect=(type,text,duration)=>game.bursts.push({lane,type,text,duration,age:0});
  row.hit=lane;
  if(lane===row.star) {
    const before=game.score;
    game.hop=game.time;
    game.score+=100;
    game.stars++;
    effect("star","100",.51);
    if(++game.lights===7) {
      game.lights=0;
      game.wins++;
      game.score+=777;
      game.bonus=game.time;
      effect("jackpot","777 BONUS!",.89);
      $("live").textContent="Jackpot! "+game.score+" points.";
    }
    if(before<GOAL && game.score>=GOAL) {
      game.bursts=game.bursts.filter(e=>e.type!=="jackpot");
      effect("goal","GOAL HIT!",1.17);
      $("live").textContent="Goal hit! Keep skating for a high score.";
    }
  } else {
    game.lights=0;
    game.bump=game.time;
    effect("cone","OUCH!",.48);
  }
}

// A damped steering spring and a short overlap window. Change lanes until
// the skates cross the marker. Passing through a clear lane leaves the lamps on.
function integrate(dt) {
  const g=game;
  g.time+=dt;
  g.speed+=(27*27*(g.lane-g.x)-2*27*g.speed)*dt;
  g.x+=g.speed*dt;
  g.history.pop();g.history.unshift(g.x);
  g.bursts=g.bursts.filter(event=>(event.age+=dt)<event.duration);
  const row=g.rows[g.row];
  if(!row) return;
  if(g.time>=row.at-.105) {
    if(Math.abs(g.x-row.star)<.49) hit(row,row.star);
    else if(g.time>=row.at) {
      const c=row.cones.find(lane=>Math.abs(g.x-lane)<.43);
      if(c!==undefined) hit(row,c);
    }
    if(row.hit!==undefined || g.time>row.at+.091) g.row++;
  }
}

function advance(now) {
  if(mode!=="playing" || now<=lastFrame) return;
  const end=Math.min(LIMIT,game.time+(now-lastFrame)/1000);
  lastFrame=now;
  while(game.time<end-1e-8) integrate(Math.min(end-game.time,1/120));
  game.time=end;
  showScore();
  if(end>=LIMIT) finish();
}
function paint(now) {
  const t=reduced.matches?0:now/1000;
  if(mode==="playing" || mode==="paused") ride(game,t);
  else poster(t,mode==="won");
}
function frame() {
  const now=performance.now();
  advance(now);
  if(mode!=="paused" && (mode==="playing" || !reduced.matches || mode!==lastMode)) paint(now);
  lastMode=mode;
  requestAnimationFrame(frame);
}
let lastMode;
$("play").addEventListener("click",start);
$("pause").addEventListener("click",pause);
$("resume").addEventListener("click",resume);
for(const button of $("steer").children)
  button.addEventListener("click",e=>{if(!e.detail)steer(+button.dataset.lane)});
function pick(e) {
  if(mode!=="playing" || e.pointerId!==held) return;
  advance(performance.now());
  steer(Math.round((e.clientX-stage.getBoundingClientRect().left-W/2)/pitch));
}
stage.addEventListener("pointerdown",e=>{
  if(mode!=="playing" || e.target.closest("#pause") || !e.isPrimary || e.button!==0) return;
  held=e.pointerId;
  stage.setPointerCapture(held);
  pick(e);
});
stage.addEventListener("pointermove",pick);
stage.addEventListener("lostpointercapture",()=>{held=null});

addEventListener("keydown",e=>{
  if(e.altKey || e.ctrlKey || e.metaKey) return;
  if(e.code==="Space" || e.code==="Enter") {
    if(e.target.closest("button")) return;
    e.preventDefault();
    if(!e.repeat) {
      if(mode==="paused") resume();
      else if(mode==="playing") pause();
      else start();
    }
    return;
  }
  if(e.code==="Escape" || e.code==="KeyP") {
    if(!e.repeat) mode==="paused"?resume():pause();
    return;
  }
  if(mode!=="playing") return;
  const dir={ArrowLeft:-1,ArrowRight:1,ArrowUp:0,KeyA:-1,KeyD:1,KeyW:0}[e.code];
  if(dir!==undefined) {
    e.preventDefault();
    advance(performance.now());
    if(!e.repeat) steer(dir===0?0:game.lane+dir);
  }
});
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
addEventListener("blur",pause);
addEventListener("resize",()=>{if(loaded){sizeScene();paint(performance.now())}});
for(const [key,url] of Object.entries(sprites)) {
  drawings[key] = new Image();
  drawings[key].src = url;
}
document.querySelectorAll("[data-key]").forEach(img=>img.src=sprites[img.dataset.key]);
Promise.all([document.fonts.load("32px Sunwheel"),...Object.values(drawings).map(img=>img.decode())]).then(()=>{
  loaded=true;
  sizeScene();
  $("rink").dataset.loaded="1";
  frame();
});

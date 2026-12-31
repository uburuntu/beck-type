// Paint the poster's bay and a new three-lane rink with a shared horizon.
const ink = "#211042", cream = "#fff3d1", gold = "#ffdf40", teal = "#54e9cf", pink = "#ff538d";
const colors = [cream,pink,gold,teal], TAU = Math.PI * 2;
const $ = id => document.getElementById(id);
const canvas = $("scene"), ctx = canvas.getContext("2d", {alpha:false});
const art = {}, drawings = {}, reduced = matchMedia("(prefers-reduced-motion: reduce)");
let W, H, u, portrait, pitch, horizon, floor, center, heroW;
// Rasterize at the actual display size, once per orientation. Repeated SVG
// painting of every knot, stitched seam and dot can stall late turns on a phone.
function stamp(source,width) {
  const image = document.createElement("canvas");
  image.width=Math.ceil(width);
  image.height=Math.ceil(width*source.height/source.width);
  image.getContext("2d").drawImage(source,0,0,image.width,image.height);
  return image;
}
function posterWidth() {
  return portrait ? Math.min(W*.72,H*.338) : Math.min(W*.463,H*.673);
}
function sizeScene() {
  W = $("rink").clientWidth;
  H = $("rink").clientHeight;
  portrait = matchMedia("(max-aspect-ratio: 11/10)").matches;
  u = portrait ? Math.min(W/410,H/790) : Math.min(W/1240,H/790);
  pitch = Math.min(W*.298,H*.38);
  heroW = Math.min(.89*pitch,.226*H);
  $("rink").style.setProperty("--u", u+"px");
  $("rink").style.setProperty("--pitch", pitch+"px");
  const scale = Math.min(devicePixelRatio || 1, 2, 2600 / Math.max(W,H));
  canvas.width = Math.round(W*scale);
  canvas.height = Math.round(H*scale);
  ctx.setTransform(scale,0,0,scale,0,0);
  ctx.lineCap = "round";
  const d = scale*1.58;
  art.skate = stamp(drawings.skate,posterWidth()*d);
  art.rider = stamp(drawings.skate,heroW*d);
  art.palm = stamp(drawings.palm,H*.34*d);
  for(const key of ["star","cone"]) art[key]=stamp(drawings[key],Math.min(pitch*.66,H*.184)*d);
  ctx.lineJoin = "round";
}
function clamp(n, low=0, high=1) { return Math.min(high, Math.max(low,n)) }
function gradient(a,b,...stops) {
  const g=ctx.createLinearGradient(0,a,0,b);
  stops.forEach(([pos,color])=>g.addColorStop(pos,color));
  return g;
}
function box(x,y,w,h,c) {
  ctx.fillStyle=c; ctx.fillRect(x,y,w,h);
}
function disk(x,y,r,c) {
  ctx.fillStyle=c; ctx.beginPath(); ctx.arc(x,y,r,0,TAU); ctx.fill();
}
function oval(x,y,w,h,c) {
  ctx.fillStyle=c; ctx.beginPath(); ctx.ellipse(x,y,w,h,0,0,TAU); ctx.fill();
}
function points(coords) {
  ctx.beginPath(); ctx.moveTo(coords[0],coords[1]);
  for(let i=2; i<coords.length; i+=2) ctx.lineTo(coords[i],coords[i+1]);
}
function path(c,width,...coords) {
  points(coords); ctx.strokeStyle=c; ctx.lineWidth=width; ctx.stroke();
}
function poly(c,...coords) {
  points(coords); ctx.fillStyle=c; ctx.fill();
}
function spark(x,y,r,c,outline=false) {
  ctx.beginPath(); ctx.moveTo(x,y-r);
  ctx.quadraticCurveTo(x+.09*r,y-.13*r,x+.77*r,y);
  ctx.quadraticCurveTo(x+.09*r,y+.13*r,x,y+r);
  ctx.quadraticCurveTo(x-.09*r,y+.13*r,x-.77*r,y);
  ctx.quadraticCurveTo(x-.09*r,y-.13*r,x,y-r);
  if(outline) {ctx.lineWidth=.12*r;ctx.strokeStyle=ink;ctx.stroke()}
  ctx.fillStyle=c;ctx.fill();
}
function palm(x,y,h,flip) {
  ctx.save();ctx.translate(x,y);ctx.scale((flip?-1:1)*h/380,h/380);
  ctx.drawImage(art.palm,-192,-136,376,518);ctx.restore();
}

// A small hand-built pier. Keep the gondolas upright as their axles turn.
function pier(x,y,r,t) {
  ctx.save();ctx.translate(x,y);ctx.scale(r/100,r/100);
  path(ink,5,-200,118,216,118);
  for(let j=-4;j<=4;j++) path(ink,4,48*j,116,48*j,133);
  path(ink,4,-37,119,0,0,37,119);
  for(const radius of [84,76,33]) {
    ctx.strokeStyle=ink;ctx.lineWidth=radius===84?3.6:2;
    ctx.beginPath();ctx.arc(0,0,radius,0,TAU);ctx.stroke();
  }
  for(let j=0;j<14;j++) {
    const a = j*TAU/14+t*.064, dx=84*Math.cos(a), dy=84*Math.sin(a);
    path(ink,1.9,0,0,dx,dy);
    path(ink,1.9,dx-6,dy+11,dx,dy,dx+6,dy+11);
    poly(ink,dx-8,dy+9,dx+8,dy+9,dx+5,dy+18,dx-5,dy+18);
    disk(dx,dy,2.4, j%2 ? gold : cream);
    disk(dx*.91,dy*.91,1.6,teal);
  }
  disk(0,0,16,ink);spark(0,0,11,pink);
  for(const [dx,hue] of [[-147,pink],[128,teal],[192,gold]]) {
    path(ink,2.6,dx,119,dx,39);
    poly(ink,dx-30,96,dx,63,dx+30,96);
    box(dx-25,94,50,24,ink);
    poly(hue,dx+1,39,dx+25,44,dx+1,52);
    path(hue,2,dx-23,97,dx+23,97);
    for(let j=-2;j<3;j++) disk(dx+j*9,102,1.3,cream);
  }
  ctx.restore();
}

function sky(title,t) {
  horizon = H*(title ? (portrait?.57:.588) : .368);
  floor = horizon + H*(title?.062:.05);
  const sunX = title ? (portrait ? W*.5 : W*.731) : center;
  const radius = title ? (portrait ? Math.min(.416*W,.247*H) : Math.min(.276*W,.35*H)) : Math.min(.275*W,.192*H);
  box(0,0,W,horizon+1,gradient(0,horizon,[0,"#280e4c"],[.28,"#62258c"],[.56,"#c52888"],[.8,"#f33e7f"],[1,"#ff865c"]));
  for(let j=0;j<94;j++) {
    const x=((.07231+j*.6180339)%1)*W, y=((j*j*.12731+.2491)%1)*horizon;
    if (y < H*(title?.112:.15)) continue;  // Clear the header and score.
    const s=(1.2+Math.cos(j*32+t*1.58)*.52)*Math.min(u,2);
    if(j%9===0) spark(x,y,4.8*s,cream);
    else disk(x,y,s,cream);
  }
  const cy=horizon+radius*.037;
  ctx.save();ctx.beginPath();ctx.arc(sunX,cy,radius,0,TAU);ctx.clip();
  const sun = gradient(cy-radius,cy,[0,"#fff5ae"],[.4,"#ffdd44"],[1,"#ff8530"]);
  for(const [a,b] of [[1,.58],[.566,.452],[.43,.343],[.318,.247],[.219,.165],[.136,.093],[.062,.04]]) {
    box(sunX-radius,cy-a*radius,2*radius,(a-b)*radius,sun);
  }
  ctx.restore();
  box(0,horizon,W,H-horizon,gradient(horizon,H,[0,"#ffcd72"],[.067,"#f3588a"],[.35,"#87359b"],[1,"#27124b"]));
  for(let j=0;j<68;j++) {
    const x=(Math.sin(8.148*j)*.48+.5)*W+Math.sin(t*1.2+j)*.013*W;
    const offset=(j*.537%1)**2;
    const len=(Math.sin(t*.7+j)*.21+.43)*W*(.08+.28*offset);
    const y=horizon+offset*(title ? floor-horizon : H*.34);
    poly(j%2?"#fff5b687":"#ffcb7c99",x-len/2,y,x+len/2,y,x+.1*len,y+u*(1.8+3.3*offset));
  }
  // Inland towers and pilings silhouetted behind the sunset.
  for(let j=0;j<72;j++) {
    const x=j*W/71, distance = Math.abs((x-sunX)/radius);
    if(distance<.78) continue;
    const h=(Math.cos(61*j)*.44+.67)*clamp(distance-.68)*H*.065;
    box(x,horizon-h,.021*W,h+H*.004,"#79236e");
    if(h>H*.04){
      box(x+W*.007,horizon-h*1.23,W*.0015,h*.28,"#79236e");
      for(let k=1;k<5;k++)box(x+W*.004,horizon-h+4*k*u,W*.004,1.1*u,"#ff8c72");
    }
  }
  const wheelX = title ? (portrait?.122*W:.539*W) : (W*.213+(center-W*.5)*.19);
  const wheelR = Math.min(.092*W,H*(title?.101:.069));
  pier(wheelX,horizon-wheelR*1.12,wheelR,t);
  for(const i of [-1,1]){
    const x = i<0?0:W, side = i<0?1:-1;
    const h = title ? (portrait?.202:.323) : .15;
    const px = x+side*(title ? (portrait?.023:.035) : .072)*W;
    const base = title ? floor : horizon+.043*H;
    palm(px,base-H*h,H*h,i>0);
    palm(x+side*(title?.093:.128)*W,base-H*h*.54,H*h*.54,i>0);
    poly("#28104b",x,base-H*h*.28,x+side*.22*W,base,x,base);
  }
}

// The ribbons are drawn from the star at the heel. The portrait version
// curves up from the side of the frame so it never runs through the play button.
function ribbon(x,y,w,t) {
  for(const [delta,thick,c] of [[0,.221,ink],[0,.195,cream],[.024,.148,pink],[.049,.098,gold],[.074,.049,teal]]) {
    ctx.strokeStyle=c;ctx.lineWidth=thick*w;
    ctx.beginPath();ctx.moveTo(x,y+delta*w);
    if(portrait)ctx.quadraticCurveTo(.21*W,y+.125*w,-.44*W,y+(.02*Math.sin(t)-.18)*w+delta*w);
    else ctx.bezierCurveTo(.46*W,y+(.18+Math.sin(t)*.025)*w+delta*w,.37*W,H*.807+delta*w,-.1*W,.616*H+delta*w);
    ctx.stroke();
  }
}

function boot(x,y,w,angle,spin,body=art.skate) {
  ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.scale(w/700,w/700);
  ctx.drawImage(body,-350,-315,700,630);
  for(const wx of [-192,157]) {
    ctx.save();ctx.translate(wx,216);ctx.rotate(spin);
    disk(23,0,4.7,ink);disk(-23,0,4.7,ink);
    ctx.restore();
  }
  ctx.restore();
}

function coverPose(t) {
  const x = portrait ? W*.52 : W*.731;
  const w = posterWidth();
  const y = H*(portrait?.464:.432) + w*.013*Math.sin(t*2.2);
  return {x,y,w,angle:-.219+.027*Math.cos(t*2.2)};
}
function poster(t,win) {
  sky(true,t);
  const {x,y,w,angle}=coverPose(t);
  const near=H;
  box(0,floor,W,H-floor,gradient(floor,near,[0,pink],[.43,"#aa43ab"],[1,"#523488"]));
  const van = floor-.068*H;
  const col=(i,z)=>x+(i-.31)*(z-van)*1.25;
  let row=0;
  for(let a=floor;a<H;row++) {
    const b=van+(a-van)*1.39;
    const count=Math.ceil(W/((a-van)*1.24))+1;
    for(let i=-count+row%2;i<count;i+=2) poly("#29144f",col(i,a),a,col(i+1,a),a,col(i+1,b),b,col(i,b),b);
    a=b;
  }
  const shadowY=H*(portrait?.669:.78);
  oval(x,shadowY,.49*w,.045*w,"#150937c9");
  ribbon(x-w*.185,y-.022*w,w,t);
  boot(x,y,w,angle,t*1.78);
  for(const [i,j,r] of [[-.55,-.19,.045],[-.42,-.46,.037],[.15,-.33,.05],[.42,-.23,.035],[.53,.119,.059],[.423,.354,.032],[-.49,.377,.035]]) {
    spark(x+i*w,y+j*w,(.87+.17*Math.sin(4*t+i*21))*r*w,cream,true);
  }
  if(win){
    for(let i=0;i<65;i++) {
      const cy = (i*.871+t*.14)%1;
      const cx = (i*.618+.01*Math.sin(3*t+i))%1;
      ctx.save();ctx.translate(cx*W,cy*H);ctx.rotate(t*2+i);
      box(-3*u,-7*u,6*u,14*u,colors[i%4]);ctx.restore();
    }
  }
}

// Far objects follow the same perspective lines as the lane edges and lights.
const projection = lead => Math.max(0,1-lead/3.08)**1.64;
const laneX = (lane,scale) => center+(W*.5-center+lane*pitch)*scale;
const laneY = scale => floor+(.836*H-floor)*(scale-.114)/.886;
function track(t,x) {
  const base=.114, edge=1.5;
  const phase = reduced.matches ? 0 : t*1.28%2;
  const panel=(a,b,l,r,color)=>{
    poly(color,laneX(l,a),laneY(a),laneX(r,a),laneY(a),laneX(r,b),laneY(b),laneX(l,b),laneY(b));
  };
  const stripe=(l,r,color)=>panel(base,1.5,l,r,color);
  const light=gradient(floor,H,[0,"#e3539c"],[.37,"#a7409d"],[1,"#593895"]);
  const shade=gradient(floor,H,[0,"#7b2a84"],[.37,"#432273"],[1,"#30185f"]);
  stripe(-edge,edge,light);
  const steps=[];
  for(let i=-14;i<=4;i++) {
    const a=Math.max(base,2**((i+phase)/3.28));
    const b=2**((i+1+phase)/3.28);
    if(b<=base || a>1.55) continue;
    steps.push([a,b]);
    for(let col = -3+((i+14)%2); col<3;col+=2) {
      panel(a,b,col/2,(col+1)/2,shade);
    }
  }
  // Border the outside of the rink with boards and a glowing handrail.
  for (const dir of [-1,1]) {
    stripe(dir*.489,dir*.511,"#fff6c977");
    stripe(dir*1.5,dir*1.82,ink);
    stripe(dir*1.47,dir*1.506,cream);
    stripe(dir*1.51,dir*1.59,pink);
    stripe(dir*1.59,dir*1.65,gold);
    stripe(dir*1.65,dir*1.73,teal);
    const railX=s=>laneX(dir*1.78,s), railY=s=>laneY(s)-.46*pitch*s;
    for (const [a,b] of steps) {
      path(ink,.054*pitch*b,railX(a),laneY(a),railX(a),railY(a));
    }
    for(const [r,c] of [[.046,ink],[.018,cream]]) {
      poly(c,railX(base),railY(base)-r*pitch*base,railX(1.6),railY(1.6)-r*pitch*1.6,
        railX(1.6),railY(1.6)+r*pitch*1.6,railX(base),railY(base)+r*pitch*base);
    }
    for(const [a] of steps) {
      disk(railX(a),railY(a),.072*pitch*a,ink);
      disk(railX(a),railY(a),.05*pitch*a,gold);
      disk(railX(a)-.016*pitch*a,railY(a)-.016*pitch*a,.018*pitch*a,cream);
    }
  }
  // A patch of reflected light under the active lane and its wake.
  const h=laneY(1.02);
  const at=laneX(x,1);
  oval(at,h,pitch*.45,pitch*.079,"#180939b9");
  oval(at,h,pitch*.376,pitch*.031,teal);
}

function token(kind,lane,lead,t) {
  const s=projection(lead);
  if(s<.11 || s>1.76) return;
  const x=laneX(lane,s), y=laneY(s);
  const w=Math.min(pitch*.528,H*.148)*s;
  const star=kind==="star", phase=lane*5+t*4;
  ctx.save();
  ctx.globalAlpha=clamp((s-.11)*11);
  oval(x,y,.47*w,.096*w,"#20103eba");
  ctx.translate(x,y-(star?.68+.045*Math.cos(phase):.416)*w);
  if(star) {
    ctx.rotate(.136*Math.sin(phase));
    spark(.42*w,-.34*w,(.104+.06*Math.sin(phase))*w,cream,true);
  }
  ctx.drawImage(art[kind],-w/2,-w/2,w,w);
  ctx.restore();
}

function trail(history) {
  for(const [i,c] of [ink,...colors].entries()) {
    const left=[],right=[];
    for(let j=0;j<history.length;j++) {
      const pos=history[j], x=laneX(pos,1);
      const y=laneY(1.02)+j*.014*H;
      const w=Math.min(pitch*.425,H*.129)*(1+j*.039);
      left.push(x+(i ? (i-3)*.25 : -.57)*w,y);
      right.unshift(x+(i ? (i-2)*.25 : .57)*w,y);
    }
    poly(c,...left,...right);
  }
}

function floatingLabel(text,x,y,font,color,angle=0) {
  ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.transform(1,0,-.105,1,0,0);
  ctx.font=font+"px Sunwheel";
  ctx.textAlign="center";ctx.textBaseline="middle";
  ctx.strokeStyle=ink;ctx.lineWidth=font*.166;
  ctx.strokeText(text,0,.054*font);
  ctx.strokeText(text,0,0);ctx.fillStyle=color;ctx.fillText(text,0,0);
  ctx.restore();
}
function burst(event) {
  const p = event.age/event.duration;
  const isCone = event.type==="cone";
  const big = event.type==="jackpot" || event.type==="goal";
  const x=laneX(event.lane,1), y=laneY(1)-.64*heroW;
  ctx.save();
  ctx.globalAlpha=clamp((1-p)*5);
  if(!reduced.matches) {
    const n=big?29:12;
    for(let i=0;i<n;i++) {
      const a=i*TAU/n;
      const d=heroW*(.27+p*(.74+.52*Math.sin(i*77)))*(big?1.43:1);
      const px=x+d*Math.cos(a), py=y+d*Math.sin(a)+p*(p-.68)*heroW*2.4;
      const r=heroW*clamp(1-p)*.054;
      if(isCone) disk(px,py,r*.67,i%2?pink:ink);
      else spark(px,py,r*(i%2?.65:1.2),colors[i%4]);
    }
  }
  if(big) {
    const size = Math.min(80*u,.117*W)*(1+Math.sin(clamp(p*4)*Math.PI)*.12);
    floatingLabel(event.text,W*.5,H*.259,size,event.type==="goal"?teal:gold,-.064);
  } else {
    const size=Math.min(heroW*.31,44*u);
    // Leave the following row visible above the boot.
    const side=x+(event.lane||1)*heroW*.65;
    floatingLabel(event.text,clamp(side,1.8*size,W-1.8*size),y+(.088-.24*p)*heroW,
      size,isCone?pink:cream,-.07);
  }
  ctx.restore();
}

function ride(state,t) {
  center=W*.5-state.x*(reduced.matches?0:pitch*.10);
  sky(false,t);
  const now=state.time;
  track(now,state.x);
  const landing=reduced.matches?1:clamp(now/.59);
  if(landing===1) trail(state.history);
  for(let i=state.rows.length-1;i>=0;i--) {
    const row=state.rows[i], lead=row.at-now;
    if(lead>2.36 || lead<-.9) continue;
    if(row.star!==row.hit) token("star",row.star,lead,t);
    for(const c of row.cones) if(c!==row.hit) token("cone",c,lead,t);
  }
  const phase=now-state.bump;
  const skip=clamp((now-state.hop)/.35);
  const bump=phase<.43 ? Math.sin(phase*Math.PI/.43) : 0;
  const lift=reduced.matches?0:heroW*(.107*bump + .038*Math.sin(skip*Math.PI));
  const angle=reduced.matches?-.03:-.036+clamp(.024*state.speed,-.233,.233)-bump*.28-.051*Math.sin(skip*Math.PI);
  const x=laneX(state.x,1), y=laneY(1.019)-.432*heroW-lift-.24*heroW*Math.abs(Math.sin(angle));
  if(landing<1) {
    // Start in the poster's pose. Glide in, then drop onto the two wheels.
    const pose=coverPose(t), glide=(1-landing)**2;
    boot(x+(pose.x-x)*glide,pose.y+(y-pose.y)*landing**2,heroW+(pose.w-heroW)*glide,
      angle+(pose.angle-angle)*(1-landing),now*9);
  } else boot(x,y,heroW,angle,reduced.matches?0:now*9,art.rider);
  for(const event of state.bursts) burst(event);
}

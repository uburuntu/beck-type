const $ = id => document.getElementById(id);
const stage = document.querySelector('main');
const use = (id, t='', props='') =>
  `<use href="#${id}" transform="${t}" ${props}/>`;
const svg = (box, content) =>
  `<svg aria-hidden="true" viewBox="${box}">${content}</svg>`;
function box(el, x, y, w, h) {
  el.style.left = (x - w/2) + 'px';
  el.style.top = (y - h/2) + 'px';
  el.style.width = w + 'px';
  if (h) el.style.height = h + 'px';
}

// Use CSS pixels for the stage. Art is built once, then instanced at the
// actual display size so buttons and their illustrated faces always coincide.
function place(id, x, y, s, cx=0, cy=0, sy=s) {
  return use(id, `translate(${x} ${y}) scale(${s} ${sy}) translate(${-cx} ${-cy})`);
}

function bank(w, h, horizon) {
  const sx = w/1600, sky = horizon/451, water = (h-horizon)/449;
  // Only broad washes stretch freely. Scale trees, leaves and the sun uniformly.
  const shore = Math.min(sx*1.23, Math.max(sx*.54, sky));
  const rim = Math.min(sx*1.43, h/900);
  function sides(id, size, bottom, anchor) {
    return ['west','east'].map((dir,i) => use(id,
      `translate(${w*i} ${bottom}) scale(${size}) translate(${-1600*i} ${-anchor})`,
      `clip-path="url(#${dir})"`)).join('');
  }
  $('valleyView').innerHTML =
    place('skyLight', 0,0,sx,0,0, sky) +
    place('clouds', 0,180*sky, sx,0,180, Math.min(sky, sx*1.15)) +
    place('dawn', w*.46,horizon, shore,736,451) +
    place('hills', 0,horizon,sx,0,451, shore) +
    place('pond', 0,horizon,sx,0,451, water) +
    place('shine', 0,horizon,sx,0,451, Math.min(water,sx*1.2)) +
    place('ripples', 0,horizon,sx,0,451, Math.min(water,sx*1.27)) +
    sides('shore',shore,horizon,451) +
    sides('riverbank',rim,h,900);
}
// Reuse the artist's original loop on the wide opening image. Re-route
// from the same point on the spool for portrait and the moving game board.
function cord(d, r) {
  const colors = ['#522438','#fc5050','#ff9b70'];
  return colors.map((c,i) =>
    `<path d="${d}" fill="none" stroke="${c}" stroke-width="${r*[1,.59,.11][i]}"
     transform="translate(0 ${i===2 ? -r*.12 : 0})"/>`).join('');
}

function coverLayout(lang) {
  const w = stage.clientWidth, h = stage.clientHeight;
  const wide = w/h > .975;
  const title = 'title-' + lang, plaque = 'start-' + lang;
  bank(w,h,wide ? h*451/900 : h*.415);
  let x,y,s;
  if (wide) {
    const z = Math.min(w/1500, h/900);
    const cx = w/2, cy = h/2;
    const art = id => place(id,cx,cy,z,800,450);
    $('coverView').innerHTML = art(title) + `<g id="startView">${art(plaque)}</g>`;
    $('swimmer').innerHTML = `<g style="--strand:inline">${art('beaver')}</g>`;
    x = cx-400*z; y = cy+151*z; s = z;
  } else {
    const t = Math.min(w/1290,h/1020);
    const b = Math.min(w/975,h/1340);
    const bx = w*.52, by = h*.518;
    x = w/2; y = h*.797; s = Math.min(w/845,h/1215);
    const x0 = bx-310*b, y0 = by+94*b;
    const r = Math.min(w/415,h/870);
    const hx = x+53*r, hy = y+121*s+52*r;
    const d = `M${x0} ${y0} C${x0-65*r} ${y0+116*r} ${x-Math.max(190*r,345*s)} ${y+93*r} ${x-41*r} ${hy+1*r}
       Q${hx-37*r} ${hy+9*r} ${hx} ${hy-10*r}
       c${-54*r} ${-22*r} ${-16*r} ${-46*r} 0 ${-24*r}
       c${16*r} ${-25*r} ${50*r} ${1*r} 0 ${24*r} q${37*r} ${18*r} ${84*r} 0`;
    $('coverView').innerHTML = place(title,w/2,h*.212,t,800,176)
      + `<g id="startView">${place(plaque,x,y,s,400,601)}</g>`;
    $('swimmer').innerHTML = place('beaver',bx,by,b,1118,584) + cord(d,7*r);
  }
  box($('play'),x,y,505*s,215*s);
}

function layout(game) {
  const w = stage.clientWidth, h = stage.clientHeight;
  const tall = w/h < 1.1 || w<460;
  stage.classList.toggle('portrait',tall);
  const edge = Math.min(w,h);
  const tool = Math.max(44, tall ? Math.min(w*.125,h*.094) : edge*.1);
  const gap = Math.min(edge*.028, tool*.25);
  const mapWidth = tool*1.86, mapHeight = Math.max(39,tool*.76);
  const strip = tool*4 + mapWidth + gap*4;
  const left = tall ? (w-strip)/2 : w*.027;
  const right = tall ? w-left : w*.973;
  const y = tall ? h-tool*.72 : Math.max(h*.108,tool*.69);
  box($('home'),left+tool/2,y,tool,tool);
  box($('map'),left+tool+gap+mapWidth/2,y,mapWidth,mapHeight);
  $('map').style.fontSize = tool*.316+'px';
  ['undo','restart','hint'].forEach((id,i) =>
    box($(id),right-tool*.5-(tool+gap)*(2-i),y,tool,tool));
  const free = tall ? w*.91 : w-(tool*3+gap*3+left)*2;
  const ww = Math.min(free, (tall ? .109 : .137)*h*game.word.length*.9);
  box($('progress'),w/2,(tall ? .077 : .109)*h,ww,(tall ? .135 : .165)*h);

  const horizon = h*(tall ? .216 : .236);
  bank(w,h,horizon);
  const bx = tall ? w*.75 : w*.815;
  const by = tall ? h*.24 : h*.713;
  const b = tall ? Math.min(w/1680,h/2550) : Math.min(w/2510,h/1330);
  const tip = $('bubble');
  box(tip,tall?w*.284:bx,tall?h*.236:h*.368,tall?w*.498:w*.298,0);
  tip.style.fontSize = (tall ? Math.max(13, Math.min(w*.041,h*.025))
    : Math.max(13,Math.min(w*.0185,h*.031)))+'px';
  $('swimmer').innerHTML = place('beaver',bx,by,b,1118,584);

  const top = h*(tall ? .366 : .277);
  const bottom = tall ? y-tool*.68 : h*.955;
  const width = tall ? w*.954 : w*.588;
  const mx = tall ? w/2 : w*.345;
  const my = (bottom+top)/2;
  const dx = width/game.cols, dy = (bottom-top)/game.rows;
  const size = Math.min(dx,dy,.217*h,.31*w);
  const stepX = Math.min(dx, size*1.44);
  const stepY = Math.min(dy, size*1.31);
  for (const p of game.spools) {
    p.cx = mx + (p.x - (game.cols-1)/2)*stepX;
    p.cy = my + (p.y - (game.rows-1)/2)*stepY;
    box(p.el,p.cx,p.cy,size,size);
  }

  $('hearts').innerHTML = place('heart',bx+269*b,by-135*b,2.25*b) +
    place('heart',bx+343*b,by-185*b,1.54*b) +
    place('heart',bx+259*b,by-235*b,1.12*b);
  const tx = bx-310*b, ty = by+94*b;
  const dest = game.start;
  const r = Math.min(size*.1,b*22);
  const curve = tall ?
    `C${tx-21*b} ${ty+205*b} ${dest.cx} ${dest.cy-stepY*1.2} ${dest.cx} ${dest.cy}` :
    `C${tx-148*b} ${ty+185*b} ${dest.cx+stepX*.81} ${dest.cy-58*b} ${dest.cx} ${dest.cy}`;
  const trail = cord(`M${tx} ${ty} ${curve}`,r);
  const lines = game.spools.map(p => p.adjacent.filter(q => q.x>p.x || q.y>p.y)
    .map(q => `M${p.cx} ${p.cy} L${q.cx} ${q.cy}`).join(' ')).join(' ');
  const guides = `<path d="${lines}" stroke="#d2ffdd" stroke-width="${size*.048}"
                    stroke-dasharray="${size*.038} ${size*.086}" opacity=".9"/>`;
  const decor = [];
  for (let y=0; y<game.rows; ++y) for (let x=0; x<game.cols; ++x) {
    if (game.spools.some(p => p.x===x && p.y===y)) continue;
    const cx = mx+(x-(game.cols-1)/2)*stepX, cy = my+(y-(game.rows-1)/2)*stepY;
    if ((x+y)%2) {
      decor.push(place('lily',cx,cy+size*.1,size*.0037));
      decor.push(place('lotus',cx,cy+size*.1,size*.0044));
    } else {
      decor.push(`<g opacity=".56">${place('minnows',cx,cy,size*.005)}</g>`);
    }
  }
  $('lace').innerHTML = decor.join('') + guides + trail;
  return {size};
}

// Small arrowheads indicate legal turns, including those leading into a tangle.
function arrows(options, p, size) {
  $('arrows').innerHTML = options.map(q => {
    const x = (p.cx+q.cx)/2, y = (p.cy+q.cy)/2;
    const angle = Math.atan2(q.y-p.y,q.x-p.x)*180/Math.PI;
    return `<path d="M-3.5 -6.8L3.5 0L-3.5 6.8Z"
      transform="translate(${x} ${y}) rotate(${angle}) scale(${size/96})"
      fill="#fff6bb" stroke="#51283b" stroke-width="2.2"/>`;
  }).join('');
}

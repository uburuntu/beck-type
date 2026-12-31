/* Sugar Lamp · original 300 × 112 night scene, 40 × 36 drink sprites */
let seed=7119, ctx
const rand=n=>Math.floor((seed=(seed*1664525+1013904223)>>>0)/4294967296*n)
const canvas=id=>ctx=document.getElementById(id).getContext('2d')
const b=(x,y,w,h,color)=>{ctx.fillStyle=color;ctx.fillRect(Math.round(x),Math.round(y),w,h)}
const dot=(x,y,col)=>b(x,y,1,1,col)
function oval(x,y,rx,ry,col){
 for(let i=-ry;i<=ry;i++){
  let width=Math.round(rx*Math.sqrt(1-i*i/((ry+.28)**2)))
  b(x-width,y+i,width*2+1,1,col)
 }
}
function line(x,y,u,v,col,size=1){
 let n=Math.max(1,Math.abs(u-x),Math.abs(v-y))
 for(let i=0;i<=n;i++)b(x+(u-x)*i/n,y+(v-y)*i/n,size,size,col)
}
function path(col,size,...points){
 for(let i=2;i<points.length;i+=2)line(points[i-2],points[i-1],points[i],points[i+1],col,size)
}
function cross(x,y,sz,c){
 b(x-sz,y,sz*2+1,1,c);b(x,y-sz,1,sz*2+1,c)
 if(sz>1)b(x,y-sz-1,1,sz*2+3,c)
 if(sz>2)b(x-1,y-1,3,3,c)
}
function rows(x,y,lines,palette){
 for(let i=0;i<lines.length;i++){
  let s=lines[i]
  for(let j=0;j<s.length;j++)if(palette[s[j]])dot(x+j,y+i,palette[s[j]])
 }
}
const ink='#2b1939',plum='#512749',berry='#9c4361',coral='#e66b60',
 gold='#ffaf57',lemon='#ffe183',cream='#fff2ba',blush='#f79e83',light='#fff8db'
canvas('sky')
let sky=ctx.createLinearGradient(0,0,0,112)
;['#2b1d50','#4b2b68','#76407b','#bc586f','#ff8f68'].forEach((c,i)=>sky.addColorStop(i/4,c))
b(0,0,300,112,sky)
// wisps, distant stars and crescent
for(let i=0;i<105;i++){
 let x=rand(300),y=rand(92)
 if(x>9 && x<154 && y>5 && y<101)continue
 b(x,y,rand(8)==0?2:1,1,['#bc76ab','#ffc786','#ffbbb1','#e4848e'][rand(4)])
}
;[[9,13,2],[55,5,1],[126,4,1],[154,50,2],[37,57,2],[9,67,3],[166,41,3],[182,36,1],[188,12,1],[274,34,2],[287,17,3],[239,61,2],[252,5,1],[154,6,1]].forEach(([x,y,s])=>cross(x,y,s,lemon))
oval(171,18,10,10,lemon);oval(175,15,9,9,'#432863')
b(163,19,1,3,cream);b(165,24,2,1,cream);cross(176,14,2,cream)
for(let i=0;i<12;i++){
 let x=148+rand(152),y=36+rand(47)
 b(x,y,14+rand(15),1,'#e8869b66')
 if(i%2==0){b(x+4,y-1,13,1,'#ed8c9955');b(x+8,y-2,6,1,'#f89d9944')}
}
for(let x=0;x<302;){
 let width=5+rand(13),h=5+rand(22)+(x>149?rand(24):0)
 if(x<155)h=4+rand(12)
 const y=112-h
 b(x,y,width,h,'#743665');b(x+1,y+1,width-2,1,'#ae5276')
 if(rand(3)==1)b(x+2,y-4,2,5,'#743665')
 for(let j=2;j<width-1;j+=3)
  for(let k=4;k<h-2;k+=5)if(rand(2))b(x+j,y+k,1,2,rand(3)?'#c5617a':'#ffb673')
 x+=width+1
}
// dusky inset behind the shop name
let dim=ctx.createLinearGradient(0,29,0,110)
dim.addColorStop(0,'#321e5700');dim.addColorStop(1,'#331944')
for(let x=0;x<179;x++){
 ctx.globalAlpha=x<=145?1:(179-x)/34;b(x,30,1,82,dim)
}
ctx.globalAlpha=1
// chimneys, peaked roofs and lit windows
function house(x,y,w,roof){
 b(x,y,w,112-y,plum);b(x+1,y,w-2,112-y,'#643458')
 b(x+w-5,y-10,3,10,ink);b(x+w-6,y-11,5,2,ink)
 for(let j=0;j<=w/2;j++){
  let rise=Math.round(j*roof/(w/2))
  b(x+j,y-rise,1,rise+1,ink);b(x+w-j,y-rise,1,rise+1,ink)
  dot(x+j,y-rise,'#b3627e');dot(x+w-j,y-rise,'#8e4970')
 }
 b(x-1,y+1,w+3,2,ink)
 for(let j=3;j<w-4;j+=7)for(let i=y+5;i<109;i+=10){
  b(x+j-1,i-1,6,8,ink)
  b(x+j,i,4,6,rand(4)?'#ea8864':'#743863')
  b(x+j,i,2,3,'#ffcd73');b(x+j+2,i,1,6,plum);b(x+j,i+2,4,1,plum)
 }
}
house(-12,90,24,16);house(146,96,19,12);house(162,83,26,17)
house(185,105,18,6);house(229,95,23,14);house(250,77,27,17);house(274,68,31,15);b(273,73,27,24,'#93456766')
// warm pool of light
let halo=ctx.createRadialGradient(210,58,10,210,58,53)
halo.addColorStop(0,'#ffb355d9');halo.addColorStop(.45,'#ffb15782');halo.addColorStop(1,'#ff966500')
b(158,0,106,111,halo)
for(const [x,y] of [[178,54],[190,78],[197,90],[240,45],[240,76],[222,89],[226,26],[195,28]]){
 cross(x,y,1,lemon)
}
// cast iron lamp post and hand-bent bracket
b(251,12,9,100,ink);b(252,13,5,99,'#563053');b(252,13,2,99,'#b95764');b(252,24,1,55,blush)
b(249,93,13,19,ink);b(250,96,3,16,'#85405d')
function collar(x,y,w){
 b(x,y,w,5,ink);b(x+1,y+1,w-2,2,'#86415c');b(x+1,y+1,Math.ceil(w/3),2,'#efa273')
}
;[16,39,86,99,107].forEach((y,i)=>collar(i>=3?246:248,y,i>=3?19:15))
oval(255,10,5,5,ink);oval(254,9,3,3,berry);b(252,8,2,2,blush);b(254,1,3,5,ink)
path(ink,4,197,16,195,13,195,10,198,7,203,7,211,13,217,15,254,15)
path(ink,3,228,16,234,25,242,33,251,35)
path(ink,2,241,33,239,28,240,23,244,21,247,22,248,25,246,27,244,27,244,25)
path(berry,1,198,17,196,14,196,11,199,8,202,8,210,14,216,16,248,16)
path(coral,1,230,19,235,25,242,32,250,34)
path(ink,2,210,16,210,27)
oval(211,26,4,4,ink);oval(211,26,2,2,'#e58467')
// enamel lantern, paneled brass frame and glowing café emblem
for(let i=0;i<10;i++){
 let w=5+2*i
 b(211-w,29+i,2*w+1,1,ink)
 b(213-w,29+i,2*w-3,1,i<4?'#ab4052':'#cb4b4f')
 b(214-w,29+i,Math.max(2,i),1,coral)
 b(210,29+i,2,1,berry)
 b(209+w-i,29+i,i,1,berry)
}
path(gold,1,207,31,193,38)
b(185,38,53,6,ink);b(186,39,50,2,berry);b(187,39,32,1,blush)
for(let j=0;j<33;j++){
 let w=23-Math.floor(j/6)
 b(211-w,44+j,2*w+1,1,ink)
 b(213-w,44+j,2*w-3,1,j<3?'#f49753':j>28?'#ffb952':lemon)
 b(213-w,44+j,3,1,gold);b(207+w,44+j,3,1,'#f18d4e')
}
oval(211,61,15,14,cream)
path(ink,2,194,43,198,77);path(ink,2,226,43,223,77)
// heart-shaped curls of steam and a cup
path(coral,2,209,55,205,51,205,49,207,47,209,47,211,49,213,47,215,47,217,49,217,51,212,55)
b(216,58,5,7,plum);b(220,59,2,5,plum);b(217,60,3,3,cream)
b(201,57,16,8,plum);b(202,65,14,2,plum);b(204,67,10,1,plum);b(203,59,1,4,coral);b(202,58,13,1,berry)
b(199,69,22,2,plum);b(201,71,18,1,coral)
b(190,76,43,5,ink);b(192,77,39,2,berry);b(192,77,17,1,blush)
for(let j=0;j<6;j++){
 let w=17-2*j
 b(211-w,81+j,2*w+1,1,ink);b(213-w,81+j,w-3,1,'#833756')
}
b(208,86,7,3,ink);b(210,89,3,2,ink)
// shop wall and a little black cat
b(262,98,38,14,ink);b(263,99,37,2,berry);b(263,99,37,1,blush)
b(265,104,35,8,'#572b51')
for(let j=0;j<3;j++)for(let k=0;k<4;k++)b(266+k*11-(j%2)*5,104+j*4,10,3,'#7f3955')
path(ink,3,281,93,286,94,292,92,294,88,294,83,292,81,289,81)
oval(279,90,7,8,ink);path('#b86575',1,267,77,267,72,269,72,272,75,278,75,282,72,284,72,284,80)
rows(268,73,[
 'ii............ii','iii..........iii','ihii........iihi','ihhiiiiiiiiiihhi','iiiiiiiiiiiiiiii','iiiiiiiiiiiiiiii','iiiyyiiiiyyiiiii','iiiyyiiiiyyiiiii','iiiiiiihiiiiiiii','iiiiiiiiiiiiiiii','..iiiiiiiiiiii..','...rrrrrrrrrr...','....iiiiyiii....'
],{i:ink,h:coral,y:lemon,r:coral})
b(268,82,1,2,blush);b(266,81,3,1,blush);b(283,81,3,1,blush);b(271,96,4,2,cream);b(278,96,4,2,cream)
path('#593253',1,279,88,280,91,280,94)
b(0,110,300,2,ink)
// Four individual illustrations. The same porcelain shapes recur on the shelf.
const cocoa='#713741',caramel='#b85e45',latte='#d88153',teal='#318782',mint='#6fc6ac',pale='#b8dfb1'
function saucer(id,tint,tint2){
 canvas(id)
 oval(20,31,16,2,'#edbb89')
 oval(19,29,16,3,plum);oval(19,28,15,3,tint)
 oval(19,28,13,2,tint2);b(9,30,8,1,light)
 cross(3,16,1,gold);cross(34,8,2,latte)
}
function steam(x,y){
 path('#d59873',1,x,y,x-2,y-3,x+1,y-7,x,y-9)
 path('#f6c594',1,x+4,y,x+3,y-3,x+5,y-5)
}
function bowl(y,w,height,base,shade,edge){
 let x=17
 oval(x+w+1,y+5,5,5,plum);oval(x+w+1,y+5,4,4,base);oval(x+w+1,y+5,3,3,plum)
 oval(x+w+1,y+5,2,2,'#fff0d1')
 b(x-6,y+height,13,2,plum);b(x-5,y+height,11,1,edge)
 for(let t=0;t<height;t++){
  let r=w-Math.round((w-7)*Math.pow(t/(height-1),2.75))
  b(x-r,y+t,r*2+1,1,plum)
  b(x-r+1,y+t,r*2-1,1,t>height-3?shade:base)
  b(x+r-4,y+t,4,1,shade);b(x+r-1,y+t,1,1,edge)
  if(t>2&&t<height-3)b(x-r+2,y+t,2,1,light)
 }
 oval(x,y,w,3,plum);oval(x,y,w-1,2,light)
 oval(x,y+1,w-2,1,cocoa)
}
saucer('latte',coral,cream)
steam(15,10);bowl(13,12,14,coral,berry,blush)
oval(17,13,9,2,caramel)
rows(11,11,['..www...www..','.w...www...w.','..www.w.www..','....wwwww....','......w......'],{w:cream})
b(14,19,1,5,blush);b(18,19,1,5,blush);b(22,19,1,4,blush)
oval(31,27,3,2,cocoa);path(latte,1,29,26,30,27,33,28)

saucer('mocha',teal,mint)
b(10,27,17,2,plum);b(11,27,15,1,light)
for(let i=0;i<=16;i++){
 let w=10-Math.floor(i/4)
 b(18-w,11+i,w*2+1,1,plum)
 b(19-w,11+i,w*2-1,1,mint)
 b(20-w,11+i,w*2-3,1,i<6?cocoa:i<8?cream:i<13?caramel:cocoa)
 b(20-w,11+i,1,1,light)
}
b(9,11,19,1,light)
path(cocoa,3,24,10,29,1);path(caramel,1,26,9,30,2)
for(const [x,y,w,h] of [[18,10,10,3],[17,7,7,3],[18,4,4,2]]){
 oval(x,y,w,h,cocoa);oval(x,y,w-1,h-1,light);b(x,y+1,w,1,'#edb57c')
}
b(16,1,2,2,cocoa);b(16,2,1,2,light)
for(let i=0;i<6;i++)dot(12+rand(12),8+rand(4),cocoa)
cross(33,21,1,teal)

saucer('tea',teal,pale)
steam(11,12);bowl(16,12,11,mint,teal,pale)
oval(17,16,10,2,latte);b(9,15,7,1,gold)
oval(23,12,6,6,cocoa);oval(23,12,5,5,gold);oval(23,12,4,4,light);oval(23,12,3,3,gold)
path(light,1,23,9,23,15);path(light,1,20,12,26,12)
b(17,17,1,4,plum);b(15,20,5,5,plum);b(16,21,3,3,cream)
path(teal,1,3,29,9,30,12,27)
oval(5,26,2,2,teal);oval(9,25,2,3,teal);path(pale,1,5,26,7,28)
oval(4,29,3,1,mint);path(teal,1,1,29,6,29)

saucer('cocoa',coral,blush)
bowl(12,10,15,'#7f5490','#4c396d','#b87bac')
oval(17,12,8,2,cocoa)
path(cocoa,3,13,9,10,2);path(latte,1,13,8,11,2)
rows(10,6,[
 '.....cccccc....','..cc.cwwwwc....','.cwwccwwwwcccc.','cwwwwcbbbccwwwc','cwwwwcbbbccwwwc','.cbbc.ccc.cwwwc','..cc......cbbbc','...........ccc.'
],{c:cocoa,w:light,b:'#fac195'})
rows(14,17,['.yy.yy.','yyyyyyy','yyyyyyy','.yyyyy.','..yyy..','...y...'],{y:lemon})
b(25,25,8,5,plum);b(26,25,3,4,caramel);b(30,25,3,4,caramel);b(26,25,3,1,blush);b(30,25,3,1,blush)

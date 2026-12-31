// One seeded pass keeps the painted details stable across language and route changes.
function paintHarbor() {
  let seed=2836;
  const r=()=>((seed=seed*16807%2147483647)-1)/2147483646;
  const int=n=>Math.floor(n*r());
  const choose=arr=>arr[int(arr.length)];
  function paint(id,count,draw) {
    let out='';
    for(let i=0;i<count;++i) out+=draw(i);
    document.getElementById(id).insertAdjacentHTML('beforeend',out);
  }
  const dot=(x,y,rad,opacity=1,fill='inherit')=>'<circle cx="'+x+'" cy="'+y+'" r="'+rad+'" fill="'+fill+'" opacity="'+opacity+'"/>';
  const spark=(x,y,s,fill)=>'<use href="#spark" transform="translate('+x+' '+y+') scale('+s+')" fill="'+fill+'"/>';
  const stroke=(x,y,w,h,color,a)=>'<path d="M'+x+' '+y+'q'+w/2+' '+(-h/2)+' '+w+' 0q'+(-w/2)+' '+2*h+' '+(-w)+' 0" fill="'+color+'" opacity="'+a+'"/>';
  paint('stars',185,()=>{
    const x=int(1280),y=int(205);
    if((x<600&&y<145) || (x-790)**2+(y-114)**2<73**2) return '';
    return r()<.07?spark(x,y,.25+r()*.35,'#fff5c9'):dot(x,y,.5+r()*1.1,.35+r()*.6);
  });
  paint('stars',1,()=>'<g id="sparkles">'+Array.from({length:64},()=>dot(int(1280),int(176),.55+r(),.6)).join('')+'</g>');
  paint('foothills',230,()=>{
    const x=int(1280), y=x<700? 272-(700-x)*.085 : 271-(x-700)*.11;
    return '<use href="#spruce" transform="translate('+x+' '+(y+6)+') scale('+(r()*.21+.12)+')"/>';
  });
  paint('shoreLights',164,()=>{
    const x=int(1280),y=273-int(6)-Math.abs(x-714)*.031;
    return dot(x,y,.5+r()*1.2,r()*.6+.3,choose(['#ffe699','#fe7850','#ffc671']));
  });
  paint('ripples',320,()=>{
    const y=int(460)+285;
    return stroke(int(1420)-140,y,12+int(y*.17),1+r()*2.4,choose(['#60a4b0','#96d8c9','#0d1c3e','#1c4674']),.04+r()*.27);
  });
  paint('reflections',96,i=>{
    const f=i/96;
    const y=287+257*f*f;
    const w=int((.6+f)*90)+12;
    return stroke(790+(r()-.5)*(140+152*f)-w/2,y,w,1.25+r()*3,choose(['#ffe99d','#fad586','#f4b377','#ffd074']),(.4+r()*.6)*(1-f)**1.35);
  });
  for(const [x,depth] of [[98,107],[148,115],[268,84],[343,65],[406,78],[487,72],[583,53],[996,67],[1064,60],[1130,138],[1227,71]]) {
    paint('reflections',24,i=>stroke(x+(r()-.5)*39-9,293+depth*i/24,5+int(28),1.8+r()*2,choose(['#f9984c','#fed063','#e57265']),(.2+r()*.6)*(1-i/24)));
  }
  paint('reflections',16,i=>stroke(1062+int(145),484+7*i,17+int(46),3,choose(['#ffd378','#cf7a57']),.8*(1-i/16)));
  paint('foliage',115,i=>{
    const x=i%2? int(287) :1280-int(287);
    const y=583+Math.min(157,Math.min(x,1280-x)*.69)+int(98);
    return '<use href="#leaf" transform="translate('+x+' '+y+') rotate('+(-63+int(128))+') scale('+(.66+r()*.89)+')" fill="'+choose(['#0d3145','#16465b','#26706b','#0c243b','#143450'])+'"/>';
  });
  paint('foliage',1,()=>'<path fill="#0b2036" d="M0 594Q87 627 272 728L916 746Q1191 677 1280 592V820H0Z"/>');
  paint('foliage',115,i=>{
    const x=i%2? int(171) :1280-int(175);
    const y=642+Math.min(144,Math.min(x,1280-x)*.7)+int(71);
    return '<use href="#leaf" transform="translate('+x+' '+y+') rotate('+(-83+int(166))+') scale('+(1.3+r()*.8)+')" fill="'+choose(['#08162c','#10203c','#0c2538'])+'"/>';
  });
  paint('fireflies',36,i=>{
    const x=i%2? int(241) :1280-int(228), y=545+int(134);
    return dot(x,y,10+r()*5,.45,'url(#warm)')+dot(x,y,.85+r()*1.35,.95,'#fff8a8');
  });
  paint('mobileRipples',425,()=>{
    return stroke(int(1420)-140,708+int(1050),18+int(130),2+r()*4,choose(['#60a4b0','#96d8c9','#0d1c3e','#1c4674']),.07+r()*.25);
  });
  const ctx=document.getElementById('grain').getContext('2d');
  const paper=ctx.createImageData(1280,820);
  for(let i=0;i<paper.data.length;i+=4) {
    const tone=int(255);
    paper.data[i]=paper.data[i+1]=paper.data[i+2]=tone;
    paper.data[i+3]=176;
  }
  ctx.putImageData(paper,0,0);
}
paintHarbor();

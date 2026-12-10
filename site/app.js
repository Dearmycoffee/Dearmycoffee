/* SaI 방 조립: layers.json(그림 위치·클릭 다각형) + site.json(물건이 하는 일·문구) + cases.json(노트).
   벽 4면 고정 시점, 버튼·키보드·스와이프로 이동, 불 스위치로 커피(jazz) ↔ UX 모드 전환. */
{
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ask=(v,t)=>v?esc(v):`<span class="ask">${esc(t)}</span>`;
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const MODES={jazz:{name:'커피',lamp:'불 끄기'},ux:{name:'UX',lamp:'불 켜기'}};
let W=1536,H=1024;
const body=document.body, track=$('#track'), tip=$('#tip');
let L,S,walls=[],at=0,mode='jazz',lastFocus=null;

Promise.all([fetch('data/layers.json').then(r=>r.json()),fetch('data/site.json').then(r=>r.json()),Note.ready]).then(([layers,site])=>{
 L=layers;S=site;walls=S.walls;[W,H]=L.size;build();fromHash();layout();
 Promise.all($$('.set.is-on img').map(i=>i.decode?i.decode().catch(()=>0):0)).then(()=>$('#loading').classList.add('is-done'));
});

function itemInfo(m,wall,key){return S.items[m]?.['*']?.[key]||S.items.both['*'][key]||{label:key}}
function build(){
 track.innerHTML=walls.map(w=>`<section class="wall" data-wall="${w.id}" aria-label="${esc(w.name)}"><div class="scroller"><div class="sizer"><div class="canvas">
  ${['jazz','ux'].map(m=>layerSet(m,w.id)).join('')}</div></div></div></section>`).join('');
 $('#dots').innerHTML=walls.map((w,i)=>`<button type="button" data-go="${i}">${esc(w.name)}</button>`).join('');
 track.addEventListener('pointerover',e=>{const h=e.target.closest('.hit');if(h)hot(h,true,e)});
 track.addEventListener('pointerout',e=>{const h=e.target.closest('.hit');if(h)hot(h,false)});
 track.addEventListener('focusin',e=>{const h=e.target.closest('.hit');if(h)hot(h,true)});
 track.addEventListener('focusout',e=>{const h=e.target.closest('.hit');if(h)hot(h,false)});
 track.addEventListener('click',e=>{const h=e.target.closest('.hit');if(h){e.preventDefault();act(h)}});
 track.addEventListener('keydown',e=>{const h=e.target.closest('.hit');if(h&&(e.key==='Enter'||e.key===' ')){e.preventDefault();act(h)}});
 $('#dots').addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(b)go(+b.dataset.go)});
 $$('.arrow').forEach(b=>b.addEventListener('click',()=>go(at+ +b.dataset.step)));
 $('#lampBtn').addEventListener('click',()=>setMode(mode==='jazz'?'ux':'jazz'));
 $('#listBtn').addEventListener('click',openList);
 setMode('jazz',true);
}
function layerSet(m,wall){
 const view=walls.find(w=>w.id===wall).view, items=L.views[m]?.[view]||{};
 const keys=Object.keys(items);
 const img=k=>{const it=items[k],[x,y,w,h]=it.box,src=`assets/room/${m}/${view}_${k}.webp`;
  return `<img class="layer${items[k].anim?' '+items[k].anim:''}" data-key="${k}" src="${src}" alt="" width="${w}" height="${h}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px" decoding="async">`};
 const hits=keys.filter(k=>!items[k].anim).map(k=>{const info=itemInfo(m,wall,k);
  return `<a class="hit" role="button" tabindex="-1" data-key="${k}" data-mode="${m}" data-wall="${wall}" aria-label="${esc(info.label)}">${items[k].poly.map(p=>`<polygon points="${p.map(q=>q.join(',')).join(' ')}"/>`).join('')}</a>`}).join('');
 return `<div class="set" data-mode="${m}"><img src="assets/room/${m}/${view}_base.webp" alt="" width="${W}" height="${H}" style="left:0;top:0;width:${W}px;height:${H}px">${m==='jazz'?fx(view):''}${keys.map(img).join('')}${m==='jazz'?beans(view):''}${clock(view)}${ttags(m,wall,items)}
  <svg viewBox="0 0 ${W} ${H}" aria-label="${esc(walls.find(w=>w.id===wall).name)} 물건">${hits}</svg></div>`;
}
function fx(view){const im=n=>`<img class="fx fx-${n}" src="assets/room/jazz/${view}_${n}.webp" alt="" width="${W}" height="${H}" style="left:0;top:0;width:${W}px;height:${H}px" decoding="async">`;return im('light')+im('hatch')}
/* 툴 이름표: 글자는 화면에서 또렷하게 (렌더 속 이름표 위에 겹친다) */
const TOOLN=['Rhino','Creo','Blender','Figma','3D Print','AI'];
function ttags(m,wall,items){return TOOLN.map((n,i)=>{const it=items['tool_'+(i+1)];if(!it)return'';const [x,y,w,h]=it.box;
 return `<span class="ttag" data-for="tool_${i+1}" style="left:${x+w/2}px;top:${y+h-17}px">${n}</span>`}).join('')}
function beans(view){const t=L.tubes?.[view];if(!t)return'';const x0=Math.min(...t.map(r=>r[0]))-4,y0=Math.min(...t.map(r=>r[1]))-4,x1=Math.max(...t.map(r=>r[2]))+4,y1=Math.max(...t.map(r=>r[3]))+4;
 return `<canvas class="beans" data-tubes='${JSON.stringify(t.map(r=>[r[0]-x0,r[1]-y0,r[2]-x0,r[3]-y0]))}' style="left:${x0}px;top:${y0}px;width:${x1-x0}px;height:${y1-y0}px" aria-hidden="true"></canvas>`}
function clock(view){const c=L.clock?.[view];if(!c)return'';const [x,y,rx,dy,R]=c,r=R||rx,pad=r*1.2;
 /* 옆벽 시계는 비스듬히 보이므로 바늘판을 같은 각도로 눌러 붙인다 */
 const mtx=`matrix(${rx/r},${dy/r},0,1,${x-x*rx/r},${-x*dy/r})`;
 return `<svg class="clock" viewBox="${x-pad} ${y-pad} ${2*pad} ${2*pad}" style="left:${x-pad}px;top:${y-pad}px;width:${2*pad}px;height:${2*pad}px" aria-hidden="true"><g transform="${mtx}">
  <line class="h" x1="${x}" y1="${y+r*.08}" x2="${x}" y2="${y-r*.45}"/><line class="m" x1="${x}" y1="${y+r*.1}" x2="${x}" y2="${y-r*.7}"/><line class="s" x1="${x}" y1="${y+r*.18}" x2="${x}" y2="${y-r*.78}"/><circle cx="${x}" cy="${y}" r="${r*.06}"/></g></svg>`}
function hot(h,on){
 const set=h.closest('.set'),img=set.querySelector(`img.layer[data-key="${h.dataset.key}"]`);
 img&&img.classList.toggle('is-hot',on);set.querySelector(`.ttag[data-for="${h.dataset.key}"]`)?.style.setProperty('transform',on?'translate(-50%,-8px)':'');
 if(!on){tip.classList.remove('is-on');return}
 const d=tipData(h.dataset.mode,h.dataset.wall,h.dataset.key,itemInfo(h.dataset.mode,h.dataset.wall,h.dataset.key));
 $('#tipK').textContent=d.k;$('#tipT').textContent=d.t;$('#tipS').textContent=d.s||'';$('#tipA').textContent=d.a||'';
 const r=(img||h).getBoundingClientRect();
 tip.hidden=false;tip.style.left=Math.max(140,Math.min(innerWidth-140,r.left+r.width/2))+'px';tip.style.top=Math.max(150,r.top)+'px';
 requestAnimationFrame(()=>tip.classList.add('is-on'));
}
function tipData(m,wall,key,info){
 if(info.case){const c=Note.list().find(x=>x.id===info.case)||{};return{k:`사례 ${c.no||''}`,t:c.title||info.label,s:c.category,a:'눌러서 노트 펼치기'}}
 if(info.photo!=null){const p=(S.photos[m]||[])[info.photo]||{};return{k:'사진벽 · 경험',t:p.place||info.label,s:p.year||'',a:p.case?'눌러서 노트 펼치기':'눌러서 보기'}}
 if(info.card==='cert'){const c=S.certs[info.index]||{};return{k:'자격',t:c.name||info.label,s:c.year,a:c.case?'눌러서 노트 펼치기':'눌러서 보기'}}
 if(info.card==='tool'){const t=(S.tools[m]||[])[info.index]||{};return{k:'쓰는 툴',t:t.name||info.label,s:t.level}}
 if(info.card==='skill'){const s=S.skills[info.index]||{};return{k:'역량',t:s.name||info.label,a:s.case?'눌러서 노트 펼치기':'눌러서 보기'}}
 if(info.card==='intro')return{k:'문에 붙은 메모',t:S.intro.title||'소개',a:'눌러서 읽기'}
 if(info.action==='out')return{k:'현관문',t:'밖으로 나가기',a:'눌러서 문 열고 다시 들어오기'}
 if(info.action==='list')return{k:'문 옆 안내도',t:'프로젝트 목록',a:'눌러서 전체 보기'}
 if(info.action==='mode')return{k:'전등 스위치',t:mode==='jazz'?'불 끄기':'불 켜기',s:mode==='jazz'?'UX 작업으로':'커피 작업으로'}
 return{k:'',t:info.label}
}
/* 크기: 데스크톱은 벽 한 면이 다 보이게, 세로 모바일은 높이에 맞추고 가로로 둘러본다 */
let sc=1;
function layout(){
 const st=$('#stage'),vw=st.clientWidth,vh=st.clientHeight,portrait=vw<760&&vh>vw;
 sc=portrait?Math.max(vh/H,vw/W):Math.min(vw/W,vh/H);
 $$('.wall').forEach((wEl,i)=>{
  const cv=wEl.querySelector('.canvas');cv.style.setProperty('--s',sc);cv.style.width=W+'px';cv.style.height=H+'px';
  const sz=wEl.querySelector('.sizer');sz.style.width=W*sc+'px';sz.style.height=H*sc+'px';
  const scr=wEl.querySelector('.scroller');scr.classList.toggle('is-wide',W*sc>vw+1);
  if(W*sc>vw+1)scr.scrollLeft=walls[i].focus*sc-vw/2;
 });
}
addEventListener('resize',()=>{clearTimeout(layout.t);layout.t=setTimeout(layout,120)});

function go(i,quiet){
 at=(i+walls.length)%walls.length;
 track.style.setProperty('--at',at);
 $$('.wall').forEach((w,j)=>{const on=j===at;w.classList.toggle('is-at',on);w.inert=!on;w.setAttribute('aria-hidden',!on)});
 $$('#dots button').forEach((b,j)=>b.setAttribute('aria-current',j===at));
 $('#wallName').textContent=walls[at].name;
 refreshTabs();tip.classList.remove('is-on');plate();near(null);
 if(!quiet&&location.hash.slice(1)!==walls[at].id)history.replaceState(null,'','#'+walls[at].id);
}
const EN={work:'Project',photo:'Abroad',tool:'Tools',entry:'Hello'};
function plate(){const p=$('#plate');p.classList.add('is-swap');setTimeout(()=>{$('#plateN').textContent=String(at+1).padStart(2,'0');$('#plateT').textContent=walls[at].name;$('#plateE').textContent=EN[walls[at].id]||'';p.classList.remove('is-swap')},reduce?0:220)}
function refreshTabs(){$$('.hit').forEach(h=>{h.setAttribute('tabindex',h.dataset.mode===mode&&h.dataset.wall===walls[at]?.id?'0':'-1')})}
function fromHash(){const i=walls.findIndex(w=>w.id===location.hash.slice(1));go(i<0?0:i,true)}
addEventListener('hashchange',fromHash);

function setMode(m,first){
 mode=m;body.dataset.mode=m;Sound.mode(m);
 const cur=$$('.wall.is-at .set').find(s=>s.dataset.mode===m);
 if(!first&&!reduce&&cur&&!cur.classList.contains('is-on')){
  cur.classList.add('is-entering');void cur.offsetWidth;cur.classList.add('go');
  setTimeout(()=>{$$('.set').forEach(s=>s.classList.toggle('is-on',s.dataset.mode===m));cur.classList.remove('is-entering','go')},980);
 }else $$('.set').forEach(s=>s.classList.toggle('is-on',s.dataset.mode===m));
 $('#modeName').textContent=MODES[m].name;$('#lampText').textContent=MODES[m].lamp;
 $('#lampBtn').setAttribute('aria-pressed',m==='jazz');
 refreshTabs();
}

/* 빈 벽을 누르면 그 자리로 다가가고, 다시 누르거나 뒤로·Esc로 물러난다 */
const NEAR=1.7;
function near(e){
 const wEl=$('.wall.is-at');if(!wEl)return;const c=wEl.querySelector('.canvas');
 if(!e||wEl.classList.contains('is-near')){$$('.wall.is-near').forEach(w=>w.classList.remove('is-near'));body.classList.remove('is-near');return}
 const r=c.getBoundingClientRect(),st=$('#stage').getBoundingClientRect();
 const px=(e.clientX-r.left)/sc,py=(e.clientY-r.top)/sc;
 const hx=st.width/sc/(2*NEAR),hy=st.height/sc/(2*NEAR);
 const cl=(v,h,M)=>h*2>=M?M/2:Math.max(h,Math.min(M-h,v)),zx=cl(px,hx,W),zy=cl(py,hy,H);
 const cx=(st.left+st.width/2-r.left)/sc,cy=(st.top+st.height/2-r.top)/sc;
 c.style.setProperty('--nx',zx+'px');c.style.setProperty('--ny',zy+'px');c.style.setProperty('--cx',cx+'px');c.style.setProperty('--cy',cy+'px');
 wEl.classList.add('is-near');body.classList.add('is-near');tip.classList.remove('is-on');
}
track.addEventListener('click',e=>{if(e.target.closest('.hit')||body.classList.contains('is-reading'))return;if(e.target.closest('.wall.is-at'))near(e)});
$('#nearBack').addEventListener('click',()=>near(null));
addEventListener('keydown',e=>{if(e.key==='Escape'&&body.classList.contains('is-near')&&!$('.sheet.is-open')&&!$('#note').classList.contains('is-open'))near(null)});

/* 시계: 지금 시각, 초침은 한 칸씩 똑딱 */
(function tickClock(){const d=new Date(),s=d.getSeconds(),m=d.getMinutes()+s/60,h=d.getHours()%12+m/60;
 $$('svg.clock').forEach(c=>{const v=c.viewBox.baseVal,x=v.x+v.width/2,y=v.y+v.height/2;/* 회전은 g 안의 원래 좌표 기준 */
  c.querySelector('.h').setAttribute('transform',`rotate(${h*30} ${x} ${y})`);c.querySelector('.m').setAttribute('transform',`rotate(${m*6} ${x} ${y})`);
  c.querySelector('.s').setAttribute('transform',`rotate(${s*6} ${x} ${y})`)});
 setTimeout(tickClock,1000-d.getMilliseconds())})();

/* 로스터 관 속 원두: 뜨거운 바람에 떠올라 가운데로 솟고 가장자리로 떨어진다 (커피 모드, 보이는 벽만) */
(()=>{if(reduce)return;const K=3,rnd=Math.random;let cvs=[];
 const setup=()=>{cvs=$$('canvas.beans').map(c=>{const t=JSON.parse(c.dataset.tubes),w=parseFloat(c.style.width),h=parseFloat(c.style.height);
  c.width=w*K;c.height=h*K;return{c,ctx:c.getContext('2d'),t,bs:t.map(()=>Array.from({length:14},()=>({a:rnd()*6.28,s:.9+rnd()*.5,r:.75+rnd()*.25,j:rnd()*6.28,rot:rnd()*6.28})))}})};
 (function loop(now){requestAnimationFrame(loop);if(mode!=='jazz')return;if(!cvs.length){if($('canvas.beans'))setup();else return}
  for(const o of cvs){if(!o.c.closest('.wall.is-at')||!o.c.closest('.set.is-on'))continue;const {ctx,t}=o;ctx.setTransform(K,0,0,K,0,0);ctx.clearRect(0,0,o.c.width,o.c.height);
   t.forEach(([x0,y0,x1,y1],i)=>{const cx=(x0+x1)/2,hw=(x1-x0)/2,hh=(y1-y0)/2,cy=(y0+y1)/2,br=Math.max(1.8,hw*.42);
    ctx.save();ctx.beginPath();ctx.rect(x0,y0,x1-x0,y1-y0);ctx.clip();
    for(const b of o.bs[i]){b.a+=.028*b.s;b.rot+=.12*b.s;const u=Math.sin(b.a),v=Math.cos(b.a);
     const x=cx+u*hw*.62*b.r+Math.sin(now/170+b.j)*.4,y=cy+v*hh*.72*b.r*(v>0?1:.85)+Math.sin(now/230+b.j)*.6;
     ctx.save();ctx.translate(x,y);ctx.rotate(b.rot);ctx.fillStyle='#4a2a17';ctx.beginPath();ctx.ellipse(0,0,br,br*.72,0,0,6.283);ctx.fill();
     ctx.strokeStyle='rgba(240,200,150,.55)';ctx.lineWidth=.35;ctx.beginPath();ctx.moveTo(-br*.6,0);ctx.quadraticCurveTo(0,br*.2,br*.6,0);ctx.stroke();ctx.restore()}
    ctx.restore()})}})(0);
})();

/* 빛 속 먼지: 펜던트 아래 원뿔 안에서만 천천히 떠다닌다 (모션 줄이기면 끔) */
(()=>{
 const cv=$('#dust');if(!cv||reduce)return;const ctx=cv.getContext('2d');let w=0,h=0,ps=[];
 const size=()=>{const r=cv.getBoundingClientRect();w=cv.width=r.width*devicePixelRatio;h=cv.height=r.height*devicePixelRatio;
  ps=Array.from({length:70},()=>({x:Math.random(),y:Math.random(),r:.6+Math.random()*1.6,vx:(Math.random()-.5)*.00012,vy:-.00004-Math.random()*.00012,p:Math.random()*6.28}))};
 size();addEventListener('resize',size);
 (function tick(t){ctx.clearRect(0,0,w,h);
  const jazz=mode==='jazz',col=jazz?'255,236,200':'90,120,255';
  for(const d of ps){d.x+=d.vx+Math.sin(t/4000+d.p)*.00006;d.y+=d.vy;if(d.y<0){d.y=1;d.x=Math.random()}if(d.x<0)d.x=1;if(d.x>1)d.x=0;
   const beam=1-Math.min(1,Math.abs(d.x-.5)/(.12+d.y*.38));if(beam<=0)continue;
   ctx.globalAlpha=beam*(jazz?.55:.35)*(.5+.5*Math.sin(t/900+d.p*3));ctx.fillStyle=`rgb(${col})`;
   ctx.beginPath();ctx.arc(d.x*w,d.y*h,d.r*devicePixelRatio,0,6.283);ctx.fill()}
  requestAnimationFrame(tick)})(0);
})();

/* 현관 인트로: 문이 열리고 문 안으로 걸어 들어간다. 한 번 본 뒤에는(같은 탭) 건너뛴다 */
(()=>{
 const el=$('#intro');if(!el)return;
 let seen=false;try{seen=sessionStorage.getItem('sai-intro')==='1'}catch(e){}
 if(reduce||seen){el.remove();return}
 const sc_=$('#introScene'),door=$('#introDoor'),room=$('#introRoom');let M=null,k=1,done=false;
 fetch('data/intro.json').then(r=>r.json()).then(m=>{M=m;place()});
 function place(){if(!M)return;const [w,h]=M.size;const [x0,y0,x1,y1]=M.doorway,[dx,dy,dw,dh]=M.door;
  const portrait=innerHeight>innerWidth;k=portrait?innerWidth/((x1-x0)*3.3):Math.max(innerWidth/w,innerHeight/h);
  const cx=portrait?(x0+x1)/2+(x1-x0)*.55:w/2, cy=portrait?(y0+y1)/2+(y1-y0)*.05:h/2;
  sc_.style.width=w*k+'px';sc_.style.height=h*k+'px';sc_.style.marginLeft=-cx*k+'px';sc_.style.marginTop=-cy*k+'px';
  Object.assign(room.style,{left:x0*k+'px',top:y0*k+'px',width:(x1-x0)*k+'px',height:(y1-y0)*k+'px'});
  Object.assign(door.style,{left:dx*k+'px',top:dy*k+'px',width:dw*k+'px',height:dh*k+'px'});
  door.style.setProperty('--hx',M.hinge==='right'?'100%':'0%');door.style.setProperty('--swing',M.hinge==='right'?'-72deg':'72deg');
  sc_.style.setProperty('--ox',(x0+x1)/2*k+'px');sc_.style.setProperty('--oy',(y0+y1)/2*k+'px')}
 addEventListener('resize',place);
 function enter(){if(done||!M)return;done=true;try{sessionStorage.setItem('sai-intro','1')}catch(e){}
  el.classList.add('is-open');
  setTimeout(()=>{const [x0,y0,x1,y1]=M.doorway;const s=Math.max(innerWidth/((x1-x0)*k),innerHeight/((y1-y0)*k))*1.15;
   el.classList.add('is-in');sc_.style.transform=`scale(${s})`},850);
  setTimeout(()=>el.classList.add('is-gone'),2050);
  setTimeout(()=>el.remove(),2600)}
 function skip(){done=true;try{sessionStorage.setItem('sai-intro','1')}catch(e){}el.classList.add('is-gone');setTimeout(()=>el.remove(),500)}
 $('#introGo').addEventListener('click',enter);door.addEventListener('click',enter);$('#introSkip').addEventListener('click',skip);
 addEventListener('keydown',e=>{if(!document.body.contains(el))return;if(e.key==='Enter'||e.key===' '){e.preventDefault();enter()}if(e.key==='Escape')skip()},true);
 setTimeout(()=>$('#introGo')?.focus({preventScroll:true}),300);
})();

/* 소리: 기본은 꺼짐. 켜면 지금 모드의 음악, 모드를 바꾸면 2초 동안 바꿔 넘긴다 */
const Sound=(()=>{
 const tr={jazz:new Audio('assets/audio/jazz.mp3'),ux:new Audio('assets/audio/ux.mp3')},VOL=.55;
 for(const a of Object.values(tr)){a.loop=true;a.preload='none';a.volume=0}
 let on=false,cur='jazz',raf=0;
 function fade(){cancelAnimationFrame(raf);let t0=performance.now();const from=Object.fromEntries(Object.entries(tr).map(([k,a])=>[k,a.volume]));
  const step=now=>{const p=Math.min(1,(now-t0)/(reduce?1:2000));
   for(const [k,a] of Object.entries(tr)){const to=on&&k===cur?VOL:0;a.volume=Math.min(1,Math.max(0,from[k]+(to-from[k])*p));if(p===1&&to===0&&!a.paused)a.pause()}
   if(p<1)raf=requestAnimationFrame(step)};raf=requestAnimationFrame(step)}
 function play(){const a=tr[cur];if(on&&a.paused)a.play().catch(()=>{on=false;ui()})}
 function ui(){const b=$('#soundBtn');b.setAttribute('aria-pressed',on);$('#soundText').textContent=on?'소리 끄기':'소리 켜기'}
 $('#soundBtn').addEventListener('click',()=>{on=!on;ui();play();fade()});
 return{mode(m){cur=m;play();fade()}};
})();

/* 물건을 누르면 */
function act(h){
 const m=h.dataset.mode,wall=h.dataset.wall,key=h.dataset.key,info=itemInfo(m,wall,key);
 lastFocus=h;tip.classList.remove('is-on');
 if(info.action==='mode'){setMode(mode==='jazz'?'ux':'jazz');h.closest('.wall').querySelector(`.set.is-on .hit[data-key="${key}"]`)?.focus({preventScroll:true});return}
 if(info.action==='list')return openList();
 if(info.action==='out'){try{sessionStorage.removeItem('sai-intro')}catch(e){}body.classList.add('is-leaving');setTimeout(()=>{location.hash='entry';location.reload()},reduce?0:600);return}
 if(info.case)return openCase(info.case,'room',h);
 if(info.photo!=null){const ph=(S.photos[m]||[])[info.photo];if(ph?.case)return openCase(ph.case,'room',h)}
 if(info.card==='skill'&&S.skills[info.index]?.case)return openCase(S.skills[info.index].case,'room',h);
 if(info.card==='cert'&&S.certs[info.index]?.case)return openCase(S.certs[info.index].case,'room',h);
 openCard(m,info);
}
function zoomTo(h){
 const it=L.views[h.dataset.mode][walls.find(w=>w.id===h.dataset.wall).view][h.dataset.key],[x,y,w,hh]=it.box,c=h.closest('.canvas');
 c.style.setProperty('--zx',x+w/2+'px');c.style.setProperty('--zy',y+hh/2+'px');
}
function openCase(id,from,h){
 if(h)zoomTo(h);body.classList.add('is-reading');
 Note.open(id,from);
}
document.addEventListener('note:close',()=>{body.classList.remove('is-reading');const f=lastFocus;setTimeout(()=>f&&f.focus({preventScroll:true}),200)});
$('#note').addEventListener('click',e=>{if(e.target.closest('[data-note-close]')||e.target.id==='note')Note.close()});

function openSheet(el){
 el.classList.add('is-open');el.setAttribute('aria-hidden','false');
 setTimeout(()=>el.querySelector('.x').focus({preventScroll:true}),60);
}
function closeSheet(el){
 if(!el.classList.contains('is-open'))return;
 el.classList.remove('is-open');el.setAttribute('aria-hidden','true');
 const f=lastFocus;setTimeout(()=>f&&f.focus({preventScroll:true}),60);
}
$$('.sheet').forEach(s=>s.addEventListener('click',e=>{if(e.target===s||e.target.closest('[data-close]'))closeSheet(s)}));

function openCard(m,info){
 let k='',t='',b='';
 if(info.photo!=null){const p=(S.photos[m]||[])[info.photo]||{};
  k=m==='jazz'?'사진벽 · 커피':'사진벽 · UX';t=p.place||info.label;
  b=`<figure class="card-photo">${p.src?`<img src="${esc(p.src)}" alt="${esc(p.caption)}">`:'사진 자리 · 4:3<br>공개 확인 후 넣습니다'}</figure>
   <dl class="card-dl"><dt>연도</dt><dd>${ask(p.year,'연도')}</dd><dt>장소</dt><dd>${ask(p.place,'장소')}</dd></dl>
   <p class="card-text">${ask(p.caption,'한 경험을 한 묶음으로: 무엇을 했고 무엇이 남았는지')}</p>${S.photoView&&/케냐/.test(p.place||'')?`<blockquote class="card-belief"><span>산지를 보는 눈</span>${esc(S.photoView)}</blockquote>`:''}`}
 else if(info.card==='cert'){const c=S.certs[info.index]||{};k='도구벽 · 자격';t=c.name||info.label;
  b=`<dl class="card-dl"><dt>이름</dt><dd>${ask(c.name,'자격 이름')}</dd><dt>취득</dt><dd>${ask(c.year,'연도')}</dd></dl><p class="card-text">${ask(c.note,'이 자격으로 할 수 있게 된 일')}</p>`}
 else if(info.card==='skill'){const s=S.skills[info.index]||{};k='도구벽 · 역량';t=s.name||info.label;
  b=`<p class="card-text">${ask(s.text,'역량을 보여 주는 결과물이나 기록 한 가지')}</p>${s.taste?`<blockquote class="card-belief"><span>내 커피의 기준</span>${esc(s.taste)}</blockquote>`:''}`}
 else if(info.card==='tool'){const s=(S.tools[m]||[])[info.index]||{};k='도구벽 · 툴';t=s.name||info.label;
  b=`<dl class="card-dl"><dt>이름</dt><dd>${ask(s.name,'툴 이름')}</dd><dt>쓰는 정도</dt><dd>${ask(s.level,'무엇을 만들 때 쓰는지')}</dd></dl>`}
 else if(info.card==='intro'){const s=S.intro||{};k='입구 · 소개';t=s.title||'안녕하세요';
  b=`<p class="card-text">${ask(s.text,'소개 문장은 직접 씁니다')}</p>${s.belief?`<blockquote class="card-belief"><span>만들고 싶은 것</span>${esc(s.belief)}</blockquote>`:''}<p class="card-text" style="display:flex;gap:8px;flex-wrap:wrap"><button type="button" class="pill" data-list>프로젝트 목록 보기</button>${s.more?`<button type="button" class="pill" data-more="${esc(s.more)}">커피로 만난 사람들</button>`:''}</p>`}
 $('#cardBody').innerHTML=`<p class="card-kicker">${esc(k)}</p><h2 class="card-title" id="cardTitle">${esc(t)}</h2>${b}`;
 $('#cardBody').querySelector('[data-list]')?.addEventListener('click',()=>{closeSheet($('#card'));openList()});
 $('#cardBody').querySelector('[data-more]')?.addEventListener('click',e=>{const id=e.currentTarget.dataset.more;closeSheet($('#card'));setTimeout(()=>openCase(id,'card'),reduce?0:250)});
 openSheet($('#card'));
}

function openList(){
 lastFocus=document.activeElement;
 const cs=Note.list().filter(c=>c.kind!=='exp'),grp=m=>cs.filter(c=>(c.mode||'jazz')===m);
 $('#idxList').innerHTML=['jazz','ux'].map(m=>`<li><h3>${MODES[m].name}</h3><ol class="idx">${grp(m).map(c=>`<li><button type="button" data-case="${esc(c.id)}" data-cmode="${m}"><span class="n">${esc(c.no)}</span><span class="t">${esc(c.title)}</span><span class="c">${esc(c.category||'')}</span></button></li>`).join('')}</ol></li>`).join('');
 openSheet($('#index'));
}
$('#idxList').addEventListener('click',e=>{const b=e.target.closest('[data-case]');if(!b)return;
 const id=b.dataset.case,m=b.dataset.cmode;closeSheet($('#index'));
 if(m!==mode)setMode(m);go(walls.findIndex(w=>w.id==='work'));
 const h=$(`.wall.is-at .set.is-on .hit[data-key="${Object.entries(S.items[m]['*']).find(([,v])=>v.case===id)?.[0]}"]`);
 lastFocus=h||$('#listBtn');setTimeout(()=>openCase(id,'list',h),reduce?0:300);
});

/* 키보드: ←/→ 벽 이동, Esc 닫기 (노트가 열려 있으면 노트가 화살표를 먼저 가져간다) */
addEventListener('keydown',e=>{
 if(e.key==='Escape'){if($('#note').classList.contains('is-open'))return Note.close();for(const s of $$('.sheet.is-open'))closeSheet(s);return}
 if($('.sheet.is-open')||$('#note').classList.contains('is-open'))return;
 if(e.target.closest('input,textarea'))return;
 if(e.key==='ArrowRight')go(at+1);if(e.key==='ArrowLeft')go(at-1);
});

/* 스와이프: 벽이 화면보다 넓으면 먼저 가로로 둘러보고, 끝에 닿은 상태에서 더 밀면 다음 벽 */
let sw=null;
$('#stage').addEventListener('touchstart',e=>{if(e.touches.length!==1)return;const scr=$('.wall.is-at .scroller');
 sw={x:e.touches[0].clientX,y:e.touches[0].clientY,l:scr.scrollLeft<=2,r:scr.scrollLeft>=scr.scrollWidth-scr.clientWidth-2}},{passive:true});
$('#stage').addEventListener('touchend',e=>{if(!sw)return;const t=e.changedTouches[0],dx=t.clientX-sw.x,dy=t.clientY-sw.y;
 if(Math.abs(dx)>60&&Math.abs(dx)>Math.abs(dy)*1.5){if(dx<0&&sw.r)go(at+1);if(dx>0&&sw.l)go(at-1)}sw=null},{passive:true});
/* 트랙패드 가로 밀기 (벽이 화면 안에 다 보일 때) */
let wx=0,wt=0;
$('#stage').addEventListener('wheel',e=>{const scr=$('.wall.is-at .scroller');if(scr.scrollWidth>scr.clientWidth+1)return;
 if(Math.abs(e.deltaX)<Math.abs(e.deltaY))return;wx+=e.deltaX;clearTimeout(wt);wt=setTimeout(()=>wx=0,180);
 if(Math.abs(wx)>120&&!go.lock){go(at+Math.sign(wx));wx=0;go.lock=1;setTimeout(()=>go.lock=0,700)}},{passive:true});
}

/* SaI 방 조립: layers.json(그림 위치·클릭 다각형) + site.json(물건이 하는 일·문구) + cases.json(노트).
   벽 4면 고정 시점, 버튼·키보드·스와이프로 이동, 불 스위치로 커피(jazz) ↔ UX 모드 전환. */
{
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ask=(v,t)=>v?esc(v):`<span class="ask">${esc(t)}</span>`;
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const MODES={jazz:{name:'커피',lamp:'불 끄기'},ux:{name:'UX',lamp:'불 켜기'}};
const W=1600,H=1000;
const body=document.body, track=$('#track'), tip=$('#tip');
let L,S,walls=[],at=0,mode='jazz',lastFocus=null;

Promise.all([fetch('data/layers.json').then(r=>r.json()),fetch('data/site.json').then(r=>r.json()),Note.ready]).then(([layers,site])=>{
 L=layers;S=site;walls=S.walls;build();fromHash();layout();
 Promise.all($$('.set.is-on img').map(i=>i.decode?i.decode().catch(()=>0):0)).then(()=>$('#loading').classList.add('is-done'));
});

function itemInfo(m,wall,key){const it=S.items[m]?.[wall]?.[key]||S.items.both?.[wall]?.[key];return it||{label:key}}
function build(){
 track.innerHTML=walls.map(w=>`<section class="wall" data-wall="${w.id}" aria-label="${esc(w.name)}"><div class="scroller"><div class="sizer"><div class="canvas">
  ${['jazz','ux'].map(m=>layerSet(m,w.id)).join('')}</div></div></div></section>`).join('');
 $('#dots').innerHTML=walls.map((w,i)=>`<button type="button" data-go="${i}">${esc(w.name)}</button>`).join('');
 track.addEventListener('pointerover',e=>{const h=e.target.closest('.hit');if(h)hot(h,true,e)});
 track.addEventListener('pointerout',e=>{const h=e.target.closest('.hit');if(h)hot(h,false)});
 track.addEventListener('pointermove',e=>{if(!tip.hidden)placeTip(e.clientX,e.clientY)});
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
 const items=L[m]?.[wall]||{}, order=S.order?.[wall]||[];
 const keys=Object.keys(items).sort((a,b)=>(order.indexOf(a)+1||99)-(order.indexOf(b)+1||99));
 const img=k=>{const it=items[k],[x,y,w,h]=it.box,src=`assets/walls/${m}/${wall}_${k}${it.anim&&reduce?'_still':''}.webp`;
  return `<img class="layer" data-key="${k}" src="${src}" alt="" width="${w}" height="${h}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px" decoding="async">`};
 const hits=keys.filter(k=>!items[k].anim).map(k=>{const info=itemInfo(m,wall,k);
  return `<a class="hit" role="button" tabindex="-1" data-key="${k}" data-mode="${m}" data-wall="${wall}" aria-label="${esc(info.label)}">${items[k].poly.map(p=>`<polygon points="${p.map(q=>q.join(',')).join(' ')}"/>`).join('')}</a>`}).join('');
 return `<div class="set" data-mode="${m}"><img src="assets/walls/${m}/${wall}_base.webp" alt="" width="${W}" height="${H}" style="left:0;top:0;width:${W}px;height:${H}px">${keys.map(img).join('')}
  <svg viewBox="0 0 ${W} ${H}" aria-label="${esc(walls.find(w=>w.id===wall).name)} 물건">${hits}</svg></div>`;
}
function hot(h,on,e){
 const set=h.closest('.set'),img=set.querySelector(`img.layer[data-key="${h.dataset.key}"]`);
 img&&img.classList.toggle('is-hot',on);
 if(h.dataset.key==='roaster'){const b=set.querySelector('img[data-key="roaster_beans"]');b&&b.classList.toggle('is-hot',on)}
 const info=itemInfo(h.dataset.mode,h.dataset.wall,h.dataset.key);
 if(on){tip.textContent=tipText(h.dataset.mode,h.dataset.wall,h.dataset.key,info);tip.hidden=false;
  if(e&&e.clientX!=null)placeTip(e.clientX,e.clientY);else{const r=h.getBoundingClientRect();placeTip(r.left+r.width/2,r.top+8)}}
 else tip.hidden=true;
}
function tipText(m,wall,key,info){
 if(info.card==='tool'){const t=(S.tools[m]||[])[info.index]||{};return t.name||`${info.label} · 이름 입력 전`}
 if(info.card==='cert'){const c=S.certs[info.index]||{};return c.name||`${info.label} · 이름 입력 전`}
 if(info.photo!=null){const p=(S.photos[m]||[])[info.photo]||{};return [p.year,p.place].filter(Boolean).join(' · ')||`${info.label} · 연도·장소 입력 전`}
 if(info.action==='mode')return mode==='jazz'?'불 끄기 → UX':'불 켜기 → 커피';
 return info.label;
}
function placeTip(x,y){tip.style.left=Math.max(60,Math.min(innerWidth-60,x))+'px';tip.style.top=Math.max(70,y-14)+'px'}

/* 크기: 데스크톱은 벽 한 면이 다 보이게, 세로 모바일은 높이에 맞추고 가로로 둘러본다 */
let sc=1;
function layout(){
 const st=$('#stage'),vw=st.clientWidth,vh=st.clientHeight,portrait=vw<760&&vh>vw;
 sc=portrait?Math.max(vh/H,vw/W):Math.min(vw/W,vh/H);
 $$('.wall').forEach((wEl,i)=>{
  wEl.querySelector('.canvas').style.setProperty('--s',sc);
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
 refreshTabs();tip.hidden=true;
 if(!quiet&&location.hash.slice(1)!==walls[at].id)history.replaceState(null,'','#'+walls[at].id);
}
function refreshTabs(){$$('.hit').forEach(h=>{h.setAttribute('tabindex',h.dataset.mode===mode&&h.dataset.wall===walls[at]?.id?'0':'-1')})}
function fromHash(){const i=walls.findIndex(w=>w.id===location.hash.slice(1));go(i<0?0:i,true)}
addEventListener('hashchange',fromHash);

function setMode(m,first){
 mode=m;body.dataset.mode=m;Sound.mode(m);
 $$('.set').forEach(s=>s.classList.toggle('is-on',s.dataset.mode===m));
 $('#modeName').textContent=MODES[m].name;$('#lampText').textContent=MODES[m].lamp;
 $('#lampBtn').setAttribute('aria-pressed',m==='jazz');
 refreshTabs();
}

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
 lastFocus=h;tip.hidden=true;
 if(info.action==='mode'){setMode(mode==='jazz'?'ux':'jazz');h.closest('.wall').querySelector(`.set.is-on .hit[data-key="${key}"]`)?.focus({preventScroll:true});return}
 if(info.case)return openCase(info.case,'room',h);
 openCard(m,info);
}
function zoomTo(h){
 const it=L[h.dataset.mode][h.dataset.wall][h.dataset.key],[x,y,w,hh]=it.box,c=h.closest('.canvas');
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
   <p class="card-text">${ask(p.caption,'한 경험을 한 묶음으로: 무엇을 했고 무엇이 남았는지')}</p>`}
 else if(info.card==='cert'){const c=S.certs[info.index]||{};k='도구벽 · 자격';t=c.name||info.label;
  b=`<dl class="card-dl"><dt>이름</dt><dd>${ask(c.name,'자격 이름')}</dd><dt>취득</dt><dd>${ask(c.year,'연도')}</dd></dl><p class="card-text">${ask(c.note,'이 자격으로 할 수 있게 된 일')}</p>`}
 else if(info.card==='skill'){const s=S.skills[info.index]||{};k='도구벽 · 역량';t=s.name||info.label;
  b=`<p class="card-text">${ask(s.text,'역량을 보여 주는 결과물이나 기록 한 가지')}</p>`}
 else if(info.card==='tool'){const s=(S.tools[m]||[])[info.index]||{};k='도구벽 · 툴';t=s.name||info.label;
  b=`<dl class="card-dl"><dt>이름</dt><dd>${ask(s.name,'툴 이름')}</dd><dt>쓰는 정도</dt><dd>${ask(s.level,'무엇을 만들 때 쓰는지')}</dd></dl>`}
 else if(info.card==='intro'){const s=S.intro||{};k='입구 · 소개';t=s.title||'안녕하세요';
  b=`<p class="card-text">${ask(s.text,'소개 문장은 직접 씁니다')}</p><p class="card-text"><button type="button" class="pill" data-list>프로젝트 목록 보기</button></p>`}
 $('#cardBody').innerHTML=`<p class="card-kicker">${esc(k)}</p><h2 class="card-title" id="cardTitle">${esc(t)}</h2>${b}`;
 $('#cardBody').querySelector('[data-list]')?.addEventListener('click',()=>{closeSheet($('#card'));openList()});
 openSheet($('#card'));
}

function openList(){
 lastFocus=document.activeElement;
 const cs=Note.list(),grp=m=>cs.filter(c=>(c.mode||'jazz')===m);
 $('#idxList').innerHTML=['jazz','ux'].map(m=>`<li><h3>${MODES[m].name}</h3><ol class="idx">${grp(m).map(c=>`<li><button type="button" data-case="${esc(c.id)}" data-cmode="${m}"><span class="n">${esc(c.no)}</span><span class="t">${esc(c.title)}</span><span class="c">${esc(c.category||'')}</span></button></li>`).join('')}</ol></li>`).join('');
 openSheet($('#index'));
}
$('#idxList').addEventListener('click',e=>{const b=e.target.closest('[data-case]');if(!b)return;
 const id=b.dataset.case,m=b.dataset.cmode;closeSheet($('#index'));
 if(m!==mode)setMode(m);go(walls.findIndex(w=>w.id==='work'));
 const h=$(`.wall.is-at .set.is-on .hit[data-key="${Object.entries(S.items[m].work).find(([,v])=>v.case===id)?.[0]}"]`);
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

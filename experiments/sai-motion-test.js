/* SaI 테스트: ① 문틈 손 + 새 입장 연출  ② 벽 층별 시선 따라가기 + 숨쉬기
   기존 app.js 뒤에 붙여 실행하는 실험용 코드. 손 그림은 임시(SVG). */
(()=>{
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const lerp=(a,b,t)=>a+(b-a)*t,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const ptr={x:innerWidth/2,y:innerHeight/2,has:false};
addEventListener('pointermove',e=>{ptr.x=e.clientX;ptr.y=e.clientY;ptr.has=true},{passive:true});

/* ---------- 스타일 ---------- */
const st=document.createElement('style');st.textContent=`
.tx-dark{position:absolute;pointer-events:none;background:
 repeating-linear-gradient(45deg,rgba(26,17,16,.9) 0 2px,transparent 2px 7px),
 repeating-linear-gradient(-45deg,rgba(26,17,16,.55) 0 1.5px,transparent 1.5px 9px),#2a1d16;transition:opacity .4s}
.tx-hand{position:fixed;left:0;top:0;z-index:45;width:var(--hw);aspect-ratio:1;transform-origin:33% 67%;
 cursor:grab;touch-action:none;will-change:transform;filter:drop-shadow(10px 18px 14px rgba(26,17,16,.35))}
.tx-hand svg{display:block;width:100%;height:100%;overflow:visible}
.tx-hand .f{transform-box:fill-box;transform-origin:50% 100%;transition:transform .22s cubic-bezier(.3,0,.2,1)}
.tx-hand.grip .f{transform:scaleY(.42)}
.tx-hand.grip{cursor:grabbing}
.tx-hint{position:absolute;left:50%;top:max(20px,5vh);translate:-50% 0;font:700 22px/1.2 "Gaegu",cursive;color:#1A1110;
 background:rgba(247,239,221,.9);border:2px solid #1A1110;box-shadow:4px 4px 0 #732210;padding:6px 16px;opacity:0;transition:opacity .5s}
.tx-hint.on{opacity:1}
`;document.head.appendChild(st);

/* ---------- ① 현관 ---------- */
const intro=$('#intro');
if(intro){
 const scene=$('#introScene'),room=$('#introRoom');
 // 기존 클릭 연결을 떼어 내기 위해 문과 버튼을 복제해 바꿔 끼움
 const oldDoor=$('#introDoor'),door=oldDoor.cloneNode(true);oldDoor.replaceWith(door);
 const oldGo=$('#introGo'),go=oldGo.cloneNode(true);oldGo.replaceWith(go);
 const dark=document.createElement('div');dark.className='tx-dark';room.after(dark);
 const hint=document.createElement('p');hint.className='tx-hint';hint.textContent='손을 잡아 주세요';intro.appendChild(hint);

 const hand=document.createElement('div');hand.className='tx-hand';hand.setAttribute('role','button');hand.setAttribute('aria-label','내민 손 잡고 들어가기');hand.tabIndex=0;
 hand.innerHTML=`<svg viewBox="0 0 300 300" aria-hidden="true">
 <defs><pattern id="txh" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="7" fill="#1A1110"/></pattern>
 <linearGradient id="txfade" x1="1" y1="0" x2="0" y2="1"><stop offset=".35" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
 <mask id="txm"><rect x="-50" y="-50" width="400" height="400" fill="url(#txfade)"/></mask></defs>
 <g mask="url(#txm)" stroke="#1A1110" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
  <path d="M10 330 L70 330 L128 214 L92 196 Z" fill="#5c3b2a"/><path d="M10 330 L70 330 L128 214 L92 196 Z" fill="url(#txh)" stroke="none"/>
  <path d="M88 200 L132 222 L120 240 L80 222 Z" fill="#8a5a3c"/>
 </g>
 <g stroke="#1A1110" stroke-width="3" stroke-linejoin="round" fill="#EBCFA6">
  <g transform="rotate(-16 141 128)"><rect class="f" x="128" y="52" width="27" height="76" rx="13.5"/></g>
  <g transform="rotate(-3 174 124)"><rect class="f" x="160" y="40" width="28" height="84" rx="14"/></g>
  <g transform="rotate(11 205 126)"><rect class="f" x="192" y="48" width="27" height="78" rx="13.5"/></g>
  <g transform="rotate(26 232 136)"><rect class="f" x="221" y="74" width="23" height="62" rx="11.5"/></g>
  <g transform="rotate(-44 87 178)"><rect class="f" x="74" y="112" width="26" height="66" rx="13"/></g>
  <path d="M96 190 C88 146 116 112 168 108 C222 104 252 126 246 168 C240 210 192 230 150 224 C124 221 104 208 96 190 Z"/>
  <path d="M120 200 C150 214 190 210 222 186" fill="none" stroke-width="2"/>
  <path d="M132 150 C160 162 196 160 224 146" fill="none" stroke-width="2"/>
  <path d="M100 196 C112 214 132 222 150 224 L146 212 C126 208 112 200 104 188 Z" fill="url(#txh)" stroke="none" opacity=".55"/>
 </g></svg>`;
 intro.appendChild(hand);

 const H={x:0,y:0,rx:0,ry:0,rz:0,s:.55,o:0,out:0};let anchor={x:0,y:0},phase='crack',raf=0;
 function measure(){const r=room.getBoundingClientRect();
  Object.assign(dark.style,{left:room.style.left,top:room.style.top,width:room.style.width,height:room.style.height});
  hand.style.setProperty('--hw',Math.max(150,r.height*.42)+'px');
  // 경첩이 오른쪽이라 문틈은 왼쪽 가장자리에 생김
  anchor={x:r.left+r.width*.16,y:r.top+r.height*.5};}
 setTimeout(measure,60);addEventListener('resize',measure);

 // 1) 문이 빼꼼 열리고 손이 나온다
 setTimeout(()=>{door.style.transition='transform 1.6s cubic-bezier(.3,0,.2,1)';door.style.transform='perspective(900px) rotateY(-24deg)';},500);
 setTimeout(()=>{phase='reach';hint.classList.add('on')},1300);

 function tick(now){const t=now/1000;
  if(phase!=='pull'){
   const vx=ptr.x-anchor.x,vy=ptr.y-anchor.y,d=Math.hypot(vx,vy),near=ptr.has?clamp(1-(d-80)/520,0,1):0;
   const tgt=phase==='crack'?{s:.55,o:0,out:0}:{s:.95+near*.3,o:1,out:1};
   H.out=lerp(H.out,tgt.out,.05);H.o=lerp(H.o,tgt.o,.08);
   H.x=lerp(H.x,ptr.has?clamp(vx*.18,-50,70):0,.06);H.y=lerp(H.y,ptr.has?clamp(vy*.18,-50,50):0,.06);
   H.ry=lerp(H.ry,ptr.has?clamp(vx/18,-22,22):0,.05);H.rx=lerp(H.rx,ptr.has?clamp(-vy/22,-16,16):0,.05);
   H.rz=lerp(H.rz,ptr.has?clamp(vx/40,-8,10):0,.04);H.s=lerp(H.s,tgt.s,.06);
  }
  const breathe=reduce?0:Math.sin(t*.9)*1.5, bob=reduce?0:Math.sin(t*1.3)*3;
  const ox=lerp(-60,40,H.out),oy=lerp(10,-10,H.out);   // 문틈에서 앞으로 나오는 이동
  hand.style.opacity=H.o.toFixed(3);
  hand.style.transform=`translate(${anchor.x-parseFloat(getComputedStyle(hand).width)*.33+ox+H.x}px,${anchor.y-parseFloat(getComputedStyle(hand).width)*.67+oy+H.y+bob}px) perspective(700px) rotateX(${H.rx}deg) rotateY(${H.ry}deg) rotate(${H.rz+breathe}deg) scale(${H.s})`;
  raf=requestAnimationFrame(tick)}
 raf=requestAnimationFrame(tick);

 // 2) 손을 잡으면: 쥐고 → 끌어당기며 문이 활짝 → 문 안 어둠으로 밀려 들어감 → 방에 불이 켜짐
 let done=false;
 function enter(){if(done)return;done=true;try{sessionStorage.setItem('sai-intro','1')}catch(e){}
  hint.classList.remove('on');intro.classList.add('is-open');hand.classList.add('grip');
  setTimeout(()=>{phase='pull';const from={...H};const t0=performance.now();
   door.style.transition='transform 1.1s cubic-bezier(.5,0,.2,1)';door.style.transform='perspective(900px) rotateY(-74deg)';
   const pull=now=>{const p=clamp((now-t0)/700,0,1),e=p*p*(3-2*p);
    H.s=lerp(from.s,.35,e);H.o=lerp(1,0,Math.max(0,e*1.4-.4));H.x=lerp(from.x,-30,e);H.y=lerp(from.y,0,e);H.ry=lerp(from.ry,-30,e);
    if(p<1)requestAnimationFrame(pull)};requestAnimationFrame(pull)},230);
  setTimeout(()=>{const r=room.getBoundingClientRect();
   const s=Math.max(innerWidth/r.width,innerHeight/r.height)*1.25;
   const tx=innerWidth/2-(r.left+r.width/2),ty=innerHeight/2-(r.top+r.height/2);
   scene.animate([{transform:'none',filter:'none'},{transform:`translate(${tx*.5}px,${ty*.5}px) scale(${1+(s-1)*.35}) rotate(-1deg)`,filter:'none',offset:.55},
     {transform:`translate(${tx}px,${ty}px) scale(${s}) rotate(0deg)`,filter:'blur(2px)'}],{duration:1150,easing:'cubic-bezier(.65,0,.3,1)',fill:'forwards'});
  },650);
  // 문틈의 어둠이 화면을 다 채운 순간 컷, 방은 꺼진 상태에서 시작
  setTimeout(()=>{const stage=$('#stage');lightsOn(stage);intro.remove();hand.remove();cancelAnimationFrame(raf)},1800);
 }
 function lightsOn(stage){if(reduce)return;
  stage.animate([{filter:'brightness(.06) saturate(.4)',transform:'scale(1.05)'},{filter:'brightness(.06) saturate(.4)',offset:.12},
   {filter:'brightness(.75) saturate(.8)',offset:.24},{filter:'brightness(.2) saturate(.5)',offset:.31},{filter:'brightness(.95) saturate(.9)',offset:.42},
   {filter:'brightness(.6) saturate(.8)',offset:.47},{filter:'brightness(1) saturate(1)',transform:'scale(1)'}],{duration:1500,easing:'ease-out'});}
 hand.addEventListener('pointerdown',e=>{e.preventDefault();enter()});
 hand.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();enter()}});
 go.addEventListener('click',enter);door.addEventListener('click',enter);
}

/* ---------- ② 벽: 시선 따라가기 + 숨쉬기 ---------- */
const f={x:0,y:0},fast={x:0,y:0},slow={x:0,y:0};
function room(now){const t=now/1000;
 const nx=ptr.has?ptr.x/innerWidth*2-1:0,ny=ptr.has?ptr.y/innerHeight*2-1:0;
 f.x=lerp(f.x,nx,.04);f.y=lerp(f.y,ny,.04);fast.x=lerp(fast.x,nx,.1);slow.x=lerp(slow.x,nx,.02);
 const calm=document.body.classList.contains('is-near')||document.body.classList.contains('is-reading')?0:1;
 const set=$('.wall.is-at .set.is-on');
 if(set&&!reduce){
  const sizer=set.closest('.sizer');sizer.style.transform=`perspective(1600px) rotateY(${f.x*1.6*calm}deg) rotateX(${-f.y*1*calm}deg)`;
  for(const el of set.children){
   const obj=el.classList.contains('layer')||el.tagName==='CANVAS'||el.tagName==='svg';
   const r=obj?14:5, swing=obj&&el.tagName==='IMG'?(fast.x-slow.x)*1.2:0;
   el.style.transform=`translate(${-f.x*r*calm}px,${-f.y*r*.6*calm}px)`+(swing?` rotate(${swing*calm}deg)`:'');
   if(el.classList.contains('fx-light'))el.style.opacity=(.9+.07*Math.sin(t*1.2)*Math.sin(t*.51)+.03*Math.sin(t*.23)).toFixed(3);
  }}
 requestAnimationFrame(room)}
requestAnimationFrame(room);
})();

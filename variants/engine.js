/* 세 시안이 함께 쓰는 공간 엔진: 돌리기, 다가가기, 열기, 닫으면 시점 복귀.
   각 시안은 이 파일보다 먼저 window.view = { show(info), hide(done), ... } 를 정의한다. */
{
const $=id=>document.getElementById(id);
const V=window.view||{};
const stage=$('stage'),cam=$('cam');
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const TILT=V.tilt??-24, FOCUS=V.focus||{yaw:0,t:1,z2:260}, BOX=V.box||{w:2263,h:2400}, LIFT=V.lift??0.09;
let yaw=reduce?-32:-58,t=0,z2=0,P=700,D=3000,vel=0,anim=null,open=false,saved=null,dragged=false,found=null;
const t0=performance.now();

function size(){
 P=innerHeight*0.84;stage.style.perspective=P+'px';
 D=P/Math.min(innerWidth*0.98/BOX.w,(innerHeight-90)*0.92/BOX.h);draw();
}
function draw(){
 const z=-D*(1-t)+z2,tl=TILT*(1-t);
 cam.style.transform=`translateY(${-innerHeight*LIFT*(1-t)}px) translateZ(${P+z}px) rotateX(${tl}deg) rotateY(${yaw}deg)`;
 V.draw&&V.draw(yaw,t,tl);
}
const ease=k=>k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;
function tween(to,ms,done){
 cancelAnimationFrame(anim);vel=0;
 const from={yaw,t,z2};
 const set=(k)=>{for(const key in to){const v=from[key]+(to[key]-from[key])*k;if(key==='yaw')yaw=v;else if(key==='t')t=v;else z2=v}};
 if(reduce){set(1);draw();done&&done();return}
 const s=performance.now();
 const step=n=>{const k=ease(Math.min(1,(n-s)/ms));set(k);draw();k<1?anim=requestAnimationFrame(step):done&&done()};
 anim=requestAnimationFrame(step);
}
const near=x=>yaw+((((x-yaw)%360)+540)%360-180);

// 드래그·스와이프로 돌리기, 두 손가락이나 휠로 다가가기
const pts=new Map();let px=0,sx=0,lt=0,pinch0=0,tAt=0;
const xy=()=>[...pts.values()];
stage.addEventListener('pointerdown',e=>{if(open)return;pts.set(e.pointerId,[e.clientX,e.clientY]);
 if(pts.size===2){const[p,q]=xy();pinch0=Math.hypot(p[0]-q[0],p[1]-q[1]);tAt=t;return}
 dragged=false;px=sx=e.clientX;lt=performance.now();vel=0;cancelAnimationFrame(anim)});
addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;pts.set(e.pointerId,[e.clientX,e.clientY]);
 if(pts.size===2){const[p,q]=xy();t=Math.max(0,Math.min(1,tAt+(Math.hypot(p[0]-q[0],p[1]-q[1])-pinch0)/300));dragged=true;draw();return}
 const dx=e.clientX-px;px=e.clientX;
 const d=-dx*(90/innerWidth)*(1.2+0.6*t);yaw+=d;const n=performance.now();vel=d/Math.max(8,n-lt)*16;lt=n;
 if(Math.abs(e.clientX-sx)>6){dragged=true;stage.classList.add('drag')}draw()});
const up=e=>{if(!pts.has(e.pointerId))return;pts.delete(e.pointerId);if(pts.size)return;stage.classList.remove('drag');
 const glide=()=>{if(Math.abs(vel)<.02)return;yaw+=vel;vel*=.92;draw();anim=requestAnimationFrame(glide)};
 if(!reduce)anim=requestAnimationFrame(glide)};
addEventListener('pointerup',up);addEventListener('pointercancel',up);
stage.addEventListener('wheel',e=>{if(open)return;e.preventDefault();cancelAnimationFrame(anim);
 t=Math.max(0,Math.min(1,t-e.deltaY/900));draw()},{passive:false});

// 열기·닫기
let trigger=null;
function info(path){if(!found)found={path,s:Math.round((performance.now()-t0)/1000)};return {path,first:found}}
const room=window.room={
 isOpen:()=>open,
 fromNote(el){if(open||dragged)return;trigger=el;saved={yaw,t,z2};open=true;
  const f=(V.focusFor&&V.focusFor(el))||FOCUS;
  tween({yaw:near(f.yaw),t:f.t,z2:f.z2},t<.5?1300:700,()=>V.show(info(el.dataset.label||'책상 위 로스팅 노트'),'note',el))},
 direct(el,path){if(open)return;trigger=el;saved={yaw,t,z2};open=true;cancelAnimationFrame(anim);vel=0;
  V.show(info(path||'프로젝트 바로 보기'),'direct',el)},
 close(){if(!open)return;
  V.hide(()=>{open=false;if(saved)tween({yaw:near(saved.yaw),t:saved.t,z2:saved.z2},saved.t<.5?1200:650);
   trigger&&trigger.focus({preventScroll:true})})},
};
document.querySelectorAll('[data-open]').forEach(el=>el.addEventListener('click',()=>room.fromNote(el)));
$('direct')&&$('direct').addEventListener('click',e=>V.direct?V.direct(e.currentTarget):room.direct(e.currentTarget));
$('tl')&&$('tl').addEventListener('click',()=>{if(!open)tween({yaw:yaw-90},600)});
$('tr')&&$('tr').addEventListener('click',()=>{if(!open)tween({yaw:yaw+90},600)});
addEventListener('keydown',e=>{
 if(e.key==='Escape')room.close();
 if(open)return;
 if(e.key==='ArrowLeft')tween({yaw:yaw-90},600);
 if(e.key==='ArrowRight')tween({yaw:yaw+90},600);
 if(e.key==='ArrowUp')tween({t:Math.min(1,t+.5)},500);
 if(e.key==='ArrowDown')tween({t:Math.max(0,t-.5)},500);
});
addEventListener('resize',size);
size();
if(!reduce)setTimeout(()=>tween({yaw:-32},1800),300);
}

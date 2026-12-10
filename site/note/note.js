/* 노트: data/cases.json의 사례 하나를 펼친 노트(4쪽, 2펼침)로 그린다.
   무드와 연출을 입히는 쪽은 아래 이벤트를 듣고 클래스에 스타일을 걸면 된다. 이 파일을 고칠 필요는 없다.
     document 이벤트  note:open {id, from} · note:turn {id, spread, dir} · note:close {id}
     클래스          .note.is-open · .note-book.is-turning (--dir: 1 다음 / -1 이전)
     표시            [data-slot] 이미지 자리, [data-anim] 연출을 걸 요소 */
{
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ASK={ // 비어 있을 때 보여 줄 안내
 oneLiner:'한 줄 소개: 무엇을 만들었고 누구를 위한 것인지',
 why:'어떤 불편이나 질문에서 출발했는지',
 role:'맡은 역할과 범위, 함께한 사람',
 memo:'손글씨 메모 한 줄: 이 프로젝트를 한마디로',
 stepTitle:'결정',stepText:'무엇을 정했고 왜 그렇게 판단했는지',
 resultValue:'숫자',resultLabel:'확인된 결과',
 after:'이 일을 하고 나서 바뀐 생각이나 일하는 방식',
 meta:'자리',caption:'이미지 설명',link:'산출물 링크',
};
const txt=(v,ask)=>v?esc(v):`<i class="tbd">${esc(ask)}</i>`;
function slot(name,img,{ratio='4/3',size='1200×900',small=false,caption=true}={}){
 const has=img&&img.src;
 const inner=has?`<img src="${esc(img.src)}" alt="${esc(img.alt)}" loading="lazy">`
  :`<div class="ph">${esc(name)} · ${esc(ratio.replace('/',':'))}<br>${esc(size)}</div>`;
 const cap=caption&&img?`<figcaption>${txt(img.caption,ASK.caption)}</figcaption>`:'';
 return `<figure class="slot${small?' is-small':''}" data-slot="${esc(name)}" style="--ratio:${ratio}"><div class="frame">${inner}</div>${cap}</figure>`;
}
function pages(c){
 const meta=(c.meta||[]).map(m=>`<dt>${esc(m.label)}</dt><dd>${txt(m.value,ASK.meta)}</dd>`).join('');
 const steps=(c.process||[]).map((s,i)=>`<li data-anim="step"><h4>${txt(s.title,ASK.stepTitle+' '+(i+1))}</h4><p>${txt(s.text,ASK.stepText)}</p>${s.image?slot('step-'+(i+1),s.image,{ratio:'3/2',size:'900×600',small:true,caption:false}):''}</li>`).join('');
 const figs=(c.results||[]).map(r=>`<div class="n-fig" data-anim="figure"><b>${txt(r.value,ASK.resultValue)}</b><span>${txt(r.label,ASK.resultLabel)}</span></div>`).join('');
 const links=(c.links||[]).map(l=>l.href?`<a href="${esc(l.href)}" target="_blank" rel="noopener">${esc(l.label||l.href)} ↗</a>`:`<i class="tbd">${esc(ASK.link)}</i>`).join('');
 return [
  // 1쪽: 표지
  `<span class="tape" data-anim="tape" aria-hidden="true"></span>
   <p class="n-kicker">${esc(c.kicker||'사례')} ${esc(c.no)}${c.category?' · '+esc(c.category):''}${c.example?' · 예시':''}</p>
   <h2 class="n-title" id="note-title" tabindex="-1">${esc(c.title)}</h2>
   <p class="n-lede">${txt(c.oneLiner,ASK.oneLiner)}</p>
   ${slot('hero',c.hero,{ratio:'4/3',size:'1200×900'})}
   <dl class="n-meta">${meta}</dl>`,
  // 2쪽: 왜, 무엇을
  `<section class="n-block"><h3 class="n-h">시작한 이유</h3><p>${txt(c.why,ASK.why)}</p></section>
   <section class="n-block"><h3 class="n-h">내가 맡은 일</h3><p>${txt(c.role,ASK.role)}</p></section>
   <p class="n-memo" data-anim="memo">${txt(c.memo,ASK.memo)}</p>`,
  // 3쪽: 과정
  `<h3 class="n-h">과정</h3><ol class="n-steps">${steps}</ol>`,
  // 4쪽: 결과와 그 뒤
  `<h3 class="n-h">결과</h3><div class="n-figs">${figs}</div>
   <section class="n-block"><h3 class="n-h">그 뒤로 달라진 것</h3><p>${txt(c.after,ASK.after)}</p></section>
   <div class="n-links">${links}</div>
   ${c.example?'<p class="n-foot">예시 사례입니다. 실제 내용은 아카이브에서 정리해 넣습니다.</p>':''}
   <p class="n-foot" id="note-log"></p>`,
  // 5쪽: 판단의 순간 (있을 때만)
  ...(c.decisions?.length?[`<h3 class="n-h">판단의 순간</h3><ol class="n-dec">${c.decisions.map(d=>`<li data-anim="step"><h4>${esc(d.title)}</h4><p>${esc(d.text)}</p>${d.why?`<p class="n-why"><b>왜</b> ${esc(d.why)}</p>`:''}</li>`).join('')}</ol>`]:[]),
  // 갤러리 (있을 때만): 두 쪽에 나눠 싣는다
  ...(c.gallery?.length?(()=>{const g=c.gallery,h=Math.ceil(g.length/2),fig=x=>`<figure class="n-gal-i"><img src="${esc(x.src)}" alt="${esc(x.alt||x.caption||'')}" loading="lazy"><figcaption>${esc(x.caption||'')}</figcaption></figure>`;
    return [`<h3 class="n-h">${esc(c.galleryTitle||'작업 사진')}</h3><div class="n-gal">${g.slice(0,h).map(fig).join('')}</div>`,`<div class="n-gal" style="margin-top:28px">${g.slice(h).map(fig).join('')}</div>`]})():[]),
  // 6쪽: 현장 기록과 내 말 그대로 (있을 때만)
  ...(c.details?.length||c.voice?.length?[`${c.details?.length?`<h3 class="n-h">${esc(c.detailsTitle||'현장 기록')}</h3><ul class="n-det">${c.details.map(d=>`<li>${d.k?`<b>${esc(d.k)}</b>`:''}${esc(d.v)}</li>`).join('')}</ul>`:''}
   ${c.voice?.length?`<h3 class="n-h" style="margin-top:22px">내 말 그대로</h3>${c.voice.map(v=>`<blockquote class="n-voice" data-anim="memo">“${esc(v.q)}”${v.when?`<cite>${esc(v.when)}</cite>`:''}</blockquote>`).join('')}`:''}`]:[]),
 ];
}

const root=document.getElementById('note');
root.innerHTML=`<div class="note-book" role="dialog" aria-modal="true" aria-labelledby="note-title">
 <button class="note-close" type="button" data-note-close aria-label="노트 덮고 돌아가기">×</button>
 <div class="note-pages"></div>
 <nav class="note-nav" aria-label="쪽 넘기기"><button type="button" data-turn="-1" aria-label="이전 쪽">‹</button><span class="note-at"></span><button type="button" data-turn="1" aria-label="다음 쪽">›</button></nav>
</div>`;
const book=root.querySelector('.note-book'),wrap=root.querySelector('.note-pages'),at=root.querySelector('.note-at');
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let cases=[],cur=null,spread=0;
const emit=(n,d)=>document.dispatchEvent(new CustomEvent('note:'+n,{detail:d}));
const ms=name=>parseFloat(getComputedStyle(root).getPropertyValue(name))||0;

function show(){
 const ps=[...wrap.children],n=Math.ceil(ps.length/2);
 ps.forEach((p,i)=>p.hidden=Math.floor(i/2)!==spread);
 at.textContent=`${spread*2+1}–${Math.min(spread*2+2,ps.length)} / ${ps.length}`;
 root.querySelector('[data-turn="-1"]').disabled=spread===0;
 root.querySelector('[data-turn="1"]').disabled=spread>=n-1;
}
function turn(dir){
 const n=Math.ceil(wrap.children.length/2),to=spread+dir;
 if(!cur||to<0||to>=n||book.classList.contains('is-turning'))return;
 book.style.setProperty('--dir',dir);
 if(reduce){spread=to;show();emit('turn',{id:cur.id,spread,dir});return}
 book.classList.add('is-turning');
 setTimeout(()=>{spread=to;show();book.classList.remove('is-turning');emit('turn',{id:cur.id,spread,dir})},ms('--note-turn-ms')/2);
}
root.addEventListener('click',e=>{const im=e.target.closest('.n-gal-i img, .slot img');if(!im)return;const z=document.createElement('div');z.className='n-zoom';z.innerHTML=`<img src="${im.src}" alt="">`;z.addEventListener('click',ev=>{ev.stopPropagation();z.remove()});document.body.appendChild(z)});
root.querySelectorAll('[data-turn]').forEach(b=>b.addEventListener('click',()=>turn(+b.dataset.turn)));
addEventListener('keydown',e=>{if(!root.classList.contains('is-open'))return;
 if(e.key==='ArrowRight'){e.stopImmediatePropagation();turn(1)}
 if(e.key==='ArrowLeft'){e.stopImmediatePropagation();turn(-1)}},true);

window.Note={
 ready:fetch('data/cases.json').then(r=>r.json()).then(d=>{cases=d.cases||[];return cases}),
 list:()=>cases,
 open(id,from,log){
  cur=cases.find(c=>c.id===id)||cases[0];if(!cur)return;
  const ps=pages(cur);if(ps.length%2)ps.push('');
  wrap.innerHTML=ps.map(h=>`<article class="note-page">${h}</article>`).join('');
  spread=0;show();
  if(log)root.querySelector('#note-log').textContent=log;
  root.classList.add('is-open');root.setAttribute('aria-hidden','false');
  setTimeout(()=>root.querySelector('#note-title').focus({preventScroll:true}),120);
  emit('open',{id:cur.id,from});
 },
 close(done){
  if(!root.classList.contains('is-open')){done&&done();return}
  root.classList.remove('is-open');root.setAttribute('aria-hidden','true');
  emit('close',{id:cur&&cur.id});setTimeout(()=>done&&done(),ms('--note-open-ms')*.6);
 },
};
}

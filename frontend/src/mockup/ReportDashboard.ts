import type {BrowserEvidence, Study, UXReview} from '../studio/model';
import {studyTitle} from '../studio/model';
import {checkHypothesis,dropLabel,outcome} from './ReportModel';
import {reactions} from './ReviewReactions';
import {portraitMarkup} from './DisplayPersona';
import './report-dashboard.css';

type Feedback=ReturnType<typeof reactions>;
type Pick={id:number;turn:number;screen:string;label:string;element?:string|null};
const esc=(s:unknown)=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const priority=['우선 수정','개선 권장','추가 검토'];
const icon=(d:string)=>`<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
const chevron=icon('m9 6 6 6-6 6');
const titleOf=(s:Study,id:number)=>s.results.find(p=>p.id===id)?.persona_id||String(id);
const ageOf=(s:Study,id:number)=>s.personas.find(p=>p.id===id)?.attributes.profile?.age;
const capture=(s:Study,p:Pick)=>s.evidence?.find(x=>x.persona_id===p.id&&x.turn===p.turn-1&&x.screen.id===p.screen);

// Only outline a single visible observed control on the exact recorded viewport.
export function observedBox(shot?:BrowserEvidence,element?:string|null){
  const v=shot?.screen.viewport;
  if(!shot?.image||!v||!(v.width>0&&v.height>0)||!element?.trim())return '';
  const matches=shot.screen.elements.filter(el=>el.in_view!==false&&el.text.trim()===element.trim());
  const b=matches.length===1&&matches[0].rect;
  if(!b||![b.x,b.y,b.width,b.height,v.width,v.height].every(Number.isFinite))return '';
  const x=Math.max(0,b.x),y=Math.max(0,b.y);
  const w=Math.min(v.width,b.x+b.width)-x,h=Math.min(v.height,b.y+b.height)-y;
  if(w<=0||h<=0)return '';
  return {x,y,w,h,v};
}
type Box=Exclude<ReturnType<typeof observedBox>,''>;
function outline({x,y,w,h,v}:Box){
  return `left:${100*x/v.width}%;top:${100*y/v.height}%;width:${100*w/v.width}%;height:${100*h/v.height}%`;
}
export function evidenceRect(shot?:BrowserEvidence,element?:string|null){
  const box=observedBox(shot,element);
  return box?outline(box):'';
}

// Use the same clipped viewport as the outline. Keep a little context for small controls.
export function magnifiedControl({x,y,w,h,v}:Box,image:string){
  const width=Math.min(v.width,Math.max(w+16,Math.min(v.width*.48,220),h*1.4));
  const height=Math.min(v.height,Math.max(Math.min(h+16,width*.34),width*.22));
  const left=Math.min(v.width-width,Math.max(0,x+(w-width)/2));
  const top=Math.min(v.height-height,Math.max(0,y+(h-height)/2));
  const style=`width:${100*v.width/width}%;height:${100*v.height/height}%;left:${-100*left/width}%;top:${-100*top/height}%`;
  return `<div class="rd-inset">
    <button type="button" data-rd-zoom class="rd-crop" aria-label="선택 영역 크게 보기" style="aspect-ratio:${width}/${height};--crop-ratio:${width/height}">
      <img src="${esc(image)}" alt="" style="${style}">
    </button>
  </div>`;
}
// Optional editorial summaries for a saved report. Never modify the evidence or exports.
type Caption = {
  title?:string; problem?:string; suggestion?:string; start?:number;
  portrait?:string; crop?:[number,number,number,number]; screen?:string;
};
export const summaryCaptions=new WeakMap<UXReview,Record<string,Caption>>();
const caption=(r:UXReview,key:string)=>summaryCaptions.get(r)?.[key];
const issueKey=(i:number)=>'issue-'+i;
const exitKey=(id:number)=>'exit-'+id;
const fullscreen=icon('M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5');
const zoom=icon('M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6M7 10h6m-3-3v6');
const arrow=icon('M4 12h15m-6-6 6 6-6 6');
const warning=icon('M12 3a9 9 0 0 1 0 18H3l1-5A9 9 0 0 1 12 3M12 8v5m0 3v.2');
const light=icon('M9 17c0-3-4-3-4-8a7 7 0 0 1 14 0c0 5-4 5-4 8H9m1 4h4');
const leave=icon('M10 3H4v18h6m-1-9h12m-5-5 5 5-5 5');
function face(s:Study,r:UXReview,id:number){
  const attrs=s.personas.find(p=>p.id===id)?.attributes;
  return attrs?.profile?portraitMarkup(attrs,'ds-face',caption(r,exitKey(id))?.portrait):'';
}

function insight(s:Study,r:UXReview,f:Feedback,key:string,step?:number){
  const exit=key.startsWith('exit-'),id=Number(key.split('-')[1]);
  const issue=exit?undefined:r.issues[id],copy=caption(r,key);
  const refs=issue?.evidence||[],count=refs.length;
  const index=Math.min(step??copy?.start??0,Math.max(0,count-1));
  const ref=refs[index],person=s.results.find(p=>p.id===(exit?id:ref?.persona_id));
  const last=exit?person?.act?.events.at(-1):undefined;
  const event=ref??last;
  const tone=exit?'exit':issue?.area==='UI'?'ui':'ux';
  const label=exit?'자발적 이탈':issue?.area||'문제';
  const title=copy?.title||issue?.title||dropLabel(person?.act?.end.drop_reason);
  const note=ref?.note||last?.reason;
  const page=event&&f.screens.byScreen.get(event.screen);
  const screen=page?.label||issue?.label||'화면 기록';
  const shot=event&&person?capture(s,{id:person.id,screen:event.screen,turn:event.turn,label:screen}):undefined;
  const img=shot?.image||(!s.evidence?.length?s.screens?.find(x=>x.id===event?.screen)?.image:null);
  let box:Box|''=observedBox(shot,ref?.element??issue?.element);
  // A hand-selected crop is valid only for the exact saved view it was drawn on.
  if(copy?.crop&&shot?.screen.viewport&&shot.screen.id===copy.screen){
    const [x,y,w,h]=copy.crop,v=shot.screen.viewport;
    if(x>=0&&y>=0&&w>0&&h>0&&x+w<=v.width&&y+h<=v.height)box={x,y,w,h,v};
  }
  const record=event&&person?`data-rv-record="${person.id}" data-rv-record-turn="${event.turn}"`:'';
  const detail=issue?`data-rd-detail="${id}" data-rd-turn="${index}"`:record;
  const problem=copy?.problem||issue?.title||title;
  const fix=issue?.fix_status==='withheld'?'':copy?.suggestion||issue?.fix?.change||(exit?checkHypothesis(person?.act?.end.drop_reason||''):'');
  const age=person&&ageOf(s,person.id);
  const pager=count>1?`<span class="ds-pager"><button type="button" data-rd-step="-1" aria-label="이전 관찰">${chevron}</button>${index+1} / ${count}<button type="button" data-rd-step="1" aria-label="다음 관찰">${chevron}</button></span>`:'';
  return `<div class="rd-proof" data-tone="${tone}" data-rd-current="${esc(key)}" data-rd-count="${count}" data-rd-index="${index}">
    <div class="ds-head"><span class="ds-tag">${esc(label)}</span><h3>${esc(title)}</h3>
      ${detail?`<button type="button" ${detail}>${issue?'문제 상세':'행동 기록'} ↗</button>`:''}</div>
    <div class="ds-body">
      ${img?`<button type="button" data-ur-zoom aria-label="${esc(screen)} 전체 화면 확대" class="ds-image"><span class="rd-frame" data-tone="${tone}"><img src="${esc(img)}" alt="${esc(screen)}">
        ${box?`<i style="${outline(box)}" aria-hidden="true"></i>`:''}</span><span class="ds-expand">${fullscreen}</span></button>`:'<span class="ds-empty">저장된 캡처 없음</span>'}
      <div class="ds-notes">
        <div class="ds-zoomtitle">${box?zoom:''}${esc(screen)}${box?' · 선택 영역 확대':''}</div>
        ${img&&box?magnifiedControl(box,img):''}
        <div class="ds-original"><b>${exit?'AI 이탈 이유 원문':'AI 관찰 원문'}</b>${pager}</div>
        ${note?`<blockquote>“${esc(note)}”</blockquote>`:'<p>연결된 관찰 문장이 없어요.</p>'}
        ${event&&person?`<button type="button" class="ds-who" ${record}>${exit?face(s,r,person.id):''}${esc(titleOf(s,person.id))}${age?' · '+esc(age)+'세':''} · ${event.turn}번째 행동</button>`:''}
      </div>
    </div>
    <div class="ds-comments">
      <div><b>${exit?'이탈 직전의 불편과 제안':fix?'불편과 개선 제안':'관찰된 불편'}</b><small>${exit?'이탈 기록':'관찰'} 요약${fix?' · 개선안 검증 전':''}</small></div>
      <p><b>${warning}불편해요</b><span>${esc(problem)}</span></p>
      ${fix?`<p><b>${light}이렇게 하면 좋겠어요</b><span>${esc(fix)}</span></p>`:''}
    </div>
  </div>`;
}

function metrics(s:Study,r:UXReview,visits:number,exits:number){
  const appName=s.product.name.trim()||studyTitle(s);
  const n=r.metrics.participants,rate=Number((100*exits/n).toFixed(1));
  const cards=[
    ['AI 페르소나',n,'명','records',icon('M14 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M2 20v-2q0-4 8-4t8 4v2M17 4q6 4 0 8m3 3q2 1 2 5')],
    ['방문 화면',visits,'곳','screens',icon('M3 4h18v16H3zM3 9h18')],
    ['개선 후보',r.issues.length,'건','issues',icon('M8 5H4v16h16V5h-4M8 3h8v4H8zM8 12h8M8 16h6')],
    ['자발적 이탈률',rate,'%','',leave]
  ] as const;
  return `<div class="ds-stats">
    <div class="ds-product">
      <span>${icon('M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z')}앱 이름</span>
      <strong title="${esc(appName)}">${esc(appName)}</strong>
    </div>
    ${cards.map(([name,value,unit,tab,glyph])=>
    `<button type="button" ${tab?`data-rd-page="${tab}"`:exits?'data-rd-page="exits"':'disabled'}>
      <span>${glyph}${name}${tab||exits?chevron:''}</span><strong>${value}<small>${unit}</small></strong>${tab?'':`<em>${exits} / ${n}명</em><i style="--rate:${rate}%"></i>`}
    </button>`).join('')}</div>`;
}

const endCap=`<span class="ds-end">${arrow}${chevron}</span>`;
const pageSize=3;
export function dashboard(s:Study,r:UXReview,f:Feedback,funnel=''){
  if(!r.metrics.participants)return '';
  const exits=s.results.filter(p=>p.act&&outcome(p)==='drop');
  const issues=r.issues.map((q,i)=>({q,i,scope:f.screens.scope(q)}))
    .sort((a,b)=>priority.indexOf(a.q.priority)-priority.indexOf(b.q.priority)||b.q.affected-a.q.affected);
  const group=(area:'UX'|'UI',exclude:typeof issues=[])=>{
    const items=issues.filter(({q})=>q.area===area||q.area==='UI·UX'||(!q.area&&area==='UX'))
      .filter(item=>!exclude.includes(item)).slice(0,pageSize);
    return items.sort((a,b)=>a.scope.label.localeCompare(b.scope.label,'ko'));
  };
  const ux=group('UX');
  // Keep shared findings selectable only once in the combined overview.
  const uiRows=group('UI',ux);
  const first=ux[0]||uiRows[0];
  const selected=first?issueKey(first.i):exits.length?exitKey(exits[0].id):'';
  const attr=(key:string)=>`type="button" data-rd-key="${key}" aria-pressed="${key===selected}"`;
  const lane=(area:string,rows:typeof issues)=>`<section class="ds-group" data-tone="${area.toLowerCase()}">
    <div class="ds-label"><span class="ds-tag">${area}</span><h3>${area==='UX'?'사용 흐름':'화면 구성'}</h3><small>불편 인원 / 방문 인원</small></div>
    ${rows.map(({q,i,scope})=>`<button ${attr(issueKey(i))} class="ds-row">
      <span>${esc(scope.label)}</span><b>${esc(caption(r,issueKey(i))?.title||q.title)}</b>
      <span class="ds-bar"><i style="width:${Math.min(100,100*q.affected/Math.max(1,scope.exposed))}%"></i></span>
      <span class="ds-count"><strong>${q.affected}</strong> / ${scope.exposed}명</span>${endCap}
    </button>`).join('')||'<div class="ds-empty">확인된 항목 없음</div>'}</section>`;
  const people=exits.map(p=>{
    const e=p.act!.events.at(-1),age=ageOf(s,p.id);
    return `<button ${attr(exitKey(p.id))} class="ds-row ds-exit">
      <span>${face(s,r,p.id)}<b>${esc(p.persona_id)}</b> ${age?esc(age)+'세':''}</span>
      <span>${esc(e&&f.screens.byScreen.get(e.screen)?.label||'화면 미상')}</span>
      <b>${esc(dropLabel(p.act!.end.drop_reason))}</b><small>${e?e.turn+'번째 행동':''}</small>${endCap}
    </button>`;
  });
  return `<div class="rd-main ds-main">
    ${metrics(s,r,f.screens.visits.length,exits.length)}
    ${funnel}
    <div class="ds-layout"><div class="ds-list">
      ${lane('UX',ux)}${lane('UI',uiRows)}
      <section class="ds-group" data-tone="exit">
        <div class="ds-label"><span class="ds-tag">${leave}</span><h3>이탈한 순간</h3><b>${exits.length}명</b><small>자발적 이탈 기준</small></div>
        <div class="ds-people">${people.join('')||'<div class="ds-empty">자발적으로 이탈한 페르소나가 없어요.</div>'}</div>
      </section>
    </div>
    <aside class="rd-aside" aria-label="선택한 항목의 화면과 관찰 근거" aria-live="polite">${selected?insight(s,r,f,selected):'<div class="ds-empty">연결된 관찰 기록이 없어요.</div>'}</aside>
    </div>
  </div>`;
}

export function selectProof(button:HTMLElement,s:Study){
  const root=button.closest<HTMLElement>('.rd-main'),panel=root?.querySelector<HTMLElement>('.rd-aside');
  const prev=panel?.querySelector<HTMLElement>('[data-rd-current]')?.dataset;
  const destination=button.dataset.rdPage;
  if(destination&&destination!=='exits'){
    const nav=root?.closest('.rv-root')?.querySelector('.rv-tabs');
    Array.from(nav?.querySelectorAll<HTMLButtonElement>('button')||[])
      .find(tab=>tab.dataset.rvTab===destination)?.click();
    return;
  }
  if(destination==='exits'){
    const row=root?.querySelector<HTMLButtonElement>('.ds-exit');
    if(!row)return;
    button=row;
    row.focus({preventScroll:true});
    row.scrollIntoView?.({block:'nearest'});
  }
  const key=button.dataset.rdKey||prev?.rdCurrent;
  const r=s.runMeta?.review;
  if(!root||!panel||!key||!r)return;
  const step=Number(button.dataset.rdStep||0),n=Number(prev?.rdCount)||1;
  const index=step?((Number(prev?.rdIndex)||0)+step+n)%n:undefined;
  root.querySelectorAll<HTMLElement>('[data-rd-key]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.rdKey===key)));
  panel.innerHTML=insight(s,r,reactions(s,r),key,index);
  if(step)panel.querySelector<HTMLElement>(`[data-rd-step="${step}"]`)?.focus({preventScroll:true});
  else if(panel.getBoundingClientRect().top<0||panel.getBoundingClientRect().bottom>window.innerHeight)
    panel.scrollIntoView?.({block:'nearest'});
}

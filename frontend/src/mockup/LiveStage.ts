import type { Study, BrowserEvidence } from '../studio/model';
import { DROP_LABELS } from '../studio/model';
import { outcome } from './ReportModel';
import { portraitMarkup, portraitPath } from './DisplayPersona';
import './live-stage.css';
const esc=(v:unknown)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const actionName=(e?:BrowserEvidence)=>{
 if(!e)return '기록 대기';
 if(e.action.status==='failed'){
  if(e.action.stage!=='decision')return '실행 차단';
  return /응답이 완료되지|출력 한도/.test(e.action.error||'')?'AI 응답 중단':'행동 선택 오류';
 }
 if(e.action.browser_back)return '뒤로 가기';
 if(e.action.action==='scroll'&&e.action.direction)return e.action.direction==='up'?'위로 스크롤':'아래로 스크롤';
 if(e.action.browser_confirmation)return {accepted:'확인창에서 확인',declined:'확인창에서 취소',blocked:'실행기가 확인창 닫음'}[e.action.browser_confirmation.status];
 if(e.action.test_photo_attached)return '테스트 사진 첨부';
 if(e.action.test_confirmation_accepted)return '테스트 확인창 승인';
 if(e.action.download_started)return '다운로드 시작 확인';
 if(e.action.same_site_popup_followed)return '같은 사이트 새 창 열기';
 return ({click:'클릭',fill:'입력',scroll:'스크롤',hover:'가리키기',drag:'끌어서 놓기',long_press:'길게 누르기',
  explored:'탐색 마침',limited:'실행 제약',abandon:'탐색 중단',complete:'목표 도달',stop:e.action.drop_reason==='MAX_TURNS'?'횟수까지':'탐색 종료'}[e.action.action||'']||'화면 관찰');
};
// 타임라인 마커 색: 클릭·입력·중단·목표·횟수까지를 한눈에 구분한다(세션 재생기의 이벤트 마커와 같은 읽는 법)
const markerKind=(e:BrowserEvidence,last:boolean,result?:string)=>e.action.status==='failed'?'fail':e.action.action==='abandon'?'stop':(e.action.action==='complete'||(last&&result==='complete'))?'goal':['stop','limited','explored'].includes(e.action.action||'')?'sys':e.action.action==='fill'?'fill':'step';
const imageSource=(value?:string)=>value&&(/^(data:image\/(jpeg|png|webp);base64,|\/api\/runs\/\d+\/evidence\/\d+\/image(?:\?|$))/.test(value))?value:'';
const IMAGE_WAIT_MS=7000,REPLAY_MS=1500;
type Frame={node:HTMLElement;image:HTMLImageElement;buffer:HTMLImageElement;requested:string;record?:BrowserEvidence;pending?:BrowserEvidence;loading:boolean;error:boolean;token:number;timer?:ReturnType<typeof setTimeout>};
export function mountLiveStage(host:HTMLElement, options:{recording?:boolean;onFrame?:(id:number)=>void}={}){
 let study:Study|null=null,key='',selected=0,person=0,personPinned=false,follow=true,playing=false,disposed=false;
 let replayTimer:ReturnType<typeof setTimeout>|undefined,liveTimer:ReturnType<typeof setTimeout>|undefined;
 let activeFrame:Frame|undefined;
 host.classList.add('ls-compact');
 host.innerHTML=`
  <header class="ls-toolbar">
   <div class="ls-heading">
    <div class="ls-title-row"><h2 data-ls-title>지금 탐색하고 있어요</h2><span data-ls-count></span></div>
    <p data-ls-sub></p>
   </div>
   <div class="ls-follow-controls">
    <button type="button" class="btn sm" data-ls-zoom aria-label="선택한 화면 확대">크게 보기</button>
    <button type="button" class="btn sm" data-ls-follow aria-pressed="true">실시간 따라가는 중</button>
   </div>
  </header>
  <div class="ls-progress" role="progressbar" aria-label="탐색 진행률" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div>
  <div class="ls-stats" role="status" aria-label="진행 현황"></div>
  <div class="ls-workspace">
   <div class="ls-people">
    <div class="studio-roster"></div>
    <label for="observedPersona">관찰할 페르소나</label>
    <select id="observedPersona" class="select" data-ls-person-select></select>
   </div>
   <section class="ls-stage-card">
    <div class="ls-person-summary ls-who">
     <span class="ls-portrait" data-ls-portrait></span>
     <div>
      <div class="ls-identity-row"><strong class="ls-person-code" data-ls-identity></strong><small data-ls-person-status></small></div>
      <span data-ls-profile></span>
     </div>
    </div>
    <div class="ls-canvas">
     <div class="ls-deck" role="region" aria-label="실제 탐색 화면">
      <div class="ls-floor" aria-hidden="true"></div><div class="ls-frames"></div>
     </div>
     <div class="ls-caption"><span id="browserEvidenceLabel"></span></div>
     <div class="ls-event-card">
      <div class="ls-detail" aria-live="polite">
       <div class="ls-event-heading"><span class="ls-action"></span><strong class="ls-target-label"></strong></div>
       <button type="button" class="ls-text-button" data-ls-reason>상세 보기</button>
       <p class="ls-reason"></p>
      </div>
      <div class="ls-activity" role="status">
       <span class="ls-live-dot" aria-hidden="true"></span><strong data-ls-status></strong>
       <button type="button" class="ls-text-button" data-ls-retry hidden>이미지 다시 불러오기 ↻</button>
      </div>
     </div>
    </div>
   </section>
   <div class="ls-history">
    <input class="studio-seek" type="range" min="0" max="0" step="1" aria-label="행동 순서">
    <button type="button" class="studio-speed" aria-label="재생 속도">1×</button>
    <div class="ls-playback" role="group"  aria-label="저장된 행동 재생">
     <button type="button" data-ls-previous aria-label="이전 행동">←</button>
     <button type="button" data-ls-play aria-pressed="false">처음부터 다시 보기</button>
     <button type="button" data-ls-next aria-label="다음 행동">→</button>
    </div>
    <div class="ls-replay-position"><strong class="ls-person-code" data-ls-position-person></strong><span data-ls-position></span></div>
    <div class="ls-timeline" id="browserEvidenceSteps" role="group" aria-label="선택한 페르소나의 행동 기록"></div>
   </div>
   <aside class="ls-inspector">
    <div class="ls-feed-head">
     <h3 class="ls-feed-title">행동 기록</h3>
    </div>
    <div class="ls-logbox"><ol class="ls-log"></ol></div>
   </aside>
  </div>
  <dialog class="ls-reason-dialog" aria-label="저장된 판단 원문">
   <header><strong>저장된 판단 원문</strong><button type="button" class="btn sm" data-ls-close>닫기 ×</button></header>
   <p data-ls-full-reason></p><small>AI 페르소나의 기록 · 실제 사용자 응답과 구분하세요.</small>
  </dialog>
  <dialog class="ls-screen-dialog" aria-label="탐색 화면 확대">
   <header><strong data-ls-zoom-label></strong><button type="button" class="btn sm" data-ls-close-screen>닫기 ×</button></header>
   <img alt="선택한 실제 탐색 화면"><p data-ls-zoom-action></p>
  </dialog>`;
 const el=<T extends HTMLElement=HTMLElement>(s:string)=>host.querySelector<T>(s)!;
 function renderButtons(container:HTMLElement, markup:string, key:string){
  if(container.innerHTML===markup)return;
  const focused=container.ownerDocument.activeElement;
  const id=focused&&container.contains(focused)?focused.getAttribute(key):null;
  container.innerHTML=markup;
  if(id!==null){
   Array.from(container.querySelectorAll<HTMLButtonElement>(`button[${key}]`))
    .find(button=>button.getAttribute(key)===id)?.focus({preventScroll:true});
  }
 }
 const events=()=>[...new Map((study?.evidence||[]).map(e=>[e.id,e])).values()].sort((a,b)=>a.id-b.id);
 const personEvents=()=>events().filter(e=>e.persona_id===person);
 function latest(){selected=personEvents().at(-1)?.id||0;}
 function clearLiveTimer(){clearTimeout(liveTimer);liveTimer=undefined;}
 function followNext(){
  if(liveTimer||!follow||disposed||!personEvents().some(e=>e.id>selected))return;
  liveTimer=setTimeout(()=>{
   liveTimer=undefined;
   if(!follow||disposed)return;
   if(activeFrame?.loading){followNext();return;}
   if(activeFrame?.error)return;
   const next=personEvents().find(e=>e.id>selected);
   if(next){selected=next.id;draw();}
  },REPLAY_MS/speed);
 }
 const personLabel=(id:number)=>study?.personas.find(p=>p.id===id)?.attributes.source.persona_id||`P${id}`;
 function stop(){playing=false;clearTimeout(replayTimer);replayTimer=undefined;}
 function releaseFrame(){
  clearLiveTimer();
  if(!activeFrame)return;
  clearTimeout(activeFrame.timer);
  activeFrame.buffer.onload=null;
  activeFrame.buffer.onerror=null;
  activeFrame.node.remove();
  activeFrame=undefined;
 }
 function resetView(){
  releaseFrame();
  for(const dialog of host.querySelectorAll<HTMLDialogElement>('dialog'))if(dialog.open)dialog.close?.();
  el<HTMLImageElement>('.ls-screen-dialog img').removeAttribute('src');
  el('[data-ls-zoom-label]').textContent='';
  el('[data-ls-zoom-action]').textContent='';
 }
 function ensureFrame(id:number){
  if(activeFrame?.node.dataset.lsFrame===String(id))return activeFrame;
  releaseFrame();
  const node=host.ownerDocument.createElement('div');node.className='ls-frame';node.dataset.lsFrame=String(id);
  node.innerHTML='<span class="ls-frame-top"><i aria-hidden="true"></i><strong class="ls-person-code"></strong></span><span class="ls-viewport"><img class="ls-current-image" alt=""><img class="ls-image-buffer" alt="" hidden aria-hidden="true"><span class="ls-placeholder">첫 화면을 준비하고 있어요</span><span class="ls-image-status" role="status" hidden></span><i class="ls-target-box" aria-hidden="true" hidden></i><i class="ls-pointer" aria-hidden="true" hidden></i><i class="ls-marker" aria-hidden="true" hidden></i><span class="ls-agent-hud" aria-hidden="true" hidden></span><span class="ls-scroll-cue" aria-hidden="true" hidden>↓<small>스크롤</small></span></span><span class="ls-frame-bottom"></span>';
  const image=node.querySelector<HTMLImageElement>('.ls-current-image')!,buffer=node.querySelector<HTMLImageElement>('.ls-image-buffer')!;
  const source=study?.workflow?.source;
  const preview=imageSource(source?.inspection?.authenticated?source.entry_preview:source?.preview);if(preview)image.src=preview;else image.hidden=true;
  activeFrame={node,image,buffer,requested:'',loading:false,error:false,token:0};
  el('.ls-frames').append(node);
  return activeFrame;
 }
 function loadFrame(f:Frame,record?:BrowserEvidence){
  const src=imageSource(record?.image)||imageSource(study?.workflow?.source.preview);f.pending=record;
  if(!src)return;
  if(f.image.getAttribute('src')===src){if(f.requested!==src){f.token++;clearTimeout(f.timer);f.buffer.onload=null;f.buffer.onerror=null;f.requested=src;}f.record=record;f.loading=false;f.error=false;return;}
  if(f.requested===src)return;
  f.requested=src;f.loading=true;f.error=false;const token=++f.token,identity=key;
  const valid=()=>!disposed&&f.loading&&key===identity&&activeFrame===f&&f.token===token;
  const fail=()=>{if(!valid())return;clearTimeout(f.timer);f.loading=false;f.error=true;draw();};
  const loaded=async()=>{
   if(!valid())return;
   try{if(f.buffer.decode)await f.buffer.decode();}catch{fail();return;}
   if(!valid())return;
   clearTimeout(f.timer);
   const previous=f.image;
   const next=f.buffer;
   previous.removeAttribute('id');
   previous.className='ls-image-buffer';
   previous.setAttribute('aria-hidden','true');
   previous.hidden=true;
   next.onload=null;
   next.onerror=null;
   next.className='ls-current-image';
   next.removeAttribute('aria-hidden');
   next.hidden=false;
   f.image=next;
   f.buffer=previous;
   f.record=f.pending;
   f.loading=false;
   f.error=false;
   f.node.classList.remove('ls-image-arrived');
   void f.node.offsetWidth;
   f.node.classList.add('ls-image-arrived');
   draw();
  };
  f.buffer.onload=()=>{void loaded();};f.buffer.onerror=fail;clearTimeout(f.timer);f.timer=setTimeout(fail,IMAGE_WAIT_MS);f.buffer.src=src;
  if(f.buffer.complete&&f.buffer.naturalWidth>0)void loaded();
 }
 function mark(f:Frame,record?:BrowserEvidence){
  const target=record?.screen.elements.find(e=>e.id===record.action.target),rect=target?.rect,viewport=record?.screen.viewport;
  const marker=f.node.querySelector<HTMLElement>('.ls-marker')!,pointer=f.node.querySelector<HTMLElement>('.ls-pointer')!,box=f.node.querySelector<HTMLElement>('.ls-target-box')!,scroll=f.node.querySelector<HTMLElement>('.ls-scroll-cue')!,hud=f.node.querySelector<HTMLElement>('.ls-agent-hud')!;
  const kind=record?.action.action,visible=Boolean(!f.loading&&!f.error&&record&&record.action.status!=='failed');
  marker.hidden=true;pointer.hidden=true;box.hidden=true;hud.hidden=true;scroll.hidden=!(visible&&kind==='scroll');
  if(!scroll.hidden)scroll.firstChild!.textContent=record?.action.direction==='up'?'↑':'↓';
  if(visible&&record?.action.browser_back){
   hud.hidden=false;hud.dataset.action='back';hud.textContent='← 이전 화면으로';
  }
  if(viewport){f.node.style.setProperty('--ls-ratio',String(viewport.width/viewport.height));f.node.querySelector<HTMLElement>('.ls-viewport')!.style.aspectRatio=`${viewport.width} / ${viewport.height}`;}
  if(visible&&kind==='abandon'){
   const dropTxt=DROP_LABELS[record?.action.drop_reason||'']||'탐색 중단';
   hud.hidden=false;hud.dataset.action='abandon';hud.textContent=`🚪 이탈 선언 · ${dropTxt}`;
  }
  if(!visible||!rect||!viewport||!['click','fill'].includes(kind||''))return;
  const x=(rect.x+rect.width/2)/viewport.width*100,y=(rect.y+rect.height/2)/viewport.height*100;
  if(x<0||x>100||y<0||y>100||rect.width<=0||rect.height<=0)return;
  marker.hidden=false;pointer.hidden=false;box.hidden=false;marker.style.left=pointer.style.left=`${x}%`;marker.style.top=pointer.style.top=`${y}%`;marker.dataset.action=kind;
  Object.assign(box.style,{left:`${rect.x/viewport.width*100}%`,top:`${rect.y/viewport.height*100}%`,width:`${rect.width/viewport.width*100}%`,height:`${rect.height/viewport.height*100}%`});box.dataset.action=kind;
  const label=(target?.text||'').trim().slice(0,22);
  hud.hidden=false;hud.dataset.action=kind||'';
  hud.textContent=kind==='fill'?`⌨️ ‘${label||'입력란'}’ 입력 중…`:`🖱️ ‘${label||'요소'}’ 클릭`;
  if(marker.dataset.event!==String(record!.id)){marker.dataset.event=String(record!.id);marker.classList.remove('is-touching');void marker.offsetWidth;marker.classList.add('is-touching');}
 }
 function draw(){
  if(!study||disposed)return;
  const all=events();
  if(!personPinned&&all.length){
   person=all[0].persona_id;
   personPinned=true;
  }
  person ||= study.personas[0]?.id||0;
  const isRunning=study.status==='running';
  const items=all.filter(e=>e.persona_id===person);
  const active=items.find(e=>e.id===selected)||(isRunning?items[0]:items.at(-1));
  selected=active?.id||0;
  host.dataset.running=String(isRunning);
  host.dataset.viewport=study.workflow?.scope.viewport==='mobile'?'mobile':'desktop';host.dataset.follow=String(follow);host.dataset.playing=String(playing);
  const finishedPeople=new Set((study.results||[]).filter(result=>result.act).map(result=>result.id));
  const errors=new Set(all.filter(e=>e.action.status==='failed'&&!finishedPeople.has(e.persona_id)).map(e=>e.persona_id));
  const personWaiting=isRunning&&!finishedPeople.has(person)&&!errors.has(person);
  const controls=el<HTMLButtonElement>('[data-ls-follow]');controls.setAttribute('aria-pressed',String(follow));
  controls.textContent=follow?(personWaiting?'실시간 따라가는 중':'마지막 기록'):'최신 화면으로 →';
  { const rs=(study.results||[]).filter(r=>r.act),total=study.personas.length;
    const terminal=finishedPeople.size,finished=study.status==='done'||study.status==='failed';
    const explored=rs.filter(r=>outcome(r)==='explored').length,limited=rs.filter(r=>outcome(r)==='limited').length;
    const done=rs.filter(r=>outcome(r)==='complete').length,stopped=rs.filter(r=>outcome(r)==='drop').length,wrapped=rs.filter(r=>outcome(r)==='system').length;
    const remaining=Math.max(0,total-terminal-errors.size),going=finished?0:remaining,lost=finished?remaining:0;
    const chip=(label:string,value:number,kind:string)=>`<div class="ls-stat" data-k="${kind}"><b>${value}</b><span>${label}</span></div>`;
    const m=chip('탐색 중·대기',going,'run')+chip('끝까지 간 사람',done,'good')+chip('중간에 멈춘 사람',stopped,'bad')+chip('시스템 종료',wrapped,'end')+(explored?chip('탐색 마침',explored,'good'):'')+(limited?chip('실행 제약',limited,'end'):'')+(errors.size?chip('실행 오류',errors.size,'bad'):'')+(lost?chip('종료 기록 누락',lost,'bad'):'');
    const box=el('.ls-stats');if(box.innerHTML!==m)box.innerHTML=m;
    el('[data-ls-count]').textContent=`${terminal} / ${total}명 종료`;
    const pct=total?Math.round(terminal/total*100):0;
    host.dataset.finished=String(finished);
    el('[data-ls-title]').textContent=isRunning?'지금 탐색하고 있어요':!finished?'저장된 탐색 기록':!terminal?'종료 기록이 없어요':terminal<total?'일부 탐색이 끝나지 않았어요':'탐색을 마쳤어요';
    const outcomes=[done&&`목표 도달 ${done}명`,stopped&&`직접 중단 ${stopped}명`,wrapped&&`자동 종료 ${wrapped}명`,errors.size&&`실행 오류 ${errors.size}명`,lost&&`종료 기록 누락 ${lost}명`];
    el('[data-ls-sub]').textContent=[study.product?.name||study.name||'테스트',...outcomes].filter(Boolean).join(' · ');
    const bar=el('.ls-progress');bar.setAttribute('aria-valuenow',String(pct));bar.querySelector<HTMLElement>('i')!.style.width=`${pct}%`; }
  const picker=el<HTMLSelectElement>('[data-ls-person-select]');
  const personaOptions=study.personas.map(p=>{
   const profile=p.attributes.profile;
   const label=[personLabel(p.id),`${profile.age}세`,profile.job_group].filter(Boolean).join(' · ');
   return `<option value="${p.id}">${esc(label)}</option>`;
  }).join('');
  if(picker.innerHTML!==personaOptions)picker.innerHTML=personaOptions;
  picker.value=String(person);
  picker.disabled=!study.personas.length;
  const roster=el('.studio-roster');
  const ended=study.status==='done'||study.status==='failed';
  const rosterMarkup=`<h3>AI 페르소나 <b>${study.personas.length}명</b></h3>`+study.personas.map(p=>{
    const result=study!.results?.find(r=>r.id===p.id);
    // 이탈은 페르소나가 직접 그만둔 경우만. 시스템이 끊은 종료는 집계와 같이 이탈로 표시하지 않는다.
    const badge=outcome(result)==='drop'?'이탈':ended&&!result?.act?'미완료':'';
    const label=personLabel(p.id);
    return `<button type="button" data-observe="${p.id}" aria-pressed="${p.id===person}">
      ${portraitMarkup(p.attributes,'ls-portrait-img')}
      <span><b>${esc(label)}</b><small>${p.attributes.profile.age}세 · ${esc(p.attributes.audience_traits?.digital_skills?'디지털 '+p.attributes.audience_traits.digital_skills:p.attributes.profile.job_group)}</small></span>
      ${badge?`<em>${badge}</em>`:''}</button>`;
  }).join('');
  if(roster.innerHTML!==rosterMarkup){
    const focused=roster.querySelector<HTMLElement>('button:focus')?.dataset.observe;
    roster.innerHTML=rosterMarkup;
    if(focused)roster.querySelector<HTMLElement>(`[data-observe="${focused}"]`)?.focus({preventScroll:true});
  }
  const frame=ensureFrame(person);
  loadFrame(frame,active);
  frame.node.querySelector('.ls-frame-top strong')!.textContent=person?personLabel(person):'탐색 화면';
  frame.image.id='browserEvidenceImage';
  frame.image.alt=frame.record?`${personLabel(person)}가 관찰한 ${frame.record.screen.label}`:'연결 시점의 시작 화면 · 실행 캡처 대기';
  const hasImage=Boolean(frame.image.getAttribute('src'));
  const placeholder=frame.node.querySelector<HTMLElement>('.ls-placeholder')!;
  placeholder.hidden=hasImage;
  placeholder.textContent=frame.error?'저장된 이미지를 불러오지 못했어요':active?'캡처를 불러오는 중이에요':personWaiting?'첫 화면을 준비하고 있어요':'저장된 화면이 없어요';
  const note=frame.node.querySelector<HTMLElement>('.ls-image-status')!;
  note.hidden=!hasImage||!(frame.loading||frame.error||active?.screen.capture_ready===false);
  note.textContent=frame.error?(frame.record?'이미지 연결 지연 · 이전 캡처 유지':'이미지 연결 지연 · 시작 화면 표시'):frame.loading?'다음 캡처를 불러오는 중 · 이전 화면 유지':'로딩 중 저장된 캡처';
  const frameCaption=hasImage?'연결한 시작 화면':'';
  frame.node.querySelector('.ls-frame-bottom')!.textContent=frame.record
    ?frame.record.screen.label
    :[frameCaption,personWaiting?'탐색 캡처 대기':hasImage?'':'탐색 캡처 없음'].filter(Boolean).join(' · ');
  mark(frame,frame.record);
  const shown=frame.record;
  const previousEvidence=host.dataset.evidence;
  host.dataset.evidence=String(shown?.id||0);
  if(shown && previousEvidence!==host.dataset.evidence)options.onFrame?.(shown.id);
  const eventCard=el('.ls-event-card');
  eventCard.dataset.waiting=String(!shown);
  const waiting=items.filter(e=>e.id>selected).length;host.dataset.pending=String(waiting);
  if(follow&&waiting)controls.title=`아직 보지 못한 기록 ${waiting}개가 순서대로 재생돼요`;else controls.removeAttribute('title');
  el('#browserEvidenceLabel').textContent=shown?`${shown.screen.label}${frame?.loading?' · 캡처 불러오는 중':''}`:active?'저장된 화면 캡처':personWaiting?'첫 행동 기록을 기다리고 있어요':'저장된 화면 없음';
  el('[data-ls-status]').textContent=playing?'저장된 기록 재생 중':frame?.error?'캡처 연결 지연':frame?.loading?'다음 캡처 불러오는 중':follow&&waiting?'행동별 실제 캡처 재생':isRunning?follow?'다음 행동을 기다리는 중':'선택한 기록 관찰 중':'';
  el('.ls-activity').hidden=!el('[data-ls-status]').textContent;
  el('[data-ls-retry]').hidden=!frame?.error;
  const action=el('.ls-action');
  const failed=shown?.action.status==='failed';
  action.dataset.kind=failed?'failed':'default';
  action.textContent=shown?actionName(shown):active?'캡처 확인':personWaiting?'기록 대기':'기록 없음';
  el('.ls-target-label').textContent=shown?.screen.elements.find(e=>e.id===shown.action.target)?.text||(shown?.action.action==='scroll'&&!shown.action.direction?'아래로 스크롤':'');
  const fullReason=shown?.action.error||shown?.action.reason||(shown?.action.action==='complete'?'설정한 완료 지점에 도달했습니다.':shown?.action.drop_reason?DROP_LABELS[shown.action.drop_reason]||shown.action.drop_reason:shown?'추가 판단 기록이 없습니다.':active?(frame?.error?'행동 기록이 저장됐어요. 이미지를 다시 불러올 수 있어요.':'화면이 열리면 기록과 함께 보여드려요.'):personWaiting?'행동과 이유가 저장되면 여기에 표시됩니다.':'이 페르소나의 저장된 행동이 없습니다.');
  el('.ls-reason').textContent=fullReason.length>180?fullReason.slice(0,180)+'…':fullReason;
  el('[data-ls-full-reason]').textContent=fullReason;el<HTMLButtonElement>('[data-ls-reason]').hidden=!shown?.action.reason&&!shown?.action.error;
  const profile=study.personas.find(p=>p.id===person);
  el('.ls-who').hidden=!profile;
  if(profile){
   const portrait=portraitPath(profile.attributes)?portraitMarkup(profile.attributes,'ls-portrait-img'):'<span class="ls-portrait-initial" aria-hidden="true">P</span>';
   const avatar=el('[data-ls-portrait]');if(avatar.innerHTML!==portrait)avatar.innerHTML=portrait;
   el('[data-ls-identity]').textContent=personLabel(person);
   el('[data-ls-profile]').textContent=`${profile.attributes.profile.age}세 · ${profile.attributes.profile.job_group}`;
   const status=el('[data-ls-person-status]');
   const ended=Boolean(study.results?.find(r=>r.id===person)?.act);
   const last=items.at(-1);
   const blocked=last?.action.status==='failed';
   status.dataset.kind=blocked?'stop':isRunning&&!ended?'live':'saved';
   status.textContent=blocked?actionName(last):ended?'탐색 종료':isRunning?'세션 진행 중':active?'저장된 기록':'기록 없음';
  }
  const timeline=el('.ls-timeline');
  const endResult=study.results?.find(r=>r.id===person)?.act?.end.result;
  const markup=items.map((e,i)=>{
   const label=esc(`${e.turn+1}번째 · ${actionName(e)}`);
   return `<button type="button" class="ls-m is-${markerKind(e,i===items.length-1,endResult)}" title="${label}" aria-label="${label}" data-ls-evidence="${e.id}" aria-pressed="${shown?.id===e.id}"><span>${e.turn+1}</span></button>`;
  }).join('');
  timeline.hidden=!items.length;
  renderButtons(timeline,markup,'data-ls-evidence');
  if(previousEvidence!==host.dataset.evidence){
   const current=timeline.querySelector('[aria-pressed="true"]');
   if(current){
    const step=current.getBoundingClientRect(),track=timeline.getBoundingClientRect();
    if(step.left<track.left+5)timeline.scrollLeft+=step.left-track.left-5;
    else if(step.right>track.right-5)timeline.scrollLeft+=step.right-track.right+5;
   }
  }
  const log=el('.ls-log');
  const logMarkup=items.map(e=>`<li class="${shown?.id===e.id?'on':''}${e.action.action==='abandon'?' stop':''}"><button type="button" data-ls-log="${e.id}" aria-pressed="${shown?.id===e.id}"><span class="ls-log-portrait" aria-hidden="true">${e.turn+1}</span><span><small>${esc(e.screen.label)}</small><em>${esc(actionName(e))}</em>${e.action.reason?`<q>${esc(e.action.reason)}</q>`:''}</span></button></li>`).join('')||(personWaiting?'<li class="empty">이 페르소나의 첫 행동을 기다리고 있어요.</li>':'<li class="empty">저장된 행동 기록이 없어요.</li>');
  const keep=log.scrollTop;
  renderButtons(log,logMarkup,'data-ls-log');
  log.scrollTop=keep;
  if(options.recording && previousEvidence!==host.dataset.evidence){
   const current=log.querySelector('li.on')?.getBoundingClientRect();
   const viewport=log.getBoundingClientRect();
   if(current && (current.top<viewport.top || current.bottom>viewport.bottom)){
    log.scrollTop+=current.top-viewport.top-(viewport.height-current.height)/2;
   }
  }
  const mineAt=items.findIndex(e=>e.id===selected);
  const seek=el<HTMLInputElement>('.studio-seek');
  seek.disabled=items.length<2;
  seek.max=String(Math.max(0,items.length-1));
  seek.value=String(Math.max(0,mineAt));
  seek.setAttribute('aria-valuetext',mineAt<0?'행동 없음':(mineAt+1)+'번째 행동');
  el<HTMLButtonElement>('[data-ls-previous]').disabled=mineAt<=0;
  el<HTMLButtonElement>('[data-ls-next]').disabled=mineAt<0||mineAt>=items.length-1;
  el<HTMLButtonElement>('[data-ls-play]').disabled=!items.length;
  el('[data-ls-play]').textContent=playing?'멈추기 Ⅱ':options.recording && mineAt<items.length-1
    ? (mineAt>0?'이어서 재생 ▷':'재생 ▷') : '처음부터 다시 보기 ▷';
  el('[data-ls-play]').setAttribute('aria-pressed',String(playing));
  el('[data-ls-position-person]').textContent=profile?personLabel(person):'';
  const shownIndex=items.findIndex(e=>e.id===shown?.id);
  const pos=el('[data-ls-position]');
  pos.textContent=shown&&shownIndex>=0?`${shownIndex+1} / ${items.length}번째 · ${actionName(shown)}`:frame?.error?'캡처 연결 지연':items.length?'캡처 불러오는 중':personWaiting?'기록 대기':'기록 없음';
  const zoomImage=frame?.image.getAttribute('src');
  el<HTMLButtonElement>('[data-ls-zoom]').disabled=!zoomImage;
  const screenDialog=el<HTMLDialogElement>('.ls-screen-dialog');
  if(screenDialog.open&&zoomImage){
   screenDialog.querySelector('img')!.src=zoomImage;
   el('[data-ls-zoom-label]').textContent=shown?.screen.label||'연결한 시작 화면';
   el('[data-ls-zoom-action]').textContent=shown?`${personLabel(person)} · ${actionName(shown)} · ${fullReason}`:'화면을 연결할 때 저장한 캡처입니다.';
  }
  followNext();
 }
 function move(delta:number){
  const items=personEvents();
  const next=items[items.findIndex(e=>e.id===selected)+delta];
  if(next){selected=next.id;follow=false;draw();}
 }
 function schedule(){
  clearTimeout(replayTimer);
  if(!playing||disposed)return;
  replayTimer=setTimeout(()=>{
   if(activeFrame?.loading){schedule();return;}
   if(activeFrame?.error||personEvents().at(-1)?.id===selected){stop();draw();return;}
   move(1);
   schedule();
  },REPLAY_MS/speed);
 }
 function replay(){
  const first=personEvents()[0];
  if(!first)return;
  stop();
  clearLiveTimer();
  follow=false;
  selected=first.id;
  playing=true;
  draw();
  schedule();
 }
 function changePerson(){
  const id=Number(el<HTMLSelectElement>('[data-ls-person-select]').value);
  if(id===person||!study?.personas.some(p=>p.id===id))return;
  stop();
  clearLiveTimer();
  person=id;
  personPinned=true;
  follow=!options.recording;
  if(options.recording) selected=personEvents()[0]?.id||0;
  else latest();
  draw();
 }
 function click(event:Event){const b=(event.target as HTMLElement).closest<HTMLButtonElement>('button');if(!b||b.disabled)return;
  if(b.matches('.studio-speed')){
    speed=speed===1?1.5:speed===1.5?2:1;
    b.textContent=speed+'×';
    b.setAttribute('aria-label','재생 속도 '+speed+'배');
    if(playing)schedule();
    return;
  }
  if(b.dataset.observe){picker.value=b.dataset.observe;changePerson();return;}
  if(b.hasAttribute('data-ls-zoom')){stop();follow=false;el<HTMLDialogElement>('.ls-screen-dialog').showModal();draw();return;}
  else if(b.hasAttribute('data-ls-close-screen')){el<HTMLDialogElement>('.ls-screen-dialog').close();return;}
  else if(b.hasAttribute('data-ls-reason')){stop();follow=false;draw();el<HTMLDialogElement>('.ls-reason-dialog').showModal();return;}
  else if(b.hasAttribute('data-ls-close')){el<HTMLDialogElement>('.ls-reason-dialog').close();return;}
  else if(b.dataset.lsEvidence||b.dataset.lsLog){stop();selected=Number(b.dataset.lsEvidence||b.dataset.lsLog);follow=false;}
  else if(b.hasAttribute('data-ls-follow')){stop();follow=!follow;if(follow)latest();}
  else if(b.hasAttribute('data-ls-previous')){stop();move(-1);return;}
  else if(b.hasAttribute('data-ls-next')){stop();move(1);return;}
  else if(b.hasAttribute('data-ls-play')){
   if(playing)stop();
   else if(options.recording && selected && selected!==personEvents().at(-1)?.id){
    clearLiveTimer();follow=false;playing=true;schedule();
   }else{replay();return;}
  }
  else if(b.hasAttribute('data-ls-retry')&&activeFrame){activeFrame.requested='';activeFrame.error=false;}
  else return;draw();
 }
 const picker=el<HTMLSelectElement>('[data-ls-person-select]');
 let speed=1;
 el<HTMLInputElement>('.studio-seek').oninput=event=>{
   const frame=personEvents()[(event.target as HTMLInputElement).valueAsNumber];
   if(frame){stop();selected=frame.id;follow=false;draw();}
 };
 picker.addEventListener('change',changePerson);
 host.addEventListener('click',click);
 return {
  update(next:Study,selectedId?:number){
   const nextKey=`${next.id}:${next.runs?.act||0}`;
   if(key!==nextKey){stop();key=nextKey;selected=0;person=0;personPinned=false;follow=true;resetView();}
   study=next;
   const hasRun=next.runs?.act||next.evidence?.length||next.results?.some(result=>result.act);
   host.hidden=!hasRun||!next.workflow||!['web','html'].includes(next.workflow.source.kind||'');
   if(host.hidden)return;
   const requested=selectedId&&next.evidence?.find(e=>e.id===selectedId);
   if(requested){
    stop();
    clearLiveTimer();
    selected=requested.id;person=requested.persona_id;personPinned=true;follow=false;
   }
   draw();
  },
  replay,pause:stop,
  dispose(){disposed=true;stop();resetView();picker.removeEventListener('change',changePerson);host.removeEventListener('click',click);host.replaceChildren();}
 };
}

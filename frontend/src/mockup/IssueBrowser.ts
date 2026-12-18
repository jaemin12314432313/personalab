import type {Study,UXReview,ReviewIssue} from '../studio/model';
import {issueFollowup,issueDropCount,type Feedback} from './ReportAnalysis';
import {observedBox,magnifiedControl,evidenceRect} from './ReportDashboard';
import {controlLabel} from './ElementAnalysis';
import {esc,icon,heading,hint,visitor,visitName,shortLabel,reviewAudit,visibleIssue,proposalStatus} from './ReportDetailUI';
import {DECISIONS,getDecision,setDecision} from './ReportDecision';
import {qualityDetails,verificationLine} from './ReviewChecks';
import './issue-browser.css';

const pager=(kind:string,title:string)=>`<div class="pager"><button type="button" data-${kind}="-1" aria-label="이전 ${title}"><span class="back">${icon('right')}</span></button><span></span><button type="button" data-${kind}="1" aria-label="다음 ${title}">${icon('right')}</button></div>`;
function position(el:HTMLElement,n:number,total:number){
  el.hidden=total<2;
  el.querySelector('span:not(.back)')!.textContent=`${n+1} / ${total}`;
  const buttons=el.querySelectorAll('button');
  buttons[0].disabled=n<=0;
  buttons[1].disabled=n>=total-1;
}
const tag=(area?:string|null)=>`<span class="kind ${area==='UI'?'UI':area==='UI·UX'?'both':'UX'}">${esc(area||'기타')}</span>`;
function repeatedPeople(q:ReviewIssue){
  const turns=new Map<number,Set<number>>();
  for(const {persona_id:id,turn} of q.evidence){
    if(!turns.has(id))turns.set(id,new Set());
    turns.get(id)!.add(turn);
  }
  return [...turns.values()].filter(v=>v.size>1).length;
}

function followup(s:Study,q:ReviewIssue){
  const {n,moved,stopped,ended,dropped}=issueFollowup(s,q);
  if(!n)return '';
  const repeated=repeatedPeople(q);
  const parts=[['행동 계속',moved,'#4862e8'],['바로 이탈',stopped,'#ee663e'],['기타 종료',ended,'#a3aec4']] as const;
  return `<section class="outcomes">
    <header><strong>첫 관찰 이후 · ${n}명</strong><span>관찰 ${q.evidence.length}건 · 반복 관찰 ${repeated}명</span></header>
    <div class="split-bar" aria-hidden="true">${parts.map(([,count,color])=>count?`<i style="flex:${count};background:${color}"></i>`:'').join('')}</div>
    <div class="key">${parts.map(([label,count,color])=>`<span><i style="background:${color}"></i>${label} <b>${count}명</b></span>`).join('')}</div>
    ${dropped>stopped?`<p>행동을 계속한 ${moved}명 중 ${dropped-stopped}명은 이후에 이탈했어요.</p>`:''}
  </section>`;
}

function evidenceLink(s:Study,f:Feedback,ref:ReviewIssue['evidence'][number]){
  const {persona_id:id,turn}=ref;
  const act=s.results.find(x=>x.id===id)?.act;
  const author=`${visitor(s,id)} · ${turn}번째 행동`;
  if(!act?.events.some(e=>e.turn===turn))return author;
  const next=act.events.find(e=>e.turn>turn);
  const page=next&&f.screens.byScreen.get(next.screen);
  const action=next&&new Map([['click','클릭'],['fill','입력'],['scroll','스크롤'],['abandon','자발적 이탈'],['hover','가리키기'],['drag','드래그'],['long_press','길게 누르기']]).get(next.action);
  return `<button type="button" data-rv-record="${id}" data-rv-record-turn="${turn}">${author} ${icon('right',14)}</button>
    ${page&&action?`<small>다음 행동 · ${visitName(f,page)} · ${action}</small>`:''}`;
}

function improvement(q:ReviewIssue,principle?:string){
  const {fix,hypothesis,guideline}=q;
  const steps=[...new Set(fix?.steps?.map(step=>step.trim()).filter(Boolean))];
  const lead=fix?.change?.trim();
  const actions=steps.length?`${lead&&!steps.includes(lead)?`<p>${esc(lead)}</p>`:''}<ul>${steps.map(step=>`<li>${esc(step)}</li>`).join('')}</ul>`:
    `<p>${esc(fix?.change||proposalStatus(q))}</p>`;
  const ref=fix?.reference;
  const citations=[ref,guideline].map((source,i)=>{
    if(!source||!(source.excerpt||source.citation||source.title))return '';
    const same=ref&&guideline&&ref.id===guideline.id&&ref.excerpt===guideline.excerpt;
    if(same&&i)return '';
    const label=same?'평가·제안 근거':i?'평가 근거':'제안 근거';
    const citation=esc(source.citation||source.title);
    const link=source.url&&/^https:\/\//i.test(source.url)
      ?`<a href="${esc(source.url)}" target="_blank" rel="noopener noreferrer">${citation} ↗</a>`:citation;
    return `<div class="citation">${label} · ${link}${(i||same)&&q.guideline_note?`<strong>${esc(q.guideline_note)}</strong>`:''}<p>${esc(source.excerpt)}</p></div>`;
  }).join('');
  return `${hypothesis?`<div class="reason"><strong>AI 원인 가설</strong><span>${esc(hypothesis)}</span></div>`:''}
    <div class="suggestion"><strong>${fix?'개선 제안':'제안 상태'}</strong><div>${actions}</div></div>
    ${fix?.retest?`<div class="retest"><strong>수정 후 확인할 점</strong><span>${esc(fix.retest)}</span></div>`:''}
    ${principle?`<div class="standard"><strong>평가 기준</strong><span>${esc(principle)}</span></div>`:''}
    ${q.basis?`<div class="basis"><strong>우선순위 근거</strong><span>${esc(q.basis)}</span></div>`:''}
    ${citations}`;
}

export function mountIssues(root:HTMLElement,s:Study,r:UXReview,f:Feedback,start:number,turn:number,save:(index:number,n:number)=>void){
  const issues=r.issues.map(q=>visibleIssue(q,r));
  const audit=reviewAudit(r);
  const checks=qualityDetails(s,r),verification=verificationLine(r);
  const auditTable=audit.length?`<section class="audit-log"><h4>평가 근거 대조</h4>${audit.map(line=>`<p>${esc(line)}</p>`).join('')}</section>`:'';
  const pages=new Map<string,string>();
  const items=issues.map((q,i)=>{
    const scope=f.screens.scope(q),[v]=scope.screens;
    const label=v&&scope.screens.size===1?visitName(f,v):esc(scope.label);
    pages.set(q.page,label);
    return {q,i,label,total:scope.exposed,drop:issueDropCount(s,q)};
  });
  if(!items.length){
    root.innerHTML=heading('문제 및 개선안','0건')+(verification||hint('저장된 개선 후보가 없어요.'))+checks+auditTable;
    return;
  }
  const order=[...pages.keys()];
  const filters=`<div class="filters"><div class="seg">${['전체','UI','UX','우선 수정'].map((t,i)=>`<button type="button" data-filter="${i}">${i===3?icon('flag',14):''}${t}<b></b></button>`).join('')}</div>
    <div class="choose"><select aria-label="화면 선택"><option value="">모든 화면</option>${order.map((page,i)=>`<option value="${i}">${pages.get(page)}</option>`).join('')}</select>${icon('down',16)}</div>
    <div class="choose"><select aria-label="문제 정렬" data-ar-sort><option value="page">화면별</option><option value="priority">우선순위순</option><option value="people">관련 인원순</option><option value="rate">관련 비율순</option><option value="drop">최종 이탈 인원순</option></select>${icon('down',16)}</div></div>`;
  root.innerHTML=heading('문제 및 개선안','',filters)+verification+`<div class="layout"><div class="register">
    <div class="tabletop columns"><span>유형</span><span>발견한 문제</span><span>관련 / 방문 인원</span><span class="repeat" title="같은 문제가 두 번 이상의 행동에서 관찰된 인원">반복 관찰</span></div>
    <div class="entries"></div>${issues.some(q=>q.area==='UI·UX')?hint('UI와 UX 공통 항목은 전체 목록에서 한 번만 집계했어요.'):''}${auditTable}</div>
    <aside><div class="switchbar"><button type="button" class="sync" role="switch" aria-checked="true"><i></i>스크롤 연동</button><button type="button" data-rd-back>종합 결과로</button>${pager('issue-step','문제')}</div>
    <div class="panel"><div class="summary"><div class="location"></div><h3 aria-live="polite"></h3></div>
    <div class="evidence"><div class="device"></div><div class="context">
      <div class="inset"></div><div class="notetop"><span>관찰 원문</span>${pager('note-step','관찰')}</div><blockquote></blockquote><div class="by"></div><div class="action-note"></div>
    </div></div><div class="plan"></div></div></aside></div>${checks}`;
  const el=(q:string)=>root.querySelector<HTMLElement>(q)!;
  const dropdown=root.querySelector('select')!;
  const sort=root.querySelector<HTMLSelectElement>('[data-ar-sort]')!;
  const view=root.ownerDocument.defaultView!;
  let active=-1,note=0,filter=0,linked=true,raf=0;
  let rows:HTMLButtonElement[]=[],ids:number[]=[];
  let anchor:{top:number;middle:number}|undefined;
  function proof(){
    const {q,label,total}=items[active],ref=q.evidence[note];
    const shot=ref&&s.evidence?.find(x=>x.persona_id===ref.persona_id&&x.turn===ref.turn-1&&x.screen.id===ref.screen);
    const image=shot?.image||(!s.evidence?.length&&ref?s.screens.find(x=>x.id===ref.screen)?.image:null);
    const element=ref?.element??q.element,box=observedBox(shot,element);
    const v=shot?.screen.viewport;
    const ratio=v&&v.width>0&&v.height>0?v.width/v.height:390/844;
    const device=el('.device');
    if(image){
      if(!device.querySelector('img'))device.innerHTML=`<button type="button" data-ur-zoom aria-label="전체 화면 확대"><span class="rd-frame"><img alt=""><i></i></span><span class="expand">${icon('zoom',16)}</span></button>`;
      const frame=el('.rd-frame'),img=device.querySelector('img')!;
      frame.style.aspectRatio=String(ratio);
      if(img.getAttribute('src')!==image)img.src=image;
      img.alt=q.label;
      const mark=el('.rd-frame i');
      mark.hidden=!box;mark.style.cssText=evidenceRect(shot,element);
    }else device.innerHTML='저장된 캡처 없음';
    el('.evidence').classList.toggle('wide',ratio>1);
    el('.location').innerHTML=`${tag(q.area)}${label}<small>${esc(q.priority)}</small><select class="decision" title="검토 상태 · 이 브라우저에 저장" aria-label="검토 상태 · 이 브라우저에 저장">${DECISIONS.map(d=>`<option>${d}</option>`).join('')}</select><span>${q.affected===1?'<em>추가 확인 필요</em>':''}${q.support==='behavior'?'행동':'관련'} ${q.affected} / ${total}명</span>`;
    el('.summary h3').textContent=q.title;
    el('.inset').innerHTML=image&&box?`<div class="zoomtitle">${icon('zoom',16)}선택 영역 확대</div>${magnifiedControl(box,image)}`:'';
    position(el('.notetop .pager'),note,q.evidence.length);
    const event=ref&&s.results.find(x=>x.id===ref.persona_id)?.act?.events.find(e=>e.turn===ref.turn&&e.screen===ref.screen);
    const reason=event?.reason?.trim();
    const observation=ref?.note?.trim()||reason;
    const level=ref?.severity;
    const severity=level==='blocking'?'진행 막힘':level==='moderate'?'중간 불편':level==='minor'?'가벼운 불편':'';
    const source=q.support==='behavior'?'행동 근거':q.support==='check'?'점검 근거':'AI 페르소나 관찰 원문';
    el('.notetop>span').textContent=[source,ref?.dimension,severity].filter(Boolean).join(' · ');
    const action=event&&({click:'클릭',fill:'입력',scroll:'스크롤',drag:'드래그',hover:'가리키기',long_press:'길게 누르기',abandon:'이탈'})[event.action];
    const target=event?.target&&shot?.screen.elements?.some(c=>c.text===event.target)?shortLabel(controlLabel(event.target)):'';
    const recorded=[action,target].filter(Boolean).join(' · ');
    el('.action-note').innerHTML=[
      recorded?`<strong>행동 기록</strong> ${esc(recorded)}`:'',
      reason&&observation!==reason?`<strong>AI 행동 이유</strong> ${esc(reason)}`:''
    ].filter(Boolean).join('<br>');
    el('blockquote').textContent=observation?`“${observation}”`:'관찰 원문 없음';
    el('.by').innerHTML=ref?evidenceLink(s,f,ref):'';
    const notices=ref?.visible_notices?.map(esc).join('<br>');
    el('.plan').innerHTML=(notices?'<div class="reason"><strong>당시 화면 안내</strong><span>'+notices+'</span></div>':'')+improvement(q,r.principles[q.principle])+followup(s,q);
    const decision=root.querySelector<HTMLSelectElement>('.decision')!;
    decision.value=getDecision(s,q.page,q.key);
    decision.onchange=()=>{
      setDecision(s,q.page,q.key,decision.value);
      const saved=getDecision(s,q.page,q.key);
      if(saved!==decision.value){
        decision.value=saved;
        decision.insertAdjacentHTML('afterend','<small role="alert">저장할 수 없어요</small>');
        return;
      }
      const status=rows[ids.indexOf(active)].querySelector<HTMLElement>('.review-status')!;
      status.textContent=saved===DECISIONS[0]?'':saved;
    };
    save(active,note);
  }
  function select(i:number,n=0){
    if(active===i&&note===n)return;
    if(active!==i)el('aside').scrollTop=0;
    active=i;note=issues[i].evidence[n]?n:0;
    rows.forEach(row=>row.setAttribute('aria-current',String(Number(row.dataset.issue)===i)));
    position(el('.switchbar .pager'),ids.indexOf(i),ids.length);
    proof();
  }
  function draw(startAt=-1,startNote=0){
    const all=items.filter(x=>!dropdown.value||order[+dropdown.value]===x.q.page);
    const matches=(x:typeof items[number],j:number)=>!j||(j===3?x.q.priority==='우선 수정':x.q.area?.includes(j===1?'UI':'UX'));
    if(!all.some(x=>matches(x,filter)))filter=0;
    root.querySelectorAll<HTMLButtonElement>('[data-filter]').forEach((b,j)=>{
      const count=all.filter(x=>matches(x,j)).length;
      b.querySelector('b')!.textContent=String(count);b.disabled=!count;
      b.setAttribute('aria-pressed',String(j===filter));
    });
    const list=all.filter(x=>matches(x,filter));
    el('.headline em').textContent=list.length+'건';
    const byPage=sort.value==='page';
    const score=(x:typeof items[number])=>{
      switch(sort.value){
        case 'priority':return x.q.priority==='우선 수정'?2:x.q.priority==='개선 권장'?1:0;
        case 'rate':return x.total?x.q.affected/x.total:-1;
        case 'drop':return x.drop??-1;
        default:return x.q.affected;
      }
    };
    if(!byPage)list.sort((a,b)=>score(b)-score(a));
    el('.entries').innerHTML=(byPage?order:['']).map(page=>{
      const group=byPage?list.filter(x=>x.q.page===page):list;
      if(!group.length)return '';
      const head=byPage?`<h3>${icon('screen')}${pages.get(page)} <small>${group.length}건</small></h3>`:'';
      return `<section>${head}${group.map(({q,i,total,label,drop})=>{
        const extra=sort.value==='drop'?` · 최종 이탈 ${drop==null?'—':drop+'명'}`:sort.value==='rate'&&total?` · ${Math.round(100*q.affected/total)}%`:'';
        const repeat=repeatedPeople(q);
        const status=getDecision(s,q.page,q.key);
        const dots=Math.min(total,10);
        return `<button type="button" class="record columns" data-issue="${i}">
          ${tag(q.area)}<span class="problem"><span>${byPage?'':`<small>${label} · ${esc(q.priority)}${extra}</small>`}${esc(q.title)} <em class="review-status">${status===DECISIONS[0]?'':status}</em></span>${q.priority==='우선 수정'?`<span class="urgent" aria-label="우선 수정" title="우선 수정">${icon('flag',14)}</span>`:''}</span>
          <span class="reach"><span><b>${q.affected}</b> / ${total}명</span><span class="dots" aria-hidden="true">${Array.from({length:dots},(_,j)=>`<i class="${j<Math.round(q.affected*dots/total)?'filled':''}"></i>`).join('')}</span></span>
          <span class="repeat${repeat?' has-repeat':''}">${repeat}명</span>
          <span class="go">${icon('right',15)}</span></button>`;
      }).join('')}</section>`;
    }).join('');
    rows=[...root.querySelectorAll<HTMLButtonElement>('.record')];ids=rows.map(row=>Number(row.dataset.issue));
    anchor=undefined;active=-1;
    select(ids.includes(startAt)?startAt:ids[0],startNote);
  }
  function choose(i:number,focus=false){
    const row=rows[ids.indexOf(i)];
    if(!row)return;
    select(i);
    const b=row.getBoundingClientRect();
    if(b.top<155||b.bottom>view.innerHeight-24)row.scrollIntoView?.({block:'center'});
    if(focus)row.focus({preventScroll:true});
    anchor={top:view.scrollY,middle:row.getBoundingClientRect().top+row.offsetHeight/2};
  }
  function follow(){
    raf=0;
    if(!linked||!root.isConnected||view.innerWidth<=980||!root.clientWidth||root.ownerDocument.querySelector('dialog[open]'))return;
    const h=view.innerHeight,top=view.scrollY;
    const max=root.ownerDocument.documentElement.scrollHeight-h;
    if(max<5)return;
    const last=rows[rows.length-1],end=last.getBoundingClientRect().top+last.offsetHeight/2;
    let probe=Math.min(h*.36,320);
    // Move the reading line towards the final record as the page runs out of scroll space.
    probe+=Math.max(0,end-(max-top)-probe)*Math.max(0,1-(max-top)/h);
    if(anchor){
      const t=Math.min(1,Math.abs(top-anchor.top)/Math.max(170,h*.85));
      probe=anchor.middle*(1-t)+probe*t;
      if(t===1)anchor=undefined;
    }
    let best=Infinity,index=0;
    for(let j=0;j<rows.length;j++){
      const b=rows[j].getBoundingClientRect(),distance=Math.abs(b.top+b.height/2-probe);
      if(distance<best){best=distance;index=j;}
    }
    const next=ids[anchor&&Math.abs(top-anchor.top)<2?ids.indexOf(active):top<=1?0:top>=max-1?ids.length-1:index];
    if(next!==active)select(next);
  }
  function scroll(){if(linked&&!raf)raf=view.requestAnimationFrame(follow);}
  root.onclick=e=>{
    const b=(e.target as Element).closest<HTMLButtonElement>('button');
    if(!b||b.disabled)return;
    const d=b.dataset;
    if(d.issue!==undefined){
      if(+d.issue===active){
        anchor={top:view.scrollY,middle:b.getBoundingClientRect().top+b.offsetHeight/2};
      }else choose(+d.issue);
      if(view.innerWidth<=980)el('aside').scrollIntoView?.({block:'start'});
    }
    else if(d.filter!==undefined){filter=+d.filter;draw();}
    else if(d.issueStep)choose(ids[ids.indexOf(active)+Number(d.issueStep)]);
    else if(d.noteStep){note+=Number(d.noteStep);proof();}
    else if(b.classList.contains('sync')){
      linked=!linked;b.setAttribute('aria-checked',String(linked));
      if(linked){anchor=undefined;follow();}
    }
  };
  root.onkeydown=e=>{
    if(!['ArrowUp','ArrowDown'].includes(e.key)||(e.target as Element).tagName==='SELECT'||e.altKey||e.ctrlKey||e.metaKey)return;
    e.preventDefault();choose(ids[ids.indexOf(active)+(e.key==='ArrowDown'?1:-1)],true);
  };
  dropdown.onchange=()=>draw();
  sort.onchange=()=>draw(active,note);
  draw(start,turn);
  // Opening a particular observation from the summary can reposition the window.
  // Establish its anchor after that scroll instead of changing the selected evidence.
  const init=view.requestAnimationFrame(()=>{
    const row=rows[ids.indexOf(active)];
    if(row===root.ownerDocument.activeElement)anchor={top:view.scrollY,middle:row.getBoundingClientRect().top+row.offsetHeight/2};
    view.addEventListener('scroll',scroll,{passive:true});
  });
  return ()=>{view.removeEventListener('scroll',scroll);view.cancelAnimationFrame(init);view.cancelAnimationFrame(raf);};
}

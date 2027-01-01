import type {Result, ReviewInsight, Study, UXReview} from '../studio/model';
import {screenTitle} from './ReportModel';
import {compareIssue, comparisons, groupLabel} from './ReviewScreens';
import {reactions} from './ReviewReactions';
import {linkedFindings} from './ReviewOverview';
import './review-insights.css';

const esc=(s:unknown)=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
type Feedback=ReturnType<typeof reactions>;
const labels={ready:'완료',partial:'일부 반영',failed:'실패',disabled:'사용 안 함',empty:'기록 없음',skipped:'미실행'};
export function reviewWarning(r:UXReview){
  const stages=[['화면 평가',r.evaluation],['흐름 평가',r.journey_evaluation],['개선안',r.improvement],['근거 대조',r.audit],['추가 해석',r.synthesis]] as const;
  const status=stages.filter(([,v])=>v==='partial'||v==='failed').map(([name,v])=>name+' '+labels[v!]);
  if(r.metrics.missing)status.push('기록 없음 '+r.metrics.missing+'명');
  return status.length?`<span class="ri-status" role="status">${status.join(' · ')}</span>`:'';
}

// 이전 실행은 저장된 근거만 다시 집계한다. 새 해석을 생성하지 않는다.
function existingStrength(f:Feedback):ReviewInsight|undefined{
  const groups=new Map<string,typeof f.rows>();
  for(const o of f.rows){
    if(!o.page)continue;
    const key=JSON.stringify([o.page,o.dimension,o.element||'']);
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key)!.push(o);
  }
  const best=[...groups.values()].map(rows=>{
    const good=rows.filter(x=>x.polarity==='good');
    return {row:good[0],count:new Set(good.map(x=>x.id)).size,mixed:rows.some(x=>x.polarity==='issue')};
  }).sort((a,b)=>b.count-a.count)[0];
  if(!best?.row)return;
  const {row,count,mixed}=best;
  return {kind:'strength',page:row.page,title:row.label+' · '+(row.element||row.dimension),
    evidence:`긍정 ${count}명 · ${mixed?'불편도 언급됨 · ':''}“${row.note.slice(0,120)}”`};
}
export function segmentNote(s:Study,f:Feedback,index:number,key:string):ReviewInsight|undefined{
  const issue=s.runMeta?.review?.issues[index];
  if(!issue||issue.support!=='reaction')return;
  const rows=compareIssue(s,f.screens.scope(issue),key).filter(x=>x.total>=3)
    .sort((a,b)=>b.affected/b.total-a.affected/a.total);
  if(rows.length<2)return;
  const a=rows[0],b=rows.at(-1)!;
  if(a.affected*b.total===b.affected*a.total)return;
  const count=(v:typeof a)=>`${v.label} ${v.affected}/${v.total}명`;
  return {kind:'segment',title:issue.title,issue:issue.key,trait:key,
    evidence:`${comparisons.find(x=>x.key===key)?.label||''} · ${count(a)} · ${count(b)}`};
}
// Earlier reports store the numbers in a formatted evidence string. Preserve
// the original text whenever the source format cannot be read unambiguously.
function ratioRow(label:string,count:number,total:number){
  return `<div class="ri-ratio"><span>${esc(label)}</span>
    <i aria-hidden="true"><i style="width:${100*count/total}%"></i></i>
    <strong>${count}<small> / ${total}명</small></strong></div>`;
}

function strengthBody(item:ReviewInsight){
  const match=/^긍정 (\d+)\s*\/\s*(\d+)명 · (불편도 언급됨 · )?(.+)$/s.exec(item.evidence);
  if(!match||!Number(match[2])||Number(match[1])>Number(match[2]))return `<p>${esc(item.evidence)}</p>`;
  return ratioRow('긍정 언급',Number(match[1]),Number(match[2]))+
    `<p class="ri-quote">${esc(match[4])}</p>${match[3]?'<small>같은 항목에 불편을 언급한 기록도 있어요.</small>':''}`;
}

function segmentBody(item:ReviewInsight){
  const [name,...parts]=item.evidence.split(' · 같은 화면의 ')[0].split(' · ');
  const groups=parts.map(text=>/^(.+?) (\d+)\s*\/\s*(\d+)명$/.exec(text));
  if(groups.length!==2||groups.some(m=>!m||!Number(m[3])||Number(m[2])>Number(m[3]))){
    return {label:'집단별 불편 언급',body:`<p>${esc(item.evidence)}</p>`};
  }
  const label=name.endsWith('불편 언급')?name:name+'별 불편 언급';
  const body=groups.map(m=>ratioRow(m![1],Number(m![2]),Number(m![3]))).join('');
  return {label,body};
}

function comparisonBody(item:ReviewInsight){
  const deltas=/^각 (\d+)명 중 자발적 이탈 (\d+)→(\d+)명 · 불편 언급 (\d+)→(\d+)명 · /.exec(item.evidence);
  if(!deltas)return `<p>${esc(item.evidence)}</p>`;
  return `<div class="ri-delta"><span>자발적 이탈</span><b>${deltas[2]}명 → ${deltas[3]}명</b></div>
    <div class="ri-delta"><span>불편 언급</span><b>${deltas[4]}명 → ${deltas[5]}명</b></div>
    <small>회차별 ${deltas[1]}명 기준</small>`;
}

export function insightCards(s:Study,r:UXReview,f:Feedback){
  const items=r.insights||[];
  const plus=items.find(x=>x.kind==='strength')||existingStrength(f);
  const ageBands=new Set(s.personas.map(person=>groupLabel(person,'age')).filter(Boolean));
  let group=items.find(x=>x.kind==='segment'&&(x.trait!=='age'||ageBands.size>1));
  if(!group&&r.metrics.participants>=6){
    for(let i=0;i<r.issues.length&&!group;i++){
      for(const key of ['age','job','digital_skills']){
        group=segmentNote(s,f,i,key);
        if(group)break;
      }
    }
  }
  // A copied sample can carry comparison evidence from its original test.
  const revision=s.workflow?.revision??1;
  const diff=revision>1?items.find(x=>x.kind==='comparison'):undefined;
  const panels=[plus,group,diff].map(item=>{
    if(!item)return '';
    const idx=r.issues.findIndex(issue=>issue.key===item.issue);
    const screen=f.screens.visits.findIndex(v=>v.id===item.page);
    const segment=item.kind==='segment'?segmentBody(item):undefined;
    const label=segment?.label||(item.kind==='strength'?'유지할 점':'이전 회차 비교');
    const link=item.kind==='comparison'?(s.serverId?'<a href="#compare">회차 비교 ↗</a>':''):
      item.kind==='segment'&&idx>=0?`<button type="button" data-ri-group="${idx}" data-trait="${esc(item.trait)}">관련 문제 →</button>`:
      screen>=0?`<button type="button" data-ri-screen="${screen}">화면 보기 →</button>`:'';
    if(item.kind==='comparison'&&item.comparable===false){
      return `<article class="ri-card ri-brief" data-kind="comparison"><b>이전 회차 비교</b>
        <span>${esc(item.title)}　·　${esc(item.evidence)}</span>${link}</article>`;
    }
    const body=segment?.body??(item.kind==='strength'?strengthBody(item):comparisonBody(item));
    return `<article class="ri-card" data-kind="${item.kind}"><header><b>${esc(label)}</b>${link}</header>
      <h3>${esc(item.title)}</h3>${body}</article>`;
  }).join('');
  const emptyComparison=diff?'':`<article class="ri-card ri-brief" data-kind="comparison">
    <b>이전 회차 비교</b><span>${revision===1?'첫 회차라 비교할 이전 결과가 없어요.':'이전 회차와 비교한 기록이 없어요.'}</span>
    ${revision>1&&s.serverId?'<a href="#compare">회차 비교 ↗</a>':''}</article>`;
  return `<section class="ri-cards" aria-label="평가 요약">${panels}${emptyComparison}</section>`;
}

export function journeyStrip(s:Study,r:Result|undefined,index:number){
  const events=r?.act?.events;
  if(!events?.length)return '';
  const action={click:'클릭',fill:'입력',scroll:'스크롤',hover:'가리키기',abandon:'이탈',long_press:'길게 누르기',drag:'끌기'};
  const review=s.runMeta?.review;
  const links=review?linkedFindings(s,review,reactions(s,review)).filter(j=>j.persona_id===r?.id):[];
  const link=links.find(j=>j.turn===events[index]?.turn);
  const next=link?events.findIndex(e=>e.turn===link.later_turn):-1;
  const end=r?.act?.end.screen;
  return `<section class="ri-path"><div><strong>탐색 경로</strong><span>${events.length}회 행동</span></div>
    <div class="ri-steps">${events.map((e,i)=>{
      const label=screenTitle(s,e.screen);
      const operation=action[e.action as keyof typeof action]||'조작';
      const note=links.find(j=>j.turn===e.turn);
      return `<button type="button" data-rv-event="${i}" data-rv-focus="step-${i}" aria-pressed="${index===i}" title="${esc([label,e.target,operation].filter(Boolean).join(' · '))}">
        <span>${e.turn}</span><b>${esc(label)}</b><small>${note?note.polarity==='issue'?'불편 · ':'긍정 · ':''}${esc(e.target||operation)}</small></button>`;
    }).join('')}${end&&end!==events.at(-1)?.screen?`<button type="button" data-rv-event="-1" data-rv-focus="step--1" aria-pressed="${index===-1}">
      <span>✓</span><b>${esc(screenTitle(s,end))}</b><small>종료 화면</small></button>`:''}</div>
    ${link&&next>=0?`<button class="rv-text-link" type="button" data-rv-event="${next}">${link.polarity==='good'?'긍정':'불편'} 언급 후 ${link.later_turn}번째 행동 보기 →</button>`:''}</section>`;
}

export function scopeSummary(s:Study){
  const map=s.workflow?.source.site_map, review=map?.feature_review;
  if(!review?.items.length)return '';
  const selected=review.items.filter(item=>review.selected.includes(item.name));
  if(!selected.length)return '';
  const labels={screen:'화면 확인',related:'관련 화면',control:'버튼만 확인',unknown:'미확인'};
  const n=selected.filter(item=>item.status==='screen').length;
  return `<details class="ri-scope"><summary>선택한 기능 ${selected.length}개 · 사전 수집에서 화면 확인 ${n}개</summary>
    <p>사전 수집 결과예요. 페르소나의 실제 방문은 아래 표에서 확인하세요.</p>
    <div>${selected.map(item=>`<span>${esc(item.name)}<b data-state="${item.status}">${labels[item.status]}</b></span>`).join('')}</div></details>`;
}

import type {Result, ReviewInsight, Study, UXReview} from '../studio/model';
import {screenTitle} from './ReportModel';
import {compareIssue, comparisons} from './ReviewScreens';
import {reactions} from './ReviewReactions';
import {linkedFindings} from './ReviewOverview';
import './review-insights.css';

const esc=(s:unknown)=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
type Feedback=ReturnType<typeof reactions>;
const labels={ready:'완료',partial:'일부 반영',failed:'실패',disabled:'사용 안 함',empty:'기록 없음',skipped:'미실행'};
export function reviewHealth(r:UXReview){
  const stages=[['화면 평가',r.evaluation],['흐름 평가',r.journey_evaluation],['개선안',r.improvement],['근거 대조',r.audit],['추가 해석',r.synthesis]] as const;
  const counts=r.journey_counts;
  const status=stages.filter(([,v])=>v==='partial'||v==='failed').map(([name,v])=>name+' '+labels[v!]);
  if(r.metrics.missing)status.push('기록 없음 '+r.metrics.missing+'명');
  return {
    warning:status.length?`<span class="ri-status" role="status">${status.join(' · ')}</span>`:'',
    detail:`<div class="ri-health">${stages.map(([name,v])=>v?`<span>${name} <b>${labels[v]}</b></span>`:'').join('')}</div>
    ${counts?.total?`<small>흐름 평가 대상 ${counts.total}명 중 ${counts.checked??0}명 확인${counts.retried?` · 재시도 ${counts.retried}명 중 ${counts.recovered??0}명 복구`:''}</small>`:''}
    <details class="ri-criteria"><summary>평가 기준과 근거</summary>
      <p>화면과 행동 기록을 기준으로 문제를 분류해요. 관찰한 내용과 원인 가설은 구분해서 읽어 주세요.</p>
      ${Object.entries(r.principles).map(([key,value])=>{
        const links=r.issues.map((q,i)=>q.principle===key?`<button type="button" data-open-issue="${i}">${esc(q.title)} ↗</button>`:'').join('');
        return links?`<div><strong>${esc(value)}</strong>${links}</div>`:'';
      }).join('')}
      <small>ISO 9241-11과 9241-110을 참고한 자체 분류 · ${esc(r.rev)}</small>
    </details>`
  };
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
  const saved=s.runMeta?.review?.insights?.find(x=>x.kind==='segment'&&x.issue===issue.key&&x.trait===key);
  if(saved)return saved;
  const rows=compareIssue(s,f.screens.scope(issue),key).filter(x=>x.total>=3)
    .sort((a,b)=>b.affected/b.total-a.affected/a.total);
  if(rows.length<2)return;
  const a=rows[0],b=rows.at(-1)!;
  if(a.affected*b.total===b.affected*a.total)return;
  const count=(v:typeof a)=>`${v.label} ${v.affected}/${v.total}명`;
  return {kind:'segment',title:issue.title,issue:issue.key,trait:key,
    evidence:`${comparisons.find(x=>x.key===key)?.label||''} · ${count(a)} · ${count(b)}`};
}
const tag={strength:'유지할 점',segment:'집단별 차이',comparison:'이전 회차 비교'};
export function insightCards(s:Study,r:UXReview,f:Feedback){
  const items=r.insights||[];
  const plus=items.find(x=>x.kind==='strength')||existingStrength(f);
  let group=items.find(x=>x.kind==='segment');
  if(!group&&r.metrics.participants>=6){
    for(let i=0;i<r.issues.length&&!group;i++){
      for(const key of ['age','job','digital_skills']){
        group=segmentNote(s,f,i,key);
        if(group)break;
      }
    }
  }
  const diff=items.find(x=>x.kind==='comparison');
  const panels=[plus,group,diff].map(item=>{
    if(!item)return '';
    const idx=r.issues.findIndex(issue=>issue.key===item.issue);
    const screen=f.screens.visits.findIndex(v=>v.id===item.page);
    const link=item.kind==='comparison'?'<a href="#compare">회차 비교 ↗</a>':
      item.kind==='segment'&&idx>=0?`<button type="button" data-ri-group="${idx}" data-trait="${esc(item.trait)}">관련 문제 →</button>`:
      screen>=0?`<button type="button" data-ri-screen="${screen}">화면 보기 →</button>`:'';
    return `<article class="ri-card" data-kind="${item.kind}"><div><b>${tag[item.kind]}</b>${link}</div>
      <h3>${esc(item.title)}</h3><p>${esc(item.evidence)}</p>
      ${item.suggestion?`<p class="ri-tip"><b>AI 제안</b> ${esc(item.suggestion)}</p>`:''}
      ${item.kind==='segment'?'<small>해당 화면 분석 인원 기준 · 차이의 원인은 검증이 필요해요.</small>':''}
      ${item.kind==='comparison'&&item.comparable?'<small>이번에 관찰되지 않은 문제도 재확인이 필요해요.</small>':''}</article>`;
  }).join('');
  const compare=!diff&&s.serverId&&(s.workflow?.revision||1)>1?'<a class="rv-text-link" href="#compare">이전 회차와 비교 →</a>':'';
  return (panels?`<section class="ri-cards" aria-label="평가 요약">${panels}</section>`:'')+compare;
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

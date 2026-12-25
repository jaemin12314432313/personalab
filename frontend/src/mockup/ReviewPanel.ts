import {analyzePaths, type PathStats} from './ReportAnalysis';
import {elementsView} from './ReportVisuals';
import {screenOpening,routeList} from './AnalysisViews';
import {screenBreakdown} from './DetailReport';
import type { Study, UXReview, ReviewIssue } from '../studio/model';
import { goalFlow, outcome } from './ReportModel';
import { reactions, reactionSplit } from './ReviewReactions';
import { balanceMarkup } from './ReviewBalance';
import { insightCards } from './ReviewInsights';
import { screenFunnel } from './ScreenFunnel';
import { productFunnel } from './ProductFunnel';
import { principleRadar } from './PrincipleRadar';
import { dashboard } from './ReportDashboard';
import './review-overview.css';
import { controlName, type Visit } from './ReviewScreens';
import './review-panel.css';

const esc=(v:unknown)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const participant=(s:Study,id:number)=>s.results.find(r=>r.id===id)?.persona_id || String(id);
const evaluationNote={
  ready:'', partial:'AI 평가 일부를 반영하지 못했어요. 행동 기록과 대조한 문제만 표시해요.',
  failed:'AI가 분석을 마치지 못했어요. 저장된 행동과 자동으로 확인한 결과만 보여드려요.',
  disabled:'이 테스트는 AI 평가 없이 진행했어요. 저장된 행동과 자동으로 확인한 결과만 보여드려요.',
  empty:'분석할 행동 기록이 없어요.'
};

type Feedback=ReturnType<typeof reactions>;
export function reviewSummary(study:Study,review:UXReview,feedback=reactions(study,review),expanded=false){
  const m=review.metrics;
  const goal=!!m.reached||(study.workflow?.scope.exploration!=='site'&&goalFlow(study))||(!study.workflow && !!study.goal);
  const { visits, failed }=feedback.screens;
  const total=m.participants+m.missing;
  const audit=review.audit_counts;
  const guided=review.issues.filter(i=>i.guideline||i.fix?.reference).length;
  const summary=review.view_grouping && review.issues.length?`<div class="ur-audit">
    <strong>우선 수정 ${review.issues.filter(i=>i.priority==='우선 수정').length}건</strong>
    <span>가이드 인용 ${guided}건</span>
    <span>관찰 기록 기반 ${review.issues.length-guided}건</span>
    <details ${expanded?'open':''}><summary>근거 확인 방식</summary>
      <p>반응을 먼저 확인하고, 실제 인용한 가이드만 표시해요. 같은 사람은 문제별로 한 번만 세요.</p>
      ${audit?.checked?`<p>AI가 후보 ${audit.checked}건을 대조해 ${audit.merged||0}건을 통합하고 근거가 부족한 반응 인용 ${audit.removed_refs||0}개를 제외했어요.</p>`:''}
    </details></div>`:'';
  const stops=study.results.filter(r=>outcome(r)==='system');
  const limits=stops.filter(r=>r.act?.end.drop_reason==='MAX_TURNS').length;
  const loops=stops.filter(r=>r.act?.end.drop_reason==='NAVIGATION_LOST').length;
  const breakdown=m.stopped>0 && limits+loops===m.stopped
    ? ' ('+[limits && `행동 한도 ${limits}명`,loops && `경로 반복 ${loops}명`].filter(Boolean).join(' · ')+')'
    : '';
  const firstFailure=[...failed.values()][0];
  const sameFailure=firstFailure && [...failed.values()].every(item=>
    controlName(item)===controlName(firstFailure) && item.action.error===firstFailure.action.error);
  const target=sameFailure && controlName(firstFailure);
  const unaccounted=m.missing-[...failed.keys()].filter(id=>!study.results.some(p=>p.id===id&&p.act)).length;
  const details=`<details class="ur-stats" ${expanded?'open':''}><summary>행동 통계</summary>
    <p>${esc(study.task)} · ${goal?`목표 도달 ${m.reached}명 · `:''}${m.explored?`탐색 마침 ${m.explored}명 · `:''}${m.limited?`실행 제약 ${m.limited}명 · `:''}스스로 중단 ${m.abandoned}명 · 시스템 종료 ${m.stopped}명${breakdown}</p>
    ${feedback.rows.length?`<div class="ur-totals">
        <div class="ur-loss">불편 언급<strong>${feedback.friction}명</strong></div>
        <div class="ur-plus">긍정 언급<strong>${feedback.good}명</strong></div>
        ${goal&&m.reached?`<div>목표 도달자 중 불편 언급<strong>${feedback.reached}명 <small>/ ${m.reached}명</small></strong></div>`:''}
      </div>`:''}
    <table class="ur-table" aria-label="행동 통계"><thead><tr><th>클릭</th><th>입력</th><th>스크롤</th><th>연속 반복</th></tr></thead>
    <tbody><tr><td>${m.clicks}회</td><td>${m.fills}회</td><td>${m.scrolls}회</td><td>${m.repeated}회</td></tr></tbody></table>
    <p>연속 반복은 같은 요소를 연달아 조작한 횟수예요. 여러 화면을 오가며 같은 경로를 반복해도 탐색이 종료될 수 있어요.</p></details>`;
  const errors=failed.size?`<details class="ur-errors" ${expanded?'open':''}><summary>${target?`‘${esc(target)}’에서 ${failed.size}명 실행 중단`:`실행 오류 ${failed.size}명`}${sameFailure&&firstFailure.action.error?.includes('허용 범위 밖')?' · 요청 차단':''}</summary>
    ${[...failed.values()].map(item=>`<p><b>${esc(participant(study,item.persona_id))} · ${item.turn+1}번째 행동</b> ${esc(controlName(item))} · ${esc(item.action.error||'실행 오류')}</p>`).join('')}</details>`:'';
  return `<section class="ur-summary" aria-label="탐색 결과">
    <div class="ur-metrics">
      <div>분석한 페르소나<strong>${m.participants}<small> / ${total}명</small></strong></div>
      <div>${goal?'목표 도달':'방문 화면'}<strong>${goal?m.reached:visits.length}<small>${goal?' / '+m.participants+'명':'곳'}</small></strong></div>
      <div>${review.view_grouping?'검토할 문제':'발견한 문제'}<strong>${review.issues.length}<small>건</small></strong></div>
      <div>실행 오류<strong class="${failed.size?'ur-loss':''}">${failed.size}<small>명</small></strong></div>
    </div>
    ${summary}<div class="ur-status">${errors}${details}</div>
    ${unaccounted>0?`<p class="ur-alert">종료 기록이 없는 ${unaccounted}명은 분석에서 제외했어요.</p>`:''}
    ${m.unchecked_transitions?`<p class="ur-alert">필수 항목을 체크하지 않고 다음 화면으로 넘어간 기록이 ${m.unchecked_transitions}건 있어요.</p>`:''}
    ${evaluationNote[review.evaluation]&&!(review.evaluation==='partial'&&m.missing)?`<p class="ur-alert">${evaluationNote[review.evaluation]}</p>`:''}
    ${review.audit==='partial'||review.audit==='failed'?'<p class="ur-alert">일부 진단은 반응과 인용문을 추가로 대조하지 못했어요.</p>':''}
    ${review.improvement==='failed'?'<p class="ur-alert">일부 수정 제안을 불러오지 못했어요. 문제와 행동 기록은 남아 있어요.</p>':''}
  </section>`;
}


function reactionTable(feedback:Feedback){
  if(!feedback.rows.length)return '';
  const rows=feedback.rows.map(o=>`<tr>
    <th scope="row"><button type="button" data-rv-record="${o.id}" data-rv-record-turn="${o.turn}">${esc(o.name)} ↗</button>${o.reached?'<small>목표 도달</small>':''}</th>
    <td>${esc(o.label)}<small>${esc(o.dimension)}</small></td>
    <td>${o.polarity==='issue'?'<b class="ur-loss">불편</b>':'<b class="ur-plus">긍정</b>'}</td>
    <td>${esc(o.note)}</td>
  </tr>`).join('');
  return `<section class="ur-block"><div class="ur-caption"><h2>페르소나가 남긴 말 <span>${feedback.rows.length}건</span></h2></div>
    <div class="ur-screens ur-notes"><table class="ur-table" aria-label="페르소나 반응 원문">
      <thead><tr><th>페르소나</th><th>화면</th><th>반응</th><th>한마디</th></tr></thead><tbody>${rows}</tbody>
    </table></div></section>`;
}

function screenTable(s:Study,feedback:Feedback,selected:Visit|undefined,paths?:PathStats){
  const {visits}=feedback.screens;
  const total=Math.max(1,s.personas.length,...visits.map(v=>v.visitors.size));
  const rows=visits.map((visit,i)=>{
    const [issue,both,good,none]=reactionSplit(feedback,visit);
    const n=visit.visitors.size;
    const error=visit.failures.size;
    const stats=paths?.stats[i];
    return `<tr class="${visit===selected?'is-related':''}">
      <th scope="row"><button type="button" data-ur-screen="${i}" data-rv-focus="ur-screen-${i}" aria-pressed="${visit===selected}">${esc(stats?.label||visit.label)}</button></th>
      <td><span class="ur-meter"><i style="width:${100*n/total}%"></i></span>${n}명</td>
      <td>${visit.analyzed.size}명</td>
      ${stats?`<td>${visit.analyzed.size?(stats.actions/visit.analyzed.size).toFixed(1)+'회':'—'}</td>`:''}
      ${[issue,both,good,none].map(count=>`<td>${visit.analyzed.size?count+'명':'—'}</td>`).join('')}
      ${stats?`<td>${stats.returns.size}명</td><td>${stats.drop}명</td>`:''}
      <td class="${error?'ur-error-count':''}">${error?error+'명':'—'}</td></tr>`;
  }).join('');
  return `<section class="ur-block"><div class="ur-caption"><h2>화면별 탐색 현황</h2><small>방문 인원순</small></div>
    <div class="ur-screens ur-visits"><table class="ur-table" aria-label="화면별 반응">
      <thead><tr><th>화면</th><th>방문</th><th>분석</th>${paths?'<th>평균 행동</th>':''}<th>불편만</th><th>둘 다</th><th>긍정만</th><th>언급 없음</th>${paths?'<th>재방문</th><th>자발적 이탈</th>':''}<th>오류</th></tr></thead>
      <tbody>${rows||`<tr><td colspan="${paths?11:8}">방문 기록 없음</td></tr>`}</tbody></table></div>
    <small>방문은 오류 전 기록도 포함해요. 불편과 긍정을 함께 언급한 사람은 ‘둘 다’에만 포함해요.</small></section>`;
}

function screenProof(s:Study,feedback:Feedback,visit:Visit,cited?:ReviewIssue["evidence"][number]){
  const failure=visit.failures.values().next().value;
  const notes=feedback.rows.filter(row=>row.page===visit.id);
  const related=notes.find(row=>row.polarity==='issue'&&row.id===cited?.persona_id&&row.turn===cited.turn
    &&(cited.observation_index==null||row.index===cited.observation_index));
  const note=related || notes.find(row=>row.polarity==='issue'&&row.severity==='blocking')
    ||notes.find(row=>row.polarity==='issue')||notes[0];
  const item=(!related&&failure) || (note && s.evidence?.find(e=>e.persona_id===note.id && e.turn===note.turn-1));
  const capture=item || visit.capture;
  const good=note?.polarity==='issue'&&(!failure||related)?notes.find(n=>n.polarity==='good'):undefined;
  const img=capture?.image;
  const count=visit.failures.size;
  const sample=failure&&!related?`<b class="ur-error-count">실행 오류 · ${count}명</b>
    <p>${esc(controlName(failure))}</p><small>${esc(failure.action.error)}</small>`:
    note?`<b class="${note.polarity==='issue'?'ur-loss':'ur-plus'}">${note.polarity==='issue'?'불편':'긍정'} · ${esc(note.dimension)}</b>
    <p>“${esc(note.note)}”</p>
    <button type="button" data-rv-record="${note.id}" data-rv-record-turn="${note.turn}">${esc(note.name)} · ${note.turn}번째 행동 보기 →</button>`
    :'<small>이 화면에 남긴 반응이 없어요.</small>';
  return `<section class="ur-block"><div class="ur-caption"><h2>화면 기록</h2></div>
    <div class="ur-preview">
      ${img?`<button type="button" data-ur-zoom aria-label="${esc(visit.label)} 확대"><img src="${esc(img)}" alt="${esc(visit.label)} 화면"></button>`:''}
      <div><h3>${esc(visit.label)}</h3>${sample}
      ${good?`<div class="ur-keep"><b class="ur-plus">긍정 · ${esc(good.dimension)}</b><p>“${esc(good.note)}”</p>
      <button type="button" data-rv-record="${good.id}" data-rv-record-turn="${good.turn}">${esc(good.name)} · ${good.turn}번째 행동 보기 →</button></div>`:''}</div>
    </div></section>`;
}

export type ReviewSection='overview'|'issues'|'screens';
export function reviewPanel(s:Study,r:UXReview,section:ReviewSection,screenIndex=-1,elementIndex=0){
  const feedback=reactions(s,r);
  if(section==='overview'){
    const funnels=screenFunnel(s,feedback.screens)+productFunnel(s,feedback.screens);
    const summary=dashboard(s,r,feedback,funnels)||reviewSummary(s,r,feedback)+funnels;
    return `<div class="ur-panel"><div data-rd-part="overview">${summary}${insightCards(s,r,feedback)}${principleRadar(r)}</div></div>`;
  }
  const {visits}=feedback.screens;
  const paths=visits.length?analyzePaths(s,feedback):undefined;
  const active=visits[screenIndex]||paths?.primary?.v||visits[0];
  return `<div class="ur-panel"><div data-rd-part="screens">
    ${active&&paths?screenOpening(s,feedback,active,paths,elementsView(s,feedback,active,elementIndex)):''}
    <div class="ur-columns ur-grid">
      ${screenTable(s,feedback,active,paths)}
      ${active?screenProof(s,feedback,active):''}
    </div>
    ${screenBreakdown(s,feedback,active)}
    ${balanceMarkup(s,feedback.rows)}
    ${paths?routeList(paths):''}
    ${reactionTable(feedback)}
    </div>
  </div>`;
}

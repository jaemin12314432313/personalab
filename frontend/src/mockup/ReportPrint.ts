import {reviewPaper} from './ReviewPaper';
import {executionState} from './ExecutionState';
import { siteCoverage, siteMode } from './SiteCoverage';
import { productKindLabel } from './WorkflowView';
import { studyTitle } from '../studio/model';
import type { Study } from '../studio/model';
import { personaId } from '../studio/model';
import { analyzeReport, observationBasis, checkHypothesis, dropLabel, outcomeLabel, screenTitle, sourceTitle } from './ReportModel';
const esc=(v:unknown)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
export function printableReport(study:Study) {
  const model=analyzeReport(study);
  if(study.runMeta?.review)return reviewPaper(study,study.runMeta.review,model);
  const coverage=siteCoverage(study);
  const header=`<header><span>PersonaLab / ${executionState(study).partial?'PARTIAL EXECUTION RECORD':'UX RESEARCH REPORT'}</span><h1>${esc(studyTitle(study))}</h1><p>${esc(study.task)}</p><p>${esc(sourceTitle(study))} · ${study.runs?.act?`실행 #${study.runs.act}`:'예시 기록'}</p></header><section><h2>${executionState(study).partial?'부분 실행 기록':'탐색 요약'}</h2><p>${esc(executionState(study).message)}</p><p>${esc(productKindLabel(study))} · 대상 사용자: ${esc(study.workflow?.scope.audience?.description||"별도 설명 없음")}</p>${study.workflow?.scope.audience?.context?`<p>사용 상황: ${esc(study.workflow.scope.audience.context)}</p>`:""}<p>기록 ${model.records.length}/${model.total}명${siteMode(study)&&study.workflow?.source.site_map?' · 사이트 전반 탐색':` · 목표 도달 ${model.complete.length}명`} · 중단 ${model.dropped.length}명 · 횟수까지 살펴봄 ${model.system.length}명 · 결과 없음 ${model.pending.length}명</p></section>`;
  const source=`<footer>출처: ${esc(sourceTitle(study))}. ${study.reportSource==='ui-mock'?'UI Mock Data':study.reportSource==='local-demo'?'직접 구성한 연결 점검 예시':'Synthetic User Response'}. 실제 사용자 응답·실제 전환율과 구분합니다. 체류 시간·시선·만족도는 측정하지 않았습니다. ${esc(observationBasis(study))}</footer>`;
  const pages=`${coverage?`<section><h2>발견한 페이지와 확인 범위</h2><p>구조 확인 ${coverage.checked}개 · ${coverage.hasAddresses?`페르소나 방문 ${coverage.visited}개 · 페르소나 미방문 ${coverage.unvisited}개`:"주소별 방문 확인 불가"}</p><ul>${coverage.pages.map(p=>`<li>${esc(p.label)} · ${esc(p.url)} · ${p.state==='loaded'?'구조 확인':p.state==='error'?'접근 실패':'구조 미확인'} / ${coverage.hasAddresses?p.visitors.length+"명 방문":"방문 확인 불가"}${p.issues?.length?' · '+p.issues.map(i=>esc(i.label)).join(', '):''}</li>`).join('')}</ul><p>발견한 목록 기준이며 사이트 전체 대비 비율이 아닙니다.</p></section>`:''}`;

  return `${header}<section><h2>핵심 발견과 확인 제안</h2>${model.findings.map((f,i)=>`<article><h3>${i+1}. ${esc(screenTitle(study,f.screen))} · ${esc(dropLabel(f.code))}</h3><p>${f.records.length}/${model.records.length}명에서 기록. 화면 ${esc(f.screen)}</p>${f.records.map(r=>`<blockquote><b>${esc(r.persona_id)}</b> — ${esc([...r.act.events].reverse().find(e=>e.action==='abandon')?.reason||'중단 이유 원문 없음')}</blockquote>`).join('')}<p><b>다음 확인 제안:</b> ${esc(checkHypothesis(f.code))}</p><small>수정 효과가 입증된 결론이 아닌 검토 가설입니다.</small></article>`).join('')||'<p>집계할 사용자 중단 기록이 없습니다.</p>'}</section>${pages}<section><h2>확인한 화면</h2><table><thead><tr><th>화면</th><th>방문 인원</th><th>중단 / 횟수까지</th></tr></thead><tbody>${model.coverage.map(c=>`<tr><td>${esc(c.screen.id)} ${esc(c.screen.label)}</td><td>${c.arrived||'미확인'}</td><td>${c.stopped} / ${c.system}</td></tr>`).join('')}</tbody></table></section><section><h2>페르소나별 탐색 결과</h2>${study.personas.map(p=>{
    const r=study.results.find(r=>r.id===p.id),act=r?.act;
    const last=act?.end.screen||act?.events.at(-1)?.screen||act?.path.at(-1);
    return `<p><b>${esc(personaId(p))}</b> · ${esc(outcomeLabel(r))}${act?` · 행동 ${act.events.length}회`:''}${last?` · 마지막 화면 ${esc(screenTitle(study,last))}`:''}</p>`;
  }).join('')}</section>${source}`;
}
export function printReport(study:Study) {
  document.getElementById('personalabPrintReport')?.remove();
  const paper=document.createElement('div');paper.id='personalabPrintReport';paper.innerHTML=printableReport(study);document.body.append(paper);
  const originalTitle=document.title;
  const title=[studyTitle(study),'UX 리포트',study.runs?.act].filter(Boolean).join(' - ');
  document.title=title;
  const cleanup=()=>{
    window.removeEventListener('afterprint',cleanup);
    paper.remove();
    if(document.title===title)document.title=originalTitle;
  };
  window.addEventListener('afterprint',cleanup);
  const show=()=>{
    if(!paper.isConnected)return;
    try{window.print();}catch(error){cleanup();throw error;}
  };
  // Print only after the captures have finished loading, including cached data URLs.
  const pending=[...paper.querySelectorAll('img')].filter(img=>!img.complete&&img.decode);
  if(!pending.length)show();
  else void Promise.allSettled(pending.map(img=>img.decode())).then(show);
}

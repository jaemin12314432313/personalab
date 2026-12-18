import type {Study,UXReview} from '../studio/model';
import {esc} from './ReportDetailUI';
import {outcome} from './ReportModel';
import './review-checks.css';

const status={screen:'화면 확인',control:'버튼 확인',related:'관련 화면',unknown:'미확인'};

export function verificationLine(r:UXReview){
  const audit=r.audit_counts;
  if(audit?.confirmed==null)return '';
  return `<div class="pl-verification">
    <strong>근거 확인 ${r.issues.length}건</strong><span>추가 확인 ${r.pending_checks?.length||0}건</span>
    <span>제외 ${audit.excluded||0}건</span>${audit.merged?`<span>중복 통합 ${audit.merged}건</span>`:''}
    ${audit.pictured_issues!=null&&r.issues.length?`<small>검토에 실제 화면 첨부 ${audit.pictured_issues}/${r.issues.length}건</small>`:'<small>근거가 확인된 문제만 개선 후보에 포함</small>'}</div>`;
}

export function qualityDetails(s:Study,r:UXReview,paper=false){
  const pending=r.pending_checks||[],features=r.feature_checks||[];
  const tasks=Object.entries(r.task_checks||{}),guard=r.limitations?.SCENARIO_GUARD;
  const follow=r.followup_checks||[];
  const exits=s.results.flatMap(person=>{
    const last=person.act?.events.at(-1);
    if(outcome(person)!=='drop'||last?.action!=='abandon')return [];
    const linked=r.issues.filter(issue=>issue.evidence.some(ref=>
      ref.persona_id===person.id&&ref.turn===last.turn));
    const name=esc(person.persona_id||person.id);
    const label=`${name} · ${last.turn}번째`;
    const record=paper?label:`<button type="button" data-rv-record="${person.id}" data-rv-record-turn="${last.turn}">${label} ↗</button>`;
    return [`<tr><td>${record}</td><td>${esc(last.reason||'이탈 사유 미기록')}</td>
      <td>${linked.length?linked.map(i=>esc(i.title)).join('<br>'):'연결된 문제 없음'}</td></tr>`];
  });
  if(!pending.length&&!features.length&&!tasks.length&&!guard&&!follow.length&&!exits.length)return '';
  const people=r.metrics.participants;
  const milestones=tasks.map(([title,n])=>`<div><span>${esc(title)}</span>
    <b>${n}<small> / ${people}명</small></b>
    <i><i style="width:${people?100*n/people:0}%"></i></i></div>`).join('');
  const rows=pending.map(item=>{
    const refs=item.evidence.map(ref=>{
      const name=`${esc(s.results.find(p=>p.id===ref.persona_id)?.persona_id||ref.persona_id)} · ${ref.turn}번째`;
      return paper?name:`<button type="button" data-rv-record="${ref.persona_id}" data-rv-record-turn="${ref.turn}">${name} ↗</button>`;
    });
    return `<tr><td>${esc(item.label)}</td><td><b>${esc(item.title)}</b>
      ${item.evidence[0]?.note?`<small>“${esc(item.evidence[0].note)}”</small>`:''}</td>
      <td>${esc(item.reason)}</td><td>${refs.join(paper?'<br>':' ')}</td></tr>`;
  }).join('');
  const controls=features.map(item=>`<tr><td>${esc(item.name)}</td><td>${status[item.preflight]}</td>
    <td>${esc(item.label||'—')}</td><td>${item.label?item.seen+'명':'—'}</td>
    <td>${item.label?item.acted+'명':'—'}</td></tr>`).join('');
  return `<div class="pl-checks">
    ${rows?`<h3>추가 확인 <small>${pending.length}건</small></h3>
      <table><thead><tr><th>화면</th><th>검토할 관찰</th><th>보류 사유</th><th>행동 기록</th></tr></thead>
      <tbody>${rows}</tbody></table>`:''}
    ${exits.length?`<h3>자발적 이탈 시점 <small>${exits.length}명</small></h3>
      <p>같은 행동에서 확인한 문제와 페르소나가 밝힌 이탈 이유는 다를 수 있습니다.</p>
      <table><thead><tr><th>행동 기록</th><th>AI 페르소나의 이탈 이유</th><th>같은 행동에서 확인한 문제</th></tr></thead>
      <tbody>${exits.join('')}</tbody></table>`:''}
    ${milestones?`<h3>과제 진행 <small>종료 기록 ${people}명 기준</small></h3>
      <div class="pl-milestones">${milestones}</div><p>각 단계가 확인된 인원입니다. 기록이 없는 단계는 성공 여부를 판단할 수 없어요.</p>`:''}
    ${guard?`<p class="pl-guard">실행기 제한 · ${guard}명　선택값과 지정한 상황이 달라 실행기가 확정을 제한한 기록입니다. 제한 자체는 앱 불편에서 제외했어요.</p>`:''}
    ${follow.length?`<h3>이탈 후 기능 확인 <small>${follow.length}명</small></h3>
      <p>이탈 이후 검증 담당 AI가 확인한 결과예요. 자연 탐색과 이탈률, 개선 후보 집계에서는 제외했어요.</p>
      <table><thead><tr><th>페르소나</th><th>이탈 시점</th><th>추가 행동</th><th>추가로 확인한 단계</th><th>종료</th></tr></thead>
      <tbody>${follow.map(c=>`<tr><td>${esc(s.results.find(p=>p.id===c.persona_id)?.persona_id||c.persona_id)}</td>
        <td>${c.exit_turn}번째</td><td>${c.actions}회</td><td>${esc(c.checks.join(' · ')||'추가 확인 없음')}<small>${esc(c.last_action)}</small></td>
        <td>${esc(c.status)}</td></tr>`).join('')}</tbody></table>`:''}
    ${controls?`<h3>${features.some(f=>f.records?.length)?'선택한 기능별 요소 조작':'선택한 기능별 기록'}</h3>
      <table><thead><tr><th>테스트 기능</th><th>사전 수집</th><th>대조한 요소</th><th>요소 표시</th><th>요소 조작</th></tr></thead>
      <tbody>${controls}</tbody></table><p>요소 조작은 표에 적힌 버튼이나 입력칸을 사용한 인원입니다. 다른 경로로 완료한 사람은 이 수치에 포함되지 않을 수 있어요. ${milestones?'완료 인원은 위의 과제 진행에서 확인하세요. ':''}— 는 대조할 요소가 없는 경우입니다.</p>`:''}
    </div>`;
}

export function featureResults(s:Study,r:UXReview,paper=false) {
  const features=(r.feature_checks||[]).filter(f=>f.confirmed!=null&&f.records?.length);
  if(!features.length)return '';
  const names=new Map(s.results.map(p=>[p.id,p.persona_id]));
  const total=r.metrics.participants;
  const completed=s.results.filter(p=>features.every(f=>f.records?.some(rec=>rec.persona_id===p.id&&rec.state==='confirmed'))).length;
  const rows=features.map(f=>{
    const n=f.confirmed||0;
    const records=f.records||[];
    const cell=(kind:'confirmed'|'attempted'|'seen'|'unseen')=>{
      const group=records.filter(item=>item.state===kind);
      if(!group.length)return '<span class="fr-none">—</span>';
      return group.map(rec=>{
        const name=esc(names.get(rec.persona_id)||rec.persona_id);
        const title=rec.turn?esc(name+' · '+rec.turn+'번째 행동 · '+(rec.proof||'마지막 확인 기록')):'';
        return paper||!rec.turn?'<span>'+name+'</span>':`<button data-rv-record="${rec.persona_id}" data-rv-record-turn="${rec.turn}" title="${title}" type="button">${name} ↗</button>`;
      }).join(' ');
    };
    const bar=records.map((x)=>`<i data-state="${x.state}" title="${esc(names.get(x.persona_id))} · ${{confirmed:'수행 확인',attempted:'조작 후 미확인',seen:'요소 표시',unseen:'미도달'}[x.state]}"></i>`).join('');
    return `<tr><th scope="row">${esc(f.name)}<small>${esc(f.success)}</small></th><td>${status[f.preflight]}</td>
      <td><b>${n}</b> / ${total}명<div class="fv-bar">${bar}</div></td>
      <td>${cell('attempted')}</td><td>${cell('seen')}</td><td>${cell('unseen')}</td></tr>`;
  }).join('');
  return `<div class="fv-out"><div class="fv-title">선택한 기능별 수행 결과 <small>${features.length}개 모두 수행 ${completed} / ${total}명 · 이탈 후 검증 제외</small></div>
    <div class="fv-grid"><table><thead><tr><th>기능 · 확인 기준</th><th>사전 수집</th><th>수행 확인</th><th>조작 후 미확인</th><th>요소만 표시</th><th>미도달</th></tr></thead>
      <tbody>${rows}</tbody></table></div><p>실행 중 완료 근거가 남은 경우만 수행으로 집계해요. 미도달은 연결된 요소나 행동 기록이 없는 경우예요.${paper?'':' 페르소나별 분석에서 해당 행동을 열 수 있어요.'}</p></div>`;
}

export function featureMatrix(s:Study,r:UXReview,paper=false){
  const all=(r.feature_checks||[]).filter(f=>f.records?.length);
  if(!all.length)return '';
  const width=paper?5:Math.max(1,all.length);
  return Array.from({length:Math.ceil(all.length/width)},(_,i)=>{
    const features=all.slice(i*width,(i+1)*width);
    const rows=s.results.map(p=>{
      const cells=features.map(f=>{
        const rec=f.records?.find(row=>row.persona_id===p.id);
        const label=!rec?'기록 없음':rec.state==='confirmed'?rec.turn+'번째':rec.state==='attempted'?'조작 후 미확인':rec.state==='seen'?'요소만 표시':'미도달';
        const go=rec?.turn&&!paper;
        return `<td class="fv-${rec?.state}">${go?`<button type="button" data-rv-record="${p.id}" data-rv-record-turn="${rec.turn}">${label} ↗</button>`:label}</td>`;
      });
      return `<tr><th scope="row">${esc(p.persona_id)}</th>${cells.join('')}</tr>`;
    });
    return `<div class="fv-out"><div class="fv-title">개인별 기능 확인 기록 <small>처음 완료가 확인된 행동 순서</small></div><div class="fv-grid"><table><thead><tr><th>페르소나</th>${features.map(f=>`<th>${esc(f.name)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div></div>`;
  }).join('');
}

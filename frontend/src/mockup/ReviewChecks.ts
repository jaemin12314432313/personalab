import type {Study,UXReview} from '../studio/model';
import {esc} from './ReportDetailUI';
import {outcome} from './ReportModel';
import './review-checks.css';

export function mainResult(s:Study,r:UXReview){
  const n=r.metrics.participants;
  if(!n)return;
  const scope=s.workflow?.scope;
  const saved=r.task_checks?.['상품 저장'];
  const goal=scope?.exploration==='journey'&&(scope.goal_text||scope.goal_url);
  const count=goal?r.metrics.reached:saved;
  if(count==null)return;
  return {label:goal?'목표 도달':'상품 등록 완료',count,n,rate:Number((count*100/n).toFixed(1))};
}

export function resultGuide(s:Study,r:UXReview){
  const result=mainResult(s,r);
  if(!result)return '';
  const {label,count,n}=result;
  const detail=r.task_checks?.['등록한 상품 상세 확인'];
  const lines=[label==='목표 도달'?`${n}명 중 ${count}명이 목표에 도달했어요.`:
    detail!=null&&detail===count&&count>0?`${n}명 중 ${count}명이 상품을 등록하고 상세 화면까지 확인했어요.`:
    `상품 등록 완료 ${count}명${detail!=null?` · 등록한 상품 상세 확인 ${detail}명`:''} (전체 ${n}명)`];
  const exits=s.results.filter(p=>p.act&&outcome(p)==='drop');
  if(exits.length){
    const screens=exits.map(p=>p.act?.events.at(-1)?.screen);
    const names=screens.map(id=>id&&r.page_labels?.[r.page_by_screen?.[id]||id]);
    const place=names[0]&&names.every(x=>x===names[0])?names[0].replace(/\s*화면$/,'')+' 화면에서 ':'';
    lines.push(`${place}${exits.length}명이 이탈했어요.`);
  }
  return lines.join('　');
}

function hasRecords(f:NonNullable<UXReview['feature_checks']>[number]){
  return f.confirmed!=null&&!!f.records?.length;
}

export function taskResults(r:UXReview){
  const n=r.metrics.participants;
  const steps=['지정 시장 일치','사진 첨부','등록 요청','상품 저장','등록한 상품 상세 확인'];
  const tasks=Object.entries(r.task_checks||{}).sort(([a],[b])=>steps.indexOf(a)-steps.indexOf(b));
  if(!n||!tasks.length)return '';
  const stages=tasks.map(([name,value])=>`<div><span>${esc(name)}</span>
    <b>${value}<small> / ${n}명</small></b>
    <i><i style="width:${100*value/n}%"></i></i></div>`).join('');
  return `<div class="fv-tasks">
    <div class="fv-title">${r.task_checks?.['상품 저장']!=null?'상품 등록 과정':'단계별 확인 인원'}</div>
    <div class="pl-milestones">${stages}</div></div>`;
}

export function qualityDetails(s:Study,r:UXReview,paper=false){
  const pending=r.pending_checks||[],features=(r.feature_checks||[]).filter(f=>!hasRecords(f));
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
  if(!pending.length&&!features.length&&!follow.length&&!exits.length)return '';
  const rows=pending.map(item=>{
    const refs=item.evidence.map(ref=>{
      const name=`${esc(s.results.find(p=>p.id===ref.persona_id)?.persona_id||ref.persona_id)} · ${ref.turn}번째`;
      return paper?name:`<button type="button" data-rv-record="${ref.persona_id}" data-rv-record-turn="${ref.turn}">${name} ↗</button>`;
    });
    return `<tr><td>${esc(item.label)}</td><td><b>${esc(item.title)}</b>
      ${item.evidence[0]?.note?`<small>“${esc(item.evidence[0].note)}”</small>`:''}</td>
      <td>${esc(item.reason)}</td><td>${refs.join(paper?'<br>':' ')}</td></tr>`;
  }).join('');
  const controls=features.map(item=>{
    const alt=(item.confirmed??0)>0&&item.acted===0&&item.label;
    return `<tr><td>${esc(item.name)}</td><td><b>${item.confirmed??'—'}${item.confirmed!=null?'명':''}</b></td>
      <td>${esc(item.success||'—')}</td><td>${esc(item.label||'—')}</td>
      <td>${item.label?item.acted+'명':'—'}${alt?'<small>다른 경로로 수행</small>':''}</td></tr>`;
  }).join('');
  return `<div class="pl-checks">
    ${rows?`<h3>추가 확인 <small>${pending.length}건</small></h3>
      <table><thead><tr><th>화면</th><th>검토할 관찰</th><th>추가 확인이 필요한 이유</th><th>행동 기록</th></tr></thead>
      <tbody>${rows}</tbody></table>`:''}
    ${exits.length?`<h3>자발적 이탈 시점 <small>${exits.length}명</small></h3>
      <p>같은 행동에서 확인한 문제와 페르소나가 밝힌 이탈 이유는 다를 수 있습니다.</p>
      <table><thead><tr><th>행동 기록</th><th>AI 페르소나의 이탈 이유</th><th>같은 행동에서 확인한 문제</th></tr></thead>
      <tbody>${exits.join('')}</tbody></table>`:''}
    ${follow.length?`<h3>이탈 후 기능 확인 <small>${follow.length}명</small></h3>
      <p>이탈 이후 검증 담당 AI가 확인한 결과예요. 자연 탐색과 이탈률, 개선 후보 집계에서는 제외했어요.</p>
      <table><thead><tr><th>페르소나</th><th>이탈 시점</th><th>추가 행동</th><th>추가로 확인한 단계</th><th>종료</th></tr></thead>
      <tbody>${follow.map(c=>`<tr><td>${esc(s.results.find(p=>p.id===c.persona_id)?.persona_id||c.persona_id)}</td>
        <td>${c.exit_turn}번째</td><td>${c.actions}회</td><td>${esc(c.checks.join(' · ')||'추가 확인 없음')}<small>${esc(c.last_action)}</small></td>
        <td>${esc(c.status)}</td></tr>`).join('')}</tbody></table>`:''}
    ${controls&&!paper&&!r.feature_checks?.some(hasRecords)?taskResults(r):''}
    ${controls?`<h3>기능 수행과 버튼 사용 <small>실행 기록 ${features.length}개 기능</small></h3><table><thead><tr><th>기능</th><th>수행 확인</th><th>완료 근거</th><th>대조한 화면 요소</th><th>해당 요소 직접 조작</th></tr></thead><tbody>${controls}</tbody></table><p>기능을 수행한 인원과 해당 버튼을 직접 누른 인원은 다를 수 있어요.</p>`:''}
    </div>`;
}

export function featureMatrix(s:Study,r:UXReview,paper=false){
  const all=(r.feature_checks||[]).filter(f=>f.records?.length);
  if(!all.length)return '';
  if(all.length>5&&!paper){
    const states={confirmed:'완료',attempted:'조작',seen:'표시',unseen:'—'};
    const people=s.results.filter(p=>all.some(f=>f.records?.some(x=>x.persona_id===p.id)));
    const rows=all.map(f=>`<tr><th scope="row">${esc(f.name)}</th>${people.map(p=>{
      const rec=f.records?.find(row=>row.persona_id===p.id);
      const label=states[rec?.state||'unseen'];
      return `<td class="fv-${rec?.state||'unseen'}">${rec?.turn?`<button type="button" data-rv-record="${p.id}" data-rv-record-turn="${rec.turn}" title="${esc(p.persona_id)} · ${esc(f.name)} · ${rec.turn}번째 행동">${label}</button>`:label}</td>`;
    }).join('')}</tr>`).join('');
    return `<div class="fv-out fv-wide"><div class="fv-title">개인별 기능 확인 기록 <small>조작은 완료 미확인, 표시는 화면에만 보인 경우예요. —는 기록이 없어요.</small></div>
      <div class="fv-grid"><table><thead><tr><th>기능</th>${people.map(p=>`<th>${esc(p.persona_id)}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div></div>`;
  }
  const width=paper?5:all.length;
  return Array.from({length:Math.ceil(all.length/width)},(_,i)=>{
    const features=all.slice(i*width,(i+1)*width);
    const rows=s.results.map(p=>{
      const cells=features.map(f=>{
        const rec=f.records?.find(row=>row.persona_id===p.id);
        const label=!rec?'기록 없음':rec.state==='confirmed'?(rec.turn?'완료 · '+rec.turn+'번째':'완료'):rec.state==='attempted'?'조작 후 미확인':rec.state==='seen'?'화면에만 표시':'기록 없음';
        const go=rec?.turn&&!paper;
        return `<td class="fv-${rec?.state}">${go?`<button type="button" data-rv-record="${p.id}" data-rv-record-turn="${rec.turn}">${label} ↗</button>`:label}</td>`;
      });
      return `<tr><th scope="row">${esc(p.persona_id)}</th>${cells.join('')}</tr>`;
    });
    return `<div class="fv-out"><div class="fv-title">개인별 기능 확인 기록 <small>숫자는 완료가 확인된 행동 순서예요.</small></div><div class="fv-grid"><table><thead><tr><th>페르소나</th>${features.map(f=>`<th>${esc(f.name)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div></div>`;
  }).join('');
}

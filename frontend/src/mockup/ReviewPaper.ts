import {featureResults,featureMatrix} from './ReviewChecks';
import {personaId,studyTitle,type Study,type UXReview,type ReviewIssue,type Result} from '../studio/model';
import {analyzeReport,dropLabel,outcome,outcomeLabel,sourceTitle} from './ReportModel';
import {executionState} from './ExecutionState';
import {issueFollowup,analyzePaths,percent,screenName,type Feedback} from './ReportAnalysis';
import {reactionSplit,reactions} from './ReviewReactions';
import {comparisonGroups,representativeNotes,exploration,journeyRows} from './ReportDetailViews';
import {screenInsights} from './ElementAnalysis';
import {getDecision} from './ReportDecision';
import {evidenceRect} from './ReportDashboard';
import {esc,shortLabel,reviewAudit,visibleIssue,proposalStatus} from './ReportDetailUI';
import {qualityDetails,verificationLine} from './ReviewChecks';
import './review-paper.css';

type Summary=ReturnType<typeof analyzeReport>;
const bar=(n:number,total:number)=>`<span class="track"><i style="width:${total?Math.min(100,100*n/total):0}%"></i></span>`;
const label=(f:Feedback,id?:string|null)=>{
  const v=id&&f.screens.byScreen.get(id);
  return v?esc(screenName(v,f.screens.visits)):'화면 미확인';
};
const table=(head:string[],rows:string,cls='')=>`<table class="${cls}"><thead><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>`;
const category=(name:string)=>`<span class="tag${name==='우선 수정'?' hot':name==='추가 검토'?' muted':''}">${esc(name)}</span>`;
const chapter=(n:string,title:string,info:string)=>`<h2 data-number="${n}">${title}<small>${info}</small></h2>`;
const state=(r?:Result)=>outcome(r)==='drop'?'자발적 이탈':r?.act?.end.drop_reason==='MAX_TURNS'?'행동 한도 도달':outcomeLabel(r);

function summary(s:Study,r:UXReview,m:Summary,f:Feedback){
  const count=m.records.length;
  const kpi=[['분석 인원',count+'명'],['방문 화면',f.screens.visits.length+'곳'],['개선 후보',r.issues.length+'건'],['자발적 이탈률',percent(m.dropped.length,count)]];
  const focus=r.issues.filter(q=>q.priority==='우선 수정');
  const featured=(focus.length?focus:[...r.issues].sort((a,b)=>b.affected-a.affected)).slice(0,3);
  const issues=featured.map(q=>{
    const {exposed}=f.screens.scope(q);
    return `<tr><th>${esc(q.label)}<b>${esc(q.title)}</b></th>
      <td>${q.affected} / ${exposed}명${bar(q.affected,exposed)}</td><td>${esc(q.fix?.change||q.fix?.steps?.[0]||proposalStatus(q))}</td></tr>`;
  }).join('');
  const drops=m.dropped.slice(0,3).map(person=>{
    const event=person.act.events.at(-1);
    const note=event?.action==='abandon'?event.reason:'';
    return `<tr><th>${esc(person.persona_id)}<small>${label(f,event?.screen||person.act.end.screen)}${event?' · '+event.turn+'번째 행동':''}</small></th>
      <td>${note?`“${esc(note)}”`:esc(dropLabel(person.act.end.drop_reason))}</td></tr>`;
  }).join('');
  const journey=r.journey_counts;
  const limits=[['화면 평가',r.evaluation],['흐름 평가',r.journey_evaluation],['개선안',r.improvement],['근거 대조',r.audit]]
    .filter(([,status])=>status==='partial'||status==='failed'||status==='disabled')
    .map(([stage,status])=>stage+(status==='partial'?' 일부 반영':' 미반영'));
  if(journey?.total)limits.push(`흐름 평가 ${journey.checked??0}/${journey.total}명`);
  return `<div class="paper-head">
    <div class="eyebrow">${executionState(s).partial?'부분 실행 기록':'AI 페르소나 테스트'}</div>
    <h1>${esc(studyTitle(s))}</h1><p>${esc(s.task)}</p>
    <div class="figures">${kpi.map(([key,val])=>`<div>${key}<b>${val}</b></div>`).join('')}</div>
    <p class="note">${m.complete.length?'목표 도달 '+m.complete.length+'명':''}${m.explored.length?`　·　탐색 마침 ${m.explored.length}명`:''}${m.limited.length?`　·　실행 제약 ${m.limited.length}명`:''}　·　시스템 종료 ${m.system.length}명　·　자발적 이탈 ${m.dropped.length}명　·　기록 없음 ${m.pending.length}명</p>
    ${issues?`<h3>${focus.length?'우선 수정':'주요 개선 후보'} <small>${featured.length}건 · 관련 인원 / 화면 분석 인원</small></h3>
    ${table(['화면과 문제','관련 인원','개선 방향'],issues,'highlights')}`:''}
    ${drops?`<h3>이탈한 순간 <small>${m.dropped.length>3?'대표 3명':m.dropped.length+'명'} · 종료 시점의 기록</small></h3>
    ${table(['페르소나와 화면','이탈 사유'],drops,'departures')}`:''}
    <div class="scope">${esc(sourceTitle(s))}${limits.length?'　·　'+limits.join('　·　'):''}
    <p>AI 페르소나의 탐색 기록입니다. 이탈률은 종료 기록이 있는 ${count}명을 기준으로 하며 실제 고객의 전환율을 예측하지 않습니다.</p></div>
  </div>`;
}

const actions={click:'클릭',fill:'입력',scroll:'스크롤',hover:'가리키기',drag:'끌기',long_press:'길게 누르기',abandon:'자발적 이탈'};
function issueCard(s:Study,r:UXReview,q:ReviewIssue,f:Feedback){
  const {exposed}=f.screens.scope(q);
  const refs=q.evidence;
  const ref=refs.find(e=>e.note?.trim())||refs[0];
  const person=ref&&s.results.find(row=>row.id===ref.persona_id);
  const event=person?.act?.events.find(e=>e.turn===ref.turn&&e.screen===ref.screen);
  const next=event&&person?.act?.events.find(e=>e.turn>event.turn);
  const shot=ref&&s.evidence?.find(e=>e.persona_id===ref.persona_id&&e.screen.id===ref.screen&&e.turn===ref.turn-1);
  const rect=evidenceRect(shot,ref?.element??q.element);
  const image=shot?.image;
  const capture=image&&/^(?:data:image\/(?:png|jpeg|webp|gif);base64,|blob:|\/(?!\/))/.test(image)
    ?`<div class="capture"><span><img alt="${esc(q.label)}" src="${esc(image)}">${rect?`<i style="${rect}"></i>`:''}</span></div>`:'';
  const observation=ref?.note?.trim()||event?.reason;
  const follow=issueFollowup(s,q);
  const row=(title:string,content:string,css='')=>content?`<div class="line ${css}"><b>${title}</b><div>${content}</div></div>`:'';
  const proposal=[...new Set([q.fix?.change,...(q.fix?.steps||[])].map(v=>v?.trim()).filter(Boolean))].map(esc).join('<br>');
  const sources=[...new Set([q.guideline,q.fix?.reference].map(v=>v?.citation||v?.title).filter(Boolean))];
  const criteria=[r.principles[q.principle],...sources].filter(Boolean).map(esc).join(' · ');
  const detail=ref?`${esc(person?.persona_id||ref.persona_id)} · ${ref.turn}번째 행동${next?`　→　${label(f,next.screen)} · ${actions[next.action]||'다음 행동'}`:''}`:'';
  const status=getDecision(s,q.page,q.key);
  return `<article class="issue">
    <div class="issue-top">${category(q.priority)} ${esc(q.area)}　${esc(q.label)}${status!=='검토 전'?' · '+esc(status):''}
    ${q.basis?`<span>·　${esc(q.basis)}</span>`:''}
    <strong>관련 ${q.affected} / ${exposed}명</strong>${bar(q.affected,exposed)}</div>
    <h4>${esc(q.title)}</h4>
    <div class="case">${capture}<div class="case-text">
      ${row('당시 화면 안내',ref?.visible_notices?.map(esc).join('<br>')||'')}
      ${observation?`<div class="quote">“${esc(observation)}”<small>${detail}</small></div>`:''}
      ${row('원인 가설',esc(q.hypothesis))}
      ${row('개선 제안',proposal||proposalStatus(q),'change')}
      ${row('수정 후 확인',esc(q.fix?.retest),'check')}
      ${follow.n?`<p class="trace">첫 관찰 이후　계속 ${follow.moved}명　·　바로 이탈 ${follow.stopped}명　·　기타 종료 ${follow.ended}명${follow.dropped>follow.stopped?`　(계속한 뒤 이탈 ${follow.dropped-follow.stopped}명)`:''}</p>`:''}
      ${criteria?`<small>평가 기준　${criteria}</small>`:''}
    </div></div>
  </article>`;
}

function screenChapter(s:Study,f:Feedback){
  const {stats}=analyzePaths(s,f);
  if(!stats.length)return '<p>저장된 방문 기록이 없습니다.</p>';
  const rows=stats.map(({v,label,returns,drop})=>{
    const split=reactionSplit(f,v);
    return `<tr><th>${esc(label)}</th><td>${v.visitors.size}</td><td>${v.analyzed.size}</td>
      <td><div class="stack">${split.map(n=>`<i style="flex:${n}"></i>`).join('')}</div></td>
      ${split.map(n=>`<td>${v.analyzed.size?n:'—'}</td>`).join('')}<td>${returns.size}</td><td class="${drop?'loss':''}">${drop}</td></tr>`;
  }).join('');
  const {dims,pages,repeats}=screenInsights(s,f);
  const heat=stats.map(({v,label,i})=>{
    return `<tr><th>${esc(label)}</th>${pages[i].counts.map(n=>{
      return `<td><div style="background:rgba(244,119,70,${n&&v.analyzed.size ? .08+.42*n/v.analyzed.size : 0})">${v.analyzed.size?n:'—'}</div></td>`;
    }).join('')}</tr>`;
  }).join('');
  const repeatExamples=repeats.slice(0,3).map(item=>{
    const person=s.results.find(row=>row.id===item.id);
    return `<tr><th>${esc(stats[item.screen].label)}<b>${esc(shortLabel(item.label))}</b></th>
      <td>${esc(person?.persona_id||item.id)}<small>${item.turn}번째 행동</small></td><td>“${esc(item.reason)}”</td></tr>`;
  });
  const controls=stats.map(({v,label,i})=>{
    const data=pages[i].controls;
    const examples=pages[i].examples.map(o=>{
      const key=o.polarity;
      return `<p><b class="${key==='issue'?'loss':'plus'}">${key==='issue'?'불편':'긍정'}</b> “${esc(o.note)}” <small>${esc(o.name)} · ${o.turn}번째 행동</small></p>`;
    }).join('');
    const elements=data.data.map(x=>{
      return `<tr><th>${esc(shortLabel(x.label))}</th><td>${x.used.size}</td><td>${x.count}</td><td>${x.inputs}</td><td>${x.repeated}</td>
        <td>${x.unused??'—'}</td><td class="${x.friction.size?'loss':''}">${data.reactions?x.friction.size:'—'}</td></tr>`;
    }).join('');
    if(!elements&&!examples)return '';
    return `<section class="control-set"><h4>${esc(label)} <small>분석 ${v.analyzed.size}명</small></h4>
      ${elements?table(['화면 요소','사용','클릭(회)','입력(회)','반복 클릭','노출 후 미사용','불편 언급'],elements,'controls'):''}
      ${examples?`<div class="examples">${examples}</div>`:''}</section>`;
  }).join('');
  return `<h3>페르소나별 화면 반응 <small>단위 명 · 화면별로 한 사람을 한 번만 집계</small></h3>
    ${table(['화면','방문','분석','반응 분포','불편만','둘 다','긍정만','무언급','재방문','이탈'],rows,'visits')}
    <p class="note">반응 분포는 불편만, 둘 다, 긍정만, 언급 없음 순입니다. 이탈은 해당 화면에서 자발적으로 종료한 인원입니다.</p>
    ${dims.length?`<h3>화면별 불편 항목 <small>색이 진할수록 화면 분석 인원 중 언급 비율이 높습니다.</small></h3>
    ${table(['화면',...dims.map(esc)],heat,'heat')}`:''}
    ${controls?`<div class="element-section"><h3>요소별 행동 분석 <small>단위 명 · 클릭과 입력은 횟수</small></h3>
    <p class="note">반복 클릭은 2회 이상 누른 인원입니다. 노출 후 미사용은 저장된 화면에 요소가 보였지만 조작 기록이 없는 인원입니다. —는 확인할 수 없는 값입니다.</p></div>${controls}
    ${repeatExamples.length?`<section class="examples-table"><h3>같은 요소를 다시 누른 순간 <small>두 번째 클릭의 행동 원문 · 대표 ${repeatExamples.length}건</small></h3>
      ${table(['화면과 요소','페르소나','다시 누른 이유'],repeatExamples.join(''),'repeats')}</section>`:''}`:''}`;
}

function personaChapter(s:Study,r:UXReview,f:Feedback){
  const {comparisons,selected}=comparisonGroups(s,r,f);
  const groups=comparisons.filter(c=>selected.has(c.key));
  const problems=(groups[0]?.rows||[]).filter(row=>row.aligned&&row.reaction&&row.issue.affected>=2)
    .sort((a,b)=>b.issue.affected-a.issue.affected).slice(0,3);
  const comparisonsTable=groups.map(group=>group.bands.map((band,i)=>{
    const counts=problems.map(p=>{
      const {n,count}=group.rows[p.i].cells[i];
      return `<td>${n?`${count} / ${n}${n>=3?bar(count,n):''}`:'—'}</td>`;
    }).join('');
    return `<tr><th>${esc(group.title)}<b>${esc(band.label)}</b></th><td>${band.n}명</td><td>${band.average.toFixed(1)}회</td><td>${band.drop}명</td>${counts}</tr>`;
  }).join('')).join('');
  const gaps=groups.map(({title,largest})=>{
    if(!largest?.low)return '';
    const {issue,high,low,gap}=largest;
    return `<div class="gap"><b>${esc(title)}　${gap}%p 차이</b>　${esc(issue.title)}
    <small>${esc(high.label)}　${high.count} / ${high.n}명 (${percent(high.count,high.n)})　　${esc(low.label)}　${low.count} / ${low.n}명 (${percent(low.count,low.n)})</small></div>`;
  }).join('');
  const pick=representativeNotes(s,r,f);
  const ids=[...new Set([...s.personas,...s.results].map(x=>x.id))];
  const results=new Map(s.results.map(x=>[x.id,x]));
  ids.sort((a,b)=>Number(outcome(results.get(b))==='drop')-Number(outcome(results.get(a))==='drop'));
  const persons=ids.map(id=>{
    const person=s.personas.find(x=>x.id===id),record=results.get(id),act=record?.act;
    const cell=(key:'good'|'issue')=>{
      const o=pick(id,key)?.o;
      return o?`<td><small>${esc(o.label)} · ${o.turn}번째 행동</small>${esc(o.note)}</td>`:`<td>${act?'언급 없음':'기록 없음'}</td>`;
    };
    const age=person?.attributes.profile.age,drop=outcome(record)==='drop';
    return `<tr><th>${esc(record?.persona_id||(person?personaId(person):id))}<small>${age?esc(age)+'세　':''}${act?act.events.length+'회':''}</small></th>
      ${cell('issue')}${cell('good')}<td class="${drop?'loss':''}">${esc(state(record))}<small>${act?label(f,act.end.screen||act.events.at(-1)?.screen):''}</small>
      ${drop?esc(dropLabel(act?.end.drop_reason)):esc(act?.end.reason)}${act?.end.task_progress?`<small>${esc(act.end.task_progress)}</small>`:''}</td></tr>`;
  }).join('');
  return `${comparisonsTable?`<h3>특성별 탐색 종료 결과 <small>불편 언급 인원 / 해당 화면 분석 인원</small></h3>
    ${table(['비교 기준','분석','평균 행동','자발적 이탈',...problems.map(p=>esc(p.issue.title))],comparisonsTable,'bands')}
    ${gaps?`<h3>기준별로 불편 언급률 차이가 가장 큰 문제</h3><p class="note">해당 화면을 살펴본 인원이 3명 이상인 그룹끼리 비교했습니다. 이번 테스트에서 관찰한 차이입니다.</p>${gaps}`:''}`:''}
    ${persons?`<h3>페르소나별 탐색 비교 <small>대표 관찰 원문과 종료 시점의 화면</small></h3>
    ${table(['페르소나','대표 불편','대표 긍정','종료 결과'],persons,'persons')}`:'<p>비교할 기록이 없습니다.</p>'}`;
}

export function reviewPaper(s:Study,r:UXReview,m:Summary){
  const f=reactions(s,r);
  const {parts,flags,total}=exploration(s,r);
  const audit=reviewAudit(r);
  const links=journeyRows(s,r,f).map(({j,observation,later,reason})=>`<tr>
    <th>${esc(observation.name)}</th><td>${j.turn}번째 · ${esc(observation.label)}<br>${esc(observation.note)}</td>
    <td>${j.later_turn}번째 · ${later}<br>${esc(reason)}</td><td>${esc(j.interpretation)}</td></tr>`).join('');
  return `<div class="pl-paper">${summary(s,r,m,f)}
    ${chapter('01','문제 및 개선안',`개선안과 재검증 조건　·　${r.issues.length}건`)}
    ${verificationLine(r)}
    ${audit.length?`<p class="note">평가 근거 대조　${audit.map(esc).join('<br>')}</p>`:''}
    ${r.issues.map(q=>issueCard(s,r,visibleIssue(q,r),f)).join('')||'<p>저장된 개선 후보가 없습니다.</p>'}
    ${qualityDetails(s,r,true)}
    ${chapter('02','화면별 분석',`방문 화면 ${f.screens.visits.length}곳`)}${total?`<p class="note">전체 행동 ${total}회　${parts.map(p=>p.label+' '+p.count+'회').join(' · ')}　${esc(flags.join(' · '))}</p>`:''}${featureResults(s,r,true)}${screenChapter(s,f)}
    ${chapter('03','페르소나별 분석',`분석 인원 ${m.records.length}명`)}${personaChapter(s,r,f)}${featureMatrix(s,r,true)}
    ${links?`<h3>반응과 이후 행동</h3>${table(['페르소나','관찰 원문','이후 행동과 이유','AI 해석'],links)}`:''}
  </div>`;
}

import {reactionMap} from './ReportVisuals';
import {attributeTableGroups} from './ReportCharts';
import {personaOpening,personAction} from './AnalysisViews';
import {issueDropCount,screenName,type GroupBy} from './ReportAnalysis';
import type {Study, UXReview, ReviewIssue, Act} from '../studio/model';
import {personaId} from '../studio/model';
import {DECISIONS,getDecision} from './ReportDecision';
import {browserReport, outcome, outcomeLabel} from './ReportModel';
import {reactions} from './ReviewReactions';
import {cleanControl,type Visit} from './ReviewScreens';
import './detail-report.css';

type Feedback=ReturnType<typeof reactions>;
type Event=Act['events'][number];
type Match={f:ReviewIssue;i:number};
const esc=(v:unknown)=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const width=(n:number,total:number)=>total>0?Math.min(100,100*n/total):0;
const ratio=(n:number,total:number)=>total?Math.round(width(n,total))+'%':'—';
const bar=(n:number,total:number,tone='blue')=>`<span class="dt-bar" aria-hidden="true"><i class="dt-${tone}" style="width:${width(n,total)}%"></i></span>`;
const box=(title:string,hint:string,html:string,cls='')=>`<section class="dt-box ${cls}"><header><h3>${esc(title)}</h3><span>${esc(hint)}</span></header>${html}</section>`;
const table=(name:string,heads:string[],rows:string,cls='')=>`<div class="dt-scroll" tabindex="0" role="region" aria-label="${esc(name)}"><table class="dt-table ${cls}" aria-label="${esc(name)}">
  <thead><tr>${heads.map(h=>`<th scope="col">${esc(h)}</th>`).join('')}</tr></thead>
  <tbody>${rows}</tbody></table></div>`;
type Band=[string, number, string];
function distribution(title:string,bands:Band[],unit:string,caption:string){
  const total=bands.reduce((n,b)=>n+b[1],0);
  return box(title,caption,`<div class="dt-dist">
    <div class="dt-stack" aria-hidden="true">${bands.map(([,n,tone])=>n?`<i class="dt-${tone}" style="width:${width(n,total)}%"></i>`:'').join('')}</div>
    <dl>${bands.map(([label,n,tone])=>`<div><dt><i class="dt-${tone}"></i>${esc(label)}</dt><dd>${n}${unit} <small>${ratio(n,total)}</small></dd></div>`).join('')}</dl>
  </div>`);
}

export function issueBreakdown(s:Study,f:Feedback,matches:Match[],selected?:ReviewIssue,print=false){
  if(!matches.length)return '';
  const list=matches.map(({f:issue,i})=>({issue,i,state:getDecision(s,issue.page,issue.key),scope:f.screens.scope(issue)}));
  const urgency:Band[]=(['우선 수정','개선 권장','추가 검토'] as const).map((label,i)=>[label,list.filter(x=>x.issue.priority===label).length,['red','blue','gray'][i]]);
  const status:Band[]=DECISIONS.map((label,i)=>[label,list.filter(x=>x.state===label).length,['gray','blue','gold','slate'][i]]);
  const rows=list.map(({issue:x,i,state,scope})=>{
    const drops=issueDropCount(s,x);
    const name=`<small>${esc([x.area,scope.label].filter(Boolean).join(' · '))}</small>${esc(x.title)}`;
    return `<tr class="${x===selected?'dt-on':''}">
      <th scope="row">${print?name:`<button type="button" data-ur-issue="${i}" aria-pressed="${x===selected}">${name} ↗</button>`}</th>
      <td class="dt-count">${x.affected} / ${scope.exposed}명${bar(x.affected,scope.exposed)}</td>${print?'':`<td>${drops==null?'—':drops+'명'}</td>`}
      <td>${esc(x.fix?.change||'개선안 미작성')}</td><td>${esc(x.fix?.retest||'검증 조건 미작성')}</td>
      <td><span class="dt-tag">${esc(state)}</span></td></tr>`;
  }).join('');
  return `<div class="dt-report"><div class="dt-pair">
    ${distribution('수정 우선순위',urgency,'건',`문제 ${list.length}건 기준`)}
    ${distribution('검토 진행 상황',status,'건','이 브라우저에 저장된 결정')}
    </div>${box('개선안과 재검증 조건',print?'관련 인원 / 해당 화면 분석 인원':'이탈은 관련 인원 중 최종 자발적 이탈 인원입니다. 원인이 같다는 뜻은 아닙니다.',table('개선안과 재검증 조건',['화면과 문제','관련 인원',...(print?[]:['이탈']),'개선 제안','다시 확인할 점','검토 상태'],rows,'dt-fixes'))}</div>`;
}

const opLabel={click:'클릭',fill:'입력',scroll:'스크롤',hover:'가리키기',drag:'끌기',long_press:'길게 누르기',abandon:'이탈'};
const op=(e:Event)=>opLabel[e.action]||'기타';
const dimensionNames=['이해','길찾기','시각','입력·피드백','신뢰','조작성','인상'];
const mark=(n:number,total:number)=>`<span class="dt-heat" style="--level:${total&&n?Math.round(14+0.85*width(n,total)):0}%">${total?n:'—'}</span>`;
function matrix(f:Feedback,active?:Visit,print=false){
  const map=new Map<string,Map<string,Set<number>>>();
  const dims=new Set(dimensionNames);
  for(const row of f.rows){
    if(row.polarity!=='issue'||!row.page)continue;
    dims.add(row.dimension);
    if(!map.has(row.page))map.set(row.page,new Map());
    const cols=map.get(row.page)!;
    if(!cols.has(row.dimension))cols.set(row.dimension,new Set());
    cols.get(row.dimension)!.add(row.id);
  }
  const rows=f.screens.visits.map((v,i)=>{
    const cell=esc(screenName(v,f.screens.visits));
    return `<tr class="${active===v?'dt-on':''}"><th scope="row">${print?cell:`<button type="button" data-ur-screen="${i}" data-dt-jump aria-pressed="${active===v}">${cell} ↗</button>`}</th>
      <td>${v.analyzed.size}명</td>${[...dims].map(d=>`<td>${mark(map.get(v.id)?.get(d)?.size||0,v.analyzed.size)}</td>`).join('')}</tr>`;
  }).join('');
  return box('화면별 불편 항목','숫자는 언급 인원 · 색이 진할수록 분석 인원 대비 비율이 높아요',table('화면별 불편 언급 인원',['화면','분석',...dims],rows,'dt-grid')+
    '<p>같은 사람이 같은 항목을 여러 번 말해도 한 번만 셉니다. 0은 언급 없음, —는 분석 기록 없음입니다.</p>');
}

function screenActivity(s:Study,f:Feedback,v:Visit){
  const actions=new Map<string,number>();
  const exits=new Map<Visit,Set<number>>();
  const lookup=f.screens.byScreen;
  let count=0;
  for(const person of s.results){
    if(!person.act)continue;
    for(const ev of person.act.events){
      if(lookup.get(ev.screen)!==v)continue;
      actions.set(op(ev),(actions.get(op(ev))||0)+1);count++;
    }
    const path=person.act.path;
    for(let i=1;i<path.length;i++){
      const target=lookup.get(path[i]);
      if(lookup.get(path[i-1])!==v||!target||target===v)continue;
      if(!exits.has(target))exits.set(target,new Set());
      exits.get(target)!.add(person.id);
    }
  }
  const actionRows=[...actions].sort((a,b)=>b[1]-a[1]).map(([key,n])=>
    `<div><b>${esc(key)}</b>${bar(n,count,'purple')}<strong>${n}회</strong><small>${ratio(n,count)}</small></div>`).join('');
  const routes=[...exits].sort((a,b)=>b[1].size-a[1].size).map(([to,ids])=>
    `<div><button type="button" data-ur-screen="${f.screens.visits.indexOf(to)}" data-dt-jump>${esc(to.label)} ↗</button>${bar(ids.size,v.analyzed.size)}<strong>${ids.size}명</strong><small>${ratio(ids.size,v.analyzed.size)}</small></div>`).join('');
  return `<div class="dt-pair">
    ${box('이 화면에서 한 행동',`${v.label} · 총 ${count}회`,`<div class="dt-ranks">${actionRows||'<p>저장된 행동이 없어요.</p>'}</div>`)}
    ${box('다음으로 이동한 화면',`${v.label} · 분석 ${v.analyzed.size}명 기준`,`<div class="dt-ranks">${routes||'<p>다른 화면으로 이동한 기록이 없어요.</p>'}</div>${routes?'<p>같은 화면 내 행동은 제외합니다. 한 사람이 여러 화면으로 이동할 수 있어요.</p>':''}`)}
  </div>`;
}
export function screenBreakdown(s:Study,f:Feedback,v?:Visit){
  return v?`<div class="dt-report">${screenActivity(s,f,v)}${matrix(f,v)}</div>`:'';
}

function members(s:Study){
  const labels=new Map(s.personas.map(p=>[p.id,personaId(p)]));
  const results=new Map(s.results.map(r=>[r.id,r]));
  for(const r of s.results)if(!labels.has(r.id))labels.set(r.id,r.persona_id);
  return [...labels].map(([id,name])=>({id,name,r:results.get(id)}));
}

function peopleTable(s:Study,f:Feedback,selected?:number,print=false){
  const people=members(s);
  if(!people.length)return '';
  const counts=new Map<number,{issue:number;good:number}>();
  for(const row of f.rows){
    const current=counts.get(row.id)||{issue:0,good:0};
    current[row.polarity]++;
    counts.set(row.id,current);
  }
  const max=people.reduce((n,p)=>Math.max(n,p.r?.act?.events.length||0),0);
  const rows=people.map(({id,name,r})=>{
    const act=r?.act;
    const seen=new Set(act?.path.map(screen=>f.screens.byScreen.get(screen)?.id||screen));
    const c=counts.get(id);
    const action=personAction(s,id);
    const label=print||!act?esc(name):`<button type="button" data-rv-focus="dt-person-${id}" data-dt-person="${id}" aria-pressed="${selected===id}">${esc(name)} ↗</button>`;
    const end=act?.end.screen||act?.path.at(-1);
    return `<tr class="${selected===id?'dt-on':''}"><th scope="row">${label}${action.attr?`<small>${esc(action.attr)}</small>`:''}</th>
      <td>${act?seen.size+'곳':'—'}</td><td>${act?`<div class="dt-volume">${bar(act.events.length,max)}<b>${act.events.length}회</b></div>`:'—'}</td>
      <td class="dt-warn">${act?(c?.issue||0)+'건':'—'}</td><td class="dt-good">${act?(c?.good||0)+'건':'—'}</td>
      <td>${esc(end?f.screens.byScreen.get(end)?.label||'기록 없음':'—')}</td>
      <td><span class="dt-tag" data-end="${outcome(r)}">${esc(outcomeLabel(r))}</span></td>${print?'':`<td>${action.interview}</td>`}</tr>`;
  }).join('');
  return box('페르소나별 탐색 비교','전체 참여자 · 불편과 긍정은 언급 건수',table('페르소나별 탐색 비교',['페르소나','방문 화면','행동 횟수','불편','긍정','마지막 화면','종료 상태',...(print?[]:['1대1 인터뷰'])],rows,'dt-people'));
}
function traitOutcomes(s:Study){
  const dimensions=attributeTableGroups(s);
  if(!dimensions.length)return '';
  const rows=dimensions.flatMap(({dim,groups})=>groups.map((g,i)=>{
    const values=[g.complete,g.drop,g.system,g.pending];
    const bars=values.map((n,k)=>n?`<i class="dt-${['green','red','blue','gray'][k]}" style="width:${width(n,g.n)}%"></i>`:'').join('');
    return `<tr class="${i?'':'vx-start'}"><th scope="row">${esc(dim)}</th><td>${esc(g.key)}</td><td>${g.n}명</td>
      <td><div class="dt-stack" aria-hidden="true">${bars}</div></td>
      ${values.map(n=>`<td>${n}명</td>`).join('')}</tr>`;
  })).join('');
  return box('특성별 탐색 종료 결과','특성 미등록 제외 · 3명 미만은 개별 사례',
    table('특성별 탐색 종료 결과',['비교 기준','그룹','인원','종료 분포','목표 도달','자발적 이탈','한도·시스템 종료','결과 없음'],rows,'vx-outcomes'));
}
export function personaBreakdown(s:Study,review:UXReview,id:number,index:number,trait:GroupBy,evidence:string){
  const f=reactions(s,review);
  const events=s.results.find(r=>r.id===id)?.act?.events||[];
  const name=members(s).find(p=>p.id===id)?.name||'';
  const notes=new Map<number,Set<string>>();
  for(const row of f.rows){
    if(row.id!==id)continue;
    if(!notes.has(row.turn))notes.set(row.turn,new Set());
    notes.get(row.turn)!.add(row.polarity);
  }
  const log=events.map((e,i)=>{
    const flags=notes.get(e.turn);
    return `<tr class="${index===i?'dt-on':''}"><th scope="row"><button type="button" data-rv-event="${i}" data-dt-jump aria-pressed="${index===i}">${e.turn} ↗</button></th>
      <td>${esc(f.screens.byScreen.get(e.screen)?.label||'화면 미상')}</td><td>${esc(op(e))}</td>
      <td>${esc(cleanControl(e.target||'—'))}</td><td>${flags?.has('issue')?'<b class="dt-warn">불편</b> ':''}${flags?.has('good')?'<b class="dt-good">긍정</b>':''}${flags?'':'—'}</td></tr>`;
  }).join('');
  const breakdown=new Map<string,number>();
  for(const e of events)breakdown.set(op(e),(breakdown.get(op(e))||0)+1);
  const tracks=[...breakdown].sort((a,b)=>b[1]-a[1]).map(([key,n])=>
    `<div><b>${esc(key)}</b>${bar(n,events.length,'purple')}<strong>${n}회</strong><small>${ratio(n,events.length)}</small></div>`).join('');
  const intro=personaOpening(s,review,trait,false,f,reactionMap(s,f));
  return `${intro}<div class="dt-report">${peopleTable(s,f,id)}${traitOutcomes(s)}</div>
    <details class="ar-evidence" open><summary>개인별 행동 근거 <span>${esc(name)} · ${events.length}회</span></summary>
    ${evidence}
    <div class="dt-report">${log?`<div class="dt-pair dt-log">
    ${box(`${name}의 행동 기록`,'순서를 누르면 해당 장면으로 이동합니다',table('행동별 탐색 기록',['순서','화면','행동','대상','반응'],log,'dt-turns'))}
    ${box('행동 유형',`총 ${events.length}회`,`<div class="dt-ranks">${tracks}</div>`)}
    </div>`:''}</div></details>`;
}

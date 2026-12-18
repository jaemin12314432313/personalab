import type {Study,UXReview} from '../studio/model';
import {controlLabel,screenInsights,type ControlStats} from './ElementAnalysis';
import {dropLabel,outcome,outcomeLabel} from './ReportModel';
import {displayAttributes,portraitMarkup} from './DisplayPersona';
import {audienceTraits} from './AudienceTraits';
import {personaId} from '../studio/model';
import {analyzeGroups,analyzePaths,type Feedback} from './ReportAnalysis';
import {controlName,groupLabel} from './ReviewScreens';
import {observedBox,evidenceRect} from './ReportDashboard';
import {esc,icon,heading,hint,meter,shortLabel,visitor,visitName} from './ReportDetailUI';
import {reactionSplit,reactions} from './ReviewReactions';
import {linkedFindings} from './ReviewOverview';
import {featureResults,featureMatrix} from './ReviewChecks';
import './report-detail-views.css';

const photo=(s:Study,id:number)=>{
  const p=s.personas.find(x=>x.id===id);
  return p?portraitMarkup(p.attributes,'face'):'';
};
const imageFor=(s:Study,f:Feedback,index:number)=>{
  const v=f.screens.visits[index];
  return v.capture?.image||(!s.evidence?.length&&s.screens.find(x=>f.screens.byScreen.get(x.id)===v)?.image)||'';
};
type Control=ControlStats['data'][number];
const elementName=(label:string)=>shortLabel(label.replace(/\s+클릭 시 미리보기$/,' · 미리보기'));
const sample=(row?:Control)=>row?.action||row?.sample;
function frame(s:Study,f:Feedback,index:number,rows:Control[],current:number){
  const v=f.screens.visits[index];
  const shot=sample(rows[current])?.shot||v.capture;
  const image=shot?.image||imageFor(s,f,index);
  if(!image)return '<div class="board">저장된 캡처 없음</div>';
  const vp=shot?.screen.viewport,ratio=vp?.width&&vp.height?vp.width/vp.height:0;
  const marks:string[]=[];
  // Only show labels found on this exact capture. Registration states may differ by turn.
  if(shot&&ratio){
    const entries=rows.flatMap((row,i)=>{
      const matches=shot.screen.elements.filter(x=>x.in_view!==false&&controlLabel(x.text)===row.label);
      const text=matches.length===1?matches[0].text:'';
      const box=observedBox(shot,text);
      return box?[{i,text,y:(box.y+box.h/2)/box.v.height}]:[];
    });
    const selected=entries.find(x=>x.i===current);
    const occupied:number[]=[];
    for(const item of selected?[selected,...entries.filter(x=>x!==selected)]:entries){
      if(occupied.some(pos=>Math.abs(pos-item.y)<(ratio>1?.11:.064)))continue;
      occupied.push(item.y);
      marks.push(`<i class="marker ${item.i===current?'chosen':''}" style="${evidenceRect(shot,item.text)}"><b>${item.i+1}</b></i>`);
    }
  }
  return `<div class="board"><button type="button" data-ur-zoom class="screen-zoom" aria-label="전체 화면 확대">
    <span class="expand">${icon('zoom')}</span><span class="rd-frame" style="--aspect:${ratio||.6}"><img alt="${visitName(f,v)}" src="${esc(image)}">${marks.join('')}</span></button></div>`;
}
// Exposure here means an in-view control on a saved frame, not eye tracking.
function controlSignals(rows:Control[],selected:number){
  const measures=[
    {label:'불편 언급',score:(x:Control)=>x.friction.size},
    {label:'반복 클릭',score:(x:Control)=>x.repeated},
    {label:'노출 후 미사용',score:(x:Control)=>x.unused??0}
  ];
  const signals=measures.map(({label,score})=>{
    const scores=rows.map(score),n=Math.max(...scores);
    if(!n)return '';
    const index=scores.reduce((best,v,i)=>v===n&&(best<0||rows[i].friction.size>rows[best].friction.size)?i:best,-1),ties=scores.filter(v=>v===n).length-1;
    return `<button type="button" data-inspect-control="${index}" aria-pressed="${index===selected}">
      <span>${label} <b>${n}명</b>${ties?` · 외 ${ties}개 동률`:''}</span>
      <strong>${esc(elementName(rows[index].label))} ${icon('right',14)}</strong></button>`;
  }).join('');
  return signals?`<div class="signals" aria-label="항목별 인원이 가장 많은 요소">${signals}</div>`:'';
}

function controlFocus(row:Control,index:number){
  const acted=row.seen.size-(row.unused??0);
  const usedWithIssue=[...row.friction].filter(id=>row.used.has(id)).length;
  const pieces=[];
  if(row.seen.size)pieces.push(`화면에 노출된 ${row.seen.size}명 중 <b>${acted}명 사용</b>`);
  if(row.friction.size)pieces.push(`불편 언급 ${row.friction.size}명 중 <b>${usedWithIssue}명 사용</b> · ${row.friction.size-usedWithIssue}명 사용 기록 없음`);
  return pieces.length?`<div class="control-focus"><b>${index+1}</b>${pieces.map(t=>`<span>${t}</span>`).join('')}</div>`:'';
}

function controlTable(rows:Control[],index:number,n:number,measured:boolean){
  const metric=(value:number,color:string)=>`<span class="metric">${meter(value,n,color)}<strong>${value}명</strong></span>`;
  const other=rows.some(row=>row.other);
  const number=(value:number,unit:string)=>`<span class="${value?'':'zero'}">${value}${unit}</span>`;
  return `<div class="chart${other?' extra':''}"><div class="hd band"><span>화면 요소</span><span>사용 인원</span><span>클릭</span><span>입력</span>${other?'<span>기타</span>':''}<span>노출 후 미사용</span><span>반복 클릭</span><span>불편 언급</span></div>${rows.map((row,i)=>{
    return `<button type="button" class="rd ${i===index?'hot':''}" data-control="${i}" aria-pressed="${i===index}">
      <span title="${esc(row.label)}"><b>${i+1}</b>${esc(elementName(row.label))}</span>
      ${metric(row.used.size,'#5067ee')}${number(row.count,'회')}${number(row.inputs,'회')}${other?number(row.other,'회'):''}
      ${row.unused==null?'<span class="zero">—</span>':number(row.unused,'명')}${number(row.repeated,'명')}${measured?metric(row.friction.size,'#f58555'):'<span>—</span>'}</button>`;
  }).join('')}</div>`;
}
function screenComparison(s:Study,r:UXReview,f:Feedback,index:number){
  const {stats}=analyzePaths(s,f);
  const total=Math.max(s.personas.length,...stats.map(x=>x.v.visitors.size));
  const scopes=r.issues.map(q=>f.screens.scope(q));
  const types=['불편만','둘 다','긍정만','언급 없음'];
  const errors=stats.some(x=>x.v.failures.size);
  const value=(n:number|undefined,color:string)=>n==null?'—':
    `<span class="comparison-value">${meter(n,total,color)}<b>${n}명</b></span>`;
  return `<section class="comparison">
    <div class="sub"><h3>화면별 비교</h3><small>${stats.length}개 화면</small></div>
    <div class="comparison-scroll"><table aria-label="화면별 비교"><thead><tr>
      <th>화면</th><th>방문</th><th>분석</th><th>평균 행동</th><th>반응 분포</th>${types.map((type,i)=>`<th><span class="tone-label part-${i}">${type}</span></th>`).join('')}<th>재방문</th><th>자발적 이탈</th><th>개선 후보</th>${errors?'<th>오류</th>':''}
    </tr></thead><tbody>${stats.map(({v,i,label,actions,returns,drop})=>{
      const split=reactionSplit(f,v),n=v.analyzed.size;
      return `<tr class="${i===index?'current':''}">
        <th scope="row"><button type="button" data-open-screen="${i}" aria-pressed="${i===index}">${esc(label)}${icon('right',15)}</button></th>
        <td>${value(v.visitors.size,'#5067ee')}</td><td>${n}명</td><td>${n?(actions/n).toFixed(1)+'회':'—'}</td>
        <td><div class="reaction-bar" aria-hidden="true">${split.map((count,k)=>count?`<i class="part-${k}" style="flex:${count}"></i>`:'').join('')}</div></td>
        ${split.map(count=>`<td class="${count?'has-count':'no-count'}">${n?count+'명':'—'}</td>`).join('')}
        <td>${returns.size}명</td><td class="${drop?'loss':''}">${drop}명</td><td>${scopes.filter(scope=>scope.screens.has(v)).length}건</td>${errors?`<td>${v.failures.size}명</td>`:''}</tr>`;
    }).join('')}</tbody></table></div>
    ${hint('한 화면에서 한 사람은 한 번만 세요. 긍정과 불편을 모두 언급하면 ‘둘 다’에 포함해요.')}
  </section>`;
}

type ScreenInsights=ReturnType<typeof screenInsights>;

function frictionHeatmap(f:Feedback,{dims,pages}:ScreenInsights,index:number){
  if(!dims.length)return '';
  const rows=pages.map(({v,index:i,counts})=>{
    const n=v.analyzed.size;
    const cells=counts.map((count,k)=>{
      if(!n)return '<td><span class="missing">—</span></td>';
      const value=Math.round(100*count/n);
      const level=count?Math.ceil(4*count/n):0;
      return `<td><span data-level="${level}" title="${esc(dims[k])} · ${count} / ${n}명 (${value}%)">${count}</span></td>`;
    }).join('');
    return `<tr><th scope="row"><button type="button" data-open-screen="${i}" aria-pressed="${i===index}">${visitName(f,v)}${icon('right',14)}</button></th>
      <td>${n}명</td>${cells}</tr>`;
  }).join('');
  return `<section class="friction-map">
    <div class="sub"><h3>화면별 불편 항목</h3><div class="scale">낮음 ${[0,1,2,3,4].map(k=>`<i data-level="${k}"></i>`).join('')} 높음</div></div>
    <div class="map-scroll"><table aria-label="화면별 불편 항목"><thead><tr><th>화면</th><th>분석 인원</th>${dims.map(d=>`<th>${esc(d)}</th>`).join('')}</tr></thead>
    <tbody>${rows}</tbody></table></div>
    ${hint('숫자는 불편을 언급한 인원이에요. 해당 화면의 분석 인원 중 언급 비율이 높을수록 색이 진해요.')}
  </section>`;
}

const actionLabels={click:'클릭',fill:'입력',scroll:'스크롤',hover:'가리키기',drag:'드래그',long_press:'길게 누르기',abandon:'이탈 선택'};
export function exploration(s:Study,r:UXReview){
  const counts=new Map<string,number>();
  for(const person of s.results){
    for(const event of person.act?.events||[]){
      counts.set(event.action,(counts.get(event.action)||0)+1);
    }
  }
  const colors=['#4664e5','#149886','#8595cc','#b89050','#499cc0','#b181e3','#ed784b'];
  const parts=Object.entries(actionLabels).map(([key,label],i)=>({label,color:colors[i],count:counts.get(key)||0})).filter(v=>v.count);
  const total=parts.reduce((n,p)=>n+p.count,0);
  const {repeated,unchecked_transitions}=r.metrics;
  const flags=[repeated!=null?`같은 요소 연속 클릭·입력 ${repeated}회`:'',unchecked_transitions!=null?`필수 체크 누락 후 이동 ${unchecked_transitions}회`:''].filter(Boolean);
  return {parts,total,flags};
}

function actionsChart(s:Study,r:UXReview){
  const {parts,total,flags}=exploration(s,r);
  if(!total)return '';
  return `<section class="action-chart">
    <div class="sub"><h3>전체 화면 행동 분포</h3><small>총 ${total}회</small></div>
    <div class="action-track" aria-hidden="true">${parts.map(p=>`<i style="flex:${p.count};background:${p.color}"></i>`).join('')}</div>
    <div class="action-key">${parts.map(p=>`<span><i style="background:${p.color}"></i>${p.label} <b>${p.count}회</b></span>`).join('')}
    <small>${esc(flags.join('　·　'))}</small></div>
  </section>`;
}

// Only show an interpretation when both referenced events and the exact observation survive review.
export function journeyRows(s:Study,r:UXReview,f:Feedback){
  return linkedFindings(s,r,f).flatMap(j=>{
    const observation=f.rows.find(o=>o.id===j.persona_id&&o.turn===j.turn&&o.index===j.observation_index&&o.polarity===j.polarity);
    const event=s.results.find(x=>x.id===j.persona_id)?.act?.events.find(e=>e.turn===j.later_turn);
    if(!observation||!event||!j.interpretation?.trim())return [];
    const page=f.screens.byScreen.get(event.screen);
    const later=[page?visitName(f,page):'',actionLabels[event.action]].filter(Boolean).join(' · ');
    return [{j,observation,later,reason:event.reason?.trim()}];
  });
}

function journeyAnalysis(s:Study,r:UXReview,f:Feedback){
  const items=journeyRows(s,r,f);
  if(!items.length)return '';
  const rows=items.map(({j,observation,later,reason})=>{
    const turn=(n:number,title:string)=>`<button type="button" data-rv-record="${j.persona_id}" data-rv-record-turn="${n}">${n}번째 · ${title} ${icon('right',13)}</button>`;
    const guide=j.guideline;
    return `<tr><th scope="row">${visitor(s,j.persona_id)}<small class="${j.polarity}">${j.polarity==='good'?'긍정':'불편'}</small></th>
      <td>${turn(j.turn,esc(observation.label))}${esc(observation.note)}</td>
      <td>${turn(j.later_turn,later)}${esc(reason)}</td>
      <td><strong>${esc(r.principles[j.principle])}</strong>${esc(j.interpretation)}
        ${guide?`<small>${esc(guide.citation||guide.title)} · ${esc(guide.excerpt)}</small>`:''}</td></tr>`;
  }).join('');
  return `<section class="journey-analysis"><div class="headline"><h3>반응과 이후 행동</h3><span>연결된 관찰 ${items.length}건</span></div>
    <div><table><thead><tr><th>페르소나</th><th>관찰 원문</th><th>이후 행동과 이유</th><th>AI 해석</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
}

function secondClicks(s:Study,f:Feedback,{repeats,pages}:ScreenInsights){
  if(!repeats.length)return '';
  return `<section class="repeat-evidence">
    <div class="sub"><h3>같은 요소를 다시 누른 순간</h3><small>두 번째 클릭의 행동 원문 · ${repeats.length}건</small></div>
    <div class="repeat-list">${repeats.map(item=>`<button type="button" data-open-screen="${item.screen}" data-index="${item.control}">
      <span class="repeat-control"><small>${visitName(f,pages[item.screen].v)}</small>${esc(elementName(item.label))}</span>
      <span class="actor">${photo(s,item.id)}<span>${visitor(s,item.id)}<small>${item.turn}번째 행동</small></span></span>
      <span class="words">“${esc(item.reason)}”</span>${icon('right',16)}
    </button>`).join('')}</div>
  </section>`;
}

function screenNotes(s:Study,notes:Feedback['rows'],rows:Control[],picked:number,examples:Feedback['rows']){
  if(!notes.length)return '';
  const rank=(o:typeof notes[number])=>(controlLabel(o.element)===rows[picked]?.label?2:0)+(o.polarity==='issue'?1:0);
  const ordered=[...new Set([...examples,...notes.slice().sort((a,b)=>rank(b)-rank(a))])];
  const preview=ordered.slice(0,2).map(o=>{
    const k=rows.findIndex(x=>x.label===controlLabel(o.element));
    return `<div class="quote"><label>${k>=0?`<b>${k+1}</b>${esc(elementName(rows[k].label))}`:esc(o.dimension)}<em class="tone ${o.polarity==='good'?'good':'issue'}">${o.polarity==='good'?'긍정':'불편'}</em></label>
      <p>“${esc(o.note)}”</p><button type="button" data-rv-record="${o.id}" data-rv-record-turn="${o.turn}" class="author">${photo(s,o.id)}${visitor(s,o.id)} · ${o.turn}번째 행동 ${icon('right',14)}</button></div>`;
  }).join('');
  const issues=notes.filter(o=>o.polarity==='issue').length;
  const more=notes.length>2;
  return `<section class="screen-notes"><div class="sub lower"><h4>페르소나의 말 <em>${notes.length}건</em></h4>
    ${more?`<button type="button" data-show-notes aria-expanded="false">전체 보기 ${icon('down',15)}</button>`:''}</div>
    <div class="quotes">${preview}</div>
    ${more?`<div class="note-browser" hidden>
      <div class="note-filters">${[['all','전체',notes.length],['issue','불편',issues],['good','긍정',notes.length-issues]].map(([key,label,count])=>
        `<button type="button" data-note-filter="${key}" aria-pressed="${key==='all'}" ${count?'':'disabled'}>${label} ${count}</button>`).join('')}</div>
      <div class="note-list">${ordered.map(o=>`<button type="button" data-tone="${o.polarity==='good'?'good':'issue'}" data-rv-record="${o.id}" data-rv-record-turn="${o.turn}">
        <em class="tone ${o.polarity==='good'?'good':'issue'}">${o.polarity==='good'?'긍정':'불편'}</em>
        <span><small>${esc(elementName(controlLabel(o.element))||o.dimension)} · ${esc(o.name)} · ${o.turn}번째 행동</small>${esc(o.note)}</span>${icon('right',15)}</button>`).join('')}</div>
    </div>`:''}</section>`;
}

export function screenDetail(s:Study,r:UXReview,f:Feedback,screen:number,control:number){
  const {visits,byScreen}=f.screens;
  if(!visits.length)return heading('화면별 분석','')+hint('저장된 방문 화면이 없어요.');
  const primary=r.issues.find(q=>q.priority==='우선 수정')||r.issues[0];
  const first=primary?.evidence[0];
  const index=visits[screen]?screen:Math.max(0,visits.findIndex(v=>v===byScreen.get(first?.screen)));
  const insights=screenInsights(s,f);
  const {v,controls:stats,notes,examples}=insights.pages[index];
  const rows=stats.data;
  const peak=Math.max(...rows.map(x=>x.friction.size));
  const picked=rows[control]?control:Math.max(0,rows.findIndex(x=>x.friction.size===peak));
  const links=visits.map((t,i)=>`<button type="button" data-screen="${i}" aria-pressed="${i===index}" class="${i===index?'selected':''}">${visitName(f,t)}</button>`).join('');
  const failure=v.failures.values().next().value;
  const candidates=r.issues.filter(q=>f.screens.scope(q).screens.has(v));
  const failureKind=failure?.action.stage;
  const failureLabel=failureKind==='decision'?'AI 행동 선택 실패':failureKind==='policy'?'실행 범위 제한':failureKind==='control'?'브라우저 조작 실패':'실행 오류';
  const excluded=[stats.unlinked&&`행동 ${stats.unlinked}건`,stats.unmatched&&`관찰 ${stats.unmatched}건`].filter(Boolean);
  return featureResults(s,r)+heading('화면별 분석','',links)+`<div class="split">${frame(s,f,index,rows,picked)}
    <article><div class="title"><h3>${visitName(f,v)}</h3><span>방문 <b>${v.visitors.size}명</b></span>
    ${candidates.length?`<button type="button" data-ar-jump="related">개선 후보 <b>${candidates.length}건 ↓</b></button>`:''}</div>
    ${failure?`<div class="screen-error">실행 오류 ${v.failures.size}명 · ${failureLabel} · ${esc(controlName(failure))} · ${esc(failure.action.error||'오류 내용 없음')}</div>`:''}
    <div class="sub"><h4>요소별 행동</h4><small>분석 ${v.analyzed.size}명 기준</small></div>
    ${rows.length?controlSignals(rows,picked)+controlTable(rows,picked,v.analyzed.size,stats.reactions)+controlFocus(rows[picked],picked):hint('이 화면에는 연결된 요소 기록이 없어요.')}
    ${rows.length?hint('노출 후 미사용은 화면에 보였지만 조작하지 않은 인원, 반복 클릭은 두 번 이상 누른 인원이에요.'+(!stats.reactions?' —는 요소별 관찰 기록이 없다는 뜻이에요.':'')):''}
    ${excluded.length?`<p class="unlinked">요소와 연결되지 않은 ${excluded.join(' · ')}은 표에서 제외했어요.</p>`:''}
    ${candidates.length?`<div class="related"><h4>연결된 문제</h4>${candidates.map(q=>`<button type="button" data-open-issue="${r.issues.indexOf(q)}"><span>${esc(q.title)}</span><small>${q.affected} / ${f.screens.scope(q).exposed}명</small>${icon('right',15)}</button>`).join('')}</div>`:''}
    ${screenNotes(s,notes,rows,picked,control<0?examples:[])}
    </article></div>${actionsChart(s,r)}${secondClicks(s,f,insights)}${screenComparison(s,r,f,index)}${frictionHeatmap(f,insights,index)}`;
}

type Comparison=ReturnType<typeof analyzeGroups> & {key:string};
function groupDifferences(groups:Comparison[],selected:Set<string>){
  const matches=new Map<number,Comparison[]>();
  for(const group of groups){
    if(!group.largest||!selected.has(group.key))continue;
    const id=group.largest.i;
    matches.set(id,[...(matches.get(id)||[]),group]);
  }
  if(!matches.size)return '';
  const cards=[...matches].map(([i,items])=>{
    const {issue,scope}=items[0].largest!;
    const pair=items.map(({title,largest})=>{
      const {high,low,gap}=largest!;
      const band=(cell:typeof high,color:string)=>`<div class="pair-row">
        <span>${esc(cell.label)}</span>${meter(cell.count,cell.n,color)}<b>${cell.count} / ${cell.n}명</b><strong>${Math.round(100*cell.count/cell.n)}%</strong></div>`;
      return `<div class="pair"><div class="pair-label">${esc(title)} <b>${gap}%p 차이</b></div>
        ${band(high,'#435ee5')}${band(low!,'#96a6d1')}</div>`;
    }).join('');
    return `<article><button type="button" data-open-issue="${i}"><small>${esc(scope.label)}</small>${esc(issue.title)} ${icon('right',16)}</button>
      <div class="pairs">${pair}</div></article>`;
  }).join('');
  return `<section class="differences"><div class="diff-title"><h3>불편 언급률 차이가 가장 큰 문제</h3>
    <small>기준별 방문자 3명 이상인 그룹 비교 · 이번 테스트 한정</small></div><div class="diff-grid">${cards}</div></section>`;
}

export function comparisonGroups(s:Study,r:UXReview,f:Feedback){
  const filters=s.workflow?.scope.audience?.filters;
  const selected=new Set<string>();
  if(filters?.age_min!=null||filters?.age_max!=null||(!filters&&s.conditions?.age))selected.add('age');
  if(filters?.jobs?.length)selected.add('job');
  if(filters?.regions?.length)selected.add('region');
  if(filters?.digital?.length)selected.add('digital_skills');
  for(const {key} of audienceTraits)if(filters?.traits?.[key]?.length)selected.add(key);
  if(!selected.size){selected.add('age');selected.add('digital_skills');}
  const keys=new Set([...selected,'age','digital_skills','learning_ease','online_transaction_familiarity']);
  const comparisons=[...keys].map(key=>({key,...analyzeGroups(s,r,f,key)}))
    .filter(group=>group.bands.some(b=>b.label!=='미등록'));
  if(comparisons.length&&!comparisons.some(group=>selected.has(group.key)))selected.add(comparisons[0].key);
  return {comparisons,selected};
}

function personaComparison(s:Study,r:UXReview,f:Feedback){
  const {comparisons,selected}=comparisonGroups(s,r,f);
  if(!comparisons.length)return '';
  const extra=comparisons.filter(group=>!selected.has(group.key)).length;
  const problems=comparisons[0].rows.filter(row=>row.aligned&&row.reaction&&row.issue.affected>=2)
    .sort((a,b)=>b.issue.affected-a.issue.affected).slice(0,3);
  const maxActions=Math.max(...comparisons.flatMap(group=>group.bands.map(b=>b.average)));
  const headers=problems.map(({issue,i})=>`<th scope="col"><button type="button" data-open-issue="${i}"><small>${esc(issue.label)} ↗</small>${esc(issue.title)}</button></th>`).join('');
  const groups=comparisons.map(group=>`<tbody data-criterion="${group.key}"${selected.has(group.key)?'':' data-other-criterion hidden'}>${group.bands.map((band,j)=>{
    const cells=problems.map(({i})=>{
      const {count,n}=group.rows[i].cells[j];
      return `<td>${n?`<span class="mention">${n>=3?meter(count,n):''}<span><b>${count}</b> / ${n}명</span></span>`:'—'}</td>`;
    }).join('');
    return `<tr>${j===0?`<th scope="rowgroup" rowspan="${group.bands.length}">${esc(group.title==='학습 용이성'?'새 서비스 적응력':group.title)}</th>`:''}
      <th scope="row">${esc(band.label)}</th><td>${band.n}명</td>
      <td><span class="mean">${meter(band.average,maxActions,'#899aad')}${band.average.toFixed(1)}회</span></td>
      <td class="${band.drop?'dropped':''}">${band.drop}명</td>${cells}</tr>`;
  }).join('')}</tbody>`).join('');
  return groupDifferences(comparisons,selected)+`<section class="group-view"><div class="group-scroll"><table aria-label="페르소나 특성별 비교">
    <thead><tr><th colspan="2">비교 기준</th><th>분석 인원</th><th>평균 행동</th><th>자발적 이탈</th>${headers}</tr></thead>
    ${groups}</table></div>
    ${extra?`<button type="button" class="more-criteria" data-toggle-criteria aria-expanded="false"><span>다른 비교 기준 ${extra}개 보기</span>${icon('down',15)}</button>`:''}
    ${problems.length?hint('자주 언급된 문제별로 불편을 언급한 인원 / 해당 화면을 방문한 분석 인원을 표시해요. 3명 미만이면 숫자만 표시해요.'):''}
  </section>`;
}


function interviewLink(s:Study,id:number,label:string,full=false){
  const result=s.results.find(p=>p.id===id);
  if(!result?.act||s.runMeta?.engine==='rule')return full?'':'—';
  return `<button type="button" class="person-chat" data-ar-chat="${id}" aria-label="${esc(label)} 1대1 인터뷰">${full?'1대1 인터뷰로 이동':'인터뷰'} ${icon('right',15)}</button>`;
}

export function profileContent(s:Study,id:number){
  const person=s.personas.find(p=>p.id===id);
  if(!person)return '';
  const label=s.results.find(r=>r.id===id)?.persona_id||personaId(person);
  const {profile}=displayAttributes(person.attributes);
  const act=s.results.find(row=>row.id===id)?.act;
  const screens=s.runMeta?.review&&reactions(s,s.runMeta.review).screens;
  const visits=screens?.visits.filter(v=>v.visitors.has(id)).length;
  const activity=act?`<div class="profile-activity">${visits!=null?`<span>방문 화면 <b>${visits}곳</b></span>`:''}<span>행동 횟수 <b>${act.events.length}회</b></span></div>`:'';
  const meta=[profile.age?profile.age+'세':'',profile.sex,profile.job_group,profile.region].filter(Boolean);
  const traits=audienceTraits.map(scale=>{
    const value=groupLabel(person,scale.key);
    return value?`<div><dt>${esc(scale.label)}</dt><dd>${esc(value)}</dd></div>`:'';
  }).join('');
  return `<div class="profile-head"><h3>페르소나 정보</h3><button type="button" data-profile-close aria-label="닫기">×</button></div>
    <div class="profile-id">${photo(s,id)}<div><strong>${esc(label)}</strong><p>${esc(meta.join(' · '))}</p></div></div>
    ${activity}${traits?`<dl>${traits}</dl>`:''}${interviewLink(s,id,label,true)}`;
}

export function representativeNotes(s:Study,r:UXReview,f:Feedback){
  const findings=linkedFindings(s,r,f);
  const perPerson=new Map<number,Feedback['rows']>();
  for(const note of f.rows){
    if(!perPerson.has(note.id))perPerson.set(note.id,[]);
    perPerson.get(note.id)!.push(note);
  }
  // 이전 리포트도 해당 인물의 원문과 일치하는 문제만 연결한다.
  const titles=new Map<string,{index?:number|null;title:string;key:string}[]>();
  const key=(id:number,turn:number,note:string)=>JSON.stringify([id,turn,note.trim()]);
  for(const issue of r.issues){
    if(issue.support&&issue.support!=='reaction')continue;
    for(const ref of issue.evidence){
      const k=key(ref.persona_id,ref.turn,ref.note);
      const list=titles.get(k)??[];
      list.push({index:ref.observation_index,title:issue.title,key:issue.key});
      titles.set(k,list);
    }
  }
  return (id:number,polarity:'issue'|'good')=>{
    const selected=findings.find(j=>j.persona_id===id&&j.polarity===polarity);
    const events=s.results.find(p=>p.id===id)?.act?.events||[];
    const turns=new Map<string,Set<number>>();
    const candidates=(perPerson.get(id)||[]).filter(o=>o.polarity===polarity).map(o=>{
      const agent=selected?.turn===o.turn&&selected.observation_index===o.index;
      const issue=polarity==='issue'?titles.get(key(id,o.turn,o.note))?.find(t=>t.index==null||t.index===o.index):undefined;
      const text=(agent&&selected?.summary?.trim())||issue?.title||o.note.trim();
      const element=controlLabel(o.element);
      const topic=issue?.key||JSON.stringify([o.page,o.dimension,element||o.note.trim()]);
      if(!turns.has(topic))turns.set(topic,new Set());
      turns.get(topic)!.add(o.turn);
      const i=events.findIndex(e=>e.turn===o.turn);
      const event=events[i],next=events[i+1];
      const continued=!!event&&event.action!=='abandon'&&!!next&&next.action!=='abandon';
      const moved=continued&&f.screens.byScreen.get(event.screen)!==f.screens.byScreen.get(next.screen);
      const used=!!element&&element===controlLabel(event?.target);
      const severity=o.severity==='blocking'?2:o.severity==='moderate'?1:0;
      return {o,text,topic,agent,issue,severity,continued,moved,used};
    });
    // 흐름 평가가 없으면 불편 강도와 반복된 행동, 긍정 이후 실제 조작과 진행을 비교한다.
    candidates.sort((a,b)=>Number(b.agent)-Number(a.agent)||(polarity==='issue'
      ? b.severity-a.severity||turns.get(b.topic)!.size-turns.get(a.topic)!.size||Number(!!b.issue)-Number(!!a.issue)
      : Number(b.continued)-Number(a.continued)||Number(b.used)-Number(a.used)||Number(b.moved)-Number(a.moved))
      ||a.text.length-b.text.length||a.o.turn-b.o.turn);
    return candidates[0];
  };
}

function individualReactions(s:Study,r:UXReview,f:Feedback){
  const pages=new Map(f.screens.visits.map(v=>[v.id,visitName(f,v)]));
  const pick=representativeNotes(s,r,f);
  return (id:number,polarity:'issue'|'good')=>{
    const choice=pick(id,polarity);
    if(!choice)return '<span class="no-feedback">언급 없음</span>';
    const {o,text}=choice;
    return `<ul><li title="${esc(o.note)}" data-turn="${o.turn}"><em>${pages.get(o.page||'')||esc(o.label)}</em><span data-summary="${esc(text)}">${esc(text)}</span></li></ul>`;
  };
}

function outcomeSummary(members:{result:Study['results'][number]|undefined}[]){
  if(!members.length)return '';
  const parts=[['complete','목표 도달','#0a9c82'],['explored','탐색 마침','#167fa2'],['limited','실행 제약','#9061bf'],['system','시스템 종료','#566dea'],['drop','자발적 이탈','#ee7747'],['pending','기록 없음','#bbc4d3']] as const;
  const data=parts.map(([key,label,color])=>({key,label,color,n:members.filter(m=>outcome(m.result)===key).length})).filter(d=>d.n);
  return `<div class="outcome-summary" role="group" aria-label="종료 유형별 인원">
    <div class="end-bar" aria-hidden="true">${data.map(d=>d.n?`<i style="flex:${d.n};background:${d.color}"></i>`:'').join('')}</div>
    ${data.map(d=>`<span data-outcome="${d.key}"><i style="background:${d.color}"></i>${d.label} <b>${d.n}명</b></span>`).join('')}
  </div>`;
}

export function personaDetail(s:Study,r:UXReview,f:Feedback){
  const {byScreen}=f.screens;
  const people=new Map(s.personas.map(p=>[p.id,p]));
  const results=new Map(s.results.map(p=>[p.id,p]));
  const ids=[...new Set([...people.keys(),...results.keys()])];
  const members=ids.map(id=>({id,result:results.get(id)}))
    .sort((a,b)=>Number(outcome(b.result)==='drop')-Number(outcome(a.result)==='drop'));
  const title=heading('페르소나별 분석',members.length+'명',outcomeSummary(members));
  if(!members.length)return title+hint('비교할 기록이 없어요.');
  const reactionsFor=individualReactions(s,r,f);
  const rows=members.map(({id,result})=>{
    const person=people.get(id),act=result?.act,reason=act?.end.drop_reason;
    const label=result?.persona_id||(person?personaId(person):String(id));
    const job=person&&groupLabel(person,'job');
    const lastKey=act?.end.screen||act?.path.at(-1)||act?.events.at(-1)?.screen;
    const last=lastKey&&byScreen.get(lastKey);
    const drop=outcome(result)==='drop',complete=outcome(result)==='complete'||outcome(result)==='explored';
    const state=drop?'자발적 이탈':reason==='MAX_TURNS'?'행동 한도 도달':outcomeLabel(result);
    return `<tr class="entry">
      <th scope="row"><div class="who">${photo(s,id)}${person?`<button type="button" data-profile-id="${id}" aria-label="${esc(label)} 페르소나 정보" aria-haspopup="dialog"><b>${esc(label)}</b></button>`:`<b>${esc(label)}</b>`}
        <small>${person?.attributes.profile.age?esc(person.attributes.profile.age)+'세':''}</small><span>${esc(job||'—')}${act?` · 행동 ${act.events.length}회`:''}</span></div></th>
      <td class="feedback negative">${act?reactionsFor(id,'issue'):'기록 없음'}</td>
      <td class="feedback positive">${act?reactionsFor(id,'good'):'기록 없음'}</td>
      <td class="ending"><span class="${drop?'drop':complete?'complete':'normal'}">${esc(state)}</span>${last?`<b>${visitName(f,last)}</b>`:''}${drop?`<small>${esc(dropLabel(reason))}</small>`:result?.act?.end.reason?`<small>${esc(result.act.end.reason)}</small>`:''}${act?.end.task_progress?`<small>${esc(act.end.task_progress)}</small>`:''}</td>
      <td>${interviewLink(s,id,label)}</td>
    </tr>`;
  }).join('');

  return title+personaComparison(s,r,f)+`<div class="headline matrix-title"><h3>개인별 탐색 결과</h3>
    <div class="reading-mode" role="group" aria-label="대표 반응 표시"><button type="button" data-reading="summary" aria-pressed="true">요약</button><button type="button" data-reading="original" aria-pressed="false">관찰 원문</button></div></div>
    <div class="matrix"><table aria-label="개인별 탐색 결과"><thead><tr><th>페르소나</th><th class="negative">대표 불편</th><th class="positive">대표 긍정</th><th>종료 결과</th><th>1대1 인터뷰</th></tr></thead>
    <tbody>${rows}</tbody></table></div>
    ${hint('대표 반응은 한 사람당 불편과 긍정 각 한 건이에요. 이탈 사유는 종료 기록을 기준으로 해요.')}${featureMatrix(s,r)}${journeyAnalysis(s,r,f)}`;
}

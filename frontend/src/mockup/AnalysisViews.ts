import type {Study,UXReview} from '../studio/model';
import {analyzeGroups,groupKeys,groupNames,issueDropCount,issueFollowup,percent,rate,unique,screenName,
  type Feedback,type GroupBy,type IssueRow,type Link,type PathStats} from './ReportAnalysis';
import {getDecision} from './ReportDecision';
import {cleanLabel as clean} from './FeatureReviewView';
import {reactions} from './ReviewReactions';
import {groupLabel,type Visit} from './ReviewScreens';
import {siteCoverage} from './SiteCoverage';
import {elementCoverage} from './ReportVisuals';
import './analysis-report.css';

const esc=(s:unknown)=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const key=(name:string)=>`<span class="ar-key">${esc(name)}</span>`;
const meter=(count:number,total:number,tone='blue')=>`<span class="ar-meter" aria-hidden="true"><i class="ar-${tone}" style="width:${Math.min(100,rate(count,total))}%"></i></span>`;
const caption=(title:string,sub='')=>`<header class="ar-title"><h3>${esc(title)}</h3>${sub?`<span>${esc(sub)}</span>`:''}</header>`;
type Stat=[string,number|string,string];
type Jump=[string,string];

function lead(title:string,stats:Stat[],links:Jump[]=[]) {
  return `<div class="ar-lead">
    <header><h2>${esc(title)}</h2>
    ${links.length?`<nav aria-label="이 탭에서 바로 가기">${links.map(([name,to])=>`<button type="button" data-ar-jump="${to}">${name}<span aria-hidden="true">↓</span></button>`).join('')}</nav>`:''}</header>
    <dl>${stats.map(([label,n,unit])=>`<div><dt>${esc(label)}</dt><dd>${esc(n)}<small>${unit}</small></dd></div>`).join('')}</dl>
  </div>`;
}
const table=(title:string,heads:string[],body:string,cls='')=>`<div class="ar-scroll" role="region" tabindex="0" aria-label="${esc(title)}"><table class="ar-table ${cls}" aria-label="${esc(title)}">
 <thead><tr>${heads.map(h=>`<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
const note=(msg:string)=>`<p class="ar-note">${esc(msg)}</p>`;
const priorities=['우선 수정','개선 권장','추가 검토'];
const sortLabels={priority:'우선순위순',people:'관련 인원순',rate:'관련 비율순',drop:'이탈 인원순'};
export type IssueOrder=keyof typeof sortLabels;
type IssueOptions={
  matches:IssueRow[];selected?:IssueRow['f'];filters:string;focus:string;order:IssueOrder;visible:boolean;preview?:string;
};

// 표의 정렬 순서가 달라져도 원본 인덱스로 상세 근거와 검토 상태를 연결한다.
export function issueOpening(s:Study,r:UXReview,feedback:Feedback,options?:IssueOptions){
  const print=!options;
  const paired=!!options?.preview;
  const all=r.issues.map((f,i)=>({f,i}));
  const {matches=all,selected,filters='',focus='all',order='priority'}=options||{};
  const names=new Map<string,{name:string;i:number;n:number}>();
  for(const {f,i} of all){
    const scope=feedback.screens.scope(f),v=[...scope.screens][0];
    const name=v&&scope.screens.size===1?screenName(v,feedback.screens.visits):scope.label;
    const entry=names.get(f.page)||{name,i,n:0};
    entry.n++;names.set(f.page,entry);
  }
  const list=matches.map(({f,i})=>{
    const total=feedback.screens.scope(f).exposed;
    const drop=issueDropCount(s,f);
    const values={priority:-priorities.indexOf(f.priority),people:f.affected,rate:total?f.affected/total:-1,drop:drop??-1};
    return {f,i,total,drop,value:values[order]};
  }).sort((a,b)=>b.value-a.value||a.i-b.i);
  const counts=priorities.map(p=>matches.filter(x=>x.f.priority===p).length);
  const summary=lead('개선 후보 분석표',[['개선 후보',list.length,'건'],
    ...priorities.map((p,i):Stat=>[p,counts[i],'건'])],
    print?[]:[...(list.length?[['수정안과 근거','ur-detail'],['개선안 비교','dt-fixes']] as Jump[]:[]),['평가 기준','ur-method']]);
  const pageFilter=names.size>1?`<select data-ar-filter aria-label="화면별 필터" data-rv-focus="page-filter">
    <option value="">전체 화면 (${names.size})</option>
    ${[...names].map(([id,x])=>`<option value="${x.i}" ${focus==='page:'+id?'selected':''}>${esc(x.name)} (${x.n})</option>`).join('')}</select>`:'';
  const sort=matches.length>1?`<select data-ar-sort aria-label="문제 정렬 기준" data-rv-focus="issue-sort">${Object.entries(sortLabels).map(([id,label])=>`<option value="${id}" ${id===order?'selected':''}>${label}</option>`).join('')}</select>`:'';
  const revision=!print&&(s.workflow?.revision||1)>1?'<a href="#compare">이전 회차 비교 ↗</a>':'';
  const controls=print||all.length<2?'':`<div class="ar-controls">
    ${filters}
    ${focus.startsWith('page:')?'<button type="button" data-ur-focus="all" class="ar-clear">필터 해제 ×</button>':''}
    <div>${revision}${pageFilter}${sort}</div>
  </div>`;
  const rows=list.map(({f,i,total,drop})=>{
    const title=print?esc(f.title):`<button type="button" data-ur-issue="${i}" data-rv-focus="ur-issue-${i}" aria-pressed="${f===selected}">${esc(f.title)}</button>`;
    const state=getDecision(s,f.page,f.key);
    return `<tr class="${f===selected?'is-selected':''}">
      <td><span class="ar-priority" data-level="${priorities.indexOf(f.priority)}">${esc(f.priority)}</span></td>
      ${paired?'':`<td>${esc(names.get(f.page)?.name)}</td>`}
      <th scope="row">${paired?`<small>${esc(names.get(f.page)?.name)}</small>`:''}<div class="ar-problem">${f.area?`<span class="ar-area">${esc(f.area)}</span>`:''}${title}</div></th>
      <td><b>${f.affected}</b> / ${total}명${paired?'':'</td><td>'}<div class="ar-rate">${meter(f.affected,total)}<b>${percent(f.affected,total)}</b></div></td>
      <td>${drop==null?'—':drop+'명'}</td>
      <td><span class="ar-status" data-state="${esc(state)}">${esc(state)}</span></td></tr>`;
  }).join('');
  const headers=paired?['우선순위','화면 · 문제','관련 / 분석','이탈','검토 상태']:['우선순위','화면','문제','관련 / 분석','관련 비율','자발적 이탈','검토 상태'];
  return `<div class="ar ar-issues ur-findings${paired?' vx-split':''}">
    ${print||options?.visible?summary:''}
    ${rows?`<section class="ar-card ar-ledger">
      ${controls}
      <div class="${print?'':'ur-list '}ar-scroll" role="region" aria-label="개선 후보 목록" tabindex="0">
      <table class="ar-table ar-issue-table" aria-label="우선순위별 문제">
        <thead><tr>${headers.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
        <tbody>${rows}</tbody></table></div>
      <footer>관련 비율 = 관련 인원 ÷ 해당 화면 분석 인원<span>자발적 이탈 = 관련 인원 중 최종 이탈 인원</span>${all.length===1?revision:''}</footer>
    </section>`:note(r.evaluation==='ready'?'해당 개선 후보 없음':'평가 기록 없음')}
    ${options?.preview||''}
  </div>`;
}

export function followupStrip(s:Study,issue:IssueRow['f']){
  const result=issueFollowup(s,issue);
  if(!result.n)return '';
  const data:[string,number,string][]=[['다음 행동',result.moved,'blue'],['바로 이탈',result.stopped,'coral'],['그 외 종료',result.ended,'muted']];
  return `<div class="ar-after"><b>문제가 나타난 뒤</b><span class="ar-stack">${data.map(([,n,t])=>n?`<i class="ar-${t}" style="width:${100*n/result.n}%"></i>`:'').join('')}</span>
    ${data.map(([label,n,t])=>`<span><i class="ar-${t}"></i>${label} <strong>${n}명</strong></span>`).join('')}
    ${result.dropped?'<small>이 문제로 이탈했는지는 확인이 필요해요.</small>':''}</div>`;
}

// 같은 척도로 좌우를 그린다. 입출입 합계는 각 열에서 선택 화면 진입 횟수와 같다.
function branches(rows:Link[],total:number,incoming:boolean){
  const data=[...rows].sort((a,b)=>b.count-a.count);
  if(data.length>5){
    const rest=data.splice(4);
    data.push({label:`그 외 ${rest.length}개 경로`,kind:'screen',index:-1,count:rest.reduce((a,b)=>a+b.count,0),people:new Set(rest.flatMap(x=>[...x.people]))});
  }
  let done=0;
  const height=278;
  return `<div class="ar-wings ${incoming?'ar-in':'ar-out'}">${data.map(edge=>{
    const target=(done+edge.count/2)/total;
    done+=edge.count;
    return {edge,target};
  }).map(({edge,target},i)=>{
    const y1=height*(i+.5)/data.length;
    const y2=height*(.31+target*.38);
    const a=height*.105*edge.count/total;
    const w=Math.max(.95,Math.min((height/data.length-12)/2,a));
    const ribbon=`M0 ${y1-w} C50 ${y1-w} 48 ${y2-a} 100 ${y2-a} L100 ${y2+a} C48 ${y2+a} 50 ${y1+w} 0 ${y1+w} Z`;
    const content=`<span>${esc(edge.label)}${edge.index>=0?' ↗':''}</span><strong>${edge.count}회</strong>`;
    return `<div class="ar-node ar-${edge.kind}" style="--edge:${rate(edge.count,total)}%">
      ${edge.index>=0?`<button type="button" data-ur-screen="${edge.index}" data-ar-flow title="${esc(edge.label)} · ${edge.people.size}명">${content}</button>`:`<div>${content}</div>`}
      <svg aria-hidden="true" viewBox="0 0 100 ${height}" preserveAspectRatio="none"><path d="${ribbon}"/></svg>
    </div>`;
  }).join('')}</div>`;
}

export function screenOpening(s:Study,f:Feedback,v:Visit,data:PathStats,elements:string){
  const row=data.stats.find(x=>x.v===v)!;
  const related=s.runMeta?.review?.issues.flatMap((issue,i)=>f.screens.scope(issue).screens.has(v)?[i]:[])||[];
  const more=related.length?`<button type="button" class="ar-matches" data-ar-page="${related[0]}">관련 문제 ${related.length}건 보기 →</button>`:'';
  return `<div class="ar ar-screens">
    ${lead('화면 행동 분석',[['방문 화면',data.stats.length,'곳'],['화면 이동',data.transitions,'회'],['재방문 인원',data.returning.size,'명'],['이동 경로',data.routes.length,'개']],
     [['요소별 행동','vx-control'],['이동 흐름','ar-flow'],['화면별 비교','ur-visits'],['불편 항목','dt-grid'],...(data.routes.length?[['전체 경로','ar-routes'] as Jump]:[])])}
    ${elements}
    <section class="ar-card ar-flow">
      <header class="ar-title"><h3>화면 이동 흐름</h3><span>${esc(row.label)}</span></header>
      ${row.entries?`<div class="ar-directions"><b>이전 화면</b><b>선택한 화면</b><b>다음 화면과 종료</b></div>
      <div class="ar-stream">
        ${branches([...row.incoming.values()],row.entries,true)}
        <div class="ar-hub"><strong>${esc(row.label)}</strong><b>${row.entries}<small>회 진입</small></b>
          <span>방문 ${row.people.size}명 · 재방문 ${row.returns.size}명</span>${more}</div>
        ${branches([...row.outgoing.values()],row.entries,false)}
      </div>${note('두꺼운 선일수록 많이 이동한 경로입니다. 앞뒤 화면을 선택해 이동 흐름을 이어 보세요.')}`:note('저장된 경로가 없어 화면 이동을 계산할 수 없습니다.')}
    </section></div>`;
}

export function routeList(paths:PathStats,print=false){
  if(!paths.routes.length)return '';
  const body=paths.routes.map(r=>{
    const nodes=r.path.map(i=>{
      const name=esc(paths.stats[i].label);
      return print?`<span>${name}</span>`:`<button type="button" data-ur-screen="${i}" data-ar-flow>${name}</button>`;
    }).join('<i aria-hidden="true">→</i>');
    return `<tr><th scope="row">${r.ids.size}명</th><td><div class="ar-route">${nodes}</div></td>
      <td><b class="dt-tag" data-end="${r.drop?'drop':''}">${r.end}</b></td></tr>`;
  }).join('');
  return `<div class="ar"><section class="ar-card ar-routes">${caption('전체 이동 경로',`같은 경로와 종료 상태를 묶은 ${paths.routes.length}개 유형`)}
    ${table('전체 이동 경로',['인원','방문 순서','종료 상태'],body,'ar-route-table')}</section></div>`;
}

function fraction(count:number,total:number,color:string){
  if(total<3)return `<div class="ar-ratio ar-small"><strong>${count}<small> / ${total}명</small></strong><span aria-hidden="true">${Array.from({length:total},(_,i)=>`<i class="ar-${i<count?color:'empty'}"></i>`).join('')}</span></div>`;
  return `<div class="ar-ratio"><strong>${count}<small> / ${total}명</small></strong>${meter(count,total,color)}<b>${percent(count,total)}</b></div>`;
}
export function personaOpening(s:Study,review:UXReview,trait:GroupBy,print=false,feedback=reactions(s,review),grid=''){
  const g=analyzeGroups(s,review,feedback,trait);
  const {bands,records,largest}=g;
  const missing=unique([...s.personas,...s.results].map(x=>x.id))-records.length;
  if(!records.length)return `<div class="ar">${lead('페르소나 비교',[['분석 인원',0,'명'],['기록 없음',missing,'명']])}</div>`;
  const stats:Stat[]=[['분석 인원',records.length,'명'],['불편 언급',g.friction,'명'],['긍정 언급',g.positive,'명'],['자발적 이탈',g.dropped,'명']];
  const tabs=groupKeys.map(k=>`<button type="button" data-ar-group="${k}" data-rv-focus="group-${k}" aria-pressed="${trait===k}">${groupNames[k]}</button>`).join('');
  const n=bands.filter(b=>b.label!=='미등록').length;
  if(n===0){
    const empty=`<section class="ar-card ar-segments"><header class="ar-title"><h3>${groupNames[trait]}별 반응과 이탈</h3>
      ${print?'':`<div role="group" aria-label="비교 기준" class="ar-tabs">${tabs}</div>`}</header>
      ${note('이 기준으로 분류할 정보가 없어 그룹을 비교할 수 없습니다.')}</section>`;
    if(print)return `<div class="ar">${empty}</div>`;
    return `<div class="ar ar-personas">${lead('페르소나 비교',stats,[['개인별 비교','dt-people'],['행동 근거','ar-evidence']])}${grid}${empty}</div>`;
  }
  const frequent=(i:number)=>{
    const matches=g.frequent[i],x=matches[0];
    if(!x)return '<span class="ar-empty">언급 기록 없음</span>';
    const label=`${esc(x.issue.title)}<small>${x.cells[i].count}명 언급${matches.length>1?` · 같은 인원 ${matches.length-1}건 더`:''}</small>`;
    const turn=x.issue.evidence.findIndex(e=>bands[i].ids.has(e.persona_id));
    return print?label:`<button type="button" data-ar-detail data-ar-turn="${Math.max(turn,0)}" data-ur-issue="${x.i}">${label}</button>`;
  };
  const rows=bands.map((b,i)=>`<tr>
    <th scope="row">${esc(b.label)}<small>${b.n}명${b.n<3?' · 소수':''}</small><small>평균 행동 ${b.average.toFixed(1)}회</small></th>
    <td>${fraction(b.friction,b.n,'coral')}</td>
    <td>${fraction(b.positive,b.n,'green')}</td>
    <td>${fraction(b.drop,b.n,'violet')}</td>
    <td class="ar-frequent">${frequent(i)}</td></tr>`).join('');
  const breakdown=g.rows.map(({issue,i,scope,cells,aligned,reaction})=>{
    const column=`<small>${esc(scope.label)} · ${reaction?'불편 언급':issue.support==='behavior'?'행동 기록':'관련 근거'}</small>${esc(issue.title)}`;
    return `<tr><th scope="row">${print?column:`<button type="button" data-ur-issue="${i}" data-ar-detail>${column} ↗</button>`}</th>
      ${cells.map(c=>`<td>${c.n?`<span class="ar-density" style="--heat:${c.n<3?0:Math.round(58*c.count/c.n)}%"><b>${c.count}</b> / ${c.n}명</span>`:aligned?'—':'미확인'}</td>`).join('')}</tr>`;
  }).join('');
  const low=largest?.low;
  const suggestion=review.insights?.find(item=>item.issue===largest?.issue.key&&item.trait===trait)?.suggestion;
  const check=largest&&low?`<div class="ar-callout"><div>${key('차이가 큰 항목')}<strong>${esc(largest.issue.title)}</strong></div>
      <p>${esc(largest.high.label)} ${largest.high.count}/${largest.high.n}명, ${esc(low.label)} ${low.count}/${low.n}명이 언급했습니다. 그룹별로 해당 화면을 3명 이상 살펴본 경우만 비교했어요.</p>
      ${suggestion?`<p>확인할 가설 · ${esc(suggestion)}</p>`:''}</div>`:'';
  const result=`<section class="ar-card ar-segments">
    <header class="ar-title"><h3>${esc(g.title)}별 반응과 이탈</h3>
      ${!print?`<div role="group" aria-label="비교 기준" class="ar-tabs">${tabs}</div>`:''}
    </header>
    ${table('그룹별 반응 비교',[g.title,'불편 언급','긍정 언급','자발적 이탈','가장 많이 언급한 문제'],rows,'ar-band-table')}
    ${note('한 사람이 긍정과 불편을 모두 말할 수 있습니다. 3명 미만인 그룹은 인원수만 표시합니다.'+(missing?` 기록 없는 ${missing}명은 제외했습니다.`:''))}
  </section>`;
  if(print)return `<div class="ar">${result}${check}</div>`;
  return `<div class="ar ar-personas">
    ${lead('페르소나 비교',stats,
      [...(feedback.screens.visits.length?[['반응표','vx-reactions'] as Jump]:[]),...(breakdown?[['문제별 비교','ar-cross'] as Jump]:[]),['개인별 비교','dt-people'],['행동 근거','ar-evidence']])}
    ${grid}
    ${result}
    ${breakdown?`<section class="ar-card ar-cross">
      ${caption('그룹별 문제 비교',`${g.title}별 관련 인원 / 해당 화면 분석 인원`)}
      ${check}
      ${table('그룹별 문제와 관련 인원',['화면과 문제',...bands.map(b=>b.label)],breakdown,'ar-cross-table')}
      ${note('해당 화면을 3명 이상 분석한 그룹만 관련 인원 비율을 색으로 표시합니다. —는 분석 인원 없음, 미확인은 근거가 부족한 경우입니다.')}
    </section>`:''}
  </div>`;
}
export function personAction(s:Study,pid:number){
  const p=s.personas.find(p=>p.id===pid);
  const attr=p?[p.attributes.profile?.age?p.attributes.profile.age+'세':'',groupLabel(p,'job')].filter(Boolean).join(' · '):'';
  const r=s.results.find(r=>r.id===pid);
  const available=!!r?.act&&s.runMeta?.engine!=='rule';
  const interview=available?`<button class="ar-interview" type="button" data-ar-chat="${pid}" aria-label="${esc(r?.persona_id)} 1대1 인터뷰">인터뷰 ↗</button>`:'—';
  return {attr,interview};
}

export function scopeOpening(s:Study,c:ReturnType<typeof siteCoverage>,f:Feedback,print=false){
  const {visits}=f.screens;
  const map=c?.map,items=map?.feature_review;
  const chosen=items?.items.filter(item=>items.selected.includes(item.name))||[];
  const remaining=chosen.filter(i=>i.status!=='screen');
  const controls=map?.actions||[];
  const scenes=map?.pages.filter(p=>p.via)||[];
  const unknown=!!c&&!c.hasAddresses;
  const count=c?.pages.length||0;
  const missing=c?.hasAddresses?c.unvisited:0;
  const sparse=visits.filter(v=>v.analyzed.size===1);
  const errors=visits.filter(v=>v.failures.size>0);
  const stats:Stat[]=c?[['수집 주소',count,'곳'],unknown?['주소별 방문','확인 불가','']:['미방문 주소',missing,'곳'],['추가 장면',scenes.length,'장'],['방문 화면',visits.length,'곳']]:
    [['방문 화면',visits.length,'곳'],['분석 1명',sparse.length,'곳'],['실행 오류',errors.length,'곳']];
  const risks:string[]=[];
  if(map?.limit_reached||map?.discovery_limited)risks.push('수집 한도 도달');
  if(map?.time_limited)risks.push('수집 시간 종료');
  if(map?.excluded_count)risks.push(`범위에서 제외된 주소 ${map.excluded_count}개`);
  if(map?.pending_actions)risks.push(`수집 대기 행동 ${map.pending_actions}개`);
  const priority:[string,string,string,string][]=[];
  if(c){
    const unvisited=c.pages.filter(x=>!x.visitors.length&&x.state==='loaded');
    const blocked=c.pages.filter(x=>x.state!=='loaded');
    if(blocked.length)priority.push(['수집 미완료',blocked.length+'곳',blocked.map(p=>p.label).join(' · '),'접근 권한과 시작 주소를 확인한 뒤 다시 수집하세요.']);
    if(c.hasAddresses&&unvisited.length)priority.push(['미방문 주소',unvisited.length+'곳',unvisited.map(p=>p.label).join(' · '),'해당 페이지로 가는 메뉴와 진입 조건을 다음 테스트에 적어 주세요.']);
    if(c.extras.length)priority.push(['목록 밖에서 방문',c.extras.length+'곳',c.extras.join(' · '),'방문 기록을 검토하고 다음 수집에 필요한 주소를 포함하세요.']);
  }
  if(remaining.length)priority.push(['기능 확인 필요',remaining.length+'개',remaining.map(x=>clean(x.name)).join(' · '),'관련 화면이나 버튼만으로는 실행 결과를 알 수 없어요. 기능을 실행하는 조건과 완료 화면을 확인하세요.']);
  if(errors.length)priority.push(['실행 오류',errors.length+'곳',errors.map(v=>screenName(v,visits)).join(' · '),'실행 환경과 오류가 난 행동을 확인한 후 다시 테스트하세요.']);
  if(sparse.length)priority.push(['분석 인원 부족',sparse.length+'곳',sparse.map(v=>screenName(v,visits)).join(' · '),'한 명만 살펴본 화면입니다. 다른 페르소나도 같은 경로로 진입할 수 있는지 확인하세요.']);
  const gaps=priority.length?table('추가 확인 목록',['구분','대상','다음 확인 방법'],priority.map(([label,n,what,why])=>
    `<tr><th scope="row">${label} <b>${n}</b></th><td>${esc(what)}</td><td>${esc(why)}</td></tr>`).join(''),'ar-gaps-table'):
    note('저장된 기록에서 따로 분류할 항목이 없습니다. 로그인이나 권한이 필요한 기능은 별도로 확인하세요.');
  const counts=controls.map(x=>x.status);
  const categories=[
    ['화면 캡처',['captured']],['중복·변화 없음',['duplicate','unchanged']],
    ['별도 조작 필요',['file','dialog','popup','form','confirmation','protected']],
    ['누락·실패',['failed','missing']],['건너뜀·대기',['pending','skipped','depth']]
  ] as const;
  const tracks=categories.map(([label,states])=>({label,n:counts.filter(k=>(states as readonly string[]).includes(k)).length}));
  const reasons=[
    ['file','파일 선택','업로드할 테스트 파일을 준비하세요.'],
    ['form','입력 필요','필수 입력 항목과 테스트용 값을 확인하세요.'],
    ['confirmation','확인 요청','확인과 취소 후 각각 어떤 화면으로 이어지는지 확인하세요.'],
    ['protected','보호된 동작','권한과 테스트 환경에서 실행해도 되는 동작인지 확인하세요.'],
    ['popup','새 창','새 창과 원래 화면을 함께 확인하세요.'],
    ['dialog','대화상자','안내 문구와 닫은 뒤의 화면을 확인하세요.']
  ].flatMap(([code,label,help])=>{
    const n=controls.filter(x=>x.status===code).length;
    return n?[`<li><b>${label} · ${n}건</b>${help}</li>`]:[];
  });
  const exceptions=reasons.length?`<details class="ar-reasons" open>
    <summary>별도 조작이 필요한 이유 · ${reasons.length}가지</summary>
    <ul>${reasons.join('')}</ul></details>`:'';
  const actions=controls.length?`<section class="ar-card ar-collection">${caption('사전 수집 중 버튼 확인 결과',`저장된 동작 ${counts.length}건`)}
    <div class="ar-action-rows">${tracks.map(x=>`<div><span>${x.label}</span>${meter(x.n,counts.length,'blue')}<b>${x.n}건</b><small>${percent(x.n,counts.length)}</small></div>`).join('')}</div>
    ${exceptions}${note('수집 도구가 메뉴와 버튼을 확인한 기록입니다. 페르소나의 행동 횟수에는 들어가지 않아요.')}</section>`:'';
  const reach=elementCoverage(s,f,print);
  return `<div class="ar ar-scope">
    ${lead('탐색 범위 분석',stats,print?[]:[...(reach?[['요소 사용 범위','vx-reach'] as Jump]:[]),['추가 확인','ar-gaps'],...(chosen.length?[['기능별 확인','dt-features'] as Jump]:[]),...(visits.length?[['방문 기록','dt-visits'] as Jump]:[])])}
    ${risks.length?`<p class="ar-limit">${esc(risks.join(' · '))}</p>`:''}
    <div class="ar-scope-list${actions?' has-actions':''}">
    ${reach}
    <section class="ar-card ar-gaps">${caption('추가 확인 항목',priority.length?priority.length+'개 유형':'')}${gaps}</section>${actions}
    </div>
  </div>`;
}

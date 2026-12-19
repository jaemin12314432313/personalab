import type {Study, ReviewIssue, Result, UXReview} from '../studio/model';
import {outcome} from './ReportModel';
import {groupLabel,comparisons,type Visit} from './ReviewScreens';
import {audienceTraits,traitValueLabel} from './AudienceTraits';
import type {reactions} from './ReviewReactions';

export type Feedback=ReturnType<typeof reactions>;
export type IssueRow={f:ReviewIssue;i:number};
export type GroupBy='age'|'digital_skills'|'job'|'learning_ease'|'online_transaction_familiarity';
export const groupKeys:GroupBy[]=['age','digital_skills','job','learning_ease','online_transaction_familiarity'];
export const groupNames={age:'연령대',digital_skills:'디지털 활용 능력',job:'직군',learning_ease:'새 서비스 적응력',online_transaction_familiarity:'온라인 거래 익숙함'};
export const hasRecord=(r:Result)=>!!r.act;
export const rate=(a:number,b:number)=>b?Math.round(a*100/b):0;
export const percent=(a:number,b:number)=>b?rate(a,b)+'%':'—';
export const unique=(ids:number[])=>new Set(ids).size;
export const screenName=(v:Visit,visits:Visit[])=>{
  const same=visits.filter(t=>t.label===v.label);
  const [title,suffix]=v.label.split(/\s+[—–]\s+/);
  const shared=suffix&&visits.some(t=>t!==v&&t.label.endsWith(suffix)&&t.label!==v.label);
  const base=shared?title:v.label;
  return same.length<2?base:`${base} (${same.indexOf(v)+1})`;
};
const intersection=(people:Set<number>,ids:Set<number>)=>{
  let n=0;
  for(const id of people)if(ids.has(id))n++;
  return n;
};

// 한 사람의 기록이 끝난 방식과 문제를 언급한 직후의 행동은 따로 센다.
export function issueFollowup(s:Study,issue:ReviewIssue){
  const first=new Map<number,number>();
  for(const e of issue.evidence){
    first.set(e.persona_id,Math.min(e.turn,first.get(e.persona_id)??Infinity));
  }
  let moved=0,stopped=0,ended=0,dropped=0;
  for(const r of s.results){
    const turn=first.get(r.id);
    if(!r.act||turn==null||!r.act.events.some(e=>e.turn===turn))continue;
    if(outcome(r)==='drop')dropped++;
    if(r.act.events.some(e=>e.turn>turn&&e.action!=='abandon'))moved++;
    else if(outcome(r)==='drop')stopped++;
    else ended++;
  }
  return {moved,stopped,ended,dropped,n:moved+stopped+ended};
}

export function issueDropCount(s:Study,issue:ReviewIssue){
  const after=issueFollowup(s,issue);
  return after.n>0&&after.n===issue.affected?after.dropped:null;
}

export function analyzeGroups(s:Study,r:UXReview,f:Feedback,trait:string){
  const people=new Map(s.personas.map(p=>[p.id,p]));
  const records=s.results.filter(hasRecord);
  const groups=new Map<string,Set<number>>();
  const loss=new Set<number>(),good=new Set<number>(),drop=new Set<number>();
  for(const n of f.rows)(n.polarity==='good'?good:loss).add(n.id);
  for(const row of records){
    const p=people.get(row.id);
    const label=p&&groupLabel(p,trait)||'미등록';
    if(!groups.has(label))groups.set(label,new Set());
    groups.get(label)!.add(row.id);
    if(outcome(row)==='drop')drop.add(row.id);
  }
  const scale=audienceTraits.find(t=>t.key===trait);
  const order=scale?.values.map(value=>traitValueLabel(scale,value))??[];
  const bands=[...groups].map(([label,ids])=>({
    label,ids,n:ids.size,friction:intersection(ids,loss),positive:intersection(ids,good),
    drop:intersection(ids,drop),
    average:records.reduce((sum,p)=>sum+(ids.has(p.id)?p.act?.events.length||0:0),0)/ids.size
  })).sort((a,b)=>a.label==='미등록'?1:b.label==='미등록'?-1:
    order.indexOf(a.label)-order.indexOf(b.label)||a.label.localeCompare(b.label,'ko',{numeric:true}));
  const rows=r.issues.map((issue,i)=>{
    const scope=f.screens.scope(issue);
    // 이전 리포트에는 근거 유형이 없다. 보존된 원문이 동일한 경우만 불편 언급으로 분류한다.
    const reaction=issue.support==='reaction'||(!issue.support&&issue.evidence.length>0&&
      issue.evidence.every(e=>f.rows.some(o=>o.polarity==='issue'&&o.id===e.persona_id&&o.turn===e.turn&&o.note===e.note)));
    const aligned=scope.related.size===issue.affected&&scope.people.size===scope.exposed&&
      [...scope.related].every(id=>scope.people.has(id));
    const cells=bands.map(b=>{
      const n=aligned?intersection(b.ids,scope.people):0;
      const count=aligned?intersection(b.ids,scope.related):0;
      return {label:b.label,n,count};
    });
    const comparable=cells.filter(x=>x.n>=3&&x.label!=='미등록').sort((a,b)=>b.count/b.n-a.count/a.n);
    const high=comparable[0],low=comparable.at(-1);
    const gap=high&&low&&reaction?Math.round(100*(high.count/high.n-low.count/low.n)):0;
    return {issue,i,cells,aligned,high,low,gap,scope,reaction};
  });
  const largest=rows.filter(x=>x.gap>0).sort((a,b)=>b.gap-a.gap)[0];
  const shared=rows.filter(x=>x.aligned&&x.reaction).map(row=>({
    ...row,groups:row.cells.filter(c=>c.count&&c.label!=='미등록').length
  })).filter(row=>row.groups>=2).sort((a,b)=>b.groups-a.groups||b.issue.affected-a.issue.affected);
  const frequent=bands.map((_,i)=>{
    const observed=rows.filter(x=>x.cells[i].count&&x.reaction);
    const counts=observed.map(x=>x.cells[i].count);
    return observed.filter(x=>x.cells[i].count===Math.max(...counts));
  });
  return {rows,bands,largest,shared,frequent,records,friction:loss.size,positive:good.size,dropped:drop.size,
    title:trait==='region'?'지역':comparisons.find(x=>x.key===trait)?.label||trait};
}

export type Link={label:string;index:number;count:number;people:Set<number>;kind:'screen'|'start'|'stop'|'end'};
export type PathStats=ReturnType<typeof analyzePaths>;

// 같은 화면에서 일어난 입력·스크롤은 이동이 아니다. 떠났다가 돌아온 경우에만 재방문이다.
export function analyzePaths(s:Study,f:Feedback){
  const {visits,byScreen}=f.screens;
  const index=new Map(visits.map((v,i)=>[v,i]));
  const stats=visits.map((v,i)=>({v,i,label:screenName(v,visits),returns:new Set<number>(),people:new Set<number>(),drop:0,
    incoming:new Map<string,Link>(),outgoing:new Map<string,Link>(),entries:0,actions:0}));
  const add=(map:Map<string,Link>,kind:Link['kind'],target:number,label:string,pid:number)=>{
    const key=`${kind}/${target}/${label}`;
    const edge=map.get(key)||{label,index:target,kind,count:0,people:new Set<number>()};
    edge.count++;edge.people.add(pid);map.set(key,edge);
  };
  const routes=new Map<string,{path:number[];ids:Set<number>;drop:number;end:string}>();
  const returning=new Set<number>();
  let transitions=0;
  for(const r of s.results){
    if(!r.act)continue;
    const path:number[]=[];
    for(const key of r.act.path){
      const v=byScreen.get(key);
      const to=v&&index.get(v);
      if(to!==undefined&&to!==path.at(-1))path.push(to);
    }
    for(const event of r.act.events){
      const v=byScreen.get(event.screen);
      const i=v&&index.get(v);
      if(i!==undefined)stats[i].actions++;
    }
    if(!path.length)continue;
    const seen=new Set<number>();
    const state=outcome(r);
    const end=state==='explored'?'탐색 마침':state==='limited'?'실행 제약':state==='drop'?'자발적 이탈':state==='complete'?'목표 도달':
      r.act.end.drop_reason==='MAX_TURNS'?'행동 한도 종료':'탐색 종료';
    for(let j=0;j<path.length;j++){
      const curr=stats[path[j]],prev=stats[path[j-1]],next=stats[path[j+1]];
      curr.entries++;curr.people.add(r.id);
      if(seen.has(curr.i)){curr.returns.add(r.id);returning.add(r.id);}
      seen.add(curr.i);
      if(prev)add(curr.incoming,'screen',prev.i,prev.label,r.id);
      else add(curr.incoming,'start',-1,'탐색 시작',r.id);
      if(next){add(curr.outgoing,'screen',next.i,next.label,r.id);transitions++;}
      else{
        if(state==='drop')curr.drop++;
        add(curr.outgoing,state==='drop'?'stop':'end',-1,end,r.id);
      }
    }
    const k=path.join('-')+'|'+end;
    const route=routes.get(k)||{path,ids:new Set<number>(),drop:0,end};
    route.ids.add(r.id);
    if(state==='drop')route.drop++;
    routes.set(k,route);
  }
  const primary=[...stats].sort((a,b)=>b.returns.size-a.returns.size||
    (b.incoming.size+b.outgoing.size)-(a.incoming.size+a.outgoing.size)||b.entries-a.entries)[0];
  return {stats,transitions,returning,primary,routes:[...routes.values()].sort((a,b)=>b.ids.size-a.ids.size)};
}

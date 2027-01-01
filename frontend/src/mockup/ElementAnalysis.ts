import type {BrowserEvidence,Study} from '../studio/model';
import type {Feedback} from './ReportAnalysis';
import {cleanControl,type Visit} from './ReviewScreens';

type Element=BrowserEvidence['screen']['elements'][number];
type Sample={shot:BrowserEvidence;target:Element};
export type ControlRow={
  label:string;seen:Set<number>;used:Set<number>;clicks:Map<number,number>;inputs:number;
  other:number;friction:Set<number>;positive:Set<number>;sample?:Sample;action?:Sample;
};
export type ControlStats=ReturnType<typeof controlStats>;
export const activeRow=(row:ControlRow)=>row.used.size>0||row.friction.size>0||row.positive.size>0;

// DOM id는 장면별로 재사용된다. 같은 사람·화면·행동 직전의 캡처 안에서만 id로 연결한다.
const ref=(id:number,screen:string,turn:number)=>JSON.stringify([id,screen,turn]);
export const controlLabel=(text?:string|null)=>cleanControl(text||'').replace(/^(storefront|photo_camera|location_on|schedule|notifications|visibility|link|search|map|add|delete|image|store|place)\s+(?=[가-힣])/,'').replace(/\s+/g,' ').trim();
const nameOf=controlLabel;
export function controlStats(s:Study,feedback:Feedback,visit:Visit){
  const shots=new Map<string,BrowserEvidence>();
  const rows=new Map<string,ControlRow>();
  const {byScreen}=feedback.screens;
  const rowFor=(name:string)=>{
    let row=rows.get(name);
    if(!row){
      row={label:name,seen:new Set(),used:new Set(),clicks:new Map(),inputs:0,other:0,friction:new Set(),positive:new Set()};
      rows.set(name,row);
    }
    return row;
  };
  const labels=new Map<string,Set<string>>();
  for(const shot of s.evidence||[]){
    const {persona_id:id,screen,turn}=shot;
    if(byScreen.get(screen.id)!==visit||!visit.analyzed.has(id))continue;
    shots.set(ref(id,screen.id,turn+1),shot);
    if(!labels.has(screen.id))labels.set(screen.id,new Set());
    for(const target of screen.elements){
      const name=nameOf(target.text);
      if(!name||target.in_view===false)continue;
      labels.get(screen.id)!.add(name);
      const row=rowFor(name);
      row.seen.add(id);
      if(shot.image&&(!row.sample||(!row.sample.target.rect&&target.rect)))row.sample={shot,target};
    }
  }
  // Keep only the second matched click for each person and control, never the input value.
  const repeats:{id:number;label:string;turn:number;reason?:string|null}[]=[];
  let unlinked=0;
  for(const r of s.results)for(const event of r.act?.events||[]){
    if(byScreen.get(event.screen)!==visit||event.action==='scroll'||event.action==='abandon')continue;
    const shot=shots.get(ref(r.id,event.screen,event.turn));
    const target=shot?.action.target?shot.screen.elements.find(el=>el.id===shot.action.target):undefined;
    // 입력값이나 임의의 대상 문자열을 요소 이름으로 만들지 않는다.
    const label=nameOf(target?.text);
    const fallback=nameOf(event.target);
    const registered=!shot&&s.screens.find(screen=>screen.id===event.screen)?.elements.some(el=>nameOf(el.text)===fallback);
    // Older captures may omit action.target. Match only a unique recorded control on the same frame.
    const exact=shot&&!shot.action.target&&fallback
      ?shot.screen.elements.filter(el=>el.in_view!==false&&nameOf(el.text)===fallback):[];
    const key=label||(exact.length===1||(!shot&&(registered||labels.get(event.screen)?.has(fallback)))?fallback:'');
    if(!key){unlinked++;continue;}
    const row=rowFor(key);
    row.used.add(r.id);
    if(event.action==='click'){
      const n=(row.clicks.get(r.id)||0)+1;
      row.clicks.set(r.id,n);
      if(n===2)repeats.push({id:r.id,label:row.label,turn:event.turn,reason:event.reason});
    }
    else if(event.action==='fill')row.inputs++;
    else row.other++;
    const clicked=target||exact[0];
    if(shot?.image&&clicked&&clicked.in_view!==false&&(!row.action||(!row.action.target.rect&&clicked.rect)))row.action={shot,target:clicked};
  }
  let unmatched=0;
  for(const note of feedback.rows){
    if(note.page!==visit.id)continue;
    const row=rows.get(nameOf(note.element));
    if(row)(note.polarity==='good'?row.positive:row.friction).add(note.id);
    else unmatched++;
  }
  const data=[...rows.values()].map(row=>{
    const clicks=[...row.clicks.values()];
    const count=clicks.reduce((a,b)=>a+b,0);
    const unused=row.seen.size?[...row.seen].filter(id=>!row.used.has(id)).length:null;
    return {...row,count,unused,repeated:clicks.filter(n=>n>1).length,actions:count+row.inputs+row.other};
  }).sort((a,b)=>b.used.size-a.used.size||b.actions-a.actions||b.friction.size-a.friction.size||b.positive.size-a.positive.size);
  return {data,repeats,unlinked,unmatched,used:data.filter(row=>row.used.size).length,
    reactions:feedback.rows.some(n=>n.page===visit.id&&n.element&&rows.has(nameOf(n.element)))};
}

export function reactionGrid(s:Study,f:Feedback){
  const {byScreen,visits}=f.screens;
  const matrix=new Map<number,Map<string,{positive:boolean;negative:boolean;turn?:number}>>();
  for(const o of f.rows){
    if(!o.page)continue;
    if(!matrix.has(o.id))matrix.set(o.id,new Map());
    const cells=matrix.get(o.id)!;
    const cell=cells.get(o.page)||{positive:false,negative:false,turn:o.turn};
    if(o.polarity==='issue'){
      if(!cell.negative)cell.turn=o.turn;
      cell.negative=true;
    }else cell.positive=true;
    cells.set(o.page,cell);
  }
  const results=new Map(s.results.map(r=>[r.id,r]));
  const ids=new Set([...s.personas,...s.results].map(p=>p.id));
  return [...ids].map(id=>{
    const result=results.get(id),act=result?.act;
    const last=act?.end.screen||act?.path.at(-1)||act?.events.at(-1)?.screen;
    const cells=visits.map(v=>{
      const m=matrix.get(id)?.get(v.id);
      const event=act?.events.find(e=>byScreen.get(e.screen)===v);
      const state=!act?'unknown':!v.visitors.has(id)?'absent':
        m?.positive&&m.negative?'both':m?.positive?'positive':m?.negative?'negative':'neutral';
      return {v,state,turn:m?.turn??event?.turn,last:!!last&&byScreen.get(last)===v};
    });
    return {id,result,cells};
  });
}

// The web and print views share the same sample, including excluded observations.
export function screenInsights(s:Study,f:Feedback){
  const dimensions=new Set<string>();
  const byPage=new Map<string,Feedback['rows']>();
  for(const note of f.rows){
    if(!note.page)continue;
    if(note.polarity==='issue')dimensions.add(note.dimension);
    if(!byPage.has(note.page))byPage.set(note.page,[]);
    byPage.get(note.page)!.push(note);
  }
  const dims=[...dimensions];
  const pages=f.screens.visits.map((v,index)=>{
    const notes=byPage.get(v.id)??[];
    const counts=dims.map(d=>new Set(notes.filter(o=>o.polarity==='issue'&&o.dimension===d).map(o=>o.id)).size);
    const examples=(['issue','good'] as const).flatMap(key=>{
      const selected=notes.find(o=>o.polarity===key&&o.severity==='blocking')||notes.find(o=>o.polarity===key);
      return selected?[selected]:[];
    });
    return {v,index,notes,counts,examples,controls:controlStats(s,f,v)};
  });
  const repeats=pages.flatMap(({index,controls})=>controls.repeats.filter(item=>item.reason?.trim()).map(item=>({
    ...item,screen:index,control:controls.data.findIndex(row=>row.label===item.label)
  })));
  return {dims,pages,repeats};
}

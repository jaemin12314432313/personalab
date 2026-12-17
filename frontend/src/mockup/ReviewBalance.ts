import type {Study, Result} from '../studio/model';
import {reactions} from './ReviewReactions';
import {outcome} from './ReportModel';

type Notes=ReturnType<typeof reactions>['rows'];
const dimensions=['이해','길찾기','시각','입력·피드백','신뢰','조작성','인상'];
const unique=(notes:Notes)=>new Set(notes.map(n=>n.id)).size;
const esc=(s:string)=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');

export function balance(results:Result[],notes:Notes){
  const records=results.filter(p=>p.act);
  const ids=new Set(records.map(p=>p.id));
  const rows=notes.filter(n=>ids.has(n.id));
  const bands=dimensions.map(label=>{
    const group=rows.filter(n=>n.dimension===label);
    return {label,issue:unique(group.filter(n=>n.polarity==='issue')),good:unique(group.filter(n=>n.polarity==='good')),group};
  });
  const actions={click:0,fill:0,scroll:0,repeat:0};
  const continued=new Set<number>();
  for(const p of records){
    const events=p.act!.events;
    const first=rows.find(n=>n.id===p.id&&n.polarity==='issue');
    if(first&&events.some(e=>e.turn>first.turn&&e.action!=='abandon'))continued.add(p.id);
    events.forEach((e,i)=>{
      if(e.action==='click'||e.action==='fill'||e.action==='scroll')actions[e.action]++;
      const prev=events[i-1];
      if((e.action==='click'||e.action==='fill')&&e.target&&prev&&prev.screen===e.screen&&prev.action===e.action&&prev.target===e.target)actions.repeat++;
    });
  }
  return {n:ids.size,bands,actions,continued:continued.size,friction:unique(rows.filter(r=>r.polarity==='issue')),
    voluntary:records.filter(p=>outcome(p)==='drop').length,system:records.filter(p=>outcome(p)==='system').length};
}

export function balanceMarkup(s:Study,rows:Notes){
  const b=balance(s.results,rows);
  if(!b.n||!rows.length)return '';
  const bar=(n:number,cls:string)=>`<span class="ur-meter ${cls}"><i style="width:${100*n/b.n}%"></i><b>${n}</b></span>`;
  return `<section class="ur-block ur-balance"><div class="ur-caption"><h2>항목별 반응</h2><small>분석 ${b.n}명 · 같은 항목에 두 반응 모두 가능</small></div>
  <div class="ur-split"><div><div class="ur-band"><strong>관찰 항목</strong><b class="ur-loss">불편 언급</b><b class="ur-plus">긍정 언급</b></div>
  ${b.bands.map(d=>`<span class="ur-band"><span>${d.label}</span>${bar(d.issue,'ur-loss')}${bar(d.good,'ur-plus')}</span>`).join('')}</div>
  <div><h3>행동 기록</h3><div class="ur-behaviors">${['클릭','입력','스크롤','연속 반복'].map((l,i)=>`<div>${l}<b>${Object.values(b.actions)[i]}회</b></div>`).join('')}</div>
  <small>연속 반복은 같은 화면에서 같은 항목을 연달아 클릭하거나 입력한 횟수예요.</small>
  <p>불편을 말한 ${b.friction}명 중 <b>${b.continued}명</b>이 이후에도 행동했어요.</p>
  <small>전체 종료 사유　자발적 중단 ${b.voluntary}명 · 시스템 종료 ${b.system}명${b.n>b.voluntary+b.system?' · 목표 도달 '+(b.n-b.voluntary-b.system)+'명':''}</small></div></div></section>`;
}

// 회차마다 DB 행 ID가 바뀐다. 중복되거나 출처를 모르는 카드는 비교에서 제외한다.
function identities(s:Study){
  const map=new Map<string,number|null>();
  for(const p of s.personas){
    const src=p.attributes.source;
    if(!src||src.stub)continue;
    const key=src.library_entry_id?`entry/${src.library_entry_id}`:src.persona_id?`persona/${src.persona_id}`:'';
    if(key)map.set(key,map.has(key)?null:p.id);
  }
  return new Map([...map].filter((pair):pair is [string,number]=>pair[1]!=null&&s.results.some(r=>r.id===pair[1]&&r.act)));
}

export function matchedComparison(a:Study,b:Study){
  const prev=identities(a),next=identities(b);
  const keys=[...prev.keys()].filter(k=>next.has(k));
  if(!keys.length)return '<p class="cmp-empty">두 회차에 모두 기록이 있는 동일 카드를 확인할 수 없어요.</p>';
  const calc=(s:Study,map:Map<string,number>)=>{
    const ids=new Set(keys.map(k=>map.get(k)));
    return balance(s.results.filter(p=>ids.has(p.id)),reactions(s,s.runMeta!.review!).rows);
  };
  const x=calc(a,prev),y=calc(b,next);
  const row=(label:string,left:string,right:string)=>`<div role="row"><strong role="rowheader">${label}</strong><span role="cell">${left}</span><span role="cell">${right}</span></div>`;
  const band=(d:typeof x.bands[number])=>`불편 ${d.issue}명 · 긍정 ${d.good}명`;
  return `<details class="wf-compare-note" open><summary>공통 페르소나 ${keys.length}명 · 반응과 행동</summary>
  <p>화면 방문 범위에 따라 언급 인원이 달라져요. 아래 문제별 수치는 각 회차 전체 기준이에요.</p>
  <div class="wf-compare-table" role="table">${row('항목',`${a.workflow?.revision||1}차`,`${b.workflow?.revision||2}차`)}
  ${x.bands.map((d,i)=>row(d.label,band(d),band(y.bands[i]))).join('')}
  ${['클릭','입력','스크롤','연속 반복'].map((l,i)=>row(l,Object.values(x.actions)[i]+'회',Object.values(y.actions)[i]+'회')).join('')}</div></details>`;
}

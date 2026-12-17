import type { Result, Study, UXReview } from '../studio/model';
import {dropLabel, outcome} from './ReportModel';
import type {reactions} from './ReviewReactions';

type Feedback=ReturnType<typeof reactions>;
const esc=(s:unknown)=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const record=(id:number,turn:number,title:string)=>`<button type="button" data-rv-record="${id}" data-rv-record-turn="${turn}">${esc(title)} ↗</button>`;
const group=(p:Result)=>{
  if(outcome(p)==='complete')return '목표 도달';
  if(outcome(p)==='explored')return '탐색 마침';
  if(outcome(p)==='limited')return '실행 제약';
  if(outcome(p)==='drop')return '자발적 중단';
  return p.act?.end.drop_reason==='MAX_TURNS'?'행동 한도':'경로 반복';
};
const labels=['목표 도달','자발적 중단','행동 한도','경로 반복','탐색 마침','실행 제약'];
const rank=['우선 수정','개선 권장','추가 검토'];

export function linkedFindings(s:Study,r:UXReview,f:Feedback){
  return (r.journeys||[]).filter(j=>{
    const p=s.results.find(p=>p.id===j.persona_id);
    return j.later_turn>j.turn && p?.act?.events.some(e=>e.turn===j.later_turn)
      && f.rows.some(n=>n.id===j.persona_id&&n.turn===j.turn&&n.index===j.observation_index&&n.polarity===j.polarity);
  });
}

export function highlights(s:Study,r:UXReview,f:Feedback){
  const people=s.results.filter(p=>p.act);
  const top=r.issues.map((issue,i)=>({issue,i})).sort((a,b)=>
    rank.indexOf(a.issue.priority)-rank.indexOf(b.issue.priority)||b.issue.affected-a.issue.affected)[0];
  const positives=f.screens.visits.map(v=>({v,good:f.byPage.get(v.id)?.good||0,bad:f.byPage.get(v.id)?.friction||0}))
    .filter(d=>d.good>0).sort((a,b)=>b.good-a.good||a.bad-b.bad||b.v.analyzed.size-a.v.analyzed.size);
  const strength=positives[0];
  const quote=strength&&f.rows.find(n=>n.page===strength.v.id&&n.polarity==='good');
  const members=new Map<number,number>();
  for(const e of top?.issue.evidence||[]){
    if(!people.some(p=>p.id===e.persona_id&&p.act?.events.some(a=>a.turn===e.turn&&a.screen===e.screen)))continue;
    members.set(e.persona_id,Math.min(members.get(e.persona_id)??Infinity,e.turn));
  }
  const continued=people.filter(p=>members.has(p.id)&&p.act!.events.some(e=>e.turn>members.get(p.id)!&&e.action!=='abandon'));
  const endings=labels.map((label,k)=>({label,k,rows:people.filter(p=>group(p)===label)})).filter(e=>e.rows.length);
  return {people,top,strength,quote,continued,members,endings};
}

export function journeyMarkup(s:Study,r:UXReview,f:Feedback){
  const list=s.results.filter(p=>p.act?.events.length);
  if(!list.length)return '';
  const status=r.journey_evaluation;
  const findings=linkedFindings(s,r,f);
  const statusText=status==='partial'?'흐름 평가 일부 반영':status==='failed'?'흐름 평가 실패 · 행동 기록만 표시':status==='ready'?'AI 흐름 평가':'저장된 행동 기록';
  const paths=list.map(p=>{
    const events=p.act!.events;
    const sequence=events.map(e=>({turn:e.turn,screen:f.screens.byScreen.get(e.screen)}))
      .filter((e,i,arr)=>!i||e.screen?.id!==arr[i-1].screen?.id);
    const notes=f.rows.filter(n=>n.id===p.id);
    const links=findings.filter(j=>j.persona_id===p.id).flatMap(j=>{
      const n=notes.find(x=>x.turn===j.turn&&x.index===j.observation_index&&x.polarity===j.polarity);
      if(!n||j.later_turn<=j.turn||!events.some(e=>e.turn===j.later_turn))return [];
      const guide=j.guideline;
      return [`<div class="ov-link"><b class="${n.polarity==='good'?'ur-plus':'ur-loss'}">${n.polarity==='good'?'도움이 된 점':'불편 이후'} · ${esc(r.principles[j.principle])}</b>
        <p>${esc(j.interpretation)}</p>${record(p.id,j.turn,j.turn+'번째 관찰')} → ${record(p.id,j.later_turn,j.later_turn+'번째 행동')}
        ${guide?`<details><summary>${esc(guide.citation)}</summary><p>${esc(guide.excerpt)}</p></details>`:''}</div>`];
    });
    const first=notes.find(n=>n.polarity==='issue');
    const next=first&&events.find(e=>e.turn>first.turn);
    const last=events.at(-1)!;
    const lastScreen=f.screens.byScreen.get(last.screen)?.label;
    return `<details class="ov-path"><summary><b>${esc(p.persona_id)}</b><span>${esc(lastScreen)}</span><span>${events.length}회</span><strong>${group(p)}</strong></summary>
      <div class="ov-path-body"><div class="ov-sequence">${sequence.map(e=>record(p.id,e.turn,e.screen?.label||'화면 미상')).join(' → ')}</div>
      ${links.join('')|| (first?`<p>${record(p.id,first.turn,'첫 불편')}　“${esc(first.note)}”</p>
      ${next?record(p.id,next.turn,'다음 행동 · '+(next.action==='abandon'?'스스로 중단':f.screens.byScreen.get(next.screen)?.label||next.action)):'<small>이후 행동 기록 없음</small>'}`:'')}
      ${outcome(p)==='drop'?`<p><b>중단 사유</b>　${esc(dropLabel(p.act!.end.drop_reason))}　${esc(last.reason)}</p>`:''}
      </div></details>`;
  }).join('');
  return `<details class="ov-paths"><summary>페르소나별 탐색 흐름　${list.length}명 <small>${statusText}</small></summary>
    <div class="ov-path-head"><span>페르소나</span><span>마지막 행동 화면</span><span>행동</span><span>종료 사유</span></div>${paths}</details>`;
}

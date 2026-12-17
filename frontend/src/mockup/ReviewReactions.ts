import type { Study, UXReview } from '../studio/model';

import { reviewScreens } from './ReviewScreens';

// 저장된 관찰만 집계한다. 중단이나 관찰 부재로 호불호를 추정하지 않는다.
export function reactions(s:Study,r:UXReview){
  const screens=reviewScreens(s,r);
  const excluded=new Set(r.excluded_observations||[]);
  const rows=s.results.flatMap(person=>person.act?.events.flatMap(e=>{
    const group=screens.byScreen.get(e.screen);
    const page=group?.id;
    return (e.observations||[]).map((o,index)=>({
      ...o, index, id:person.id, name:person.persona_id, turn:e.turn, page,
      label:group?.label||'화면 미상',
      reached:person.act?.end.result==='complete'
    })).filter(o=>o.note.trim()&&!excluded.has(`${o.id}:${o.turn}:${o.index}`));
  })||[]);
  const counts=(items:typeof rows)=>{
    const positive=new Set(items.filter(x=>x.polarity==='good').map(x=>x.id));
    const issues=items.filter(x=>x.polarity==='issue');
    return {
      both:new Set(issues.map(x=>x.id).filter(id=>positive.has(id))).size,
      friction:new Set(issues.map(x=>x.id)).size,
      reached:new Set(issues.filter(x=>x.reached).map(x=>x.id)).size,
      good:positive.size
    };
  };
  const groups=new Map<string,typeof rows>();
  for(const row of rows){
    if(!row.page)continue;
    if(!groups.has(row.page))groups.set(row.page,[]);
    groups.get(row.page)!.push(row);
  }
  const byPage=new Map([...groups].map(([page,items])=>[page,counts(items)]));
  return {screens,rows,byPage,...counts(rows)};
}

// 한 화면에서 한 사람을 한 번만 센다. 반응이 없는 경우도 별도로 표시한다.
export function reactionSplit(f:ReturnType<typeof reactions>,v:ReturnType<typeof reviewScreens>['visits'][number]){
  const data=f.byPage.get(v.id);
  const both=data?.both??0;
  const issue=(data?.friction??0)-both,good=(data?.good??0)-both;
  return [issue,both,good,v.analyzed.size-issue-both-good] as const;
}

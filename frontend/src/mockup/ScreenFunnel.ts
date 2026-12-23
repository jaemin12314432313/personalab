import type { Study } from '../studio/model';
import type { reviewScreens } from './ReviewScreens';
import './screen-funnel.css';

type Screens = ReturnType<typeof reviewScreens>;
const escapeText = (text: string) => text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const percent = (count: number, total: number) => (100 * count / total).toFixed(1) + '%';

export function screenFunnel(study: Study, screens: Screens) {
  // Match GROUP BY screen_name even when different page IDs share a label.
  const groups = new Map<string, {visits: Set<number>; drops: Set<number>; errors: Set<number>}>();
  const people = new Set<number>();
  function record(id: number, screen: string, drop = false, error = false) {
    const name = screens.byScreen.get(screen)?.label || study.screens.find(s=>s.id===screen)?.label || screen;
    const group = groups.get(name) ?? {visits:new Set<number>(), drops:new Set<number>(), errors:new Set<number>()};
    groups.set(name, group);
    people.add(id);
    group.visits.add(id);
    if (error) group.errors.add(id);
    else if (drop) group.drops.add(id);
  }
  // Evidence includes partial runs which may have no final act result.
  for (const item of study.evidence ?? []) {
    record(item.persona_id, item.screen.id, item.action.action === 'abandon', item.action.status === 'failed');
  }
  for (const {id, act} of study.results) {
    if (!act) continue;
    for (const event of act.events) record(id, event.screen, event.action === 'abandon');
    if (!act.events.length) for (const screen of act.path) record(id, screen);
    if (act.end.result === 'drop' && act.end.screen) record(id, act.end.screen, true);
  }
  if (!people.size) return '';
  const rows = [...groups].sort((a,b)=>b[1].visits.size-a[1].visits.size);
  const base = rows[0][1].visits.size;
  const exits = new Set(rows.flatMap(([,g])=>[...g.drops])).size;
  const bars = rows.map(([name,g],i)=>{
    const reach = percent(g.visits.size,base);
    const rate = percent(g.drops.size,g.visits.size);
    const summary = `${escapeText(name)} · 순방문 ${g.visits.size}명 · 도달률 ${reach} · 자발적 이탈 ${g.drops.size}명 · 이탈률 ${rate} · 실행 오류 ${g.errors.size}명`;
    return `<div class="sf-column" tabindex="0" role="img" aria-label="${summary}"
      style="--reach:${reach};--loss:${rate}">
      <div class="sf-track"><div class="sf-bar"><b><span>${reach}</span><span>${rate}</span></b></div></div>
      <div class="sf-name"><small>${i+1}</small>${escapeText(name)}</div>
      <div class="sf-tip" aria-hidden="true"><b>${escapeText(name)}</b>
        <div>순방문 ${g.visits.size}명 · 도달 ${reach}</div>
        <div>이탈 ${g.drops.size}명 · 이탈률 ${rate}</div>
        <div>실행 오류 ${g.errors.size}명</div>
      </div></div>`;
  }).join('');
  return `<section class="screen-funnel" aria-label="화면별 도달률과 이탈률">
    <div class="sf-top"><h3>화면별 도달률과 이탈률</h3>
      <label class="sf-switch"><input type="checkbox" role="switch" aria-label="그래프를 이탈률로 전환">
        <span>도달률</span><span>이탈률</span></label></div>
    <div class="sf-layout">
      <div class="sf-summary"><div>전체 자발적 이탈률</div>
        <strong>${percent(exits,people.size)}</strong>
        <div>전체 방문 <b>${people.size}명</b></div><div>자발적 이탈 <b>${exits}명</b></div>
      </div>
      <div class="sf-chart"><div class="sf-bars">${bars}</div></div>
    </div>
    <p>도달률은 화면별 순방문자 수를 가장 많이 방문한 화면의 순방문자 수로 나눕니다. 같은 이름의 화면은 한 사람당 한 번만 셉니다.</p>
    <p>이탈률은 화면 순방문자 중 그 화면에서 스스로 그만둔 비율입니다. 실행 오류가 난 사람도 방문에 포함하며, 오류 자체는 이탈에 포함하지 않습니다.</p>
  </section>`;
}

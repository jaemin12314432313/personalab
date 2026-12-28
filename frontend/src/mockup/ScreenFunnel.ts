import type { Study } from '../studio/model';
import { reviewScreens } from './ReviewScreens';
import './screen-funnel.css';

type Screens = ReturnType<typeof reviewScreens>;
const escapeText = (text: string) => text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const percent = (count: number, total: number) => (100 * count / total).toFixed(1) + '%';

function funnelData(study: Study, screens?: Screens) {
  // Match GROUP BY screen_name even when different page IDs share a label.
  const groups = new Map<string, {visits: Set<number>; drops: Set<number>; errors: Set<number>}>();
  const people = new Set<number>();
  function record(id: number, screen: string, drop = false, error = false) {
    const name = screens?.byScreen.get(screen)?.label || study.screens.find(s=>s.id===screen)?.label || screen;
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
  const rows = [...groups].sort((a,b)=>b[1].visits.size-a[1].visits.size);
  const base = rows[0]?.[1].visits.size ?? 0;
  const exits = new Set(rows.flatMap(([,g])=>[...g.drops])).size;
  return {rows,base,exits,people};
}


const funnelHeader = `<div class="sf-top"><h3>화면별 도달률과 이탈률</h3>
      <label class="sf-switch"><input type="checkbox" role="switch" aria-label="그래프를 이탈률로 전환">
        <span>도달률</span><span>이탈률</span></label></div>`;

export function compareScreenFunnels(before: Study, after: Study) {
  const rounds = [before,after].map((study,i)=>{
    const review = study.runMeta?.review;
    const data = funnelData(study,review ? reviewScreens(study,review) : undefined);
    const revision = study.workflow?.revision;
    return {data,label:(i ? '이후' : '이전')+(revision ? ' · '+revision+'차' : '')};
  });
  const names = [...new Set(rounds.flatMap(({data})=>data.rows.map(([name])=>name)))];
  if (!names.length) return '';
  return `<section class="screen-funnel cmp-funnel" aria-label="회차별 화면 도달률과 이탈률">
    ${funnelHeader}
    <div class="sf-rounds">${rounds.map(({data,label})=>funnelLayout(data,names,label)).join('')}</div>
    <p>같은 이름의 화면을 위아래로 맞췄습니다. 도달률은 각 회차에서 순방문자가 가장 많은 화면을 100%로 봅니다. 이탈률은 해당 화면 방문자 중 자발적으로 이탈한 사람의 비율입니다.</p>
  </section>`;
}

export function screenFunnel(study: Study, screens: Screens) {
  const data = funnelData(study,screens);
  if (!data.people.size) return '';
  return `<section class="screen-funnel" aria-label="화면별 도달률과 이탈률">
    ${funnelHeader}
    ${funnelLayout(data,data.rows.map(([name])=>name))}
  </section>`;
}

function funnelLayout({rows,base,exits,people}: ReturnType<typeof funnelData>, names: string[], label = '') {
  const groups = new Map(rows);
  let previousVisits = 0;
  const bars = names.map((name,i)=>{
    const caption = `<div class="sf-name"><small>${i+1}</small>${escapeText(name)}</div>`;
    const g = groups.get(name);
    if (!g) return `<div class="sf-column sf-empty"><div class="sf-track">방문 기록 없음</div>${caption}</div>`;
    const declined = g.visits.size < previousVisits;
    previousVisits = g.visits.size;
    const reach = percent(g.visits.size,base);
    const rate = percent(g.drops.size,g.visits.size);
    const summary = `${escapeText(name)} · 순방문 ${g.visits.size}명 · 도달률 ${reach} · 자발적 이탈 ${g.drops.size}명 · 이탈률 ${rate} · 실행 오류 ${g.errors.size}명`;
    return `<div class="sf-column" tabindex="0" role="img" aria-label="${summary}"
      style="--reach:${reach};--loss:${rate}">
      <div class="sf-track"><div class="sf-bar${declined ? ' sf-decline' : ''}"><b><span>${reach}</span><span>${rate}</span></b></div></div>
      ${caption}
      <div class="sf-tip" aria-hidden="true"><b>${escapeText(name)}</b>
        <div>순방문 ${g.visits.size}명 · 도달 ${reach}</div>
        <div>이탈 ${g.drops.size}명 · 이탈률 ${rate}</div>
        <div>실행 오류 ${g.errors.size}명</div>
      </div></div>`;
  }).join('');
  return `<div class="sf-layout">
      <div class="sf-summary">
        ${label ? `<h4>${label}</h4>` : ''}
        <div>전체 자발적 이탈률</div>
        <strong>${people.size ? percent(exits,people.size) : '—'}</strong>
        <div>전체 방문 <b>${people.size}명</b></div><div>자발적 이탈 <b>${exits}명</b></div>
      </div>
      <div class="sf-chart"><div class="sf-bars">${bars}</div></div>
    </div>`;
}

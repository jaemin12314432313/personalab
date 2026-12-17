import type { Study } from '../studio/model';
import { ageBand, browserReport, dropLabel, goalFlow, outcome, screenTitle, type analyzeReport } from './ReportModel';
import { siteCoverage, siteMode } from './SiteCoverage';

type Model = ReturnType<typeof analyzeReport>;
type Status = 'complete' | 'explored' | 'limited' | 'drop' | 'limit' | 'system' | 'error' | 'pending';
type Counts = Record<Status, number>;

const RESULTS = [
  { key: 'complete', label: '목표 도달' },
  { key: 'explored', label: '탐색 마침' },
  { key: 'limited', label: '실행 제약' },
  { key: 'drop', label: '자발적 이탈' },
  { key: 'limit', label: '횟수 제한' },
  { key: 'system', label: '시스템 종료' },
  { key: 'error', label: '실행 오류' },
  { key: 'pending', label: '결과 없음' },
] as const;
const blank = (): Counts => ({ complete: 0, explored: 0, limited: 0, drop: 0, limit: 0, system: 0, error: 0, pending: 0 });
const percent = (count: number, total: number) => `${Math.round(count / total * 100)}%`;
const esc = (value: string) => value.replace(/[&<>"']/g, char =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!,
);

function splitBar(counts: Counts) {
  return `<div class="rc-outcome-bar" aria-hidden="true">${RESULTS.filter(({ key }) => counts[key])
    .map(({ key }) => `<span data-result="${key}" style="flex:${counts[key]}"></span>`).join('')}</div>`;
}

function breakdown(counts: Counts) {
  return RESULTS.filter(({ key }) => counts[key]).map(({ key, label }) => `${label} ${counts[key]}명`).join(' · ');
}

function rate(count: number, total: number) {
  return total ? `<b>${count}/${total}명</b> <span>${percent(count, total)}</span>` : '<b>—</b>';
}

function detail(title: string, hint: string, body: string) {
  return `<details class="rc-table rc-outcome-detail">
    <summary><span><strong>${title}</strong><small>${esc(hint)}</small></span></summary>
    <div class="rc-outcome-detail-body">${body}</div>
  </details>`;
}

function collectOutcomes(study: Study, model: Model) {
  const statuses = new Map<number, Status>();
  const endings = new Map<string, Counts>();
  const paths = new Map<number, string[]>();
  const confirmedScreens = new Set(model.visited);
  const captures = new Map<number, { turn: number; screen: string }[]>();
  const failed = new Map<number, { turn: number; screen: string }>();
  const pending = new Set(model.pending);
  const urls = new Map<string, string>();
  const addEnding = (screen: string | null | undefined, status: Status) => {
    if (status === 'explored' || status === 'complete' || status === 'pending') return;
    const id = screen ?? '';
    const counts = endings.get(id) ?? blank();
    counts[status]++;
    endings.set(id, counts);
  };

  for (const capture of study.evidence ?? []) {
    const { id, url } = capture.screen;
    confirmedScreens.add(id);
    if (url) urls.set(id, url);
    if (!pending.has(capture.persona_id)) continue;
    const track = captures.get(capture.persona_id) ?? [];
    const step = { turn: capture.turn, screen: id };
    track.push(step);
    captures.set(capture.persona_id, track);
    if (capture.action.status === 'failed' && (failed.get(capture.persona_id)?.turn ?? -1) <= step.turn) {
      failed.set(capture.persona_id, step);
    }
  }
  for (const record of model.records) {
    const kind = outcome(record);
    const status = kind === 'system' && record.act.end.drop_reason === 'MAX_TURNS' ? 'limit' : kind;
    statuses.set(record.id, status);
    paths.set(record.id, record.act.path);
    addEnding(record.act.end.screen ?? record.act.path.at(-1), status);
  }
  for (const id of pending) {
    const error = failed.get(id);
    statuses.set(id, error ? 'error' : 'pending');
    if (error) addEnding(error.screen, 'error');
    const track = captures.get(id);
    if (track?.length) paths.set(id, track.sort((a, b) => a.turn - b.turn).map(step => step.screen));
  }

  const overall = blank();
  for (const status of statuses.values()) overall[status]++;
  const unlinkedErrors = Math.min(overall.pending, Math.max(0, (study.runMeta?.failed_personas ?? 0) - overall.error));
  overall.error += unlinkedErrors;
  overall.pending -= unlinkedErrors;
  const groupCounts = new Map<string, Counts>();
  const ages = new Map(study.personas.map(person => [person.id, person.attributes.profile?.age]));
  for (const [id, status] of statuses) {
    const group = ageBand(ages.get(id)) || '연령 정보 없음';
    const counts = groupCounts.get(group) ?? blank();
    counts[status]++;
    groupCounts.set(group, counts);
  }
  return { overall, unlinkedErrors, endings, groupCounts, paths, confirmedScreens, urls };
}

export function liveOutcomesMarkup(study: Study, model: Model) {
  const total = model.total;
  if (!total) return '';
  const targeted = browserReport(study) ? !siteMode(study) : goalFlow(study) || Boolean(study.goal);
  const { overall, unlinkedErrors, endings, groupCounts, paths, confirmedScreens, urls } = collectOutcomes(study, model);
  const pathOf = (id: string) => urls.get(id)?.replace(/^https?:\/\/[^/]+/i, '') || '';
  const title = (id: string) => {
    const label = screenTitle(study, id), path = pathOf(id);
    return path && path !== label ? `${label} · ${path}` : label;
  };
  const urlsByTitle = new Map<string, Set<string>>();
  for (const [id, url] of urls) {
    const label = screenTitle(study, id);
    const addresses = urlsByTitle.get(label) ?? new Set<string>();
    addresses.add(url);
    urlsByTitle.set(label, addresses);
  }
  const routeTitle = (id: string) => {
    const label = screenTitle(study, id);
    return (urlsByTitle.get(label)?.size ?? 0) > 1 ? pathOf(id) || label : label;
  };

  const legend = RESULTS.filter(({ key }) => overall[key] || key === 'complete' || key === 'drop')
    .map(({ key, label }) => `<li><i data-result="${key}" aria-hidden="true"></i>${label} <b>${overall[key]}명</b> <small>${percent(overall[key], total)}</small></li>`).join('');
  const separatelyCounted = RESULTS.filter(({ key }) => key !== 'complete' && key !== 'drop' && overall[key])
    .map(({ key, label }) => `${label} ${overall[key]}명`).join(' · ');
  const drops = new Map<string, number>();
  for (const { act } of model.dropped) {
    const label = dropLabel(act.end.drop_reason);
    drops.set(label, (drops.get(label) ?? 0) + 1);
  }
  const reasons = [...drops].sort((a, b) => b[1] - a[1]).map(([label, count]) => `${label} ${count}명`).join(' · ');
  const exitCounts = [...endings].map(([id, counts]) => ({ id, counts, total: counts.drop + counts.limit + counts.system + counts.limited + counts.error }))
    .sort((a,b) => b.total - a.total);
  const exitRows = exitCounts.map(({ id, counts, total: ended }) =>
    `<li><div><b>${esc(title(id))}</b><strong>${ended}명</strong></div>${splitBar(counts)}<small>${breakdown(counts)}</small></li>`,
  ).join('');
  const exits = detail('이탈·종료 화면',
    exitCounts.length ? `최다 ${title(exitCounts[0].id)} · ${exitCounts[0].total}명` : '종료 위치 기록 없음',
    `${exitRows ? `<ul class="rc-outcome-list">${exitRows}</ul>` : '<p>집계할 이탈·종료 화면이 없어요.</p>'}
     ${reasons ? `<p>자발적 이탈 이유 · ${esc(reasons)}</p>` : ''}
     ${unlinkedErrors ? `<p>오류 ${unlinkedErrors}명은 종료 화면 정보가 없어요.</p>` : ''}`,
  );

  const groups = [...groupCounts].sort(([a],[b]) => a.localeCompare(b, 'ko', { numeric: true })).map(([label, counts]) => {
    const size = Object.values(counts).reduce((sum, count) => sum + count, 0);
    return `<li><div><b>${esc(label)} · ${size}명</b>${targeted ? `<strong>이탈률 ${rate(counts.drop, counts.complete + counts.drop)}</strong>` : ''}</div>
      ${splitBar(counts)}<small>${breakdown(counts)}</small></li>`;
  }).join('');
  const groupResults = detail(targeted ? '그룹별 이탈률' : '그룹별 종료 결과', `연령대 기준 · ${groupCounts.size}개 그룹`,
    `<ul class="rc-outcome-list">${groups}</ul><p>인원이 적은 그룹은 인원 수와 함께 읽어 주세요.${unlinkedErrors ? ` 개인을 확인할 수 없는 오류 ${unlinkedErrors}명은 그룹에서 결과 없음으로 표시돼요.` : ''}</p>`,
  );

  const routes = new Map<string, { path: string[]; count: number }>();
  for (const rawPath of paths.values()) {
    const path = rawPath.filter((screen, index) => screen !== rawPath[index - 1]);
    if (!path.length) continue;
    const key = JSON.stringify(path);
    const route = routes.get(key) ?? { path, count: 0 };
    route.count++;
    routes.set(key, route);
  }
  const ranked = [...routes.values()].sort((a,b) => b.count - a.count);
  const routed = ranked.reduce((sum, route) => sum + route.count, 0);
  const routeRows = ranked.slice(0, 5).map(({ path, count }) =>
    `<li><span class="rc-outcome-route">${path.map(id => `<span title="${esc(title(id))}">${esc(routeTitle(id))}</span>`).join('<span aria-hidden="true">→</span>')}</span>
    <strong>${count}명 <small>${percent(count, routed)}</small></strong></li>`,
  ).join('');
  const site = siteCoverage(study);
  const registered = study.screens.filter(screen => !confirmedScreens.has(screen.id));
  const missing = site ? site.pages.filter(page => !page.visitors.length).map(page => page.label ? `${page.label} · ${page.url}` : page.url)
    : browserReport(study) ? [] : registered.map(screen => title(screen.id));
  const coverage = site ? `발견한 페이지 ${site.pages.length}개 중 ${site.visited}개 방문`
    : browserReport(study) ? `방문이 기록된 화면 ${confirmedScreens.size}개`
    : `등록 화면 ${study.screens.length}개 중 ${study.screens.length - registered.length}개 방문`;
  const routeDetail = detail('주요 경로', ranked.length ? `가장 많이 간 경로 ${ranked[0].count}명 · ${coverage}` : coverage,
    `${routeRows ? `<ul class="rc-outcome-list rc-outcome-routes">${routeRows}</ul><p>경로 기록이 있는 ${routed}명 기준${ranked.length > 5 ? ' · 상위 5개 경로' : ''}</p>` : '<p>경로 기록이 없어요.</p>'}
     ${missing.length ? `<details class="rc-outcome-unseen"><summary>미방문 ${site ? '페이지' : '화면'} ${missing.length}개</summary><ul>${missing.map(label => `<li>${esc(label)}</li>`).join('')}</ul></details>` : ''}`,
  );

  return `<section class="rc-card rc-wide rc-outcomes" aria-label="이탈 현황">
    <h3>이탈 현황</h3>
    <p class="rc-sub">AI 페르소나 ${total}명의 탐색이 어떻게 끝났는지 보여줘요.</p>
    <div class="rc-outcome-summary">
      <div>${splitBar(overall)}<ul class="rc-outcome-legend">${legend}</ul></div>
      <dl class="rc-outcome-rates">
        ${targeted ? `<div><dt>완주율</dt><dd>${rate(overall.complete, total)}</dd><small>전체 참여 인원 기준</small></div>
        <div><dt>이탈률</dt><dd>${rate(overall.drop, overall.complete + overall.drop)}</dd><small>목표 도달 + 자발적 이탈 인원 기준</small></div>`
          : `<div><dt>자발적 이탈</dt><dd><b>${overall.drop}명</b></dd><small>탐색 종료 기록 기준</small></div>`}
      </dl>
    </div>
    ${separatelyCounted ? `<p class="rc-outcome-note"><b>별도 종료·미집계 기록</b> ${separatelyCounted}.${exitCounts.length ? ' 이탈·종료 화면에서 종료 지점을 확인할 수 있어요.' : ''}</p>` : ''}
    <div class="rc-outcome-details">${exits}${groupResults}${routeDetail}</div>
  </section>`;
}

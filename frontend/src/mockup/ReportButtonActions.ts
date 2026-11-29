import type { Study } from '../studio/model';
import { browserReport, screenTitle, type analyzeReport } from './ReportModel';

type Model = ReturnType<typeof analyzeReport>;
type Clicks = { label: string; count: number; people: Set<number>; destinations: Set<string> };
type Links = Map<string, Set<string>>;
export type ButtonSignal = Pick<Clicks, 'label' | 'count' | 'people'> & { screen: string; targetCount: number; targets: Set<string>; mapped: boolean };

const text = (value: string) => value.trim().replace(/\s+/g, ' ');
const esc = (value: string) => value.replace(/[&<>"']/g, char =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!,
);

function addLink(links: Links, label: string, destination: string) {
  const targets = links.get(label) ?? new Set<string>();
  targets.add(destination);
  links.set(label, targets);
}

export function buttonActionsReport(study: Study, model: Model) {
  const visits = new Map<string, Set<number>>();
  const clicks = new Map<string, Map<string, Clicks>>();
  const routes = new Map<string, { from: string; to: string; steps: number; people: number }>();
  for (const record of model.records) {
    const { id, act } = record;
    for (const screen of new Set([...act.path, ...act.events.map(event => event.screen)])) {
      const people = visits.get(screen) ?? new Set<number>();
      people.add(id);
      visits.set(screen, people);
    }
    for (const event of act.events) {
      const label = text(event.target ?? '');
      if (event.action !== 'click' || !label) continue;
      const buttons = clicks.get(event.screen) ?? new Map<string, Clicks>();
      const button = buttons.get(label) ?? { label, count: 0, people: new Set(), destinations: new Set() };
      button.count++;
      button.people.add(id);
      if (event.to && event.to !== event.screen) button.destinations.add(event.to);
      buttons.set(label, button);
      clicks.set(event.screen, buttons);
    }
    const path = act.path.filter((screen, index) => index === 0 || screen !== act.path[index - 1]);
    if (act.end.result === 'complete' && path.length >= 3 && new Set(path).size === path.length &&
        act.events.length >= 2 && act.events.every(event => event.action === 'click')) {
      const key = JSON.stringify(path);
      const route = routes.get(key) ?? { from: path[0], to: path[path.length - 1], steps: path.length - 1, people: 0 };
      route.people++;
      routes.set(key, route);
    }
  }

  const urls = new Map((study.evidence ?? []).map(({ screen }) => [screen.id, screen.url]));
  const title = (screen: string) => {
    const path = urls.get(screen)?.replace(/^https?:\/\/[^/]+/i, '');
    return path ? `${screenTitle(study, screen)} · ${path}` : screenTitle(study, screen);
  };
  const inventory = new Map<string, Links>();
  function register(screen: string, label: string, destination?: string | null) {
    if (!visits.has(screen) || !label || !destination || destination === screen) return;
    const links = inventory.get(screen) ?? new Map<string, Set<string>>();
    addLink(links, label, destination);
    inventory.set(screen, links);
  }
  if (browserReport(study)) {
    for (const { screen } of study.evidence ?? []) for (const element of screen.elements) {
      if (element.href && /^(?:https?:\/\/|\/(?!\/))/i.test(element.href) && element.href.split('#')[0] !== screen.url?.split('#')[0]) {
        register(screen.id, text(element.text), element.href);
      }
    }
  } else {
    for (const screen of study.screens) for (const element of screen.elements) {
      register(screen.id, text(element.text), element.to);
    }
  }

  const usage = (screen: string, label: string) => clicks.get(screen)?.get(label)?.count ?? 0;
  const entry = (heading: string, detail: string) => `<li><b>${esc(heading)}</b><small>${esc(detail)}</small></li>`;
  const merge: string[] = [], clarify: string[] = [], shortcuts: string[] = [];
  const signals: ButtonSignal[] = [];
  const ambiguous = new Set<string>();
  for (const [screen, links] of inventory) {
    const destinations = new Map<string, string[]>();
    for (const [label, targets] of links) {
      if (targets.size > 1) {
        ambiguous.add(JSON.stringify([screen, label]));
        const click = clicks.get(screen)?.get(label);
        if (click) signals.push({ screen, label, count: click.count, people: click.people, targetCount: targets.size, targets, mapped: true });
        continue;
      }
      const destination = [...targets][0];
      const labels = destinations.get(destination) ?? [];
      labels.push(label);
      destinations.set(destination, labels);
    }
    if ((visits.get(screen)?.size ?? 0) < 2) continue;
    for (const labels of destinations.values()) {
      if (labels.length < 2 || !labels.some(label => usage(screen, label) > 0)) continue;
      const detail = labels.map(label => `‘${label}’ ${usage(screen, label)}회`).join(' · ');
      merge.push(entry('같은 목적지로 가는 링크 통합 검토', `${title(screen)} · ${detail}. 역할도 겹치는지 확인하고 하나로 합쳐 보세요.`));
    }
  }
  const ranked = [...clicks].flatMap(([screen, buttons]) => [...buttons.values()].map(button => ({ screen, ...button })))
    .sort((a, b) => b.count - a.count || b.people.size - a.people.size);
  for (const button of ranked) {
    if (button.destinations.size < 2 || ambiguous.has(JSON.stringify([button.screen, button.label]))) continue;
    signals.push({ screen: button.screen, label: button.label, count: button.count, people: button.people, targetCount: button.destinations.size, targets: button.destinations, mapped: false });
  }
  for (const { screen, label, count, targetCount, mapped } of signals) {
    const detail = mapped ? `같은 이름의 링크가 ${targetCount}곳으로 이어져요(클릭 ${count}회). 이름에 목적지를 넣어 구분해 보세요.`
      : `${count}회 선택에서 서로 다른 도착 화면 ${targetCount}개가 기록됐어요. 각 선택 뒤 어디로 가는지 안내해 보세요.`;
    clarify.push(entry(`‘${label}’에 목적지 표시`, `${title(screen)} · ${detail}`));
  }
  for (const route of routes.values()) {
    if (route.people < 2) continue;
    shortcuts.push(entry('바로가기 버튼 추가 검토', `${title(route.from)}에서 ${title(route.to)}까지 ${route.people}명이 같은 ${route.steps}단계 경로로 도착했어요. 필수 입력이나 확인 절차가 없는 경로라면 바로가기를 검토해 보세요.`));
  }

  const column = (tone: string, label: string, items: string[]) => items.length
    ? `<div class="rc-tier ${tone}"><h4>${label}<em>${Math.min(items.length, 3)}</em></h4><ul>${items.slice(0, 3).join('')}</ul></div>` : '';
  const total = ranked.reduce((sum, button) => sum + button.count, 0);
  const suggestions = column('t-stop', '제거·통합 검토', merge) + column('t-sys', '라벨·안내 개선', clarify) + column('t-go', '버튼 추가 검토', shortcuts);
  const top = ranked[0];
  const headline = top ? `<div class="rc-click-highlight"><div><span>가장 많이 누른 요소</span><b>${esc(top.label)}</b><small>${esc(title(top.screen))}</small></div><p><strong>${top.count}회</strong><span>방문 ${visits.get(top.screen)?.size ?? 0}명 중 ${top.people.size}명 클릭</span></p></div>` : '';
  const breakdown = ranked.map(({ screen, label, count, people }) =>
    `<li><span><b>${esc(label)}</b><small>${esc(title(screen))}</small></span><strong>${count}회</strong><small>${people.size}명 클릭 · ${visits.get(screen)?.size ?? 0}명 방문</small></li>`,
  ).join('');
  const markup = `<section class="rc-card rc-wide rc-button-actions" aria-label="버튼 클릭과 개선 제안">
    <h3>버튼 클릭과 개선 제안</h3>
    <p class="rc-sub">화면별로 이름이 같은 버튼과 링크를 묶어 클릭 횟수와 인원을 셌어요. 아래 제안은 저장된 탐색 기록에서 찾은 개선 가설이에요.</p>
    ${headline}
    ${suggestions ? `<div class="rc-tiers">${suggestions}</div>` : '<p class="rc-none">버튼 변경안을 뒷받침할 기록이 아직 충분하지 않아요.</p>'}
    ${total ? `<details class="rc-table rc-click-details"><summary>버튼별 클릭 기록 · 총 ${total}회</summary><ul>${breakdown}</ul></details>`
      : '<p class="rc-more">이 실행에는 버튼이나 링크의 이름이 남은 클릭 기록이 없어요.</p>'}
  </section>`;
  return { markup, visits, signals };
}

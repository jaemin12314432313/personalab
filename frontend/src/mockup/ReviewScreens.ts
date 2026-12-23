import type { BrowserEvidence, Persona, ReviewIssue, Study, UXReview } from '../studio/model';
import { ageBand } from './ReportModel';
import { regionName } from './RegionNames';
import { audienceTraits, traitValueLabel } from './AudienceTraits';

export function cleanControl(text: string) {
  return text.split(/\n+/).map(line => line.trim()).filter(line =>
    !/^(?:[a-z]+_[a-z_]+|edit|check|close|person|logout|home)$/.test(line)
  ).join(' ') || text;
}

export function controlName(item: BrowserEvidence) {
  const control = item.screen.elements.find(el => el.id === item.action.target);
  return cleanControl(control?.text || '');
}

// 기록에 페이지 제목만 남은 SPA도 폼의 용도와 본문 제목으로 구분한다.
// 오류 문구, 입력값, 스크롤 위치가 달라도 같은 화면으로 센다.
export function viewName(screen: BrowserEvidence['screen']) {
  const lines = (screen.description || '').split(/\n+/).map(s => s.trim()).filter(Boolean);
  const intro = lines.slice(0, 12);
  const fields = screen.elements.filter(el => el.kind === 'input' || el.kind === 'textarea');
  const password = fields.filter(el => el.type === 'password').length;
  if (intro.some(line => /가입이?\s*완료되|가입이?\s*완료됐|가입을 완료했/.test(line))) return '회원가입 완료';
  if (password > 1 && intro.some(line => /회원\s*가입|sign up/i.test(line))) return '회원가입';
  if (password && intro.some(line => /^(로그인|sign in|log in)$/i.test(line))) return '로그인';
  const recovery = intro.slice(0, 4).find(line => /^(아이디|비밀번호|계정)\s*(찾기|재설정)$/.test(line));
  if (recovery) return recovery;
  const heading = intro.find(line => /^(계정 정보|회원 정보|내 프로필|주문 내역|주문 상세|장바구니|배송지 관리|결제 정보)$/.test(line));
  if (heading && screen.elements.some(el => el.text.includes(heading) || /수정|삭제|변경/.test(el.text))) return heading;
  // 상단에 같은 이름의 주요 동작이 있는 경우에만 섹션 제목으로 쓴다.
  const section = intro.find(line => /^(새 )?[가-힣 ]{2,16} (등록|작성|검색|예약|신청|목록|상세)$/.test(line)
    && screen.elements.some(el => el.text.includes(line.replace(/^새 /, ''))));
  return section?.replace(/^새 /, '');
}

export type Visit = {
  id: string;
  label: string;
  visitors: Set<number>;
  analyzed: Set<number>;
  failures: Map<number, BrowserEvidence>;
  capture?: BrowserEvidence;
};

export function reviewScreens(study: Study, review: UXReview) {
  const original = new Map(Object.entries(review.page_by_screen || {}));
  for (const issue of review.issues) {
    for (const event of issue.evidence) original.set(event.screen, issue.page);
  }
  const labels = new Map(study.screens.map(screen => [screen.id, screen.label]));
  const byScreen = new Map<string, Visit>();
  const groups = new Map<string, Visit>();
  const failed = new Map<number, BrowserEvidence>();
  const analyzed = new Set(study.results.filter(r => r.act).map(r => r.id));
  // 에러로 끝난 사람은 평가 결과에 없을 수 있다. 같은 주소의 기존 화면과 연결한다.
  const route = (screen: BrowserEvidence['screen']) => JSON.stringify([screen.url?.replace(/\?[^#]*/, ''), screen.label]);
  const routes = new Map<string, string>();
  for (const { screen } of study.evidence || []) {
    const page = original.get(screen.id);
    if (page && screen.url) routes.set(route(screen), page);
  }
  function visit(screenId: string, person: number, item?: BrowserEvidence) {
    let group = byScreen.get(screenId);
    if (!group) {
      const screen = item?.screen;
      const web = screen?.url && study.reportSource !== 'ui-mock';
      // 새 분석은 서버에서 폼·창을 구분한다. 누락 화면을 주소만으로 마지막 폼에 붙이지 않는다.
      const base = original.get(screenId) || (web && !review.view_grouping && routes.get(route(screen))) || (web ? route(screen) : screenId);
      const name = web && !(review.view_grouping && original.has(screenId)) ? viewName(screen) : undefined;
      const id = name ? JSON.stringify([base, name]) : base;
      const label = name || review.page_labels?.[base] || labels.get(screenId) || screen?.label || '화면 미상';
      group = groups.get(id) || { id, label, visitors: new Set(), analyzed: new Set(), failures: new Map() };
      groups.set(id, group);
      byScreen.set(screenId, group);
    }
    group.visitors.add(person);
    if (analyzed.has(person)) group.analyzed.add(person);
    if (item?.image && !group.capture) group.capture = item;
    if (item?.action.status === 'failed') {
      group.failures.set(person, item);
      failed.set(person, item);
    }
  }
  for (const item of study.evidence || []) visit(item.screen.id, item.persona_id, item);
  for (const person of study.results) {
    if (!person.act) continue;
    for (const id of person.act.path) visit(id, person.id);
    for (const event of person.act.events) visit(event.screen, person.id);
  }
  const visits = [...groups.values()].sort((a, b) => b.visitors.size - a.visitors.size);
  function scope(issue: ReviewIssue) {
    const screens = new Set<Visit>();
    for (const e of issue.evidence) {
      const group = byScreen.get(e.screen);
      if (group) screens.add(group);
    }
    const people = new Set([...screens].flatMap(group => [...group.analyzed]));
    const related = new Set(issue.evidence.map(e => e.persona_id));
    const complete = related.size === issue.affected && [...related].every(id => people.has(id));
    return {
      screens, related, people,
      label: [...screens].map(s => s.label).join(' · ') || issue.label,
      exposed: complete && people.size ? people.size : issue.exposed,
    };
  }
  return { visits, byScreen, failed, scope };
}

export const comparisons = [
  { key: 'age', label: '연령대' },
  { key: 'job', label: '직군' },
  ...audienceTraits,
];

export function groupLabel(person:Persona,key:string) {
  const a=person.attributes;
  if (key==='age') return a.profile.age>0 ? ageBand(a.profile.age) : '';
  if (key==='region') return regionName(a.profile.region||'');
  if (key==='job') return a.profile.job_group==='미등록' ? '' : a.profile.job_group || '';
  const scale=audienceTraits.find(t=>t.key===key);
  const value=a.audience_traits?.[key] ?? a.traits?.[key];
  return scale?.values.includes(value) ? traitValueLabel(scale,value) : '';
}

export function compareIssue(study: Study, scope: { people: Set<number>; related: Set<number> }, key: string) {
  const scale = audienceTraits.find(t => t.key === key);
  const groups = new Map<string, { label: string; total: number; affected: number }>();
  for (const person of study.personas) {
    if (!scope.people.has(person.id)) continue;
    const label = groupLabel(person,key);
    if (!label) continue;
    const group = groups.get(label) || { label, total: 0, affected: 0 };
    group.total++;
    if (scope.related.has(person.id)) group.affected++;
    groups.set(label, group);
  }
  const order=scale?.values.map(v=>traitValueLabel(scale,v));
  return [...groups.values()].sort((a, b) => order
    ? order.indexOf(a.label) - order.indexOf(b.label)
    : a.label.localeCompare(b.label, 'ko', { numeric: true }));
}

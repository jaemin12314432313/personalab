import { heuristicMarkup } from './HeuristicView';
// 리포트 지표와 분포 차트. 이미 저장된 기록(경로·종료·관찰)을 세기만 한다. 새 AI 호출이나 저장 구조는 쓰지 않는다.
import type { Study } from '../studio/model';
import { audienceTraits, traitValueLabel } from './AudienceTraits';
import { displayAttributes } from './DisplayPersona';
import { ageBand, outcome, screenTitle, type analyzeReport } from './ReportModel';
import { journeyRows } from './ReportJourney';
import { buttonActionsReport } from './ReportButtonActions';
import { liveOutcomesMarkup } from './ReportOutcomes';
import { reportScreenFindings } from './ReportScreenFindings';

type Model = ReturnType<typeof analyzeReport>;
const esc = (v: unknown) => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
type Group = { key: string; n: number } & Record<ReturnType<typeof outcome>, number>;

export function attributeTableGroups(study: Study) {
  const dims: [string, (person: Study['personas'][number]) => string][] = [
    ['연령대', person => ageBand(person.attributes.profile?.age)],
    ['직업군', person => person.attributes.profile?.job_group || ''],
    ['성별', person => displayAttributes(person.attributes).profile.sex || ''],
    ['지역', person => displayAttributes(person.attributes).profile.region || ''],
  ];
  if (study.runMeta?.review) {
    for (const scale of audienceTraits) {
      dims.push([scale.label,person=>{
        const value=person.attributes.audience_traits?.[scale.key]??person.attributes.traits?.[scale.key];
        return value!==undefined&&scale.values.includes(value)?traitValueLabel(scale,value):'';
      }]);
    }
  }
  const outcomes = new Map(study.results.map(record => [record.id, outcome(record)]));
  const dimensions: { dim: string; groups: Group[] }[] = [];
  for (const [dim, keyOf] of dims) {
    const groupsByKey = new Map<string, Group>();
    for (const person of study.personas) {
      const key = keyOf(person);
      if (!key) continue;
      const group = groupsByKey.get(key) ?? { key, n: 0, complete: 0, explored: 0, limited: 0, drop: 0, system: 0, pending: 0 };
      group.n++;
      group[outcomes.get(person.id) ?? 'pending']++;
      groupsByKey.set(key, group);
    }
    if (groupsByKey.size < 2) continue;
    const groups = [...groupsByKey.values()].sort((a, b) =>
      dim === '연령대' ? a.key.localeCompare(b.key, 'ko-KR', { numeric: true }) : b.n - a.n || a.key.localeCompare(b.key, 'ko-KR'),
    );
    dimensions.push({ dim, groups });
  }
  return dimensions;
}

function heuristicExampleMarkup(uid: string) {
  const helpId = `${esc(uid)}-heuristic-help`;
  const grades = [
    { key: 'good', label: '좋음' },
    { key: 'fair', label: '보통' },
    { key: 'poor', label: '나쁨' },
    { key: 'unknown', label: '판단 불가' },
  ] as const;
  const example = [
    { criterion: '현재 상태 안내', counts: [4, 0, 0, 0] },
    { criterion: '익숙한 표현 사용', counts: [0, 4, 0, 0] },
    { criterion: '자유로운 되돌리기', counts: [4, 0, 0, 0] },
    { criterion: '일관성과 표준 준수', counts: [1, 3, 0, 0] },
    { criterion: '오류 예방과 복구 지원', counts: [1, 2, 1, 0] },
    { criterion: '기억보다 인식', counts: [3, 1, 0, 0] },
    { criterion: '빠른 경로와 도움말 제공', counts: [0, 0, 4, 0] },
    { criterion: '간결한 화면 구성', counts: [0, 1, 3, 0] },
  ];
  const legend = grades.map(({ key, label }) => `<span><i class="rc-key" data-grade="${key}" aria-hidden="true"></i>${label}</span>`).join('');
  const priority = [...example].filter(({ counts }) => counts[2] > 0)
    .sort((a, b) => b.counts[2] - a.counts[2]).slice(0, 2)
    .map(({ criterion, counts }) => `${criterion} ${counts[2]}명`).join(' · ');
  const rows = example.map(({ criterion, counts }) => {
    const segments = grades.map((grade, index) => ({ ...grade, count: counts[index] })).filter(({ count }) => count > 0);
    const distribution = segments.map(({ label, count }) => `${label} ${count}명`).join(' · ');
    const bar = segments.map(({ key, label, count }) => `<span data-grade="${key}" style="flex:${count}">${label} <b>${count}</b></span>`).join('');
    return `<div><dt>${criterion}</dt><dd role="img" aria-label="${distribution}">${bar}</dd></div>`;
  }).join('');
  return `<section class="rc-card rc-wide rc-heuristic" aria-label="휴리스틱 평가">
    <div class="rc-heuristic-title">
      <h3>휴리스틱 평가</h3>
      <span class="rc-heuristic-help">
        <button type="button" aria-label="휴리스틱 평가란?" aria-describedby="${helpId}" data-rv-focus="heuristic-help">?</button>
        <span class="rc-heuristic-tooltip" id="${helpId}" role="tooltip">화면이 쓰기 쉬운지 정해진 기준으로 점검하는 방법이에요. 예를 들어 지금 어느 단계인지 알 수 있는지, 실수했을 때 되돌릴 수 있는지 살펴봐요.</span>
      </span>
    </div>
    <p class="rc-sub">닐슨의 10가지 사용성 원칙을 8개 기준으로 묶었어요. 막대는 별도 실험에서 AI가 평가한 4명분의 기록을 등급별 인원으로 보여 줘요.</p>
    ${priority ? `<p class="rc-heuristic-note"><b>예시에서 ‘나쁨’이 많았던 기준</b> ${priority}</p>` : ''}
    <div class="rc-legend">${legend}</div>
    <dl class="rc-heuristic-rows">${rows}</dl>
  </section>`;
}

export function tables(study: Study, model: Model) {
  const screens = model.coverage.map(({ screen, arrived, stopped, system }) => [screenTitle(study, screen.id), arrived, stopped, system]);
  const attrs = attributeTableGroups(study);
  const paths = journeyRows(study, model);
  const table = (head: string[], rows: (string | number)[][]) => `<table><thead><tr>${head.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => i ? `<td>${esc(c)}</td>` : `<th scope="row">${esc(c)}</th>`).join('')}</tr>`).join('')}</tbody></table>`;
  const a = screens.length ? `<h4>화면별</h4>${table(['화면', '도착', '멈춤', '횟수까지'], screens)}` : '';
  const b = attrs.map(({ dim, groups }) => `<h4>${esc(dim)}</h4>${table(['그룹', '인원', '목표 도달', ...(model.explored.length?['탐색 마침']:[]), ...(model.limited.length?['실행 제약']:[]), '탐색 중단', '시스템 종료', '결과 없음'], groups.map(g => [g.key+(study.runMeta?.review&&g.n<5?' · 소수 사례':''), g.n, g.complete, ...(model.explored.length?[g.explored]:[]), ...(model.limited.length?[g.limited]:[]), g.drop, g.system, g.pending]))}`).join('');
  const c = paths.length ? `<h4>사람별 경로</h4>${table(['사람', '지나간 화면', '끝난 모습'], paths)}` : '';
  return a || b || c ? `<details class="rc-table"><summary>${study.runMeta?.review?'화면별 경로와 페르소나 특성별 결과':'표로 보기'}</summary>${a}${c}${b}</details>` : '';
}

/** 리포트 개요에 붙는 지표·분포 영역. 오류 기록만 있으면 종료 결과를 먼저 보여 준다. */
export function chartsMarkup(study: Study, model: Model, uid = 'report'): string {
  const hasErrors = Boolean(study.runMeta?.failed_personas || study.evidence?.some(capture => capture.action.status === 'failed'));
  if (!model.records.length && !hasErrors && !study.heuristic?.results.length) return '';
  const header = '<header class="rc-head"><h2>상세 리포트</h2><p>AI 페르소나의 저장된 탐색 기록을 집계했어요.</p></header>';
  const outcomes = liveOutcomesMarkup(study, model);
  if (!model.records.length) return `<section class="rc-wrap" aria-label="상세 리포트">${header}${outcomes}${heuristicMarkup(study, true)}</section>`;
  const buttons = buttonActionsReport(study, model);
  const fallbackHeuristic = study.reportSource === 'ui-mock' ? heuristicExampleMarkup(uid) : '';
  return `<section class="rc-wrap" aria-label="상세 리포트">${header}${outcomes}${buttons.markup}${heuristicMarkup(study, true) || fallbackHeuristic}${reportScreenFindings(study, model, buttons)}${tables(study, model)}</section>`;
}

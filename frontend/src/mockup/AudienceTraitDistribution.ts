import type { Persona } from '../studio/model';
import { audienceTraits, traitValueLabel } from './AudienceTraits';
import './audience-trait-distribution.css';

const percent = new Intl.NumberFormat('ko-KR', {style: 'percent', maximumFractionDigits: 1});
const levels = ['매우 낮음', '낮음', '보통', '높음', '매우 높음'];
const columnsByScale: Record<number, readonly number[]> = {
  3: [2, 3, 4],
  4: [1, 2, 4, 5],
  5: [1, 2, 3, 4, 5],
};
const distributionOrder = [
  'learning_ease', 'online_transaction_familiarity', 'information_verification', 'help_availability',
  'digital_skills', 'novelty', 'privacy_concern', 'generative_ai_familiarity',
];
const orderedTraits = [...audienceTraits].sort((a, b) => distributionOrder.indexOf(a.key) - distributionOrder.indexOf(b.key));

export function audienceTraitDistributionMarkup(people: readonly Persona['attributes'][], total: number) {
  const rows = orderedTraits.map(scale => {
    const grades = scale.values.map((value, index) => ({
      label: traitValueLabel(scale, value),
      count: people.filter(person => person.audience_traits?.[scale.key] === value).length,
      column: columnsByScale[scale.values.length][index],
    }));
    const missing = total - grades.reduce((sum, grade) => sum + grade.count, 0);
    const cells = levels.map((_, index) => {
      const grade = grades.find(item => item.column === index + 1);
      if (!grade?.count) return `<div class="ab-distribution-cell" role="cell"><span class="ab-distribution-empty" aria-hidden="true">–</span>${grade ? `<span class="sr-only">${grade.label} 0명</span>` : ''}</div>`;
      return `<div class="ab-distribution-cell" role="cell"><span class="ab-distribution-grade" data-grade="${grade.column}" title="${grade.label}"><span class="sr-only">${grade.label} </span>${grade.count}명</span></div>`;
    }).join('');
    const registered = grades.filter(grade => grade.count);
    const responses = missing ? [...registered, {label: '미등록', count: missing, column: 'missing'}] : registered;
    const segments = responses.map(({count, column}) =>
      `<i data-grade="${column}" style="--segment-size:${count}"></i>`).join('');
    const breakdown = responses.map(({label, count, column}) =>
      `<li data-grade="${column}">${label} <strong>${percent.format(count / total)}</strong>${column === 'missing' ? ` <small>(${count}명)</small>` : ''}</li>`).join('');

    return `<div class="ab-distribution-row" role="row" data-trait-distribution="${scale.key}">
      <div class="ab-distribution-metric" role="rowheader">
        <strong>${scale.label}</strong>
        <span class="ab-distribution-help">
          <button type="button" class="ab-distribution-help-icon" aria-label="${scale.label} 설명" aria-describedby="audience-trait-tip-${scale.key}">?</button>
          <span class="ab-distribution-tooltip" id="audience-trait-tip-${scale.key}" role="tooltip">${scale.description}</span>
        </span>
      </div>
      ${cells}
      <div class="ab-distribution-summary" role="cell">
        <div class="ab-distribution-track" aria-hidden="true">${segments}</div>
        <ul class="ab-distribution-breakdown">${breakdown}</ul>
      </div>
    </div>`;
  }).join('');

  const header = levels.map((label, index) => `<div class="ab-distribution-cell" role="columnheader"><span class="ab-distribution-level" data-grade="${index + 1}"><strong>${label}</strong><small>(${index + 1})</small></span></div>`).join('');
  const legend = levels.map((label, index) => `<li data-grade="${index + 1}">${label}</li>`).join('');
  return `<div class="ab-distribution-scroll" tabindex="0" role="region" aria-label="참여자 분포 표">
    <div class="ab-trait-distribution" role="table" aria-label="테스트 참여자의 특성별 분포">
      <div class="ab-distribution-row ab-distribution-header" role="row"><span role="columnheader">지표 및 특성</span>${header}<div class="ab-distribution-header-total" role="columnheader"><strong>전체 응답 분포</strong><small>${total}명 기준</small></div></div>
      ${rows}
    </div>
  </div>
  <div class="ab-distribution-legend">
    <strong>응답 수준</strong>
    <ul aria-label="응답 수준 색상 범례">${legend}<li data-grade="missing">미등록</li></ul>
  </div>`;
}

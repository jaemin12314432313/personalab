import type { Study } from '../studio/model';
import { browserSource } from './WorkflowView';
import { siteMode } from './SiteCoverage';
import './run-preparation.css';

export type PreparationCheck = {
  label: string; ok: boolean; value: string; detail?: string; href: string;
};
const esc = (value: unknown) => String(value ?? '').replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]!));
const previewLimit = 120;
const brief = (value: string) => [...value].length > previewLimit ? [...value].slice(0, previewLimit).join('') + '…' : value;
const settingIcons: Readonly<Record<string, string>> = {
  product: '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4M3 8h18"/>',
  'source-review': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="m14 17 3 3 5-6"/>',
  panel: '<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
  personas: '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a7 7 0 0 1 14 0v2M17 3a4 4 0 0 1 0 8M22 21v-2a7 7 0 0 0-4-6"/>',
  scope: '<circle cx="12" cy="12" r="9"/><path d="m16 8-2.5 5.5L8 16l2.5-5.5z"/>',
};

export function runPreparationMarkup(
  study: Study,
  checks: readonly PreparationCheck[],
  extra: Readonly<Record<string, string>>,
  options: { open?: ReadonlySet<string>; executed?: boolean; recording?: boolean } = {},
) {
  const source = study.workflow?.source;
  const features = source?.site_map?.feature_review?.selected;
  const mode = browserSource(study) ? siteMode(study) ? '전반 탐색' : '특정 목표 탐색' : '화면 흐름 탐색';
  const image = source?.entry_preview || source?.preview || study.screens[0]?.image;
  const product = checks.find(check => check.href === 'product');
  const rows = checks.map(({ label, ok, value, detail, href }) => {
    const longText = [...value].length > previewLimit || [...(detail || '')].length > previewLimit;
    const supplement = href === 'personas' ? '' : extra[href] || '';
    const hasMore = longText || Boolean(supplement);
    const chips = href === 'source-review' && features?.length
      ? `<div class="run-confirm-feature-chips">${features.slice(0, 3).map(name => `<span>${esc(name)}</span>`).join('')}${features.length > 3 ? `<span class="run-confirm-feature-rest">외 ${features.length - 3}개</span>` : ''}</div>` : '';
    const focus = href === 'scope' ? [study.workflow?.scope.goal_text, options.recording ? '' : study.workflow?.scope.focus].filter(Boolean).join(' · ') : '';
    const recordingNote = href === 'source-review' && options.recording
      ? `<p class="run-confirm-recording-note">나중에 수집한 기능 목록이에요. 저장된 리포트는 최초 실행의 ${study.runMeta?.review?.feature_checks?.length || 0}개 기능을 기준으로 해요.</p>` : '';
    return `<article class="run-confirm-setting" data-setting="${esc(href)}" data-ready="${ok}">
      <header class="run-confirm-setting-header"><span class="run-confirm-setting-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${settingIcons[href] || settingIcons.product}</svg></span><h3>${esc(label)}</h3><a href="#${esc(href)}" class="run-confirm-edit">${ok ? options.executed ? '설정 보기' : '수정' : '설정하기'} <span aria-hidden="true">↗</span></a></header>
      <div class="run-confirm-glance"><strong>${esc(brief(value))}</strong>${detail ? `<p>${esc(brief(detail))}</p>` : ''}${focus ? `<p>${esc(brief(focus))}</p>` : ''}${chips}${recordingNote}${href === 'personas' ? extra.personas || '' : ''}</div>
      ${hasMore ? `<details class="run-confirm-more" data-confirm-section="${esc(href)}" ${options.open?.has(href) ? 'open' : ''}><summary><span>${href === 'source-review' && features ? `전체 기능 ${features.length}개 보기` : '자세히 보기'}</span><span class="run-confirm-chevron" aria-hidden="true">›</span></summary><div class="run-confirm-setting-body">${longText ? `<strong>${esc(value)}</strong>${detail ? `<p>${esc(detail)}</p>` : ''}` : ''}${supplement}</div></details>` : ''}
    </article>`;
  }).join('');
  return `<section class="run-confirm-summary" aria-labelledby="runConfirmSummaryTitle">
    <h2 id="runConfirmSummaryTitle">테스트 설정 요약</h2>
    <dl class="run-confirm-metrics">
      <div><dt>참여 페르소나</dt><dd data-confirm-metric="people">${study.personas.length}<small>명</small></dd></div>
      <div><dt>선택 기능</dt><dd data-confirm-metric="features">${features ? `${features.length}<small>개</small>` : '<span class="run-confirm-unset">미확인</span>'}</dd></div>
      <div><dt>탐색 방식</dt><dd class="run-confirm-mode" data-confirm-metric="mode">${mode}</dd></div>
    </dl>
  </section>
  <div class="run-confirm-layout">
    <article class="run-confirm-preview"><header><h2>시작 화면</h2><a href="#product">연결 보기 <span aria-hidden="true">↗</span></a></header>
      <p class="run-confirm-product">${esc(product?.value || study.product.name || source?.title || '화면 연결 필요')}</p>
      ${image ? `<img class="confirm-preview" src="${esc(image)}" alt="테스트 시작 화면">` : '<div class="run-confirm-preview-empty">화면을 연결하면<br>시작 화면이 여기에 표시돼요.</div>'}
      ${product?.detail ? `<p class="run-confirm-preview-note">${esc(product.detail)}</p>` : ''}
    </article>
    <section class="run-confirm-settings" aria-label="세부 설정">${rows}</section>
  </div>`;
}

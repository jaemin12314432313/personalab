import type { AudienceFilters } from '../studio/model';
import { audienceTraits as scales, traitValueLabel as valueLabel, type TraitScale, type TraitValue } from './AudienceTraits';
import './audience-trait-filters.css';

type TraitFilters = NonNullable<AudienceFilters['traits']>;

function selectionLabel(scale: TraitScale, values: readonly TraitValue[]) {
  const selected = scale.values.filter(value => values.includes(value));
  if (!selected.length || selected.length === scale.values.length) return '전체';
  const first = selected[0], last = selected[selected.length - 1];
  const width = scale.values.indexOf(last) - scale.values.indexOf(first) + 1;
  if (selected.length === 1 || selected.length < width) return selected.map(value => valueLabel(scale, value)).join(' · ');
  return `${valueLabel(scale, first)} – ${valueLabel(scale, last)}`;
}

export function traitFilterSummary(filters: TraitFilters = {}) {
  return scales.flatMap(scale => filters[scale.key]?.length ? [`${scale.label} ${selectionLabel(scale, filters[scale.key])}`] : []);
}

export function traitFiltersMarkup(filters: TraitFilters = {}) {
  const rows = scales.map(scale => {
    const { key, label, values } = scale;
    const stored = filters[key]?.filter(value => values.includes(value)) ?? [];
    const selected = values.filter(value => stored.includes(value));
    const summary = selectionLabel(scale, selected);
    const titleId = `audience-trait-${key}`;
    const header = `<div class="ab-trait-heading"><span id="${titleId}">${label}</span><button type="button" class="ab-trait-reset" data-trait-reset ${summary === '전체' ? 'data-current' : ''} aria-label="${label} 전체 범위로 초기화">전체</button></div><span class="ab-trait-summary sr-only" aria-live="polite">${summary}</span>`;
    const last = values.length - 1;
    const min = selected.length ? values.indexOf(selected[0]) : 0;
    const max = selected.length ? values.indexOf(selected[selected.length - 1]) : last;
    const hasGaps = selected.length > 0 && selected.length < max - min + 1;
    // Saved checkbox selections can have gaps or use the former display order.
    const keepStored = hasGaps || stored.some((value, index) => value !== selected[index]);
    const savedPicks = keepStored ? ` data-saved-picks="${stored.map(value => values.indexOf(value)).join(',')}"` : '';
    const group = `<div class="ab-trait-filter" role="group" aria-labelledby="${titleId}" data-trait-filter="${key}"${savedPicks}>${header}`;
    const slider = (bound: 'min' | 'max', index: number) => `<input type="range" data-trait-bound="${bound}" min="0" max="${last}" value="${index}" aria-label="${label} ${bound === 'min' ? '최소' : '최대'}" aria-valuetext="${valueLabel(scale, values[index])}">`;
    const note = hasGaps ? `<p class="ab-trait-saved-note">저장된 선택 · ${summary}</p>` : '';
    return `${group}<div class="ab-trait-range" style="--trait-start:${min / last * 100}%;--trait-end:${max / last * 100}%" ${min === max ? 'data-collapsed' : ''} ${hasGaps ? 'data-saved-selection' : ''}>${slider('min', min)}${slider('max', max)}</div><div class="ab-trait-ticks" aria-hidden="true">${values.map(value => `<span>${valueLabel(scale, value)}</span>`).join('')}</div>${note}</div>`;
  }).join('');
  return `<section class="ab-trait-filters" aria-label="페르소나 특성 조건"><div class="ab-trait-filters-title"><strong>페르소나 특성</strong><span>선택</span></div>${rows}<p class="ab-note">범위를 좁히면 해당 등급 값이 있는 페르소나만 찾아요.</p></section>`;
}

export function readTraitFilters(host: HTMLElement, changed?: EventTarget | null): TraitFilters {
  const filters: TraitFilters = {};
  for (const scale of scales) {
    const row = host.querySelector<HTMLElement>(`[data-trait-filter="${scale.key}"]`);
    if (!row) continue;
    const min = row.querySelector<HTMLInputElement>('[data-trait-bound="min"]')!;
    const max = row.querySelector<HTMLInputElement>('[data-trait-bound="max"]')!;
    const reset = row.querySelector<HTMLButtonElement>('[data-trait-reset]')!;
    const track = min.parentElement!;
    if (row.dataset.savedPicks && (changed === min || changed === max || changed === reset)) {
      delete row.dataset.savedPicks;
      track.removeAttribute('data-saved-selection');
      row.querySelector('.ab-trait-saved-note')?.remove();
    }
    if (min.valueAsNumber > max.valueAsNumber) {
      if (changed === min) min.value = max.value;
      else max.value = min.value;
    }
    const start = min.valueAsNumber, end = max.valueAsNumber, last = scale.values.length - 1;
    const selected = row.dataset.savedPicks
      ? row.dataset.savedPicks.split(',').map(index => scale.values[Number(index)])
      : scale.values.slice(start, end + 1);
    min.setAttribute('aria-valuetext', valueLabel(scale, scale.values[start]));
    max.setAttribute('aria-valuetext', valueLabel(scale, scale.values[end]));
    track.style.setProperty('--trait-start', `${start / last * 100}%`);
    track.style.setProperty('--trait-end', `${end / last * 100}%`);
    track.toggleAttribute('data-collapsed', start === end);
    const summary = selectionLabel(scale, selected);
    const status = row.querySelector('.ab-trait-summary')!;
    if (status.textContent !== summary) status.textContent = summary;
    reset.toggleAttribute('data-current', summary === '전체');
    if (selected.length && selected.length < scale.values.length) filters[scale.key] = selected;
  }
  return filters;
}

export function resetTraitFilter(button: HTMLButtonElement) {
  const row = button.closest('[data-trait-filter]')!;
  row.querySelectorAll<HTMLInputElement>('[data-trait-bound]').forEach(input => {
    input.value = input.dataset.traitBound === 'min' ? input.min : input.max;
  });
  button.dispatchEvent(new button.ownerDocument.defaultView!.Event('input', {bubbles: true}));
}

export function mountTraitRangePointers(host: HTMLElement) {
  let dragged: HTMLInputElement | undefined;
  function move(event: PointerEvent) {
    const track = dragged?.parentElement;
    if (!dragged || !track?.hasPointerCapture(event.pointerId)) return;
    const bounds = track.getBoundingClientRect();
    const fraction = (event.clientX - bounds.left - 7) / Math.max(1, bounds.width - 14);
    const index = Math.round(Math.max(0, Math.min(1, fraction)) * Number(dragged.max));
    if (dragged.valueAsNumber === index) return;
    dragged.value = String(index);
    dragged.dispatchEvent(new Event('input', {bubbles: true}));
  }
  function press(event: PointerEvent) {
    const track = (event.target as HTMLElement).closest<HTMLElement>('.ab-trait-range');
    if (!track || event.button !== 0 || dragged) return;
    const [min, max] = track.querySelectorAll<HTMLInputElement>('input');
    if (min.disabled || max.disabled) return;
    const bounds = track.getBoundingClientRect();
    const index = (event.clientX - bounds.left - 7) / Math.max(1, bounds.width - 14) * Number(min.max);
    dragged = index < (min.valueAsNumber + max.valueAsNumber) / 2 ? min : max;
    dragged.focus({preventScroll: true});
    track.setPointerCapture(event.pointerId);
    move(event);
  }
  function release() { dragged = undefined; }
  host.addEventListener('pointerdown', press);
  host.addEventListener('pointermove', move);
  host.addEventListener('lostpointercapture', release);
  return () => {
    host.removeEventListener('pointerdown', press);
    host.removeEventListener('pointermove', move);
    host.removeEventListener('lostpointercapture', release);
  };
}

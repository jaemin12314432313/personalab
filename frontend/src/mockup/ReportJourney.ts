// 개별 경로 표와 사람 × 화면 히트맵.
import type { Study } from '../studio/model';
import { personaId } from '../studio/model';
import { displayAttributes, portraitMarkup } from './DisplayPersona';
import { outcome, screenTitle, type analyzeReport } from './ReportModel';

type Model = ReturnType<typeof analyzeReport>;
type Kind = 'complete' | 'drop' | 'system' | 'pending';

const KIND_LABEL: Record<Kind, string> = { complete: '목표 도달', drop: '탐색 중단', system: '횟수까지 살펴봄', pending: '결과 없음' };
const HEATMAP_MAX_COLS = 12;
const HEATMAP_MAX_ROWS = 12;

const esc = (v: unknown) => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
const shorten = (text: string, max: number) => text.length > max ? `${text.slice(0, max - 1)}…` : text;
export const pidOf = (study: Study, r: { id: number; persona_id: string }) => {
  const p = study.personas.find(x => x.id === r.id);
  return p ? personaId(p) : r.persona_id;
};

/** 사람 × 화면. 칸 안의 숫자는 그 화면을 몇 번째로 봤는지다. 빗금은 가지 않은 화면이다. */
function heatmap(study: Study, model: Model) {
  const recs = model.records.slice(0, HEATMAP_MAX_ROWS);
  if (!recs.length || !study.screens.length) return '';
  const order: string[] = [];
  for (const r of model.records) for (const id of r.act.path) if (!order.includes(id)) order.push(id);
  const unseen = study.screens.map(s => s.id).filter(id => !order.includes(id));
  const ids = [...order, ...unseen].slice(0, HEATMAP_MAX_COLS);
  const skipped = order.length + unseen.length - ids.length;
  const head = ids.map(id => `<span class="rc-hm-col" title="${esc(screenTitle(study, id))}"><span>${esc(shorten(screenTitle(study, id), 9))}</span></span>`).join('');
  const rows = recs.map(r => {
    const p = study.personas.find(x => x.id === r.id), kind = outcome(r) as Kind, pid = pidOf(study, r);
    const face = p ? portraitMarkup(displayAttributes(p.attributes), 'rc-face') : '';
    const cells = ids.map(id => {
      const at = r.act.path.indexOf(id), title = `${pid} · ${screenTitle(study, id)}`;
      if (at < 0) return `<span class="rc-hm-cell is-none" title="${esc(`${title}: 방문하지 않음`)}"></span>`;
      const isEnd = r.act.end.screen === id && at === r.act.path.length - 1;
      const tone = isEnd ? (kind === 'complete' ? 'go' : kind === 'drop' ? 'stop' : 'sys') : 'pass';
      return `<span class="rc-hm-cell is-${tone}" title="${esc(`${title}: ${at + 1}번째${isEnd ? ` · ${KIND_LABEL[kind]}` : ''}`)}">${at + 1}</span>`;
    }).join('');
    return `<div class="rc-hm-row"><span class="rc-label rc-who">${face}<span class="rc-name"><b>${esc(pid)}</b><small>${KIND_LABEL[kind]}</small></span></span>${cells}</div>`;
  }).join('');
  const legend = '<div class="rc-legend"><span><i class="rc-key is-flow"></i>지나감</span><span><i class="rc-key is-complete"></i>목표 도달</span><span><i class="rc-key is-drop"></i>멈춤</span><span><i class="rc-key is-system"></i>횟수까지</span><span><i class="rc-key is-none"></i>방문 없음</span></div>';
  const more = `${skipped > 0 ? `<p class="rc-more">그 외 ${skipped}개 화면은 표에서 확인하세요.</p>` : ''}${model.records.length > recs.length ? `<p class="rc-more">외 ${model.records.length - recs.length}명은 기록 탭에서 확인하세요.</p>` : ''}`;
  return `<section class="rc-card rc-wide"><h3>사람 × 화면</h3><p class="rc-sub">칸의 숫자는 그 화면을 몇 번째로 봤는지예요. 빗금 칸은 그 사람이 가지 않은 화면이에요.</p>${legend}<div class="rc-hm-scroll"><div class="rc-hm" style="--cols:${ids.length}"><div class="rc-hm-head"><span></span>${head}</div>${rows}</div></div>${more}</section>`;
}

/** 표로 보기에 들어갈 사람별 경로. */
export function journeyRows(study: Study, model: Model): (string | number)[][] {
  return model.records.map(r => [pidOf(study, r), r.act.path.map(s => screenTitle(study, s)).join(' → '), KIND_LABEL[outcome(r) as Kind]]);
}

export function journeyMarkup(study: Study, model: Model) {
  return { heatmap: heatmap(study, model) };
}

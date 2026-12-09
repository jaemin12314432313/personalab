import type { Heuristic, HeuristicLabel, Study } from '../studio/model';
import { personaId } from '../studio/model';

const esc = (v: unknown) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const LABELS: HeuristicLabel[] = ['나쁨', '보통', '좋음', '판단불가'];
const CLASS: Record<HeuristicLabel, string> = { 나쁨: 'bad', 보통: 'mid', 좋음: 'good', 판단불가: 'na' };
const MAX_EVIDENCE = 5;
const MAX_SUGGESTIONS = 5;

/** 사람 한 명을 알아보는 이름. 패널에 없으면 번호로 표시한다 */
function who(study: Study, id: number) {
  const p = study.personas.find(x => x.id === id);
  return p ? `${personaId(p)} · ${p.attributes.profile.age}세 ${p.attributes.profile.job_group}` : `#${id}`;
}
function bar(counts: Record<string, number>, total: number) {
  return `<span class="hv-bar" aria-hidden="true">${LABELS.map(l => counts[l] ? `<i class="hv-${CLASS[l]}" style="width:${counts[l] / total * 100}%"></i>` : '').join('')}</span>`;
}
function suggestions(h: Heuristic) {
  const seen = new Map<string, number>();
  for (const r of h.results) { const t = r.opinions?.suggestion?.trim(); if (t) seen.set(t, (seen.get(t) || 0) + 1); }
  return [...seen].sort((a, b) => b[1] - a[1]).slice(0, MAX_SUGGESTIONS);
}
/** 휴리스틱 평가 카드. 평가가 없으면 빈 문자열이다 */
export function heuristicMarkup(study: Study, inReport = false): string {
  const h = study.heuristic;
  if (!h || !h.results.length) return '';
  const total = h.results.length;
  const rows = h.criteria.map(c => {
    const counts = h.summary[c.key] || {};
    const bad = h.results.filter(r => r.criteria[c.key]?.label === '나쁨');
    const evidence = bad.slice(0, MAX_EVIDENCE).map(r => `<li><b>${esc(who(study, r.persona_id))}</b> ${esc(r.criteria[c.key].evidence)}</li>`).join('');
    const more = bad.length > MAX_EVIDENCE ? `<li class="hv-more">외 ${bad.length - MAX_EVIDENCE}명</li>` : '';
    return `<details class="hv-row"><summary><strong>${esc(c.name)}</strong>${bar(counts, total)}<span class="hv-count">${LABELS.filter(l => counts[l]).map(l => `${l} ${counts[l]}`).join(' · ')}</span></summary><p class="hv-desc">${esc(c.description)}</p>${bad.length ? `<ul class="hv-evidence">${evidence}${more}</ul>` : '<p class="hv-desc">나쁨으로 본 사람이 없습니다.</p>'}</details>`;
  }).join('');
  const done = h.results.filter(r => r.complete === '예').length;
  const tips = suggestions(h);
  return `<section class="hv${inReport ? ' rc-card rc-wide rc-heuristic' : ''}" data-hv><div class="rv-section-heading"><div><span class="rv-eyebrow">HEURISTIC EVALUATION</span><h2>휴리스틱 평가 <small>${total}명</small></h2></div><p>Nielsen 10 휴리스틱을 8개로 묶은 기준입니다.<br>화면 기록을 본 AI의 판단이며 실제 참가자의 응답이 아닙니다 (Synthetic User Response).</p></div><div class="hv-legend">${LABELS.map(l => `<span><i class="hv-${CLASS[l]}"></i>${l}</span>`).join('')}</div>${rows}${h.failed_personas ? `<p class="rv-muted">평가하지 못한 사람 ${h.failed_personas}명은 제외했습니다.</p>` : ''}${done ? `<p class="rv-muted">평가 AI가 목표를 마쳤다고 본 사람: ${done} / ${total}명</p>` : ''}${tips.length ? `<details class="hv-row"><summary><strong>수정 제안</strong><span class="hv-count">${tips.length}건</span></summary><ul class="hv-evidence">${tips.map(([t, n]) => `<li>${esc(t)}${n > 1 ? ` <small>(${n}명)</small>` : ''}</li>`).join('')}</ul></details>` : ''}</section>`;
}

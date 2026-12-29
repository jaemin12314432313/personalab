import type { Study } from '../studio/model';
import { controlName, viewName, reviewScreens } from './ReviewScreens';
import './screen-funnel.css';
import './product-funnel.css';

type Progress = { signup:boolean; attempt?:number; detail?:number; confirmed?:number; abandon?:number };

export function productFunnel(study: Study, screens: ReturnType<typeof reviewScreens>) {
  const stats = productStats(study,screens);
  return stats ? productSection(productLayout(stats)) : '';
}

export function compareProductFunnels(before: Study, after: Study) {
  const [a,b] = [before,after].map((study,i)=>{
    const review = study.runMeta?.review;
    const revision = study.workflow?.revision;
    const label = (i ? '이후' : '이전') + (revision ? ' · '+revision+'차' : '');
    return {label, stats:productStats(study,review ? reviewScreens(study,review) : undefined)};
  });
  const stats = a.stats || b.stats;
  if (!stats) return '';
  function value(label:string, metric?:Metric) {
    return `<div role="group" aria-label="${label}"><strong>${metric ? percent(metric.count,metric.total) : '—'}</strong>
      <small>${!metric ? '기록 없음' : metric.total ? metric.base+' '+metric.total+'명 중 '+metric.count+'명' : metric.base+' 없음'}</small></div>`;
  }
  const cards = stats.metrics.map(({label,loss},i)=>{
    const prev = a.stats?.metrics[i], next = b.stats?.metrics[i];
    const delta = prev?.total && next?.total
      ? Number((100*(next.count/next.total-prev.count/prev.total)).toFixed(2)) : null;
    const change = delta === null ? '비교 불가' : (delta>0?'+':'')+delta+'%';
    return `<article class="pf-metric${loss?' pf-loss':''}">
      <header><h4>${label}</h4><b class="${delta ? 'pf-change' : ''}" aria-label="이전 대비 ${change}">${change.replace('%','<span>%</span>')}</b></header>
      <div class="pf-values">${value(a.label,prev)}<span aria-hidden="true">→</span>${value(b.label,next)}</div>
    </article>`;
  }).join('');
  const missing = !a.stats ? a.label : !b.stats ? b.label : '';
  return productSection(`${missing ? `<p>${missing} 회차는 집계할 수 있는 기록이 없습니다.</p>` : ''}
    <div class="pf-metrics">${cards}</div>`, `<div class="pf-rounds">${a.label}<span>→</span><b>${b.label}</b></div>`);
}

type Metric = {label:string; count:number; total:number; base:string; loss?:boolean};
const percent = (n:number, total:number) => total ? Number((100*n/total).toFixed(2))+'%' : '—';

function productStats(study: Study, screens?: ReturnType<typeof reviewScreens>) {
  const logs = study.evidence ?? [];
  if (!logs.some(e => /마켓로그|MarketLog/i.test(e.screen.label) || e.screen.url?.includes('role=merchant'))) return;
  const people = new Map<number, Progress>();
  for (const item of logs) {
    const { persona_id, screen, action, turn } = item;
    const p: Progress = people.get(persona_id) ?? { signup:false };
    people.set(persona_id, p);
    if (!p.signup && (screens?.byScreen.get(screen.id)?.label === '회원가입 완료' ||
      viewName(screen) === '회원가입 완료')) p.signup = true;
    if (action.status === 'failed') continue;
    if (action.action === 'click') {
      const name = controlName(item) || action.target || '';
      if (name === '사진 불러오기') p.attempt = Math.min(p.attempt ?? turn, turn);
      if (name.endsWith('상품 상세')) p.detail = Math.max(p.detail ?? turn, turn);
    }
    if (action.action === 'explored' && /품질/.test(action.reason ?? '') && /확인/.test(action.reason ?? ''))
      p.confirmed = Math.max(p.confirmed ?? turn, turn);
    if (action.action === 'abandon') p.abandon = Math.max(p.abandon ?? turn, turn);
  }
  const all = [...people.values()];
  const attempts = all.filter(p => p.attempt != null);
  if (!attempts.length && !logs.some(e => e.screen.url?.includes('role=merchant'))) return;
  const success = all.filter(p => p.attempt != null && p.detail != null && p.confirmed != null
    && p.attempt < p.detail && p.detail < p.confirmed).length;
  const exits = all.filter(p => p.abandon != null);
  const dropped = exits.filter(p => p.attempt != null && p.abandon! > p.attempt).length;
  const metrics:Metric[] = [
    {label:'목표 행동 완료율', count:success, total:all.length, base:'참여자'},
    {label:'가입 완료율', count:all.filter(p=>p.signup).length, total:all.length, base:'참여자'},
    {label:'진입 후 성공률', count:success, total:attempts.length, base:'진입자'},
    {label:'자발적 이탈률', count:exits.length, total:all.length, base:'참여자', loss:true},
    {label:'진입 후 이탈률', count:dropped, total:attempts.length, base:'진입자', loss:true},
    {label:'진입 후 이탈 비중', count:dropped, total:exits.length, base:'이탈자', loss:true},
  ];
  return {metrics,success,participants:all.length,entries:attempts.length};
}

function productLayout({metrics,success,participants,entries}: NonNullable<ReturnType<typeof productStats>>) {
  function bar(label:string, count:number, total:number, base:string, loss=false) {
    const rate = percent(count,total);
    return `<div class="pf-row${loss ? ' pf-loss' : ''}" tabindex="0" role="img"
      aria-label="${label} ${rate}, ${base} ${total}명 중 ${count}명">
      <span>${label}</span>
      <div class="pf-track" style="--pf-rate:${total ? rate : '0%'}">
        <div class="pf-bar" style="width:${total ? rate : '0%'}"></div>
        <b>${rate}</b>
        <div class="sf-tip" aria-hidden="true">
          <strong>${label} · ${rate}</strong><br>${base} ${total}명 중 ${count}명
        </div>
      </div>
    </div>`;
  }
  return `<div class="sf-layout">
      <div class="sf-summary">
        <div>목표 행동 완료율</div><strong>${percent(success,participants)}</strong>
        <div>전체 참여 <b>${participants}명</b></div><div>핵심 단계 진입 <b>${entries}명</b></div><div>목표 성공 <b>${success}명</b></div>
      </div>
      <div class="sf-chart"><div class="pf-plot">
          ${metrics.map(m=>bar(m.label,m.count,m.total,m.base,m.loss)).join('')}
        <div class="pf-axis" aria-hidden="true"><div>${[0,20,40,60,80,100].map(n=>`<span>${n}%</span>`).join('')}</div></div>
      </div></div>
    </div>`;
}

function productSection(layout: string, rounds = '') {
  return `<section class="product-funnel" aria-label="목표 성공과 이탈">
    <div class="sf-top"><h3>목표 성공과 이탈</h3>
      ${rounds || '<div class="pf-legend"><span>성공·전환</span><span>이탈</span></div>'}
    </div>
    ${layout}
    <details><summary>집계 기준 보기</summary>
      <p>이번 테스트의 핵심 단계는 상품 등록이에요. ‘사진 불러오기’를 누르면 이 단계에 진입한 것으로 봐요. 이후 상품 상세를 열고 탐색 완료 발언에 ‘품질’과 ‘확인’이 모두 있으면 목표 성공으로 추정해요.</p>
      <p>진입 후 이탈률은 핵심 단계에 진입한 사람 중 몇 명이 이탈했는지, 진입 후 이탈 비중은 전체 이탈자 중 몇 명이 핵심 단계 진입 후 이탈했는지 보여줘요. 기준 인원이 없으면 —로 표시해요.</p>
    </details></section>`;
}

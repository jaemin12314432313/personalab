import type { Study } from '../studio/model';
import { controlName, viewName, reviewScreens } from './ReviewScreens';
import './screen-funnel.css';
import './product-funnel.css';

type Progress = { signup:boolean; attempt?:number; detail?:number; confirmed?:number; abandon?:number };

export function productFunnel(study: Study, screens: ReturnType<typeof reviewScreens>) {
  const layout = productLayout(study,screens);
  return layout ? productSection(layout) : '';
}

export function compareProductFunnels(before: Study, after: Study) {
  const rounds = [before,after].map((study,i)=>{
    const review = study.runMeta?.review;
    const revision = study.workflow?.revision;
    const label = (i ? '이후' : '이전') + (revision ? ' · '+revision+'차' : '');
    const layout = productLayout(study,review ? reviewScreens(study,review) : undefined,label);
    return {label,layout};
  });
  if (!rounds.some(r=>r.layout)) return '';
  return productSection(rounds.map(({label,layout})=>layout ||
    `<div class="sf-layout"><div class="sf-summary"><h4>${label}</h4></div><p>과업을 집계할 수 있는 기록이 없습니다.</p></div>`
  ).join(''));
}

function productLayout(study: Study, screens?: ReturnType<typeof reviewScreens>, label = '') {
  const logs = study.evidence ?? [];
  if (!logs.some(e => /마켓로그|MarketLog/i.test(e.screen.label) || e.screen.url?.includes('role=merchant'))) return '';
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
  if (!attempts.length && !logs.some(e => e.screen.url?.includes('role=merchant'))) return '';
  const success = all.filter(p => p.attempt != null && p.detail != null && p.confirmed != null
    && p.attempt < p.detail && p.detail < p.confirmed).length;
  const exits = all.filter(p => p.abandon != null);
  const dropped = exits.filter(p => p.attempt != null && p.abandon! > p.attempt).length;
  const percent = (n:number, total:number) => total ? Number((100*n/total).toFixed(2))+'%' : '—';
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
      <div class="sf-summary">${label ? `<h4>${label}</h4>` : ''}
        <div>목표 행동 완료율</div><strong>${percent(success,all.length)}</strong>
        <div>전체 참여 <b>${all.length}명</b></div><div>핵심 단계 진입 <b>${attempts.length}명</b></div><div>목표 성공 <b>${success}명</b></div>
      </div>
      <div class="sf-chart"><div class="pf-plot">
          ${bar('목표 행동 완료율', success, all.length, '참여자')}
          ${bar('가입 완료율', all.filter(p => p.signup).length, all.length, '참여자')}
          ${bar('진입 후 성공률', success, attempts.length, '진입자')}
          ${bar('자발적 이탈률', exits.length, all.length, '참여자', true)}
          ${bar('진입 후 이탈률', dropped, attempts.length, '진입자', true)}
          ${bar('진입 후 이탈 비중', dropped, exits.length, '이탈자', true)}
        <div class="pf-axis" aria-hidden="true"><div>${[0,20,40,60,80,100].map(n=>`<span>${n}%</span>`).join('')}</div></div>
      </div></div>
    </div>`;
}

function productSection(layout: string) {
  return `<section class="product-funnel" aria-label="목표 성공과 이탈">
    <div class="sf-top"><h3>목표 성공과 이탈</h3>
      <div class="pf-legend"><span>성공·전환</span><span>이탈</span></div>
    </div>
    ${layout}
    <details><summary>집계 기준 보기</summary>
      <p>이번 테스트의 핵심 단계는 상품 등록이에요. ‘사진 불러오기’를 누르면 이 단계에 진입한 것으로 봐요. 이후 상품 상세를 열고 탐색 완료 발언에 ‘품질’과 ‘확인’이 모두 있으면 목표 성공으로 추정해요.</p>
      <p>진입 후 이탈률은 핵심 단계에 진입한 사람 중 몇 명이 이탈했는지, 진입 후 이탈 비중은 전체 이탈자 중 몇 명이 핵심 단계 진입 후 이탈했는지 보여줘요. 기준 인원이 없으면 —로 표시해요.</p>
    </details></section>`;
}

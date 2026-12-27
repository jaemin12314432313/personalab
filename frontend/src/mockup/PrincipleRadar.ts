import type { Study, UXReview } from '../studio/model';
import './principle-radar.css';

const axes = ['과제 적합성','정보 명확성','예측 가능성','학습 용이성','사용자 통제성','오류 대응성','사용자 참여와 신뢰'];

// Seven clockwise spokes in a 200 × 200 coordinate system.
function point(index:number, radius:number) {
  const angle = 2*Math.PI*index/axes.length;
  return [100+radius*Math.sin(angle),100-radius*Math.cos(angle)];
}

const explanation = '바깥쪽일수록 해당 원칙에서 불편을 경험한 참여자 비율이 높아요. 한 사람은 원칙마다 한 번만 세요.';

export function comparePrincipleRadars(before:Study, after:Study) {
  const cards = [before,after].map((study,i)=>{
    const revision = study.workflow?.revision;
    const label = (i ? '이후' : '이전') + (revision ? ' · '+revision+'차' : '');
    const review = study.runMeta?.review;
    return (review && principleRadar(review,label)) ||
      `<section class="hr-card"><div class="hr-heading"><h3>${label}</h3></div>
        <p>이 회차에 표시할 휴리스틱 평가 결과가 없습니다.</p></section>`;
  });
  return `<section class="cmp-radars" aria-label="휴리스틱 지표">
    <h2>휴리스틱 지표 · 사용성 원칙별 불편 경험률</h2>
    <p>${explanation}</p>
    <div class="hr-rounds">${cards.join('')}</div>
  </section>`;
}

export function principleRadar(review:UXReview, round = '') {
  const total = review.metrics.participants;
  if (!total || !['ready','partial'].includes(review.evaluation)) return '';
  const rows = axes.map((name,i)=>{
    const key = '5.'+(i+1);
    const issues = review.issues.filter(issue=>issue.principle===key);
    const people = new Set(issues.flatMap(issue=>issue.evidence.map(e=>e.persona_id)));
    const rate = 100*people.size/total;
    return {name,key,count:people.size,issues:issues.length,rate,xy:point(i,rate)};
  });
  if (!rows.every(row=>review.principles?.[row.key])) return '';
  const partial = review.evaluation==='partial' || review.audit==='partial' || review.audit==='failed';
  const rings = [100,80,60,40,20].map(radius=>
    `<polygon points="${rows.map((_,i)=>point(i,radius).join(',')).join(' ')}"/>`).join('');
  const spokes = rows.map((_,i)=>{
    const [x,y]=point(i,100);
    return `<line x1="100" y1="100" x2="${x}" y2="${y}"/>`;
  }).join('');
  const labels = rows.map((row,i)=>{
    const [x,y]=point(i,50);
    const pct=Number(row.rate.toFixed(1))+'%';
    const detail=`참여자 ${total}명 중 ${row.count}명 · 개선 후보 ${row.issues}건`;
    return `<div class="hr-axis hr-axis-${i}" style="--x:${x-50}%;--y:${y-50}%">
      <button type="button" aria-label="${row.name} 불편 경험률 ${pct}, ${detail}">${row.name}<strong>${pct}</strong></button>
      <div class="hr-info" aria-hidden="true"><b>${row.name} · ${pct}</b>${detail}</div>
    </div>`;
  }).join('');
  const title = round || '사용성 원칙별 불편 경험률';
  return `<section class="hr-card" aria-label="${title}">
    <div class="hr-heading"><h3>${title}</h3><span>참여자 ${total}명</span></div>
    ${round ? '' : `<p>${explanation}</p>`}
    <div class="hr-plot">
      <svg viewBox="-3 -3 206 206" aria-hidden="true">
        <g class="hr-rings">${rings}</g>
        <polygon class="hr-area" points="${rows.map(r=>r.xy.join(',')).join(' ')}"/>
        <g class="hr-spokes">${spokes}</g>
        ${rows.map(({xy:[x,y]})=>`<circle cx="${x}" cy="${y}" r="2.5"/>`).join('')}
      </svg>
      ${labels}
    </div>
    <div class="hr-scale">중심 0% · 한 칸 20%p · 바깥선 100%</div>
    ${partial?'<p class="hr-warning">일부 평가 또는 검증이 완료되지 않아 확인된 결과만 표시해요.</p>':''}
  </section>`;
}

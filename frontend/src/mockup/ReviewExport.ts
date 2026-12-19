import type { Study } from '../studio/model';
import { compareIssue, comparisons, controlName } from './ReviewScreens';
import { reactions, reactionSplit } from './ReviewReactions';
import {highlights, linkedFindings} from './ReviewOverview';
import {goalFlow} from './ReportModel';
import { getDecision } from './ReportDecision';

// Markdown과 인쇄에 같은 진단, 인용, 검증 조건을 남긴다.
export function reviewLines(study:Study){
  const review=study.runMeta?.review;
  if(!review)return [];
  const m=review.metrics;
  const feedback=reactions(study,review);
  const {top,strength,quote,continued,members}=highlights(study,review,feedback);
  const journeys=linkedFindings(study,review,feedback);
  const goal=m.reached>0||(study.workflow?.scope.exploration!=='site'&&goalFlow(study))||(!study.workflow&&!!study.goal);
  return ['## UX 진단과 개선안',`- 분석 버전 ${review.rev} · 평가 ${review.evaluation} · 개선 ${review.improvement}`,
    ...(review.journey_counts?.total?[`- 흐름 평가 ${review.journey_counts.checked??0}/${review.journey_counts.total}명 · 재시도 후 복구 ${review.journey_counts.recovered??0}명`]:[]),
    ...(review.synthesis==='failed'?['- 추가 해석 실패 · 확인된 관찰과 집계만 표시합니다.']:[]),
    ...(review.insights||[]).flatMap(i=>[
      `### ${({strength:'유지할 점',segment:'집단별 차이',comparison:'이전 회차 비교'})[i.kind]} · ${i.title}`,
      `- ${i.evidence}`,...(i.suggestion?[`- AI 제안 · ${i.suggestion}`]:[]),
      ...(i.kind==='segment'?['- 해당 화면 분석 인원 기준입니다. 집단 차이의 원인은 검증이 필요합니다.']:[]),
      ...(i.comparable?['- 이번에 관찰되지 않은 문제도 재확인이 필요합니다.']:[]),
    ]),
    ...(top?[`- ${top.issue.priority} · ${top.issue.title} · ${top.issue.affected}/${feedback.screens.scope(top.issue).exposed}명`,
      ...(members.size===top.issue.affected&&top.issue.support==='reaction'?[`- 첫 언급 이후에도 행동한 페르소나 ${continued.length}/${members.size}명`]:[])]:[]),
    ...(strength&&quote?[`- 긍정 반응 · ${strength.v.label} · ${strength.good}/${strength.v.analyzed.size}명 · ${quote.name} “${quote.note}”`]:[]),
    feedback.rows.length?`- 불편만 ${feedback.friction-feedback.both}명 · 긍정과 불편 모두 ${feedback.both}명 · 긍정만 ${feedback.good-feedback.both}명${m.reached?` · 목표 도달자 ${m.reached}명 중 불편 언급 ${feedback.reached}명`:''}`:'- 저장된 불편·긍정 반응 없음',
    `- ${goal?'목표 도달 '+m.reached+'명':'전반 탐색 · 완료 지점 없음'} · 자발적 이탈 ${m.abandoned}명 · 시스템 종료 ${m.stopped}명 · 종료 기록 없음 ${m.missing}명`,
    `- 클릭 ${m.clicks}회 · 입력 ${m.fills}회 · 스크롤 ${m.scrolls}회 · 연속 행동 ${m.repeated}회 · 필수 체크 누락 후 이동 ${m.unchecked_transitions}회`,
    'ISO 9241-11과 ISO 9241-110을 참고한 자체 분석입니다. 목표 도달은 필수 조건 충족 여부와 별도로 집계합니다.',
    ...(review.journey_evaluation&&review.journey_evaluation!=='skipped'?['','## 페르소나별 탐색 흐름',
      `- 흐름 평가 ${review.journey_evaluation}`,...journeys.map(j=>
        `- ${study.results.find(p=>p.id===j.persona_id)?.persona_id} · ${j.turn} → ${j.later_turn}번째 행동 · ${j.polarity==='good'?'긍정':'불편'} · ${j.interpretation}${j.guideline?' · '+j.guideline.citation+' “'+j.guideline.excerpt+'”':''}`)]:[]),
    '', '## 화면별 탐색 현황',
    ...feedback.screens.visits.map(v=>{
      const [issue,both,good,none]=reactionSplit(feedback,v);
      const split=v.analyzed.size?`불편만 ${issue}명 · 둘 다 ${both}명 · 긍정만 ${good}명 · 언급 없음 ${none}명`:'반응 기록 없음';
      return `- ${v.label} · 방문 ${v.visitors.size}명 · 분석 ${v.analyzed.size}명 · ${split} · 실행 오류 ${v.failures.size}명`;
    }),
    ...[...feedback.screens.failed.values()].map(e=>`- 실행 오류 · ${study.results.find(r=>r.id===e.persona_id)?.persona_id||e.persona_id} · ${e.turn+1}번째 행동 · ${controlName(e)} · ${e.action.error||'오류 상세 없음'}`),
    '', '## 발견한 문제와 개선안',
    ...review.issues.flatMap(f=>{
      const scope=feedback.screens.scope(f);
      const ref=f.fix?.reference, guide=f.guideline;
      const same=guide&&ref&&guide.id===ref.id&&guide.excerpt===ref.excerpt;
      return ['',`### ${f.priority} · ${f.area?f.area+' · ':''}${scope.label} · ${f.title}`,
        `- ISO 9241-110 ${f.principle} ${review.principles[f.principle]} · ${f.basis} · ${f.affected}/${scope.exposed}명 · ${getDecision(study,f.page,f.key)}`,
        ...comparisons.filter(d=>['age','digital_skills','learning_ease','privacy_concern'].includes(d.key)).flatMap(dim=>{
          const groups=compareIssue(study,scope,dim.key);
          return groups.length ? [`- ${dim.label}별 관련 인원 / 분석 인원 · ${groups.map(g=>`${g.label} ${g.affected}/${g.total}명`).join(' · ')}`] : [];
        }),
        ...f.evidence.map(e=>`- ${study.results.find(r=>r.id===e.persona_id)?.persona_id??e.persona_id} · ${e.turn}턴 · ${e.action} ${e.target} · ${e.note}`),
        ...(guide?[`- 기준 대조 · ${f.guideline_note}`,`- 평가 근거 · ${guide.citation} “${guide.excerpt}” ${guide.url||''}`]:[]),
        `- 원인 가설 · ${f.hypothesis}`,
        ...(f.related_context?[`- 함께 관찰된 문제 · ${f.related_context}`]:[]),
        ...(f.fix?[`- 수정 제안 · ${f.fix.change}`,
          ...(f.fix.steps||[]).map(step=>`- 변경 방법 · ${step}`),
          ...(ref&&f.fix.reference_action?[`- 지침 적용 범위 · ${f.fix.reference_action}`]:[]),
          same?'- 수정 근거 · 평가와 동일':ref?`- 수정 근거 · ${ref.citation} “${ref.excerpt}” ${ref.url||''}`:'- AI 자체 제안 · 직접 인용 없음',`- 재테스트 · ${f.fix.retest}`]:[])];
    }),
    ...(feedback.rows.length?['','## 페르소나가 남긴 말',...feedback.rows.map(o=>
      `- ${o.name}${o.reached?' · 목표 도달':''} · ${o.label} · ${o.dimension} · ${o.polarity==='issue'?'불편':'긍정'} · ${o.note}`)]:[])];
}

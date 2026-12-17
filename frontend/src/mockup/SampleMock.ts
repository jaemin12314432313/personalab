// 체험용 샘플 사이트(모아북)로 돌린 실행은 규칙 기반이라 대부분 "한도 종료"로 끝나 리포트가 비어 보인다.
// 그래서 샘플 사이트에 한해, 화면 구성을 확인할 수 있게 직접 만든 예시 결과를 입혀 보여 준다.
// 실제 실행 결과가 아니며 리포트에는 "직접 만든 데이터" 표시(reportSource='ui-mock')가 붙는다.
import type { Act, Observation, Result, Study } from '../studio/model';
import { SAMPLE_SITE } from './sampleSite';
import { outcome } from './ReportModel';

type Step = { match: RegExp; click: string; reason: string; reaction?: Observation };
const start:Step={match:/홈|읽은 책/,click:'무료로 시작하기',reason:'무료라서 한번 써 보려고요.'};
const browse:Step={match:/홈|읽은 책/,click:'책 둘러보기',reason:'먼저 어떤 책이 있는지 보고 싶었어요.'};
const signup:Step={match:/시작하기/,click:'가입 완료하기',reason:'두 칸만 채우면 되니까 가입할게요.'};
const books:Step={match:/둘러보기/,click:'자세히 보기',reason:'책 소개부터 보려고요.'};
const plans:Step={match:/느리게|작은 습관/,click:'요금 안내 보기',reason:'무료로 몇 권까지 쓸 수 있는지 보려고요.'};
const join:Step={match:/요금/,click:'가입 화면으로 이동',reason:'일단 무료로 써 볼게요.'};
const goal={match:/환영/,kind:'goal'} as const;
const ROUTES: { steps: Step[]; end: { match: RegExp; kind: 'drop' | 'goal'; code?: string; reason?: string } }[] = [
  {steps:[start],end:{match:/시작하기/,kind:'drop',code:'PRIVACY',reason:'이메일이랑 닉네임을 어디에 쓰는지 몰라서 여기까지만 할래요.'}},
  {steps:[browse,books,plans,{...join,reaction:{dimension:'이해',polarity:'issue',severity:'minor',note:'월 3,900원이면 책 추천이 어떻게 달라지는지 잘 모르겠어요.'}},signup],end:goal},
  {steps:[start,{...signup,reaction:{dimension:'신뢰',polarity:'issue',severity:'moderate',note:'가입은 했는데 닉네임이 다른 사람한테도 보이는 건지 신경 쓰여요.'}}],end:goal},
  {steps:[browse,{...books,reaction:{dimension:'길찾기',polarity:'issue',severity:'minor',note:'기록하려는데 목록에는 ‘자세히 보기’만 있어서 일단 눌렀어요.'}},plans,{...join,reaction:{dimension:'이해',polarity:'good',note:'무료로 월 5권까지라고 적혀 있어서 바로 골랐어요.'}},signup],end:goal},
  {steps:[{...start,reaction:{dimension:'시각',polarity:'good',note:'‘무료로 시작하기’ 버튼이 커서 바로 눈에 들어왔어요.'}},{...signup,reaction:{dimension:'입력·피드백',polarity:'good',note:'이메일과 닉네임 두 칸뿐이라 금방 끝났어요.'}}],end:goal},
];

export const isSampleStudy = (study: Pick<Study, 'product'>) => study.product?.name === SAMPLE_SITE.name;

export function sampleMockResults(results: Result[], screens: Study['screens']): Result[] {
  const find = (re: RegExp) => screens.find(s => re.test(s.label))?.id;
  let n = 0;
  return results.map(r => {
    if (!r.act) return r;
    const route = ROUTES[n++ % ROUTES.length];
    const path: string[] = [], events: Act['events'] = [];
    route.steps.forEach((step, i) => { const id = find(step.match); if (!id) return; path.push(id); events.push({ turn: i + 1, screen: id, action: 'click', target: step.click, reason: step.reason, observations:step.reaction?[step.reaction]:[] }); });
    const last = find(route.end.match);
    if (!path.length || !last) return r;
    path.push(last);
    if (route.end.kind === 'drop') {
      events.push({ turn: events.length + 1, screen: last, action: 'abandon', target: null, reason: route.end.reason, drop_reason: route.end.code, observations:[{dimension:'신뢰',polarity:'issue',severity:'blocking',note:route.end.reason!}] });
      return { ...r, act: { path, events, end: { result: 'drop', screen: last, drop_reason: route.end.code } } };
    }
    return { ...r, act: { path, events, end: { result: 'complete', screen: last } } };
  });
}

/** 샘플 사이트 실행이고 사용자 중단 기록이 하나도 없을 때만 예시 결과를 입힌다. */
export function withSampleMock(study: Study, results: Result[]): { results: Result[]; mocked: boolean } {
  // 규칙 기반 탐색(AI 없음)으로 돌린 기록일 때만 입힌다. LLM으로 돌린 진짜 결과는 이탈이 없어도 절대 덮지 않는다.
  const ruleRun = results.some(r => r.act?.events.some(e => (e.reason || '').startsWith('규칙 기반 탐색')));
  if (!isSampleStudy(study) || !ruleRun || results.some(r => r.act && outcome(r) === 'drop')) return { results, mocked: false };
  const mocked = sampleMockResults(results, study.screens);
  return { results: mocked, mocked: mocked.some((r, i) => r !== results[i]) };
}

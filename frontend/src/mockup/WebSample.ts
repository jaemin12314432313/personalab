import { DEMO } from '../studio/model';
import type { ReviewIssue, Screen, Study } from '../studio/model';
import { demoStudy } from './DemoData';
import { sampleMockResults } from './SampleMock';
import { SAMPLE_SITE } from './sampleSite';
import { defaultScope } from './WorkflowView';
import capture from './web-sample-capture.json';
// 실제 분석과 구분되는 읽기 전용 예시. 인원과 턴은 가상 경로에서 직접 계산한다.
function exampleReview(study:Study){
  const exposure = Object.fromEntries(study.screens.map(s=>[s.id,study.results.filter(r=>r.act?.path.includes(s.id)).length]));
  const issues: ReviewIssue[]=[];
  for(const [page,principle,kind,title,hypothesis,change,retest] of [
    ['signup','5.7','privacy','이메일 용도·닉네임 공개 범위 불명확',
      '개인정보가 어디에 쓰일지 걱정했을 수 있어요.',
      '입력칸 아래에 이메일 용도와 닉네임 공개 범위를 적어 주세요.',
      '입력 전에 두 항목의 용도를 찾는지 확인하세요.'],
    ['plans','5.1','trust','유료 요금제의 추천 기능 설명 부족',
      '‘추천 책 목록’만으로는 혜택을 짐작하기 어려울 수 있어요.',
      '플러스 카드에 추천 책 목록 예시를 한 줄 넣어 주세요.',
      '요금제를 고를 때 추천 기능을 설명할 수 있는지 확인하세요.'],
    ['books','5.2','label','책 목록에서 기록 시작점 찾기 어려움',
      '책을 눌러야 기록할 수 있다는 단서가 부족했을 수 있어요.',
      '책 제목 아래에 ‘상세 화면에서 기록하기’를 표시하세요.',
      '목록에서 책을 골라 독서 기록을 시작하는지 확인하세요.']
  ]){
    const evidence=study.results.flatMap(r=>r.act?.events.filter(e=>e.screen===page&&e.observations?.some(o=>o.polarity==='issue'))
      .map(e=>({persona_id:r.id,screen:page,turn:e.turn,action:e.action,target:e.target||'',note:e.observations?.find(o=>o.polarity==='issue')?.note||''}))||[]).sort((a,b)=>Number(a.action==='abandon')-Number(b.action==='abandon'));
    if(!evidence.length)continue;
    const reference=page==='signup'?{id:'KRDS-0581',source:'krds',authority:'행정안전부 KRDS',
      title:'개인 식별 정보 입력',citation:'KRDS 2025.08 · 개인 식별 정보 입력 (p.754)',page:754,url:'https://www.krds.go.kr',
      excerpt:'사용자에게 개인 식별 정보의 입력을 요청하기 전에 해당 정보를 반드시 수집해야 하는지 다시 한 번 점검하고 사용자에게 입력이 필요한 이유를 명확하게 설명하는 것이 좋다.'}
      :page==='books'?{id:'KRDS-0318',source:'krds',authority:'행정안전부 KRDS',
      title:'링크 레이블',citation:'KRDS 2025.08 · 링크 (p.503)',page:503,url:'https://www.krds.go.kr',
      excerpt:'링크 레이블은 연결된 목적지 정보를 예측할 수 있는 내용으로 제공한다.'}:null;
    issues.push({key:kind,page,principle,kind,label:study.screens.find(s=>s.id===page)!.label,title,hypothesis,
      priority:evidence.length>1?'우선 수정':'개선 권장',basis:'가상 페르소나의 불편 언급',affected:new Set(evidence.map(e=>e.persona_id)).size,
      guideline:reference,guideline_note:page==='signup'?'이메일 입력 전에 수집 이유를 알기 어려워요.':
        page==='books'?'‘자세히 보기’만으로는 다음 화면에서 할 일을 알기 어려워요.':'',
      exposed:exposure[page],evidence,fix:{change,retest,reference}});
  }
  const mentions=(polarity:'issue'|'good')=>study.results.filter(r=>r.act?.events.some(e=>e.observations?.some(o=>o.polarity===polarity)));
  const n=study.results.length;
  const reached=study.results.filter(r=>r.act?.end.result==='complete').length;
  study.runMeta={engine:'llm',review:{rev:'가상 예시',evaluation:'ready',improvement:'ready',exposure,issues,
    page_labels:Object.fromEntries(study.screens.map(s=>[s.id,s.label])),
    abandoned_by_page:Object.fromEntries(study.screens.map(s=>[s.id,study.results.filter(r=>{
      const last=r.act?.events.at(-1);
      return last?.action==='abandon'&&last.screen===s.id;
    }).length])),
    principles:{'5.1':'과제 적합성','5.2':'정보 명확성','5.3':'예측 가능성','5.4':'학습 용이성','5.5':'사용자 통제성','5.6':'오류 대응성','5.7':'사용자 참여와 신뢰'},
    metrics:{participants:n,reached,abandoned:n-reached,stopped:0,missing:0,
      clicks:study.results.flatMap(r=>r.act?.events||[]).filter(e=>e.action==='click').length,
      fills:0,scrolls:0,repeated:0,unchecked_transitions:0,positive_people:mentions('good').length,friction_people:mentions('issue').length,
      reached_with_friction:mentions('issue').filter(r=>r.act?.end.result==='complete').length}}};
}

/** 데스크톱 웹 결과 화면을 둘러보는 읽기 전용 UI 예시. */
export function webSampleStudy(): Study {
  const study = demoStudy(DEMO.personas.map(person => person.id));
  const screens: Screen[] = [
    { id:'home', label:'홈', description:'독서 기록 서비스 소개와 시작하기, 책 둘러보기 링크가 있는 웹 메인 화면', elements:[{text:'무료로 시작하기',to:'signup'},{text:'책 둘러보기',to:'books'}] },
    { id:'books', label:'책 둘러보기', description:'인기 책 목록을 살펴보는 웹 화면', elements:[{text:'자세히 보기',to:'book'}] },
    { id:'book', label:'작은 습관의 힘', description:'선택한 책 소개와 이용 안내를 확인하는 화면', elements:[{text:'요금 안내 보기',to:'plans'}] },
    { id:'plans', label:'요금 안내', description:'무료와 유료 기능을 비교하는 화면', elements:[{text:'가입 화면으로 이동',to:'signup'}] },
    { id:'signup', label:'시작하기', description:'이메일과 닉네임을 입력하는 가입 화면', elements:[{text:'가입 완료하기',to:'welcome'}] },
    { id:'welcome', label:'환영', description:'가입 완료 후 다음 행동을 안내하는 화면', elements:[] },
  ];
  study.id='web-ui-sample'; study.name='모아북 · 웹 UI 예시'; study.product={name:SAMPLE_SITE.name,description:SAMPLE_SITE.description,features:['독서 기록','책 탐색','요금 안내'],price:''};
  study.screens=screens; study.task='책을 둘러보고 가입 흐름을 확인하세요'; study.goal='welcome';
  study.results=sampleMockResults(study.results,screens); study.reportSource='ui-mock';
  exampleReview(study);
  study.workflow={study_id:0,root_study_id:0,revision:1,source:{kind:'html',title:'모아북 · 데스크톱 웹 예시',preview:capture},scope:{...defaultScope(),viewport:'desktop',product_kind:'web'}};
  let evId = 1;
  study.evidence = study.results.flatMap(result => {
    const events = result.act?.events || [];
    return events.map((ev, idx) => {
      const scr = screens.find(s => s.id === ev.screen) || screens[0];
      const elems = scr.elements.map((element,i)=>({...element,id:'item-'+i}));
      const targetEl = elems.find(e=>e.text===ev.target);
      return {
        id: evId++,
        persona_id: result.id,
        turn: idx,
        screen: { ...scr, viewport: { width: 1200, height: 680 }, elements: elems },
        image: '/review-sample/'+scr.id+'.png',
        action: { action: ev.action, target: targetEl?.id, reason: ev.reason || '예시 화면에서 선택했습니다.' },
      };
    });
  });
  return study;
}

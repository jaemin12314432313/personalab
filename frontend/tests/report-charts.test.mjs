import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {JSDOM} from 'jsdom';

async function withReport(callback){
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  const dom=new JSDOM('<main id="a"></main><main id="b"></main>',{url:'http://localhost/#sample',pretendToBeVisual:true});
  const originals=new Map();
  for(const[name,value]of Object.entries({window:dom.window,document:dom.window.document,CSS:{escape:s=>s}})){originals.set(name,Object.getOwnPropertyDescriptor(globalThis,name));Object.defineProperty(globalThis,name,{value,writable:true,configurable:true});}
  let views=[];
  try {
    const {mockReportStudy}=await server.ssrLoadModule('/src/mockup/ReportFixture.ts');
    const {mountReport}=await server.ssrLoadModule('/src/mockup/ReportView.ts');
    const model=await server.ssrLoadModule('/src/mockup/ReportModel.ts');
    const charts=await server.ssrLoadModule("/src/mockup/ReportCharts.ts");
    const {DEMO}=await server.ssrLoadModule('/src/studio/model.ts');
    await callback({dom,charts,fixture:mockReportStudy,model,DEMO,mount:(id,study,options)=>{const view=mountReport(dom.window.document.getElementById(id),study,options);views.push(view);return view;}});
  } finally {views.forEach(v=>v.dispose());dom.window.close();await server.close();for(const[k,v]of originals){if(v)Object.defineProperty(globalThis,k,v);else delete globalThis[k];}}
}
test('charts retain the evidence tables after removing the extra metric cards',async()=>withReport(async({fixture,model,charts})=>{
  const s=fixture(),a=model.analyzeReport(s),html=charts.chartsMarkup(s,a);
  assert.ok(html.includes('<h2>상세 리포트</h2>'));
  assert.ok(!html.includes('>METRICS<'));
  const table = html.slice(html.indexOf('<summary>표로 보기</summary>'));
  assert.ok(table.includes('사람별 경로') && table.includes('직업군') && table.includes('대학생') && table.includes('대학원생'));
  assert.ok(html.includes('횟수까지 살펴봄')&&html.includes('표로 보기'));
  for (const metric of ['행동 수 중앙값', '가장 길게 간 행동 수', '문제로 기록된 관찰', '잘 된 점으로 기록된 관찰']) {
    assert.equal(html.includes(metric), false);
  }
}));
test('charts stay empty without records and never fabricate groups',async()=>withReport(async({fixture,model,charts})=>{
  const s=fixture();s.results=s.results.map(r=>({...r,act:null}));
  assert.equal(charts.chartsMarkup(s,model.analyzeReport(s)),'');
}));
test('report overview mounts the chart section',async()=>withReport(async({fixture,mount,dom})=>{
  mount('a',fixture(),{compact:true});
  assert.ok(dom.window.document.querySelector('#a .rc-wrap'),'개요에 지표 영역이 있어야 한다');
  const evaluation = dom.window.document.querySelector('#a .rc-heuristic');
  assert.equal(evaluation.querySelector('.rc-flag'), null);
  const help = evaluation.querySelector('button');
  const tooltip = evaluation.querySelector('[role="tooltip"]');
  assert.equal(help.getAttribute('aria-describedby'), tooltip.id);
  assert.match(tooltip.textContent, /정해진 기준으로 점검/);
  const distributions = [...evaluation.querySelectorAll('dd')].map(bar => bar.getAttribute('aria-label'));
  assert.deepEqual(distributions, ['좋음 4명', '보통 4명', '좋음 4명', '좋음 1명 · 보통 3명', '좋음 1명 · 보통 2명 · 나쁨 1명', '좋음 3명 · 보통 1명', '나쁨 4명', '보통 1명 · 나쁨 3명']);
  const headings = [...dom.window.document.querySelectorAll('#a .rc-card h3')].map(heading => heading.textContent);
  assert.deepEqual(headings, ['이탈 현황', '버튼 클릭과 개선 제안', '휴리스틱 평가', '그룹별 관찰 차이', '화면별 발견과 근거', '다음 수정 제안']);
  const outcomes = dom.window.document.querySelector('#a .rc-outcomes');
  assert.match(outcomes.querySelector('.rc-outcome-rates').textContent, /완주율2\/6명 33%/);
  assert.match(outcomes.querySelector('.rc-outcome-rates').textContent, /이탈률2\/4명 50%/);
  assert.match(outcomes.querySelector('.rc-outcome-legend').textContent, /횟수 제한 1명/);
  assert.equal(outcomes.querySelectorAll('.rc-outcome-detail').length, 3);
  assert.match(outcomes.querySelector('.rc-outcome-routes').textContent, /2명 40%/);
}));
test('error-only runs show errors separately and leave the dropout rate unknown',async()=>withReport(async({fixture,mount,dom})=>{
  const study = fixture();
  study.results = study.results.map(result => ({...result, act:null}));
  study.runMeta = {engine:'rule', failed_personas:2};
  study.evidence = [{
    id:1, persona_id:study.results[0].id, turn:0, screen:study.screens[0], image:'', action:{status:'failed'},
  }];
  mount('a',study,{compact:true});
  const card = dom.window.document.querySelector('#a .rc-outcomes');
  const legend = card.querySelector('.rc-outcome-legend').textContent;
  assert.match(legend, /실행 오류 2명/);
  assert.match(legend, /결과 없음 4명/);
  assert.match(legend, /자발적 이탈 0명/);
  assert.match(card.querySelector('.rc-outcome-rates').textContent, /이탈률—/);
  assert.match(card.querySelector('.rc-outcome-detail-body').textContent, /오류 1명은 종료 화면 정보가 없어요/);
}));
test('button suggestions use shared destinations and observed click paths', async()=>withReport(async({fixture,mount,dom})=>{
  const study = fixture();
  study.workflow = undefined;
  study.screens = [
    {id:'A',label:'홈',description:'',elements:[{text:'상세',to:'B'},{text:'다른 상세',to:'B'},{text:'보기',to:'B'},{text:'보기',to:'C'}]},
    {id:'B',label:'상세 화면',description:'',elements:[{text:'완료',to:'C'}]},
    {id:'C',label:'목표 화면',description:'',elements:[]},
  ];
  const path = ['A', 'B', 'C'];
  study.results = study.results.slice(0, 2).map((record,index) => ({
    ...record,
    act: {
      path,
      end: {result:'complete',screen:'C'},
      events: [{turn:1,screen:'A',action:'click',target:index ? '보기' : '상세',to:'B'},{turn:2,screen:'B',action:'click',target:'완료',to:'C'}],
    },
  }));
  mount('a',study,{compact:true});
  const card = dom.window.document.querySelector('#a .rc-button-actions');
  assert.match(card.querySelector('.t-stop').textContent, /‘상세’ 1회 · ‘다른 상세’ 0회/);
  assert.match(card.querySelector('.t-sys').textContent, /‘보기’에 목적지 표시/);
  assert.match(card.querySelector('.t-go').textContent, /2명이 같은 2단계 경로로 도착/);
  assert.match(card.querySelector('details').textContent, /총 4회/);
  assert.match(card.querySelector('details li').textContent, /2명 클릭 · 2명 방문/);
  const report=dom.window.document.getElementById('a');
  assert.match(report.querySelector('.rc-finding-groups table').textContent, /‘보기’ 클릭/);
  assert.match(report.querySelector('.rc-finding-groups table').textContent, /1\/1명/);
  assert.match(report.querySelector('.rc-finding-groups table').textContent, /0\/1명/);
  assert.match(report.querySelector('.rc-finding-screens').textContent, /‘보기’ · 1회 클릭/);
  assert.match(report.querySelector('.rc-finding-next').textContent, /‘보기’에 목적지가 드러나는 이름/);
  assert.match(report.querySelector('.rc-finding-next').textContent, /확인된 근거/);
  assert.match(report.querySelector('.rc-finding-next').textContent, /수정 방법/);
  assert.match(report.querySelector('.rc-finding-next').textContent, /다음 회차에서 확인/);
}));
test('first-click advice uses only recorded destination addresses in its baseline',async()=>withReport(async({fixture,mount,dom})=>{
  const study = fixture();
  const goal = 'https://example.com/goal', other = 'https://example.com/other';
  study.workflow = {source:{kind:'web'},scope:{exploration:'journey',goal_url:goal}};
  study.screens = [
    {id:'start',label:'시작',description:'',elements:[{text:'자세히 보기',href:goal},{text:'자세히 보기',href:other}]},
    {id:'goal',label:'목표',description:'',elements:[]},
    {id:'other',label:'다른 화면',description:'',elements:[]},
  ];
  study.results = study.results.slice(0, 3).map((record, index) => {
    const to = ['goal', 'other', null][index];
    return {...record, act:{path:to ? ['start', to] : ['start'],
      end:{result:index ? 'drop' : 'complete',screen:to ?? 'start',drop_reason:index ? 'MAX_TURNS' : null},
      events:[{turn:1,screen:'start',action:'click',target:'자세히 보기',to}],
    }};
  });
  study.personas = study.personas.slice(0, 3);
  study.evidence = study.screens.map((screen, index) => ({
    id:index + 1, persona_id:study.results[0].id, turn:index,
    screen:{...screen,url:['https://example.com/',goal,other][index]},image:'',action:{},
  }));
  mount('a',study,{compact:true});
  const next = dom.window.document.querySelector('#a .rc-finding-next');
  assert.match(next.textContent, /\[게시물 제목\] 보기/);
  assert.match(next.textContent, /이번 회차 첫 클릭 직후 목표에 도달한 인원 1\/2명/);
  assert.match(next.textContent, /첫 클릭의 도착 주소가 저장된 인원 기준/);
}));

import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {JSDOM} from 'jsdom';

test('overview radar counts each participant once per principle and omits unavailable evaluations', async () => {
  const vite = await createServer({server:{middlewareMode:true,hmr:false,ws:false},appType:'custom'});
  try {
    const {webSampleStudy} = await vite.ssrLoadModule('/src/mockup/WebSample.ts');
    const {reviewPanel} = await vite.ssrLoadModule('/src/mockup/ReviewPanel.ts');
    const {principleRadar} = await vite.ssrLoadModule('/src/mockup/PrincipleRadar.ts');
    const study = webSampleStudy();
    const review = study.runMeta.review;
    review.evaluation = 'ready';
    review.principles = Object.fromEntries(Array.from({length:7},(_,i)=>['5.'+(i+1),'원칙']));
    const dom = JSDOM.fragment(reviewPanel(study,review,'overview'));
    assert.ok(dom.querySelector('[data-rd-part="overview"] > .hr-card:last-child'));
    const issue = (principle,...ids)=>({principle,evidence:ids.map(persona_id=>({persona_id}))});
    review.metrics.participants = 4;
    review.issues = [issue('5.2',1,1),issue('5.2',1,2),issue('5.7',2)];
    const card = JSDOM.fragment(principleRadar(review));
    assert.deepEqual([...card.querySelectorAll('.hr-axis strong')].map(el=>el.textContent),
      ['0%','50%','0%','0%','0%','0%','25%']);
    assert.match(card.querySelector('.hr-axis-1 .hr-info').textContent,/4명 중 2명 · 개선 후보 2건/);
    assert.equal(principleRadar({...review,evaluation:'failed'}),'');
    assert.equal(principleRadar({...review,metrics:{participants:0}}),'');
  } finally { await vite.close(); }
});

test('counts distinct visitors by screen name and separates errors from voluntary exits',async()=>{
  const vite=await createServer({server:{middlewareMode:true,hmr:false,ws:false},appType:'custom'});
  try {
    const {screenFunnel}=await vite.ssrLoadModule('/src/mockup/ScreenFunnel.ts');
    const {reviewScreens}=await vite.ssrLoadModule('/src/mockup/ReviewScreens.ts');
    const visits = [10,10,9,9,9,9,9,9,9,7,7].flatMap((count,i)=>
      Array.from({length:count},(_,persona_id)=>({persona_id,screen:{id:String(i+1)},action:{action:'click'}})));
    const report = JSDOM.fragment(screenFunnel({screens:[],results:[],evidence:visits},{byScreen:new Map()}));
    assert.deepEqual([...report.querySelectorAll('.sf-decline')].map(bar=>
      bar.closest('.sf-column').querySelector('small').textContent),['3','10']);
    const evidence=[
      [1,'a','click'],[1,'b','abandon'],[2,'b','click'],[3,'a','click','failed'],[2,'c','explored'],
    ].map(([persona_id,id,action,status])=>({persona_id,screen:{id},action:{action,status}}));
    const study={screens:[],evidence,results:[{id:1,act:{path:['a','b'],events:[{screen:'b',action:'abandon'}],end:{result:'drop',screen:'b'}}}]};
    const review={issues:[],page_by_screen:{a:'one',b:'two',c:'three'},page_labels:{one:'가입',two:'가입',three:'<완료>'}};
    const dom=JSDOM.fragment(screenFunnel(study,reviewScreens(study,review)));
    assert.equal(dom.querySelector('table'),null);
    const bars=Array.from(dom.querySelectorAll('.sf-column'),bar=>bar.getAttribute('aria-label'));
    assert.deepEqual(bars,[
      '가입 · 순방문 3명 · 도달률 100.0% · 자발적 이탈 1명 · 이탈률 33.3% · 실행 오류 1명',
      '<완료> · 순방문 1명 · 도달률 33.3% · 자발적 이탈 0명 · 이탈률 0.0% · 실행 오류 0명',
    ]);
    assert.equal(screenFunnel({results:[]},{byScreen:new Map()}),'');
    // A fourth visitor starts on another screen. MAX(cnt) stays 3.
    evidence.push({persona_id:4,screen:{id:'c'},action:{action:'explored'}});
    const chart=JSDOM.fragment(screenFunnel(study,reviewScreens(study,review)));
    assert.equal(chart.querySelector('.sf-summary strong').textContent,'25.0%');
    assert.deepEqual([...chart.querySelectorAll('.sf-decline span:first-child')].map(n=>n.textContent),['66.7%']);
    assert.deepEqual(Array.from(chart.querySelectorAll('.sf-bar span'),s=>s.textContent),
      ['100.0%','33.3%','66.7%','0.0%']);
    const {compareScreenFunnels}=await vite.ssrLoadModule('/src/mockup/ScreenFunnel.ts');
    const before={...study,runMeta:{review},workflow:{revision:1}};
    const after={...before,workflow:{revision:2},results:[],evidence:evidence.slice(0,1)};
    const comparison=JSDOM.fragment(compareScreenFunnels(before,after));
    const rounds=[...comparison.querySelectorAll('.sf-layout')];
    assert.deepEqual(rounds.map(r=>r.querySelector('h4').textContent),['이전 · 1차','이후 · 2차']);
    assert.equal(comparison.querySelectorAll('.sf-switch').length,1);
    for (const r of rounds) assert.deepEqual([...r.querySelectorAll('.sf-name')].map(n=>n.textContent),['1가입','2<완료>']);
    assert.deepEqual([...comparison.querySelectorAll('.sf-bar span')].map(n=>n.textContent),
      ['100.0%','33.3%','66.7%','0.0%','100.0%','0.0%']);
    assert.equal(rounds[1].querySelector('.sf-empty .sf-track').textContent,'방문 기록 없음');
    assert.deepEqual(rounds.map(r=>r.querySelectorAll('.sf-decline').length),[1,0]);
    assert.doesNotMatch(compareScreenFunnels(before,{...after,evidence:[]}),/NaN/);
  } finally { await vite.close(); }
});

test('the report overview shows one interactive screen funnel directly below the metrics', async () => {
  const vite = await createServer({server:{middlewareMode:true,hmr:false,ws:false},appType:'custom'});
  try {
    const {webSampleStudy} = await vite.ssrLoadModule('/src/mockup/WebSample.ts');
    const {reviewPanel} = await vite.ssrLoadModule('/src/mockup/ReviewPanel.ts');
    const study = webSampleStudy();
    const {comparisonMarkup}=await vite.ssrLoadModule('/src/mockup/WorkflowView.ts');
    assert.ok(JSDOM.fragment(comparisonMarkup(study,study)).querySelector('.cmp-funnel .sf-bars'));
    const dom = JSDOM.fragment(reviewPanel(study, study.runMeta.review, 'overview'));
    const overview = dom.querySelector('[data-rd-part="overview"]');
    assert.equal(overview.querySelectorAll('.screen-funnel').length, 1);
    const chart = overview.querySelector('.ds-stats + .screen-funnel');
    assert.ok(chart);
    assert.ok(chart.querySelector('.sf-bar'));
    const toggle = chart.querySelector('input[role="switch"]');
    assert.equal(toggle.checked, false);
    toggle.click();
    assert.equal(toggle.checked, true);
    const log = (persona_id, turn, action, text='', reason='') => ({
      persona_id, turn, action:{action, target:'button', reason},
      screen:{id:'shared',label:'MarketLog',description:turn===1?'가입이 완료되었습니다!':'',
        elements:[{id:'button',text}]}
    });
    study.evidence = [
      log(1,1,'click','사진 불러오기'),log(1,2,'click','사진 불러오기'),
      log(1,3,'click','사과 상품 상세'),log(1,4,'explored','','품질 확인'),
      log(2,1,'click','사진 불러오기'),log(2,2,'abandon'),log(3,0,'abandon')
    ];
    const rates = () => Array.from(JSDOM.fragment(reviewPanel(study, study.runMeta.review, 'overview'))
      .querySelectorAll('.ds-stats + .screen-funnel + .product-funnel .pf-track b'), el=>el.textContent);
    const rows = JSDOM.fragment(reviewPanel(study, study.runMeta.review, 'overview')).querySelectorAll('.pf-row');
    assert.deepEqual(Array.from(rows, row=>row.classList.contains('pf-loss')), [false,false,false,true,true,true]);
    assert.deepEqual(rates(),['33.33%','66.67%','50%','66.67%','50%','50%']);
    const before = {...study};
    study.evidence = study.evidence.filter(e=>e.persona_id===1);
    assert.deepEqual(rates(),['100%','100%','100%','0%','0%','—']);
    const compare = after => JSDOM.fragment(comparisonMarkup(before,after))
      .querySelector('.cmp-funnel + .product-funnel');
    const task = compare(study);
    assert.equal(task.querySelectorAll('details').length,1);
    assert.deepEqual([...task.querySelectorAll('.pf-metric')].map(card=>
      [...card.querySelectorAll('header b, strong')].map(n=>n.textContent)),[
      ['+66.67%','33.33%','100%'],['+33.33%','66.67%','100%'],['+50%','50%','100%'],
      ['-66.67%','66.67%','0%'],['-50%','50%','0%'],['비교 불가','50%','—']
    ]);
    assert.equal(task.querySelector('.pf-values small').textContent,'참여자 3명 중 1명');
    assert.equal(compare(before).querySelector('.pf-metric b').textContent,'0%');
    assert.match(compare({...study,evidence:[]}).textContent,/집계할 수 있는 기록이 없습니다/);
  } finally { await vite.close(); }
});

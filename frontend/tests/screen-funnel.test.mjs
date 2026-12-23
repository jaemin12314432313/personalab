import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {JSDOM} from 'jsdom';

test('counts distinct visitors by screen name and separates errors from voluntary exits',async()=>{
  const vite=await createServer({server:{middlewareMode:true,hmr:false,ws:false},appType:'custom'});
  try {
    const {screenFunnel}=await vite.ssrLoadModule('/src/mockup/ScreenFunnel.ts');
    const {reviewScreens}=await vite.ssrLoadModule('/src/mockup/ReviewScreens.ts');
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
    assert.deepEqual(Array.from(chart.querySelectorAll('.sf-bar span'),s=>s.textContent),
      ['100.0%','33.3%','66.7%','0.0%']);
  } finally { await vite.close(); }
});

test('the report overview ends with one interactive screen funnel', async () => {
  const vite = await createServer({server:{middlewareMode:true,hmr:false,ws:false},appType:'custom'});
  try {
    const {webSampleStudy} = await vite.ssrLoadModule('/src/mockup/WebSample.ts');
    const {reviewPanel} = await vite.ssrLoadModule('/src/mockup/ReviewPanel.ts');
    const study = webSampleStudy();
    const dom = JSDOM.fragment(reviewPanel(study, study.runMeta.review, 'overview'));
    const overview = dom.querySelector('[data-rd-part="overview"]');
    assert.equal(overview.querySelectorAll('.screen-funnel').length, 1);
    const chart = overview.lastElementChild;
    assert.ok(chart.querySelector('.sf-bar'));
    const toggle = chart.querySelector('input[role="switch"]');
    assert.equal(toggle.checked, false);
    toggle.click();
    assert.equal(toggle.checked, true);
  } finally { await vite.close(); }
});

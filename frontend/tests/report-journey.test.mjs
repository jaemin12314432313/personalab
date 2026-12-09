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
    const journey=await server.ssrLoadModule("/src/mockup/ReportJourney.ts");
    const {DEMO}=await server.ssrLoadModule('/src/studio/model.ts');
    await callback({dom,journey,fixture:mockReportStudy,model,DEMO,mount:(id,study,options)=>{const view=mountReport(dom.window.document.getElementById(id),study,options);views.push(view);return view;}});
  } finally {views.forEach(v=>v.dispose());dom.window.close();await server.close();for(const[k,v]of originals){if(v)Object.defineProperty(globalThis,k,v);else delete globalThis[k];}}
}
test('journey heatmap retains participant counts and unvisited screens',async()=>withReport(async({fixture,model,journey})=>{
  const study=fixture(), analysis=model.analyzeReport(study), {heatmap}=journey.journeyMarkup(study,analysis);
  const rows=(heatmap.match(/class="rc-hm-row"/g)||[]).length;
  const cols=Number(/--cols:(\d+)/.exec(heatmap)[1]);
  assert.equal(rows,analysis.records.length);
  assert.equal((heatmap.match(/class="rc-hm-cell /g)||[]).length,rows*cols);
  assert.ok(heatmap.includes('is-none'));
  assert.ok(heatmap.includes(journey.pidOf(study,analysis.records[0])));
}));
test('a decision on a finding is saved, shown in the list, and restored on the next mount',async()=>withReport(async({fixture,mount,dom})=>{
  const doc=dom.window.document,study=fixture();
  mount('a',study,{compact:true});
  const btn=doc.querySelector('#a [data-rv-decide="수정 예정"]');
  assert.ok(btn,'결정 버튼이 있어야 한다');
  assert.equal(btn.getAttribute('aria-checked'),'false');
  btn.click();
  assert.equal(doc.querySelector('#a [data-rv-decide="수정 예정"]').getAttribute('aria-checked'),'true');
  assert.ok(doc.querySelector('#a .rp-row .rp-dec')?.textContent.includes('수정 예정'));
  mount('b',study,{compact:true});         // 새로 열어도 남아 있다
  assert.equal(doc.querySelector('#b [data-rv-decide="수정 예정"]').getAttribute('aria-checked'),'true');
  doc.querySelector('#b [data-rv-decide="검토 전"]').click();   // 되돌리면 표시가 사라진다
  assert.equal(doc.querySelector('#b .rp-row .rp-dec'),null);
}));

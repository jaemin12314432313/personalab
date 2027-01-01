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
    const exporter=await server.ssrLoadModule('/src/mockup/ReportExport.ts');
    const printer=await server.ssrLoadModule('/src/mockup/ReportPrint.ts');
    const workflow=await server.ssrLoadModule('/src/mockup/WorkflowView.ts');
    const {DEMO}=await server.ssrLoadModule('/src/studio/model.ts');
    const {webSampleStudy}=await server.ssrLoadModule('/src/mockup/WebSample.ts');
    const analysis={
      ...await server.ssrLoadModule('/src/mockup/ReportAnalysis.ts'),
      ...await server.ssrLoadModule('/src/mockup/ElementAnalysis.ts')
    };
    const {reactions}=await server.ssrLoadModule('/src/mockup/ReviewReactions.ts');
    const {reviewSummary}=await server.ssrLoadModule('/src/mockup/ReviewPanel.ts');
    await callback({reviewSummary,analysis,reactions,dom,workflow,webSampleStudy,fixture:mockReportStudy,model,exporter,printer,DEMO,mount:(id,study,options)=>{const view=mountReport(dom.window.document.getElementById(id),study,options);views.push(view);return view;}});
  } finally {views.forEach(v=>v.dispose());dom.window.close();await server.close();for(const[k,v]of originals){if(v)Object.defineProperty(globalThis,k,v);else delete globalThis[k];}}
}
test('linked issue list includes all findings, filters shared areas, and keeps quotes and fixes together',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),review=s.runMeta.review;
  const sample=review.issues[0];
  review.issues=Array.from({length:21},(_,i)=>({...sample,key:String(i),area:i<8?'UI':i===8?'UI·UX':'UX',
    title:'후보 '+i,priority:i<3?'우선 수정':'개선 권장',fix:{change:'<script>'+i+'</script>'}}));
  const view=mount('a',s,{compact:true});
  view.showTab('issues');
  const list=()=>root.querySelectorAll('.pl-issues .record');
  assert.equal(list().length,21);
  list()[20].click();
  assert.equal(root.querySelector('.summary h3').textContent,'후보 20');
  assert.equal(root.querySelector('.suggestion p').textContent,'<script>20</script>');
  assert.equal(root.querySelector('.pl-issues script'),null);
  root.querySelector('[data-issue-step="-1"]').click();
  assert.equal(root.querySelector('.record[aria-current=true]').dataset.issue,'19');
  assert.equal(root.querySelector('.sync').getAttribute('aria-checked'),'false');
  root.querySelector('.sync').click();
  assert.equal(root.querySelector('.sync').getAttribute('aria-checked'),'true');
  view.showTab('overview');
  view.showTab('issues');
  assert.equal(root.querySelector('.sync').getAttribute('aria-checked'),'false');
  for(const [key,count] of [[1,9],[2,13],[3,3],[0,21]]){
    root.querySelector(`[data-filter="${key}"]`).click();
    assert.equal(list().length,count);
  }
  review.issues=[];view.update(s);
  assert.equal(list().length,0);
  assert.match(root.querySelector('.pl-issues').textContent,/0건/);
}));

test('issue detail separates evidence, proposal and acceptance criteria and supports previous runs',()=>withReport(async({webSampleStudy,dom,mount,printer,exporter})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const [item,older]=s.runMeta.review.issues;
  const steps=['상단에 이전 단계 이름 표시','<script>안내 문구</script>'];
  item.affected=1;
  item.fix={change:'이동 방법 안내',steps,retest:'같은 과제에서 이전 단계로 돌아간다.',
    reference:{citation:'테스트 자료',excerpt:'근거 문구',url:'javascript:alert(1)'}};
  older.guideline=null;
  older.fix={change:'예전 개선안',retest:'다시 시도'};
  mount('a',s,{compact:true}).showTab('issues');
  const pick=q=>root.querySelector('.pl-issues '+q);
  assert.equal(root.querySelector('[data-report-source]'),null);
  assert.equal(pick('.tabletop span:nth-child(2)').textContent,'발견한 문제');
  assert.equal(pick('.register').textContent.includes(item.fix.change),false);
  assert.equal(pick('.plan .retest strong').textContent,'수정 후 확인할 점');
  assert.equal(pick('.plan .reason span').textContent,item.hypothesis);
  assert.equal(pick('.standard span').textContent,s.runMeta.review.principles[item.principle]);
  assert.ok(pick('.suggestion').textContent.includes(item.fix.change));
  assert.deepEqual([...root.querySelectorAll('.plan .suggestion li')].map(x=>x.textContent),steps);
  assert.equal(pick('.plan .retest span').textContent,item.fix.retest);
  assert.equal(pick('.location em').textContent,'추가 확인 필요');
  assert.ok(pick('.citation').textContent.includes('테스트 자료'));
  assert.equal(pick('.citation').querySelector('a'),null);
  assert.equal(pick('.citation a[href^="javascript:"]'),null);
  assert.equal(pick('.plan script'),null);
  assert.ok(exporter.reportMarkdown(s).includes(steps[0]));
  assert.ok(printer.printableReport(s).includes('&lt;script&gt;안내 문구&lt;/script&gt;'));
  pick('[data-issue="1"]').click();
  assert.equal(pick('.suggestion p').textContent,older.fix.change);
  assert.equal(pick('.plan .retest span').textContent,older.fix.retest);
  assert.equal(pick('.citation'),null);
}));

test('persona rows pair observations with the recorded outcome and interview',()=>withReport(async({webSampleStudy,dom,mount,reactions})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),r=s.runMeta.review;
  const ref=r.issues[0].evidence[0];
  r.issues[0].evidence.push({...ref});
  const view=mount('a',s,{compact:true}),f=reactions(s,r);
  view.showTab('records');
  assert.equal(root.querySelectorAll('.matrix .entry').length,s.personas.length);
  const v=f.screens.byScreen.get(ref.screen);
  const name=s.results.find(p=>p.id===ref.persona_id).persona_id;
  const row=[...root.querySelectorAll('.matrix .entry')].find(el=>el.querySelector('.who b').textContent===name);
  assert.equal(row.cells.length,5);
  assert.ok(row.querySelector('.negative li'));
  for(const [cls,tone] of [['negative','issue'],['positive','good']]){
    const list=row.querySelectorAll('.'+cls+' li');
    const observed=f.rows.filter(o=>o.id===ref.persona_id&&o.polarity===tone);
    assert.equal(list.length,observed.length?1:0);
    for(const item of list)assert.ok(observed.some(o=>o.note===item.title));
    assert.equal(new Set([...list].map(el=>el.title)).size,list.length);
  }
  assert.ok(row.querySelector('.ending').textContent);
  assert.equal(root.querySelector('[data-rv-tab=coverage]'),null);
  assert.equal(root.querySelector('.pl-records [data-rv-record],[data-report-source]'),null);
  assert.equal(row.querySelector('[data-profile-id]').dataset.profileId,String(ref.persona_id));
  assert.equal(row.querySelector('[data-ar-chat]').dataset.arChat,String(ref.persona_id));
  openRecordAppendix(root,ref.persona_id);
  assert.equal(root.querySelector('.dt-people .dt-on button').dataset.dtPerson,String(ref.persona_id));
  root.querySelector('[data-report-source]').click();
  assert.ok(root.querySelector('.matrix'));
  view.showTab('screens');
  assert.equal(root.querySelector('.ar-flow'),null);
  const other=root.querySelectorAll('[data-screen]')[1];
  other.click();
  assert.equal(root.querySelector('.selected').dataset.screen,'1');
}));

test('representative reactions use linked summaries and fall back to a repeated issue and a useful action',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),review=s.runMeta.review;
  const actor=s.results.find(r=>r.act?.events.length>=3);
  const [one,two,three]=actor.act.events;
  for(const e of actor.act.events)e.observations=[];
  const issue={polarity:'issue',dimension:'입력',severity:'moderate',element:'검색',note:'검색 입력이 어려워요'};
  const good={polarity:'good',dimension:'길찾기',element:'목록',note:'목록 버튼을 찾기 쉬워요'};
  one.action='click';one.target='목록';
  one.observations=[issue,good];
  two.screen=one.screen;two.action='click';
  two.observations=[{...issue,note:'검색 입력이 또 어려워요'}];
  three.observations=[{...issue,element:'메뉴',note:'혼란'},{...good,element:'홈',note:'쉬움'}];
  review.journeys=[];review.issues=[];review.excluded_observations=[];
  const view=mount('a',s,{compact:true});view.showTab('records');
  const cell=cls=>root.querySelector(`[data-profile-id="${actor.id}"]`).closest('tr').querySelector('.'+cls+' li');
  assert.equal(cell('negative').title,issue.note);
  assert.equal(cell('positive').title,good.note);
  const link={persona_id:actor.id,turn:one.turn,later_turn:two.turn,observation_index:1,polarity:'good',summary:'목록 버튼이 눈에 잘 띔'};
  review.journeys=[{...link,later_turn:999,summary:'근거 없음'},link];
  view.update(s);
  assert.equal(cell('positive').title,good.note);
  assert.equal(cell('positive').querySelector('span').textContent,link.summary);
  root.querySelector('[data-reading=original]').click();
  assert.ok(cell('positive').textContent.includes(good.note));
  assert.ok(cell('positive').textContent.includes(one.turn+'번째 행동'));
  root.querySelector('[data-reading=summary]').click();
  assert.equal(cell('positive').querySelector('span').textContent,link.summary);
  assert.equal(root.querySelector('.matrix').textContent.includes('근거 없음'),false);
}));

test('personal feedback uses unique observations and omits excluded or missing reactions',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const actor=s.results.find(r=>r.act?.events.length);
  for(const event of actor.act.events)event.observations=[];
  const event=actor.act.events[0];
  const good={polarity:'good',dimension:'이해',note:'<script>명확해요</script>'};
  event.observations=[good,{...good},{...good,polarity:'issue',note:'제외된 원문'}];
  s.runMeta.review.excluded_observations=[`${actor.id}:${event.turn}:2`];
  mount('a',s,{compact:true}).showTab('records');
  const row=root.querySelector(`[data-profile-id="${actor.id}"]`).closest('tr');
  assert.equal(row.querySelector('.negative').textContent,'언급 없음');
  assert.equal(row.querySelectorAll('.positive li').length,1);
  assert.equal(row.querySelector('.positive li span').textContent,good.note);
  assert.equal(row.querySelector('script'),null);
}));

function openRecordAppendix(root,id){
  root.querySelector('[data-rv-tab="screens"]').click();
  const screens=root.querySelectorAll('.pl-screens [data-screen]').length;
  for(let i=0;i<screens;i++){
    root.querySelector(`.pl-screens [data-screen="${i}"]`).click();
    root.querySelector('[data-show-notes]')?.click();
    const link=root.querySelector(id?`.pl-screens [data-rv-record="${id}"]`:'.pl-screens [data-rv-record]');
    if(link){link.click();return;}
  }
  assert.fail('No linked observation');
}

test('chosen audience criteria open first and profile and direct interviews select the intended persona',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  s.workflow.scope.audience={filters:{regions:['서울'],jobs:[],age_min:null,age_max:null,digital:[],traits:{privacy_concern:[4]}}};
  s.personas.forEach(p=>{
    p.attributes.profile.region='서울';
    p.attributes.audience_traits={digital_skills:'충분',privacy_concern:4};
  });
  let sent=0;
  const report=mount('a',s,{compact:true,independentInterview:true,askInterview:async()=>{sent++;}});
  report.showTab('records');
  const visible=()=>[...root.querySelectorAll('[data-criterion]:not([hidden])')].map(x=>x.dataset.criterion);
  assert.deepEqual(visible(),['region','privacy_concern']);
  const toggle=root.querySelector('[data-toggle-criteria]');
  toggle.click();
  assert.deepEqual(visible(),['region','privacy_concern','age','digital_skills']);
  toggle.click();
  assert.deepEqual(visible(),['region','privacy_concern']);
  dom.window.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
  dom.window.HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new dom.window.Event('close'));};
  const [a,b]=s.results.filter(x=>x.act);
  const open=root.querySelector(`[data-profile-id="${b.id}"]`);
  open.click();
  const dialog=root.querySelector('dialog[open]');
  assert.equal(dialog.querySelector('strong').textContent,b.persona_id);
  assert.match(dialog.textContent,/서울특별시/);
  assert.match(dialog.querySelector('.profile-activity').textContent,/방문 화면.*행동 횟수/);
  assert.match(dialog.textContent,/개인정보 우려4점/);
  dialog.querySelector('[data-profile-close]').click();
  assert.equal(root.querySelector('dialog'),null);
  assert.equal(dom.window.document.activeElement,open);
  open.click();
  root.querySelector('dialog [data-ar-chat]').click();
  assert.equal(root.querySelector('[data-rv-select-person]').value,String(b.id));
  report.showTab('records');
  root.querySelector(`.matrix [data-ar-chat="${a.id}"]`).click();
  assert.equal(root.querySelector('[data-rv-select-person]').value,String(a.id));
  assert.equal(sent,0);
}));

test('age and digital skills compare recorded groups inline with matching denominators',()=>withReport(async({webSampleStudy,dom,mount,analysis,reactions})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),r=s.runMeta.review;
  s.personas.forEach((p,i)=>{
    p.attributes.profile.age=i%2?29:65;
    p.attributes.audience_traits={digital_skills:i%2?'낮음':'충분',learning_ease:i%2?'중간':'높음',online_transaction_familiarity:i%2?'낮음':'중간'};
  });
  r.issues[0].support='reaction';
  const f=reactions(s,r);
  mount('a',s,{compact:true}).showTab('records');
  const groups=root.querySelectorAll('.group-view tbody');
  assert.equal(groups.length,4);
  assert.equal(groups[2].hidden,true);
  assert.equal(groups[3].hidden,true);
  for(const [idx,key] of ['age','digital_skills','learning_ease','online_transaction_familiarity'].entries()){
    const data=analysis.analyzeGroups(s,r,f,key);
    const problems=data.rows.filter(x=>x.aligned&&x.reaction&&x.issue.affected>=2).sort((a,b)=>b.issue.affected-a.issue.affected).slice(0,3);
    assert.equal(groups[idx].rows.length,data.bands.length);
    data.bands.forEach((band,j)=>{
      const row=groups[idx].rows[j],cols=row.querySelectorAll('td');
      assert.equal(row.querySelector('th[scope=row]').textContent,band.label);
      assert.equal(cols[0].textContent,band.n+'명');
      assert.equal(cols[2].textContent,band.drop+'명');
      problems.forEach((problem,k)=>{
        const {count,n}=problem.cells[j];
        assert.equal(cols[k+3].textContent,n?`${count} / ${n}명`:'—');
        assert.equal(!!cols[k+3].querySelector('.bar'),n>=3);
      });
    });
  }
  assert.equal(root.querySelectorAll('.matrix td.positive').length,s.personas.length);
}));

test('screen comparison selects a screen and shows its own notes, filters and action evidence',()=>withReport(async({webSampleStudy,dom,mount,reactions,analysis})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),r=s.runMeta.review;
  const actor=s.results.find(x=>x.act?.events.some(e=>e.observations?.length));
  const event=actor.act.events.find(e=>e.observations?.length);
  for(const polarity of ['issue','issue','good'])event.observations.push({...event.observations[0],polarity,note:'<script>원문</script>'});
  const f=reactions(s,r),v=f.screens.byScreen.get(event.screen),index=f.screens.visits.indexOf(v);
  const notes=f.rows.filter(o=>o.page===v.id);
  mount('a',s,{compact:true}).showTab('screens');
  const pick=q=>root.querySelector(q);
  assert.equal(pick('[data-report-source]'),null);
  assert.equal(root.querySelectorAll('.comparison tbody tr').length,f.screens.visits.length);
  pick(`.comparison [data-open-screen="${index}"]`).click();
  assert.equal(pick('.selected').dataset.screen,String(index));
  const cells=pick('.comparison .current').cells;
  const parts=[0,1,2,3].map(i=>Number(cells[4].querySelector('.part-'+i)?.textContent||0));
  const counts=f.byPage.get(v.id);
  assert.equal(parts[0]+parts[1],counts.friction);
  assert.equal(parts[1]+parts[2],counts.good);
  assert.ok(parts[1]>0);
  assert.equal(pick('.screen-positive b').textContent,counts.good+'명');
  assert.equal(pick('.screen-negative b').textContent,counts.friction+'명');
  assert.equal(pick('.compare-link'),null);
  assert.equal(pick('.chart .hd').textContent,'화면 요소사용 인원긍정 언급불편 언급');
  assert.equal(parts.reduce((sum,n)=>sum+n,0),v.analyzed.size);
  const {data:rows,reactions:measured}=analysis.controlStats(s,f,v);
  for(const [i,row] of rows.entries()){
    const fields=pick(`[data-control="${i}"]`).children;
    assert.equal(fields.length,4);
    assert.equal(fields[1].textContent,row.used.size+'명');
    assert.equal(fields[2].textContent,measured?row.positive.size+'명':'—');
    assert.equal(fields[3].textContent,measured?row.friction.size+'명':'—');
  }
  assert.equal(root.querySelectorAll('.quote').length,2);
  const map=pick('.friction-map table');
  assert.equal(map.tBodies[0].rows.length,f.screens.visits.length);
  const heatRow=map.tBodies[0].rows[index];
  for(const th of [...map.tHead.rows[0].cells].slice(2)){
    const people=new Set(notes.filter(o=>o.polarity==='issue'&&o.dimension===th.textContent).map(o=>o.id));
    assert.equal(heatRow.cells[th.cellIndex].textContent,String(people.size));
  }
  pick('[data-show-notes]').click();
  assert.equal(pick('.note-browser').hidden,false);
  assert.equal(pick('.note-list script'),null);
  for(const key of ['issue','good','all']){
    pick(`[data-note-filter="${key}"]`).click();
    assert.equal(root.querySelectorAll('[data-tone]:not([hidden])').length,notes.filter(o=>key==='all'||o.polarity===key).length);
  }
  pick('[data-show-notes]').click();
  assert.equal(pick('.note-browser').hidden,true);
  pick('[data-show-notes]').click();
  const link=pick('[data-tone]'),{rvRecord,rvRecordTurn}=link.dataset;
  link.click();
  assert.equal(pick('.dt-people .dt-on button').dataset.dtPerson,rvRecord);
  assert.equal(pick('.dt-turns .dt-on button').dataset.rvEvent,String(+rvRecordTurn-1));
}));

function openScreenAppendix(root){
  openRecordAppendix(root);
  root.querySelector('.vx-map [data-ri-screen]').click();
}

test('the sole report toolbar action opens the full PDF printout from any tab',()=>withReport(async({webSampleStudy,dom,mount,fixture})=>{
  const d=dom.window.document, s=webSampleStudy();
  d.title='PersonaLab';
  mount('a',s,{compact:true,independentInterview:true,onNext:()=>assert.fail('revision')});
  mount('b',fixture());
  assert.equal(d.querySelector('#a .rv-heading h1').textContent,'테스트 리포트');
  assert.match(d.querySelector('#a .rv-review-guide p').textContent,/화면별/);
  assert.equal(d.querySelectorAll('#a .ds-stats > *').length,5);
  assert.equal(d.querySelector('#a .ds-product strong').textContent,s.product.name);
  assert.equal(d.querySelectorAll('#a .ds-stats > button').length,4);
  for(const header of d.querySelectorAll('.rv-heading')){
    assert.equal(header.querySelectorAll('.rv-toolbar button,.rv-toolbar summary').length,1);
    assert.equal(header.querySelector('[data-rv-next],[data-rv-replay],.rv-export'),null);
    assert.match(header.querySelector('[data-rv-print]').textContent,/PDF 내보내기/);
  }
  const tab=d.querySelector('#a [data-rv-tab="records"]');
  tab.click();
  let printed;
  dom.window.print=()=>{printed=d.querySelector('#personalabPrintReport')?.textContent;};
  d.querySelector('#a [data-rv-print]').click();
  assert.match(printed,/문제 및 개선안/);
  assert.match(printed,/페르소나별 탐색 비교/);
  assert.doesNotMatch(printed,/부록/);
  assert.match(d.title,/UX 리포트/);
  dom.window.dispatchEvent(new dom.window.Event('afterprint'));
  assert.equal(d.title,'PersonaLab');
  assert.equal(d.querySelector('#personalabPrintReport'),null);
  assert.equal(d.querySelector('#a [data-rv-tab="records"]').getAttribute('aria-selected'),'true');
}));

test('review follows the cited turn and exports all issues safely without decision controls',()=>withReport(async({webSampleStudy,dom,mount,exporter,printer})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  r.issues[0].hypothesis='<script>throw "bad"</script>';
  mount('a',s,{compact:true,independentInterview:true});
  const root=dom.window.document.querySelector('#a');
  root.querySelector('[data-rv-tab="issues"]').click();
  assert.equal(root.querySelectorAll('.pl-issues .record').length,3);
  assert.equal(root.querySelector('script'),null);
  assert.ok(root.querySelector('.citation').textContent.includes('p.754'));
  assert.ok(root.querySelector('.citation').textContent.includes('수집 이유'));
  assert.equal(root.querySelectorAll('.citation p').length,1);

  assert.ok(exporter.reportMarkdown(s).includes('기준 대조'));
  assert.ok(printer.printableReport(s).includes('p.503'));
  assert.equal(root.querySelector('.rc-heuristic'),null);
  root.querySelector('[data-issue="1"]').click();
  assert.ok(root.querySelector('.device img').src.endsWith('/plans.png'));
  assert.equal(root.querySelector('.citation'),null);
  assert.equal(root.querySelector('.decision,.review-status,.pt-col,.pt-fix,.pl-verification'),null);
  root.querySelector('[data-issue="0"]').click();
  root.querySelector('[data-issue="1"]').click();
  root.querySelector('.by [data-rv-record]').click();

  assert.ok(root.querySelector('.rv-compact-quote').textContent.includes('3,900원'));
  assert.equal(exporter.reportPayload(s).review.issues.length,3);
  for(const f of r.issues){
    assert.ok(exporter.reportMarkdown(s).includes(f.fix.retest));
    assert.ok(printer.printableReport(s).includes(f.fix.retest));
  }
  assert.ok(!printer.printableReport(s).includes('<script>'));
}));

test('review tabs isolate evidence and keep the chosen capture without execution details',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy();
  s.runMeta.review.issues.forEach((f,i)=>{f.area=i?'UI':'UX';});
  mount('a',s,{compact:true,independentInterview:true});
  const root=dom.window.document.querySelector('#a');
  const active=()=>Array.from(root.querySelectorAll('[data-rd-part]:not([hidden])'),el=>el.dataset.rdPart);
  assert.deepEqual(active(),['overview']);
  assert.equal(root.querySelector('[data-rd-part="issues"]'),null);
  root.querySelector('[data-rd-key="issue-1"]').click();
  root.querySelector('[data-rd-detail]').click();
  assert.deepEqual(active(),['issues']);
  assert.equal(root.querySelector('.pl-issues [aria-current=true]').dataset.issue,'1');
  root.querySelector('[data-rd-back]').click();
  assert.equal(root.querySelector('.rd-proof').dataset.rdCurrent,'issue-1');
  assert.deepEqual([...root.querySelectorAll('[data-rv-tab]')].map(b=>b.textContent.trim()),
    ['종합 결과','문제 및 개선안','화면별 분석','페르소나별 분석']);
  root.querySelector('[data-rv-tab="screens"]').click();
  assert.deepEqual(active(),['screens']);
  for(const tab of ['overview','issues','screens','records']){
    root.querySelector(`[data-rv-tab="${tab}"]`).click();
    assert.deepEqual(active(),[tab]);
    assert.equal(root.querySelector('.rv-review-guide details, .ri-criteria, .rv-run-meta'),null);
    assert.doesNotMatch(root.querySelector('.rv-heading').textContent,/실행 정보/);
  }
  root.querySelector('[data-rv-tab="issues"]').click();
  assert.equal(root.querySelector('.ur-list,[data-report-source]'),null);
  assert.doesNotMatch(root.textContent,/개선 후보 분석표/);

}));

test('brief persona path opens the same interview with an unsent question',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),d=dom.window.document;
  const id=s.results.find(p=>p.act?.events.length>=2).id;
  let calls=0;
  mount('a',s,{compact:true,independentInterview:true,askInterview:async()=>{calls++;}});
  openRecordAppendix(d,id);
  d.querySelector('.ri-steps button').click();
  assert.equal(d.querySelector('.rv-selected-evidence h2').textContent,d.querySelector('.ri-steps button b').textContent);
  assert.equal(d.querySelectorAll('.rv-compact-quote blockquote').length,1);
  assert.equal(d.querySelector('.ri-steps button').getAttribute('aria-pressed'),'true');
  d.querySelector('[data-rv-interview]').click();
  assert.equal(d.querySelector('[data-rv-conversation-person]').dataset.rvConversationPerson,String(id));
  assert.match(d.querySelector('[data-rv-input]').value,/1번째 행동/);
  assert.equal(calls,0);
}));

test('review insights keep a partial warning, cite the right screen and expose selected features',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),d=dom.window.document,r=s.runMeta.review;
  r.journey_evaluation='partial';r.journey_counts={total:5,checked:4,retried:2,recovered:1};
  r.insights=[{kind:'strength',title:'가입 · 다음',page:'signup',evidence:'긍정 2명',suggestion:'안내 유지 <script>bad</script>'},
    {kind:'segment',title:r.issues[0].title,issue:r.issues[0].key,trait:'age',evidence:'기록 비교',suggestion:'재확인'},
    {kind:'comparison',title:'이전 회차',evidence:'미확인',comparable:false}];
  s.workflow.source.site_map??={pages:[]};
  s.workflow.source.site_map.feature_review={items:[{name:'검색',status:'screen'},{name:'찜',status:'unknown'}],selected:['검색']};
  mount('a',s,{compact:true,independentInterview:true});
  assert.equal(d.querySelectorAll('.ri-card').length,3);
  assert.equal(d.querySelector('.ri-card script'),null);
  assert.match(d.querySelector('.ri-status').textContent,/흐름 평가 일부/);
  assert.match(printer.printableReport(s),/흐름 평가 4\/5명/);
  d.querySelector('[data-ri-group]').click();
  assert.equal(d.querySelector('.rv-root').dataset.reportTab,'issues');
  assert.equal(d.querySelector('[data-rv-tab="coverage"]'),null);
  assert.doesNotMatch(printer.printableReport(s),/탐색 범위|발견한 페이지와 확인 범위/);
}));

test('the remaining detailed views link figures to the selected issue, screen, person and turn',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),d=dom.window.document;
  const pick=q=>d.querySelector(q);
  const review=s.runMeta.review;
  review.issues[1].fix.retest='<script>test</script>';
  mount('a',s,{compact:true,independentInterview:true});
  pick('[data-rv-tab="issues"]').click();
  assert.equal(d.querySelectorAll('.pl-issues .record').length,review.issues.length);
  pick('.record[data-issue="1"]').click();
  assert.equal(pick('.plan script'),null);
  assert.equal(pick('.record[aria-current=true]').dataset.issue,'1');
  assert.equal(pick('.record[aria-current=true] .review-status'),null);
  assert.equal(d.querySelectorAll('.pl-issues .tabletop span').length,3);

  openScreenAppendix(d);
  pick('.dt-grid tbody tr:last-child button').click();
  assert.equal(pick('.ur-visits [aria-pressed=true]').dataset.urScreen,pick('.dt-grid [aria-pressed=true]').dataset.urScreen);
  const cell=pick('.ur-visits')?.closest('.ur-panel').querySelector('[data-rv-record][data-rv-record-turn]'),{rvRecord,rvRecordTurn}=cell.dataset;
  cell.click();
  assert.equal(pick('.rv-root').dataset.reportTab,'records');
  assert.equal(pick('.dt-people .dt-on button').dataset.dtPerson,rvRecord);
  assert.equal(pick('.dt-turns .dt-on button').dataset.rvEvent,String(+rvRecordTurn-1));
  const other=pick('.dt-people tr:not(.dt-on) button');
  other.click();
  assert.equal(pick('.rv-person-records [aria-pressed=true]').dataset.rvRecord,other.dataset.dtPerson);
  pick('.dt-turns tr:last-child button').click();
  assert.equal(pick('.ri-steps [aria-pressed=true]').dataset.rvEvent,pick('.dt-turns [aria-pressed=true]').dataset.rvEvent);
  const html=printer.printableReport(s);
  for(const title of ['개선안과 재검증 조건','화면별 불편 항목','페르소나별 탐색 비교'])assert.ok(html.includes(title));
  assert.ok(!html.includes('<script>'));
}));

test('screen counts deduplicate mentions while persona counts preserve multiple observations',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),d=dom.window.document;
  const p=s.results.find(x=>x.act?.events.some(e=>e.observations.some(o=>o.polarity==='issue')));
  const event=p.act.events.find(e=>e.observations.some(o=>o.polarity==='issue'));
  const obs=event.observations.find(o=>o.polarity==='issue');
  event.observations.push({...obs},{...obs});
  s.runMeta.review.excluded_observations=[p.id+':'+event.turn+':'+(event.observations.length-1)];
  mount('a',s,{compact:true,independentInterview:true});
  openScreenAppendix(d);
  const col=[...d.querySelectorAll('.dt-grid thead th')].findIndex(x=>x.textContent===obs.dimension);
  const n=[...d.querySelectorAll('.dt-grid tbody tr')].reduce((total,row)=>total+Number(row.cells[col].textContent),0);
  const expected=s.results.filter(x=>x.act?.events.some(e=>e.observations.some(o=>o.dimension===obs.dimension&&o.polarity==='issue'))).length;
  assert.equal(n,expected);
  openRecordAppendix(d,p.id);
  const row=d.querySelector(`[data-dt-person="${p.id}"]`).closest('tr');
  assert.equal(row.querySelector('.dt-warn').textContent,'2건');
}));

test('review shows the suggested change even when the capture is missing',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy();
  for(const item of s.evidence) item.image='';
  mount('a',s,{compact:true});
  const root=dom.window.document.querySelector('#a');
  assert.equal(root.querySelector('.ri-criteria'),null);
  root.querySelector('[data-rv-tab="issues"]').click();
  assert.equal(root.querySelector('.device img'),null);
  root.querySelector('[data-issue="2"]').click();
  assert.equal(root.querySelector('.record[aria-current=true]').dataset.issue,'2');
  assert.equal(root.querySelector('.suggestion p').textContent,s.runMeta.review.issues[2].fix.change);
  assert.ok(root.querySelector('.by [data-rv-record]'));
  root.querySelector('[data-rv-tab="screens"]').click();
  assert.equal(root.querySelectorAll('.comparison tbody tr').length,6);
  const selected=[...root.querySelectorAll('.comparison tbody tr')].find(row=>row.cells[0].textContent.includes('책 둘러보기'));

  const count=k=>Number(selected.querySelector('.reaction-bar .part-'+k)?.textContent||0);
  assert.equal(count(0)+count(1),1);
  assert.ok(selected);
}));

test('filtered issues preserve the original reaction and turn',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),review=s.runMeta.review;
  review.view_grouping=true;
  review.issues.forEach((f,i)=>Object.assign(f,{area:i===1?'UI':'UX',support:'reaction'}));
  const ui=review.issues[1];
  const r=s.results.find(p=>p.id===ui.evidence[0].persona_id);
  const e=r.act.events.find(x=>x.turn===ui.evidence[0].turn);
  const note='두 번째 반응의 근거';
  e.observations=[{dimension:'이해',polarity:'issue',note:'다른 반응'},{dimension:'시각',polarity:'issue',note}];
  Object.assign(ui.evidence[0],{note,observation_index:1,dimension:'시각'});
  for(const p of s.personas)p.attributes.audience_traits={digital_skills:'충분',privacy_concern:4};
  mount('a',s,{compact:true});
  const root=dom.window.document.querySelector('#a');
  root.querySelector('[data-rv-tab="issues"]').click();
  root.querySelector('[data-filter="1"]').click();
  assert.equal(root.querySelectorAll('.record').length,1);
  assert.match(root.querySelector('.context blockquote').textContent,/두 번째 반응의 근거/);
  assert.equal(root.querySelector('.record').dataset.issue,'1');
  assert.equal(root.querySelector('.by button').dataset.rvRecord,String(r.id));
  assert.equal(root.querySelector('.by button').dataset.rvRecordTurn,String(e.turn));

}));

test('shows limits and repeated paths separately from a voluntary stop',()=>withReport(async({reviewSummary,webSampleStudy,dom,mount})=>{
  const s=webSampleStudy();
  s.runMeta.review.evaluation='partial';
  Object.assign(s.runMeta.review.metrics,{abandoned:1,stopped:2});
  s.results.forEach((r,i)=>{
    if(!r.act)return;
    r.act.end={result:i<3?'drop':'complete',screen:'plans',drop_reason:i===0?'MAX_TURNS':i<3?'NAVIGATION_LOST':null};
    if(i<3)r.act.events=[{turn:1,screen:'plans',action:i===2?'abandon':'click',target:null,reason:'확인'}];
  });
  mount('a',s,{compact:true});
  const root=dom.window.document.querySelector('#a');
  root.innerHTML=reviewSummary(s,s.runMeta.review);
  assert.match(root.querySelector('.ur-stats').textContent,/스스로 중단 1명 · 시스템 종료 2명 \(행동 한도 1명 · 경로 반복 1명\)/);
  assert.match(root.textContent,/AI 평가 일부/);
}));

test('reacting is independent of reaching the goal, dropping or repeating a note',()=>withReport(async({reviewSummary,webSampleStudy,dom,mount,exporter,printer})=>{
  const s=webSampleStudy();
  const events=s.results.find(r=>r.act.end.result==='complete'&&r.act.events.some(e=>e.screen==='plans')).act.events;
  const ev=events.find(e=>e.screen==='plans');
  ev.observations.push({...ev.observations[0]});
  s.runMeta.review.metrics.friction_people=99;
  mount('a',s,{compact:true});
  const root=dom.window.document.querySelector('#a');
  const stats=dom.window.document.createElement('div');
  stats.innerHTML=reviewSummary(s,s.runMeta.review);
  const totals=stats.querySelector('.ur-totals').textContent;
  assert.match(totals,/불편 언급4명/);
  assert.match(totals,/긍정 언급2명/);
  assert.match(totals,/목표 도달자 중 불편 언급3명.*4명/);
  openScreenAppendix(root);
  assert.ok(root.querySelector('.ur-notes').textContent.includes('목표 도달'));
  assert.ok(root.querySelector('.ur-notes').textContent.includes('바로 골랐어요'));

  assert.ok(exporter.reportMarkdown(s).includes('목표 도달자 4명 중 불편 언급 3명'));
  assert.ok(printer.printableReport(s).includes('바로 골랐어요'));
  const old=webSampleStudy();
  for(const r of old.results)for(const e of r.act.events)e.observations=[];
  mount('b',old,{compact:true});
  stats.innerHTML=reviewSummary(old,old.runMeta.review);
  assert.equal(stats.querySelector('.ur-totals'),null);
}));

test('same-address views include interrupted visits without inflating the evaluated sample',()=>withReport(async({webSampleStudy,mount,dom,exporter})=>{
  const study=webSampleStudy();
  delete study.reportSource;
  const [first,second]=study.personas;
  const login={id:'login',label:'앱',url:'https://example.test/',description:'로그인',elements:[{kind:'input',type:'password',text:'비밀번호'}]};
  const account={...login,id:'account',description:'계정 정보',elements:[{id:'edit',text:'edit\n계정 정보 수정'}]};
  const event={screen:'login',turn:1,action:'click',target:'로그인',observations:[]};
  study.results=[
    {id:first.id,persona_id:'A',act:{path:['login'],events:[event],end:{result:'complete'}}},
    {id:second.id,persona_id:'B'},
  ];
  study.screens=[login,account];
  study.personas=[first,second];
  study.evidence=[
    {persona_id:first.id,screen:login,turn:0,action:{}},
    {persona_id:second.id,screen:login,turn:0,action:{}},
    {persona_id:second.id,screen:{...login,id:'scrolled'},turn:1,action:{}},
    {persona_id:second.id,screen:account,turn:2,action:{status:'failed',target:'edit',error:'요청 차단'}},
  ];
  Object.assign(study.runMeta.review,{issues:[],exposure:{app:1},page_by_screen:{login:'app'},page_labels:{app:'앱'}});
  Object.assign(study.runMeta.review.metrics,{participants:1,missing:1});
  mount('a',study,{compact:true});
  const root=dom.window.document.querySelector('#a');
  root.querySelector('[data-rv-tab="screens"]').click();
  const rows=root.querySelectorAll('.comparison tbody tr');
  assert.equal(rows.length,2);
  assert.deepEqual([...rows[0].cells].map(cell=>cell.textContent.trim()),['로그인','2명','1명','1.0회','1','0명','0명','0명','0건','—']);
  assert.deepEqual([...rows[1].cells].map(cell=>cell.textContent.trim()),['계정 정보','1명','0명','—','—','0명','0명','1명','0건','—']);
  rows[1].querySelector('button').click();
  assert.match(root.querySelector('.screen-error').textContent,/계정 정보 수정.*요청 차단/s);
  assert.match(exporter.reportMarkdown(study),/계정 정보 · 방문 1명 · 분석 0명 · 반응 기록 없음 · 실행 오류 1명/);
}));

test('comparison keeps missing coverage, changed conditions and non-observation separate',()=>withReport(async({webSampleStudy,workflow})=>{
  const a=webSampleStudy(),b=webSampleStudy();
  b.runMeta.review.issues.shift();
  const compared=workflow.comparisonMarkup(a,b);
  assert.ok(compared.includes('재발')&&compared.includes('이번 회차 미관찰'));
  assert.match(compared,/자발적 이탈률/);
  b.runMeta.review.journey_evaluation='partial';
  assert.doesNotMatch(workflow.comparisonMarkup(a,b),/재발/);
  b.runMeta.review.journey_evaluation='ready';
  delete b.runMeta.review.exposure.signup;
  assert.ok(workflow.comparisonMarkup(a,b).includes('미확인'));
  b.runMeta.review.rev='newer';
  assert.ok(!workflow.comparisonMarkup(a,b).includes('재발'));
}));

test('mixed outcomes keep unreceived and system stops out of user findings and export provenance',async()=>withReport(async({fixture,model,exporter,DEMO})=>{
  const original=JSON.stringify(DEMO),s=fixture(),a=model.analyzeReport(s);
  assert.equal(a.total,6);assert.equal(a.records.length,5);assert.equal(a.complete.length,2);assert.equal(a.dropped.length,2);assert.equal(a.system.length,1);assert.equal(a.pending.length,1);
  assert.deepEqual(a.findings.map(f=>f.code),['PRIVACY','TOO_MANY_STEPS']);assert.equal(a.coverage[2].system,1);assert.equal(a.coverage[4].arrived,2);
  const payload=exporter.reportPayload(s);assert.equal(payload.source,'ui-mock');assert.equal(payload.response_label,'UI Mock Data');assert.equal(payload.summary.pending,1);assert.equal(payload.findings[0].denominator,5);
  assert.ok(exporter.reportMarkdown(s).includes('실제 실행 결과가 아닙니다'));assert.ok(exporter.reportMarkdown(s).includes('결과 없음'));
  assert.ok(model.recordAnswer(s,102,'왜 홈에서 멈췄나요?').includes('방문하지 않은 화면'));
  assert.ok(model.recordAnswer(s,105,'왜 멈췄나요?').includes('한도'));assert.ok(!model.recordAnswer(s,105,'왜 멈췄나요?').includes('개인정보'));
  assert.ok(model.recordAnswer(s,101,'왜 멈췄나요?').includes('중단 이유는 없습니다'));assert.ok(model.recordAnswer(s,106,'왜 멈췄나요?').includes('아직 없습니다'));
  assert.equal(JSON.stringify(DEMO),original);
}));
test('finding selection updates screen and quote; filters, keyboard tabs and per-person questions stay scoped',async()=>withReport(async({fixture,dom,mount,DEMO})=>{
  const view=mount('a',fixture());mount('b',DEMO);const host=dom.window.document.getElementById('a'),other=dom.window.document.getElementById('b');
  host.querySelector('[data-rv-finding="1"]').click();assert.ok(host.querySelector('.rv-evidence h2').textContent.includes('관심분야'));assert.ok(host.querySelector('blockquote').textContent.includes('다섯 개'));
  host.querySelector('[data-rv-interview]').click();host.querySelector('[data-rv-question="0"]').click();assert.ok(host.querySelector('.rv-messages').textContent.includes('다섯 개'));assert.equal(other.querySelectorAll('.rv-messages').length,0);
  host.querySelector('[data-rv-chat-person="102"]').click();assert.equal(host.querySelectorAll('.rv-messages article').length,0);host.querySelector('[data-rv-question="2"]').click();assert.ok(host.querySelector('.rv-messages').textContent.includes('방문하지 않은 화면'));
  host.querySelector('[data-rv-chat-person="103"]').click();assert.ok(host.querySelector('.rv-messages').textContent.includes('다섯 개'));
  host.querySelector('[data-rv-tab="interview"]').dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'ArrowLeft',bubbles:true}));assert.equal(host.querySelector('[data-rv-tab="records"]').getAttribute('aria-selected'),'true');assert.equal(dom.window.document.activeElement.dataset.rvTab,'records');
  const select=host.querySelector('[data-rv-filter]');select.value='pending';select.dispatchEvent(new dom.window.Event('change',{bubbles:true}));assert.equal(host.querySelectorAll('tbody tr').length,1);assert.ok(host.querySelector('tbody').textContent.includes('M06'));
  host.querySelector('[data-rv-record="106"]').click();assert.ok(host.querySelector('blockquote').textContent.includes('방문하지 않았습니다'));
  view.update(DEMO);assert.equal(host.querySelectorAll('[data-rv-finding]').length,2);assert.equal(host.querySelector('[data-rv-tab="overview"]').getAttribute('aria-selected'),'true');host.querySelector('[data-rv-tab="interview"]').click();assert.equal(host.querySelectorAll('.rv-messages article').length,0);
}));
test('empty report and untrusted text never fabricate completion or execute markup',async()=>withReport(async({fixture,dom,mount})=>{
  const s=fixture();s.id='empty';s.results=[];s.personas=[];s.screens=[];s.product.name='<img src=x onerror=alert(1)>';s.status='draft';mount('a',s);const host=dom.window.document.getElementById('a');
  assert.ok(host.textContent.includes('탐색 결과를 기다리고'));assert.equal(host.querySelectorAll('img').length,0);assert.equal(host.querySelector('.rv-metrics strong').textContent,'0 / 0명');
  host.querySelector('[data-rv-tab="interview"]').click();const input=host.querySelector('[data-rv-input]');assert.equal(input.disabled,true);input.value='<script>alert(1)</script>';input.dispatchEvent(new dom.window.Event('input',{bubbles:true}));host.querySelector('[data-rv-form]').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));assert.equal(host.querySelectorAll('script').length,0);assert.ok(host.querySelector('.rv-messages').textContent.includes('아직 없습니다'));
}));

test('interviews default to LLM only when both grants allow it; records stay selectable and a manual choice sticks',async()=>withReport(async({fixture,dom,mount})=>{
  let permitted=true;const calls=[];
  const view=mount('a',fixture(),{canUseLlm:()=>permitted,loadInterview:async()=>({messages:[],llm_allowed:true}),askInterview:async(id,question,mode)=>{calls.push({id,mode});return {question,answer:'mock answer',mode,evidence:[{log_id:9,screen_id:'S02',screen_label:'회원가입'}]};}});
  view.showTab('interview');await new Promise(r=>setTimeout(r,0));const host=dom.window.document.getElementById('a');
  assert.equal(host.querySelector('[data-rv-mode]').value,'llm');   // 두 허용이 모두 있으면 LLM이 기본
  host.querySelector('[data-rv-question="0"]').click();await new Promise(r=>setTimeout(r,0));assert.equal(calls[0].mode,'llm');
  assert.ok(host.querySelector('.rv-messages').textContent.includes('로그를 근거로 생성한 AI 답변'));
  let select=host.querySelector('[data-rv-mode]');select.value='records';select.dispatchEvent(new dom.window.Event('change',{bubbles:true}));   // 직접 고른 방식은 유지된다
  host.querySelector('[data-rv-question="0"]').click();await new Promise(r=>setTimeout(r,0));assert.equal(calls[1].mode,'records');
  permitted=false;host.querySelector('[data-rv-question="0"]').click();await new Promise(r=>setTimeout(r,0));assert.equal(calls[2].mode,'records');
  assert.equal(host.querySelector('[data-rv-mode] option[value="llm"]').disabled,true);
  const blocked=mount('b',fixture(),{canUseLlm:()=>true,loadInterview:async()=>({messages:[],llm_allowed:false})});blocked.showTab('interview');await new Promise(r=>setTimeout(r,0));assert.equal(dom.window.document.querySelector('#b [data-rv-mode] option[value="llm"]').disabled,true);assert.equal(dom.window.document.querySelector('#b [data-rv-mode]').value,'records');
}));

test('interview source identity change clears conversations and blocks a late answer',async()=>withReport(async({fixture,dom,mount})=>{
  let finish;const s=fixture();const view=mount('a',s,{askInterview:()=>new Promise(r=>{finish=r;})});const host=dom.window.document.getElementById('a');
  view.showTab('interview');host.querySelector('[data-rv-question="0"]').click();
  const other=fixture();other.id='other-owner';view.update(other);finish({question:'old private question',answer:'old private answer'});await new Promise(r=>setTimeout(r,0));view.showTab('interview');
  assert.ok(!host.textContent.includes('old private'));assert.equal(host.querySelectorAll('.rv-messages article').length,0);
}));

test('print report includes every finding, coverage, source and original quote safely',async()=>withReport(async({fixture,printer,dom})=>{
  const s=fixture();s.product.name='<img src=x onerror=alert(1)>';const host=dom.window.document.getElementById('a');host.innerHTML=printer.printableReport(s);
  assert.equal(host.querySelectorAll('img,script').length,0);assert.ok(host.textContent.includes('UI 목데이터'));
  assert.ok(host.textContent.includes('개인정보 요구'));assert.ok(host.textContent.includes('복잡한 절차'));
  assert.ok(host.textContent.includes('결과 없음 1명'));assert.ok(host.textContent.includes('횟수까지 살펴봄 1명'));assert.ok(host.textContent.includes('수정 효과가 입증된 결론이 아닌'));
  for(const p of s.personas)assert.ok(host.textContent.includes(p.attributes.source.persona_id));
  for(const screen of s.screens)assert.ok(host.textContent.includes(screen.label));
}));

test('revision comparison distinguishes changed goals and unobserved issues from fixes',async()=>withReport(async({fixture,workflow})=>{
  const a=fixture(),b=structuredClone(a);
  a.workflow={revision:1,source:{kind:'web'},scope:{goal_url:'https://example.com/done',goal_text:'',scenario:'탐색',viewport:'desktop',focus:''}};
  b.workflow=structuredClone(a.workflow);b.workflow.revision=2;
  assert.ok(workflow.comparisonMarkup(a,b).includes('페르소나와 탐색 조건이 같습니다.'));
  b.workflow.scope.test_location={latitude:35,longitude:127};
  assert.match(workflow.comparisonMarkup(a,b),/가상 위치 · 미사용 → 사용/);
  a.workflow.scope.test_location={latitude:35,longitude:128};
  assert.match(workflow.comparisonMarkup(a,b),/위도 또는 경도가 변경/);
  assert.doesNotMatch(workflow.comparisonMarkup(a,b),/페르소나와 탐색 조건이 같습니다/);
  a.workflow.scope.test_location={...b.workflow.scope.test_location};
  assert.match(workflow.comparisonMarkup(a,b),/페르소나와 탐색 조건이 같습니다/);
  b.workflow.scope.goal_url='https://example.com/other';
  assert.ok(workflow.comparisonMarkup(a,b).includes('탐색 조건이 달라졌습니다.'));
  b.results=[];
  const out=workflow.comparisonMarkup(a,b);
  assert.ok(out.includes('관련 화면을 이번 회차에서 아무도 방문하지 않음'));
  assert.ok(out.includes('해결로 볼 수 없어요'));   // 안 본 화면의 문제를 해결로 표시하지 않는다
}));

test('browser reports keep captured evidence and unknown site coverage in exports',async()=>withReport(async({fixture,exporter,printer,mount,dom})=>{
  const s=fixture();s.workflow={revision:2,root_study_id:1,source:{kind:'html'},scope:{goal_url:'/done.html'}};
  s.evidence=[{id:11,persona_id:s.personas[0].id,turn:0,screen:s.screens[0],image:'/api/runs/4/evidence/11/image',action:{action:'click'}}];
  const payload=exporter.reportPayload(s);
  assert.equal(payload.workflow.revision,2);assert.equal(payload.evidence[0].image,s.evidence[0].image);
  assert.ok(payload.limits.some(x=>x.includes('미방문 영역은 집계하지 않습니다')));
  assert.ok(exporter.reportMarkdown(s).includes('전체 사이트 대비 비율 아님'));
  assert.ok(printer.printableReport(s).includes('미방문 영역은 집계하지 않습니다'));
  mount('a',s);assert.ok(dom.window.document.getElementById('a').textContent.includes('미방문 영역은 집계하지 않습니다'));
}));

test('overview offers comparison only for two completed rounds and report respects a running revision lock',async()=>{
 await withReport(async({dom,workflow,fixture,mount})=>{
  const study=fixture();study.serverId=81;study.status='running';study.runs={act:900};
  const revisions=[{study_id:81,revision:2,name:'2차',status:'running',runs:[{id:900,mode:'act',status:'running',progress:.3}]},{study_id:80,revision:1,name:'1차',status:'done',runs:[{id:899,mode:'act',status:'done',progress:1}]}];
  assert.ok(!workflow.overviewMarkup(study,revisions).includes('href="#compare"'));
  revisions[0].runs[0].status='done';assert.ok(workflow.overviewMarkup(study,revisions).includes('href="#compare"'));
  mount('a',study,{onNext:()=>{},canCreateNext:()=>false});
  assert.equal(dom.window.document.querySelector('[data-rv-next]').disabled,true);
 });
});

test('independent report labels partial runs in screen and exports and moves interview outside report tabs',async()=>withReport(async({fixture,dom,mount,exporter,printer})=>{
 const s=fixture();s.status='failed';const changes=[];const view=mount('a',s,{independentInterview:true,onTabChange:t=>changes.push(t)}),host=dom.window.document.getElementById('a');
 assert.ok(host.textContent.includes('부분 실행 기록'));assert.equal(host.querySelector('[data-rv-tab="interview"]'),null);
 assert.equal(exporter.reportPayload(s).completion.partial,true);assert.ok(exporter.reportMarkdown(s).includes('부분 실행 기록'));assert.ok(printer.printableReport(s).includes('PARTIAL EXECUTION RECORD'));
 const person=s.results.find(r=>r.act).id;view.selectPersona(person,'interview');assert.equal(changes.at(-1),'interview');assert.equal(host.querySelector('.rv-tabs').hidden,true);
 assert.ok(host.querySelector('[role=tabpanel]').getAttribute('aria-labelledby').includes('interview-title'));
}));

test('compact report bounds long lists, omits coverage and preserves full evidence and exports',async()=>withReport(async({fixture,dom,mount,exporter})=>{
 const s=fixture();const reason='상세 판단 원문입니다. '.repeat(70)+'끝까지 보존';
 for(const r of s.results)if(r.act)for(const e of r.act.events)e.reason=reason;
 s.workflow={source:{kind:'web',site_map:{pages:Array.from({length:31},(_,i)=>({url:`https://example.com/p${i}`,label:`페이지 ${i}`,state:'loaded',issues:[]})),edges:[],max_pages:31,limit_reached:true}},scope:{exploration:'site'}};
 const more=Array.from({length:24},(_,i)=>({...structuredClone(s.personas[0]),id:700+i,attributes:{...structuredClone(s.personas[0].attributes),source:{persona_id:`P${700+i}`}}}));s.personas.push(...more);
 dom.window.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
 const view=mount('a',s,{compact:true,independentInterview:true}),host=dom.window.document.getElementById('a');
 assert.ok(host.querySelector('.rv-compact'));assert.equal(host.querySelector('.rv-metrics'),null);assert.equal(host.querySelector('.rv-coverage'),null);assert.equal(host.querySelector('.site-coverage'),null);
 assert.equal(host.querySelector('[data-rv-tab="interview"]'),null);assert.equal(host.querySelector('[data-rv-tab="coverage"]'),null);
 host.querySelector('[data-rv-tab="records"]').click();
 assert.ok(host.querySelector('.rv-compact-quote blockquote').textContent.length<=191);
 host.querySelector('[data-rv-detail]').click();assert.equal(host.querySelector('dialog').open,true);assert.ok(host.querySelector('dialog').textContent.includes(reason));
 host.querySelector('[data-rv-close-detail]').click();assert.equal(host.querySelector('dialog'),null);assert.ok(exporter.reportMarkdown(s).includes(reason));

 host.querySelector('[data-rv-tab="records"]').click();assert.equal(host.querySelectorAll('[data-rv-record]').length,6);host.querySelector('[data-rv-page="records:1"]').click();assert.equal(host.querySelectorAll('[data-rv-record]').length,6);
 view.showTab('overview');assert.ok(host.querySelectorAll('.rp-card').length>=1);assert.ok(host.querySelector('.rp-card [data-rv-interview]'));assert.ok(host.querySelector('.rp-conclusion').textContent.includes('멈'));
}));

test('compact interview keeps one composer, preserves per-person history and exposes LLM transmission cost',async()=>withReport(async({fixture,dom,mount})=>{
 const s=fixture(),id=s.results.find(r=>r.act).id;let sent;
 const next=s.results.find(r=>r.act&&r.id!==id).id;
 s.personas.find(p=>p.id===id).attributes.audience_traits={privacy_concern:4,generative_ai_familiarity:'이용',digital_skills:'충분'};
 s.personas.find(p=>p.id===next).attributes.audience_traits={generative_ai_familiarity:'모름'};
 const view=mount('a',s,{compact:true,independentInterview:true,canUseLlm:()=>true,loadInterview:async()=>({messages:[],llm_allowed:true}),askInterview:async(person,question,mode)=>{sent={person,question,mode};return {question,answer:'저장된 맥락에서 답했습니다.',mode};}}),host=dom.window.document.getElementById('a');
 view.selectPersona(id,'interview');await new Promise(r=>setTimeout(r,0));
 const trait=key=>host.querySelector(`[data-interview-trait="${key}"]`);
 assert.equal(host.querySelectorAll('[data-interview-trait]').length,8);
 assert.equal(trait('privacy_concern').querySelector('strong').textContent,'4점');
 assert.equal(trait('privacy_concern').querySelectorAll('i').length,5);
 assert.equal(trait('digital_skills').querySelector('strong').textContent,'충분');
 assert.equal(trait('generative_ai_familiarity').querySelector('strong').textContent,'써봤어요');
 assert.equal(trait('learning_ease').querySelector('strong').textContent,'미등록');
 assert.equal(trait('learning_ease').querySelector('[data-current]'),null);
 assert.equal(host.querySelectorAll('textarea').length,1);assert.ok(host.querySelectorAll('[data-rv-question]').length<=2);assert.equal(host.querySelector('.rv-chat-intro'),null);assert.ok(host.querySelector('.rv-tabs').hidden);
 const mode=host.querySelector('[data-rv-mode]');mode.value='llm';mode.dispatchEvent(new dom.window.Event('change',{bubbles:true}));assert.ok(host.querySelector('.rv-mode-warning').textContent.includes('모델에 전송'));assert.ok(host.querySelector('.rv-mode-warning').textContent.includes('토큰 사용'));
 const input=host.querySelector('[data-rv-input]');input.value='어디서 멈췄나요?';input.dispatchEvent(new dom.window.Event('input',{bubbles:true}));host.querySelector('form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));await new Promise(r=>setTimeout(r,0));
 assert.equal(sent.mode,'llm');assert.equal(sent.person,id);assert.ok(host.querySelector('.rv-messages').textContent.includes('저장된 맥락'));assert.equal(host.querySelector('.rv-question-chips'),null);assert.equal(host.querySelector('[data-rv-input]').value,'');
 const select=host.querySelector('[data-rv-select-person]');select.value=String(next);select.dispatchEvent(new dom.window.Event('change',{bubbles:true}));await new Promise(r=>setTimeout(r,0));assert.ok(!host.querySelector('.rv-messages').textContent.includes('저장된 맥락'));assert.equal(host.querySelector('[data-rv-mode]').value,'llm');
 assert.equal(trait('generative_ai_familiarity').querySelector('strong').textContent,'몰라요');
 assert.equal(trait('privacy_concern').querySelector('strong').textContent,'미등록');
}));

test('system-forced NAVIGATION_LOST is not a user drop, but a persona-chosen abandon with the same code is',async()=>withReport(async({model})=>{
  const act=(events,end)=>({id:1,persona_id:'P1',ask:null,act:{path:['S1','S2'],events,end}});
  const click={turn:1,screen:'S1',action:'click',target:'다음',reason:'둘러보려고 눌렀어요'};
  const forced=act([click,{turn:2,screen:'S2',action:'scroll',target:null,reason:'조금 더 내려 봤어요'}],{result:'drop',screen:'S2',drop_reason:'NAVIGATION_LOST'});
  const chosen=act([click,{turn:2,screen:'S2',action:'abandon',target:null,reason:'어디로 가야 할지 모르겠어요',drop_reason:'NAVIGATION_LOST'}],{result:'drop',screen:'S2',drop_reason:'NAVIGATION_LOST'});
  assert.equal(model.outcome(forced),'system');   // 시스템이 같은 화면 반복을 끊은 것
  assert.equal(model.outcome(chosen),'drop');     // 페르소나가 직접 포기한 것: 사용자 이탈
  assert.equal(model.outcomeLabel(forced),'시스템 종료');
}));

test('comparison keeps neutral metrics neutral, flags AI noise and changed model, and uses arrivals as the denominator',async()=>withReport(async({fixture,workflow})=>{
  const a=fixture(),b=structuredClone(a);
  a.workflow={revision:1,source:{kind:'web'},scope:{goal_url:'https://example.com/done',goal_text:'',scenario:'탐색',viewport:'desktop',focus:''}};
  b.workflow=structuredClone(a.workflow);b.workflow.revision=2;
  // 시스템 종료만 늘어난 비교: 개선이 아니므로 good/bad 색이 붙으면 안 된다
  const sys=(s,n)=>{s.results=s.results.map((r,i)=>i<n&&r.act?{...r,act:{...r.act,end:{result:'drop',screen:r.act.path.at(-1),drop_reason:'MAX_TURNS'}}}:r);};
  sys(a,0);sys(b,2);
  const rule=workflow.comparisonMarkup(a,b);
  const systemCard=rule.split('<div class="cmp-card">').find(c=>c.includes('시스템 종료'));
  assert.ok(systemCard&&!/cmp-delta (good|bad)/.test(systemCard));
  assert.ok(!rule.includes('오차 범위'));   // 규칙 기반은 같은 입력이면 같은 결과라 오차 경고가 없다
  // AI(LLM) 실행: 작은 차이는 오차 범위, 모델·프롬프트가 달라지면 조건 변경 안내
  a.runMeta={engine:'llm',model:'gpt-5.4-mini',prompt_rev:'r1'};b.runMeta={engine:'llm',model:'gpt-5.4-mini',prompt_rev:'r1'};
  const ai=workflow.comparisonMarkup(a,b);
  assert.ok(ai.includes('cmp-noise-note')&&ai.includes('같은 조건에서도 매번 조금씩'));
  b.runMeta={engine:'llm',model:'other-model',prompt_rev:'r2'};
  const changed=workflow.comparisonMarkup(a,b);
  assert.ok(changed.includes('탐색 조건이 달라졌습니다.')&&changed.includes('AI 엔진·모델·프롬프트 개정이 달라서'));
  // 문제 표의 분모는 전체 참여가 아니라 그 화면에 도착한 사람
  assert.ok(/명 멈춤 \/ 도착 \d+명/.test(workflow.comparisonMarkup(a,b))||workflow.comparisonMarkup(a,b).includes('cmp-empty'));
}));

test('a persona who reached the goal still contributes UX observations by dimension, without counting as a drop',async()=>withReport(async({fixture,model,mount,dom})=>{
  const s=fixture();
  const done=s.results.find(r=>r.act&&model.outcome(r)==='complete');
  assert.ok(done);
  const screen=done.act.events[0].screen;
  done.act.events[0]={...done.act.events[0],observations:[
    {dimension:'신뢰',polarity:'issue',severity:'blocking',note:'왜 이 정보가 필요한지 설명이 없다'},
    {dimension:'시각',polarity:'good',severity:null,note:'버튼이 눈에 잘 띈다'}]};
  const a=model.analyzeReport(s);
  assert.equal(a.dropped.some(r=>r.id===done.id),false);                  // 이탈로는 세지 않는다
  const issue=a.evaluation.find(x=>x.dimension==='신뢰'&&x.screen===screen&&x.polarity==='issue');
  assert.ok(issue&&issue.severity==='blocking'&&issue.people.some(p=>p.record.id===done.id));
  assert.ok(a.evaluation.find(x=>x.dimension==='시각'&&x.polarity==='good'));
  assert.equal(a.evaluation[0].polarity,'issue');                         // 문제가 잘 된 점보다 먼저
  const view=mount('a',s,{compact:true,independentInterview:true});const host=dom.window.document.getElementById('a');
  view.showTab('overview');
  const box=host.querySelector('.rc-finding-screens');
  assert.ok(box&&box.textContent.includes('화면별 발견과 근거'));
  assert.match(box.textContent, /왜 이 정보가 필요한지 설명이 없다/);
  assert.match(box.textContent, /불편 · 막힘/);
  assert.match(box.textContent, /잘 된 점/);
  assert.ok(box.textContent.includes('AI 인상 · 확인 필요'));              // 시각·인상은 낮은 신뢰로 표시
  box.querySelector('blockquote button[data-rv-record-turn="1"]').click();
  assert.equal(host.querySelector('.rv-root').dataset.reportTab,'records');
  assert.equal(host.querySelector('.rv-selected-evidence h2').textContent,model.screenTitle(s,screen));
}));

test('legacy concern records are read as a moderate issue in the closest dimension',async()=>withReport(async({fixture,model})=>{
  const s=fixture();const r=s.results.find(x=>x.act);
  r.act.events[0]={...r.act.events[0],concern:{code:'PRIVACY',note:'예전 기록의 걱정'}};
  const e=model.analyzeReport(s).evaluation.find(x=>x.people.some(p=>p.note==='예전 기록의 걱정'));
  assert.ok(e&&e.dimension==='신뢰'&&e.polarity==='issue'&&e.severity==='moderate');
}));

test('report renders RAG standard prescriptions with citations and screenshot pinpoint box',async()=>withReport(async({fixture,mount,dom,model})=>{
  const s=fixture();
  const top=model.analyzeReport(s).findings[0];
  s.reportSource=undefined; // 실제 서버 실행 리포트에서는 더미 휴리스틱 예시를 숨긴다
  s.evidence=[{
    id:77,persona_id:top.records[0].id,turn:1,
    image:'data:image/jpeg;base64,YQ==',
    screen:{id:top.screen,label:'회원가입',description:'입력',viewport:{width:400,height:800},elements:[{id:'pl-1',kind:'input',text:'휴대폰 번호 *',to:null,rect:{x:40,y:200,width:320,height:48}}]},
    action:{action:'abandon',target:'pl-1',drop_reason:top.code,reason:'이유 없이 번호를 요구함'},
  }];
  s.prescriptions=[{
    screen:top.screen,code:top.code,affected_count:top.records.length,
    summary:'필수 식별 항목만 남기고 휴대폰 번호는 선택(건너뛰기)으로 분리하세요.',
    references:[
      {id:'KRDS-0102',source:'krds',authority:'행정안전부 KRDS',title:'신청서 작성',citation:'디지털 정부서비스 UI/UX 가이드라인(2025.08) · 서비스 패턴 > 신청서 작성 (p.1100)',url:'https://www.krds.go.kr',page:1100,domain:'UI·UX',excerpt:'선택 입력에는 건너뛰기를 제공한다.'},
      {id:'TOSS-0014',source:'toss',authority:'토스 UI/UX 가이드',title:'다크패턴 방지',citation:'토스 UI/UX 가이드 · 다크패턴 방지 정책',url:'https://developers-apps-in-toss.toss.im',domain:'UX',excerpt:'명확한 행동 결과를 안내한다.'},
    ],
  }];
  mount('a',s,{compact:true});
  const host=dom.window.document.getElementById('a');
  assert.equal(host.querySelector('.rc-heuristic'),null);
  assert.ok(host.querySelector('.rp-pin-box'),'캡처 위에 문제 요소 핀포인트 박스가 표시되어야 한다');
  assert.ok(host.textContent.includes('디자인 가이드 참고 자료'));
  assert.ok(host.textContent.includes('필수 식별 항목만 남기고 휴대폰 번호는 선택(건너뛰기)으로 분리하세요.'));
  assert.ok(host.textContent.includes('KRDS-0102'));
  assert.ok(host.textContent.includes('p.1100'));
  assert.ok(host.querySelector('.rc-finding-next').textContent.includes('TOSS-0014'));
}));

test('screen flow counts actual returns and separates voluntary exits from action limits',()=>withReport(async({analysis,reactions,webSampleStudy})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  const first=s.screens[0].id,second=s.screens[1].id;
  s.results=s.results.slice(0,2);
  s.results[0].act.path=[first,first,second,first];
  s.results[1].act.path=[first,second];
  s.results[0].act.end={result:'drop',drop_reason:'CONFUSION'};
  s.results[1].act.end={result:'drop',drop_reason:'MAX_TURNS'};
  const feedback=reactions(s,r),paths=analysis.analyzePaths(s,feedback);
  const entry=paths.stats.find(x=>x.v===feedback.screens.byScreen.get(first));
  assert.equal(entry.entries,3);
  assert.equal(entry.people.size,2);
  assert.deepEqual([...entry.returns],[s.results[0].id]);
  assert.equal(paths.transitions,3);
  assert.equal(paths.returning.size,1);
  assert.equal(entry.drop,1);
  assert.deepEqual(paths.routes.map(x=>x.end),['자발적 이탈','행동 한도 종료']);
  for(const step of paths.stats)for(const links of [step.incoming,step.outgoing]){
    assert.equal([...links.values()].reduce((n,e)=>n+e.count,0),step.entries);
  }
}));

test('problem follow-up deduplicates evidence and ignores missing turns',()=>withReport(async({analysis,webSampleStudy})=>{
  const s=webSampleStudy();
  s.results=s.results.slice(0,3);
  const evidence=s.results.map((p,i)=>{
    p.act.events=[{turn:1,action:'click'},{turn:2,action:i===0?'fill':'abandon'}];
    p.act.end={result:'drop',drop_reason:i===2?'MAX_TURNS':'CONFUSION'};
    return {persona_id:p.id,turn:1};
  });
  evidence.unshift({...evidence[0],turn:2},evidence[1],{persona_id:-1,turn:10});
  assert.deepEqual(analysis.issueFollowup(s,{evidence}),{moved:1,stopped:1,ended:1,dropped:2,n:3});
}));

test('persona comparison keeps evidence visible under the matrix and selected person',()=>withReport(async({dom,webSampleStudy,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  mount('a',s,{compact:true});
  const click=q=>root.querySelector(q).click();
  openRecordAppendix(root);
  assert.ok(root.querySelector('.ar-personas .ar-band-table'));
  assert.equal(root.querySelector('details.ar-evidence').open,true);
  for(const group of ['digital_skills','job','age']){
    click('[data-ar-group="'+group+'"]');
    assert.equal(root.querySelector('[data-ar-group][aria-pressed="true"]').dataset.arGroup,group);
    for(const row of root.querySelectorAll('.ar-band-table tbody tr')){
      if(row.querySelector('th').textContent.includes('소수'))assert.doesNotMatch(row.textContent,/%/);
    }
  }
  click('.dt-people [data-dt-person]');
  assert.equal(root.querySelector('details.ar-evidence').open,true);
  const problem=root.querySelector('.ar-frequent button');
  assert.ok(problem);
  problem.click();
  assert.ok(root.querySelector('.pl-issues .outcomes'));
  assert.equal(dom.window.document.activeElement,root.querySelector('.record[aria-current=true]'));
  assert.equal(root.querySelector('[data-report-source]'),null);

}));

test('groups use matched records and never treat a behavior or a count mismatch as a common complaint',()=>withReport(async({analysis,reactions,webSampleStudy})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  const groups=()=>analysis.analyzeGroups(s,r,reactions(s,r),'age');
  assert.ok(groups().rows.some(x=>x.reaction));
  for(const item of r.issues)item.support='behavior';
  assert.equal(groups().frequent.flat().length,0);
  for(const item of r.issues){item.support='reaction';item.affected++;}
  assert.equal(groups().shared.length,0);
  assert.ok(groups().rows.every(x=>!x.aligned));
}));

test('print joins cited observations and follow-up actions to every issue and omits raw appendices',()=>withReport(async({webSampleStudy,printer,dom})=>{
  const s=webSampleStudy(),node=dom.window.document.createElement('main');
  const {issues}=s.runMeta.review;
  const ref=issues[0].evidence[0];
  ref.note='<script>bad()</script>';
  const record=s.results.find(p=>p.id===ref.persona_id);
  record.act.events[0].reason='UNSELECTED_RAW_TURN';
  node.innerHTML=printer.printableReport(s);
  assert.deepEqual([...node.querySelectorAll('.pl-paper>h2')].map(x=>x.firstChild.textContent),['문제 및 개선안','화면별 분석','페르소나별 분석']);
  assert.equal(node.querySelector('.ar-appendix,.ar-logbook,script'),null);
  assert.doesNotMatch(node.textContent,/부록|UNSELECTED_RAW_TURN/);
  const cards=node.querySelectorAll('.issue');
  assert.equal(cards.length,issues.length);
  issues.forEach((issue,i)=>{
    assert.equal(cards[i].querySelector('h4').textContent,issue.title);
    assert.ok(cards[i].querySelector('.quote').textContent.includes(issue.evidence[0].note));
    assert.ok(cards[i].textContent.includes(issue.fix.retest));
    assert.ok(cards[i].querySelector('.trace'));
  });
  assert.ok(cards[0].querySelector('.quote').textContent.includes(record.persona_id));
  assert.ok(cards[0].querySelector('img').src.endsWith('/signup.png'));
  assert.equal(node.querySelectorAll('.persons tbody tr').length,s.personas.length);
  assert.equal(node.querySelectorAll('.visits tbody tr').length,s.screens.length);
  assert.ok(node.querySelector('.examples'));
  s.evidence=[];
  node.innerHTML=printer.printableReport(s);
  assert.equal(node.querySelector('.capture'),null);
  assert.ok(node.querySelector('.quote'));
}));

test('preflight counts stay separate from persona visits, and missing URL evidence is unknown',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  s.evidence.forEach(e=>delete e.screen.url);
  const page={url:'https://example.org/test',label:'테스트',state:'loaded',issues:[]};
  s.workflow.source.site_map={pages:[page,{...page,via:'click'},{...page,via:'scroll'}],edges:[],
    actions:['file','file','dialog','captured'].map(status=>({status,root:page.url,path:[]}))};
  mount('a',s,{compact:true});
  assert.equal(root.querySelector('[data-rv-tab="coverage"]'),null);
  assert.equal(root.querySelector('.ar-scope'),null);
  root.querySelector('[data-rv-tab="screens"]').click();
  assert.equal(root.querySelectorAll('.comparison tbody tr').length,s.screens.length);
}));

test('links between flow, filtered problems and detail keep the chosen context',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const root=dom.window.document.querySelector('#a');
  mount('a',webSampleStudy(),{compact:true});
  openScreenAppendix(root);
  const link=root.querySelector('[data-ar-flow]');
  const target=link.dataset.urScreen;
  link.click();
  assert.equal(root.querySelector('[data-ar-select]').value,target);
  assert.equal(root.querySelector('.ur-visits [aria-pressed="true"]').dataset.urScreen,target);
  root.querySelector('[data-rv-tab="issues"]').click();
  const filter=root.querySelector('.filters select[aria-label="화면 선택"]');
  filter.selectedIndex=1;
  filter.dispatchEvent(new dom.window.Event('change',{bubbles:true}));
  assert.equal(root.querySelectorAll('.record').length,1);
  filter.selectedIndex=0;
  filter.dispatchEvent(new dom.window.Event('change',{bubbles:true}));
  assert.equal(root.querySelectorAll('.record').length,3);

}));

test('each detail tab starts with a concise heading, including single issue and empty cases',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const root=dom.window.document.querySelector('#a'),s=webSampleStudy();
  s.runMeta.review.issues=s.runMeta.review.issues.slice(0,1);
  const view=mount('a',s,{compact:true});
  for(const [tab,title] of Object.entries({issues:'문제 및 개선안',screens:'화면별 분석',records:'페르소나별 분석'})){
    view.showTab(tab);
    const intro=root.querySelector('.pl-detail .headline');
    assert.equal(intro.querySelector('h2').firstChild.textContent,title);
    assert.equal(intro.querySelector('p'),null);
    assert.equal(root.querySelector('.ar-issue-table,[data-report-source]'),null);
  }
  view.showTab('issues');
  assert.equal(root.querySelectorAll('.record').length,1);
  assert.ok(root.querySelector('.plan .suggestion'));
  s.runMeta.review.issues=[];
  view.update(s);
  assert.equal(root.querySelector('.headline h2').textContent,'문제 및 개선안0건');
  assert.equal(root.querySelector('.plan'),null);

}));

test('issue sorting retains the selected issue and the original action evidence',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const r=s.runMeta.review;
  mount('a',s,{compact:true}).showTab('issues');

  const change=value=>{
    const sort=root.querySelector('[data-ar-sort]');
    sort.value=value;sort.dispatchEvent(new dom.window.Event('change',{bubbles:true}));
  };
  change('rate');
  const rates=[...root.querySelectorAll('.record .problem small')].map(x=>Number(x.textContent.match(/(\d+)%/)[1]));
  assert.deepEqual(rates,[...rates].sort((a,b)=>b-a));
  const selected=root.querySelector('.record');
  const id=Number(selected.dataset.issue);

  selected.click();
  for(const value of ['drop','people','priority']){
    change(value);
    assert.equal(root.querySelector('.record[aria-current=true]').dataset.issue,String(id));
    assert.equal(root.querySelector('.summary h3').textContent,r.issues[id].title);

  }
}));

test('controls match only the recorded viewport, count people once, and distinguish repeated clicks and unused controls',()=>withReport(async({webSampleStudy,analysis,reactions})=>{
  const s=webSampleStudy(),r=s.results[0],screen=s.screens[0],review=s.runMeta.review;
  s.results=[r];
  r.act.events=[1,2,3].map(turn=>({turn,action:'click',target:'x',screen:screen.id,
    observations:[{polarity:'issue',element:'등록',note:'등록을 찾기 어려움',dimension:'이해'}]}));
  s.evidence=[0,1,2].map(turn=>({turn,persona_id:r.id,screen:{...screen,
    elements:[{id:'x',text:turn===2?'다음':'등록'},{id:'y',text:'등록'},{id:'z',text:'취소'},{text:'숨김',in_view:false}]},
    action:{target:'x'},image:'capture'}));
  const f=reactions(s,review),v=f.screens.byScreen.get(screen.id);
  const stats=analysis.controlStats(s,f,v);
  assert.equal(stats.data.length,3);
  assert.equal(stats.used,2);
  assert.deepEqual(stats.repeats.map(x=>[x.id,x.label,x.turn]),[[r.id,'등록',2]]);
  assert.deepEqual(stats.data.map(x=>[x.label,x.count,x.used.size,x.repeated,x.friction.size]),
    [['등록',2,1,1,1],['다음',1,1,0,0],['취소',0,0,0,0]]);
  review.excluded_observations=[1,2,3].map(turn=>r.id+':'+turn+':0');
  const updated=reactions(s,review);
  assert.equal(analysis.controlStats(s,updated,updated.screens.byScreen.get(screen.id)).data[0].friction.size,0);
}));

test('reaction matrix retains both reactions and separates missing records, no visit and no comment',()=>withReport(async({webSampleStudy,analysis,reactions})=>{
  const s=webSampleStudy(),r=s.results[0],event=r.act.events[0];
  event.observations=['good','issue'].map(polarity=>({note:polarity,dimension:'이해',polarity}));
  s.results.at(-1).act=null;
  const f=reactions(s,s.runMeta.review),rows=analysis.reactionGrid(s,f);
  const cells=rows.find(p=>p.id===r.id).cells;
  assert.equal(cells.find(c=>c.v===f.screens.byScreen.get(event.screen)).state,'both');
  assert.ok(rows.some(p=>p.cells.every(x=>x.state==='unknown')));
  assert.ok(rows.some(p=>p.cells.some(x=>x.state==='absent')));
  assert.ok(rows.some(p=>p.cells.some(x=>x.state==='neutral')));
}));

test('detail sections start expanded and all control and reaction tables print',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const view=mount('a',s,{compact:true});
  view.showTab('issues');
  assert.ok(root.querySelector('.pl-issues .evidence .context'));

  assert.equal(root.querySelectorAll('[data-rd-part="issues"] details:not([open])').length,0);
  openScreenAppendix(root);
  assert.ok(root.querySelector('.vx-control .vx-current'));
  assert.equal(root.querySelectorAll('[data-rd-part="screens"] details:not([open])').length,0);
  openRecordAppendix(root);
  assert.ok(root.querySelector('.ar-evidence').open);
  assert.equal(root.querySelectorAll('.vx-map tbody tr').length,s.personas.length);
  root.querySelector('.vx-map button.vx-cell').click();
  assert.ok(root.querySelector('.ar-evidence').open);
  const paper=printer.printableReport(s);
  for(const title of ['페르소나별 화면 반응','요소별 반응','특성별 탐색 종료 결과'])assert.ok(paper.includes(title));
}));

test('group differences use eligible visitors only and link to the selected problem',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a'),r=s.runMeta.review;
  const issue=r.issues[0],ref=issue.evidence[0];
  const person=s.personas[0],result=s.results.find(p=>p.id===ref.persona_id);
  s.evidence=[];
  s.personas=Array.from({length:6},(_,i)=>{
    const p=structuredClone(person);
    p.id=i+1;
    p.attributes.profile.age=i<3?22:67;
    p.attributes.audience_traits={digital_skills:'낮음'};
    return p;
  });
  s.results=s.personas.map(({id})=>({...structuredClone(result),id,persona_id:'P'+id}));
  r.issues=[{...issue,support:'reaction',affected:3,exposed:6,evidence:[1,2,4].map(id=>({...ref,persona_id:id}))}];
  const view=mount('a',s,{compact:true});
  view.showTab('records');
  assert.match(root.querySelector('.pair-label').textContent,/33%p/);
  assert.deepEqual([...root.querySelectorAll('.pair-row>b')].map(x=>x.textContent),['2 / 3명','1 / 3명']);
  root.querySelector('.diff-grid button').click();
  assert.equal(root.querySelector('.summary h3').textContent,issue.title);
  assert.equal(root.querySelector('.ur-list,[data-report-source]'),null);
  s.results.pop();
  view.update(s);
  view.showTab('records');
  assert.equal(root.querySelector('.differences'),null);
}));

test('element signals select the corresponding row and show the exposed and active counts',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const r=s.results[0],screen=s.screens[0];
  s.results=[r];
  s.runMeta.review.issues=[];
  r.act.path=[screen.id];
  r.act.events=[1,2].map(turn=>({turn,screen:screen.id,action:'click',target:'등록',observations:[
    {polarity:'issue',dimension:'이해',element:'취소',note:'취소할 수 있는지 모르겠어요.'}]}));
  s.evidence=[0,1].map(turn=>({turn,persona_id:r.id,screen:{...screen,elements:[{id:'x',text:'등록'},{id:'y',text:'취소'}]},action:{target:'x'}}));
  mount('a',s,{compact:true}).showTab('screens');
  assert.match(root.querySelector('.control-focus').textContent,/1명 사용 기록 없음/);
  assert.deepEqual([...root.querySelectorAll('.chart .hot .metric strong')].map(n=>n.textContent),['0명','0명','1명']);
  root.querySelector('[data-control="0"]').click();
  assert.match(root.querySelector('.chart .hot').textContent,/등록/);
  assert.match(root.querySelector('.control-focus').textContent,/1명 중 1명 사용/);
}));

test('web and print match second-click reasons and the web jumps to the right control',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),actor=s.results[0],screen=s.screens[0],root=dom.window.document.querySelector('#a');
  s.results=[actor];s.runMeta.review.issues=[];
  actor.act.path=[screen.id];
  actor.act.events=[1,2,3].map(turn=>({turn,action:'click',target:'다음',screen:screen.id,
    reason:turn===2?'<script>원문</script>':String(turn),observations:[]}));
  s.evidence=[0,1,2].map(turn=>({turn,persona_id:actor.id,screen:{...screen,elements:[{id:'x',text:'다음'},{id:'y',text:'저장'}]},action:{target:'x'}}));
  mount('a',s,{compact:true}).showTab('screens');
  assert.equal(root.querySelectorAll('.repeat-list button').length,1);
  assert.equal(root.querySelector('.repeat-list script'),null);
  assert.match(root.querySelector('.repeat-list').textContent,/2번째 행동.*원문/s);
  assert.match(printer.printableReport(s),/&lt;script&gt;원문/);
  root.querySelector('[data-control="1"]').click();
  root.querySelector('.repeat-list button').click();
  assert.equal(root.querySelector('.chart .hot').dataset.control,'0');
  assert.equal(root.querySelector('.friction-map'),null);
}));

test('outcome summary counts forced stops separately from voluntary exits and missing results',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  s.personas=s.personas.slice(0,4);
  s.results=s.personas.slice(0,3).map((p,i)=>({id:p.id,persona_id:'P'+i,act:{
    path:[],events:[],end:{result:i?'drop':'complete',drop_reason:i===1?'MAX_TURNS':'CONFUSION'}
  }}));
  s.runMeta.review.issues=[];s.evidence=[];
  mount('a',s,{compact:true}).showTab('records');
  assert.deepEqual([...root.querySelectorAll('[data-outcome] b')].map(x=>x.textContent),['1명','1명','1명','1명']);
}));

test('pending evidence stays out of the actionable list and survives empty web and PDF reports',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  const person=s.results.find(p=>p.act?.events.length),[a]=person.act.events;
  r.issues=[];
  r.audit_counts={confirmed:0,pending:1,excluded:2};
  r.pending_checks=[{label:'시장 선택',title:'직접 입력 후 <확정>',reason:'후속 행동 확인 필요',
    evidence:[{persona_id:person.id,turn:a.turn,note:'확정했는지 모르겠어요.'}]}];
  r.feature_checks=[{name:'사진으로 등록',label:'',preflight:'unknown',acted:0,seen:0}];
  r.task_checks={'사진 첨부':1,'상품 저장':0};
  r.limitations={SCENARIO_GUARD:2};
  const root=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  view.showTab('issues');
  const paper=printer.printableReport(s);
  assert.doesNotMatch(root.textContent,/실행기 제한|개선안 제시|후보 외/);
  assert.doesNotMatch(paper,/실행기 제한|개선안 제시|후보 외/);
  const paperBody=new dom.window.DOMParser().parseFromString(paper,'text/html').body;
  for(const container of [root,paperBody]){
    assert.match(container.querySelector('.pl-checks h3').textContent,/추가 확인\s*1건/);
  }
  for(const text of ['후속 행동 확인 필요','상품 저장','사진으로 등록']){
    assert.ok(root.textContent.includes(text),text);
    assert.ok(paper.includes(text),text);
  }
  assert.equal(root.querySelector('.pl-checks button').dataset.rvRecord,String(person.id));
  assert.equal(root.querySelectorAll('.pl-issues .record').length,0);
  assert.ok(paper.includes('&lt;확정&gt;'));
}));

test('voluntary exit reason remains visible without an attributed issue',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  const person=s.results.find(p=>p.act?.events.length);
  const event=person.act.events.at(-1);
  Object.assign(event,{action:'abandon',reason:'스캔 <시작점> 확인 어려움'});
  Object.assign(person.act.end,{result:'drop',drop_reason:'UNCLEAR_PURPOSE'});
  r.issues=[];
  const root=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  view.showTab('issues');
  const table=root.querySelector('.pl-checks');
  assert.ok(table.textContent.includes(event.reason));
  assert.ok(table.textContent.includes('연결된 문제 없음'));
  assert.ok(table.querySelector(`[data-rv-record="${person.id}"][data-rv-record-turn="${event.turn}"]`));
  assert.ok(printer.printableReport(s).includes('스캔 &lt;시작점&gt; 확인 어려움'));
}));

test('web and PDF share evidence, audit units and only verified journey links',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),r=s.runMeta.review,q=r.issues[0];
  const person=s.results.find(p=>p.act?.events.length>=2),[a,b]=person.act.events;
  a.observations=[{note:'처음에 상품을 찾기 어려움',polarity:'issue',dimension:'길찾기'}];
  const link={persona_id:person.id,turn:a.turn,observation_index:0,later_turn:b.turn,polarity:'issue',principle:q.principle,interpretation:'검색으로 경로 변경 <img>'};
  r.journeys=[link,{...link,later_turn:9999,interpretation:'연결할 수 없는 해석'}];
  r.audit_counts={checked:12,merged:3,removed_refs:4};
  q.basis='중간 이상 불편 두 명';
  const root=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  view.showTab('issues');
  assert.ok(root.querySelector('.audit-log').textContent.includes('관찰 근거 제외 4건'));
  assert.ok(root.querySelector('.basis').textContent.includes(q.basis));
  view.showTab('screens');
  const total=s.results.reduce((n,p)=>n+(p.act?.events.length||0),0);
  assert.ok(root.querySelector('.action-chart').textContent.includes('총 '+total+'회'));
  view.showTab('records');
  assert.equal(root.querySelectorAll('.journey-analysis tbody tr').length,1);
  assert.equal(root.querySelector('.journey-analysis img'),null);
  assert.ok(root.querySelector('.journey-analysis').textContent.includes(link.interpretation));
  const paper=printer.printableReport(s);
  for(const text of [q.basis,'관찰 근거 제외 4건','검색으로 경로 변경 &lt;img&gt;','전체 행동 '+total+'회'])assert.ok(paper.includes(text),text);
  assert.ok(!paper.includes('연결할 수 없는 해석'));
  r.excluded_observations=[`${person.id}:${a.turn}:0`];
  view.update(s);
  assert.equal(root.querySelector('.journey-analysis'),null);
  assert.ok(!printer.printableReport(s).includes('검색으로 경로 변경'));
}));

test('exploration endings, tool limits and withheld fixes stay separate across web and paper',()=>withReport(async({webSampleStudy,dom,mount,printer,model})=>{
  const s=webSampleStudy(),[a,b]=s.results;
  a.act.end={result:'explored',screen:a.act.end.screen,reason:'가격 확인 후 마침'};
  b.act.end={result:'limited',screen:b.act.end.screen,reason:'테스트 파일 미제공 <script>',task_progress:'동일 상품 상세 미확인 <script>'};
  const q=s.runMeta.review.issues[0];
  q.fix={change:'검증 전 초안',retest:'검증 전 조건'};q.fix_status='withheld';
  s.runMeta.review.audit_counts={confirmed:2,fix_checked:2,fix_withheld:1};
  const host=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  view.showTab('records');
  assert.equal(model.outcome(a),'explored');
  assert.equal(model.outcome(b),'limited');
  assert.equal(model.analyzeReport(s).dropped.some(p=>p===a||p===b),false);
  for(const key of ['explored','limited'])assert.equal(host.querySelector(`[data-outcome="${key}"] b`).textContent,'1명');
  assert.ok(host.querySelector('.matrix').textContent.includes('가격 확인 후 마침'));
  assert.match(host.querySelector('.matrix').textContent,/동일 상품 상세 미확인/);
  assert.equal(host.querySelector('.matrix script'),null);
  view.showTab('issues');
  assert.ok(host.querySelector('.entries').textContent.includes(q.title));
  assert.equal(host.querySelector('.plan .suggestion'),null);
  assert.match(host.querySelector('.audit-log').textContent,/개선안 대조 2건/);
  assert.doesNotMatch(host.textContent,/개선안 보류|검증 전 초안|검증 전 조건/);
  assert.equal(host.querySelector('.entries .pt-fix'),null);
  const html=printer.printableReport(s);
  for(const term of ['탐색 마침 1명','실행 제약 1명','가격 확인 후 마침','미제공 &lt;script&gt;','동일 상품 상세 미확인 &lt;script&gt;'])assert.ok(html.includes(term),term);
  assert.doesNotMatch(html,/개선안 보류|검증 전 초안|검증 전 조건/);
}));

test('screen analysis excludes feature audit tables while persona records retain evidence links',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),[a,b]=s.results;
  s.runMeta.review.feature_checks=[{name:'예약 조회',preflight:'unknown',success:'예약 상세 확인',confirmed:1,seen:2,acted:2,records:[
    {persona_id:a.id,state:'confirmed',turn:2},{persona_id:b.id,state:'attempted',turn:1}
  ]}];
  const host=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  view.showTab('screens');
  assert.equal(host.querySelector('.fv-out,[data-ar-jump="fv-results"]'),null);
  assert.doesNotMatch(host.querySelector('.pl-screens').textContent,/예약 상세 확인|모두 수행|기능별 결과/);
  view.showTab('records');
  assert.equal(host.querySelector('.fv-confirmed button').dataset.rvRecordTurn,'2');
  assert.match(host.querySelector('.fv-attempted').textContent,/조작 후 미확인/);
  assert.equal(host.querySelector('.fv-attempted button').dataset.rvRecord,String(b.id));
  const paper=printer.printableReport(s);
  assert.doesNotMatch(paper,/선택한 기능별 수행 결과|실행 기록 기준 수행 결과/);
  assert.match(paper,/개인별 기능 확인 기록/);
  assert.match(paper,/예약 조회/);
  assert.ok(!paper.includes('data-rv-record-turn='));
}));


test('report separates task completion from selected feature coverage, including zero and missing checks',()=>withReport(async({webSampleStudy,dom,mount,printer})=>{
  const s=webSampleStudy(),r=s.runMeta.review,[a,b]=s.results;
  delete s.reportSource;
  s.runMeta.engine='llm';
  s.task='내부 탐색 지시문';
  r.metrics.participants=2;
  r.task_checks={'상품 저장':1,'등록한 상품 상세 확인':0,'사진 첨부':2};
  r.feature_checks=Array.from({length:19},(_,i)=>({
    name:'기능 '+i,preflight:'unknown',success:'완료 안내',confirmed:i===0?1:0,seen:1,acted:1,
    records:[{persona_id:a.id,state:i===0?'confirmed':'seen',turn:2},{persona_id:b.id,state:'unseen'}]
  }));
  const host=dom.window.document.querySelector('#a'),view=mount('a',s,{compact:true});
  assert.equal(host.querySelector('.ds-product strong').textContent,s.product.name);
  assert.doesNotMatch(host.querySelector('.ds-stats').textContent,/상품 등록 완료/);
  assert.equal(host.querySelector('.rv-review-guide p').textContent,'AI 페르소나가 겪은 불편과 개선안을 화면별로 볼 수 있어요.');
  view.showTab('screens');
  assert.equal(host.querySelector('.fv-results,[data-ar-jump="fv-results"]'),null);
  assert.doesNotMatch(host.textContent,/모두 수행|미도달/);
  assert.match(host.querySelector('.fv-tasks').textContent,/사진 첨부[\s\S]*상품 저장[\s\S]*상세 확인\s*0/);
  view.showTab('records');
  assert.equal(host.querySelectorAll('.fv-wide tbody tr').length,19);
  assert.equal(host.querySelector('.fv-wide .fv-confirmed button').dataset.rvRecord,String(a.id));
  const paper=printer.printableReport(s);
  assert.match(paper,/상품 등록 완료\s*50%/);
  assert.doesNotMatch(paper,/모두 수행|data-rv-record-turn=|내부 탐색 지시문/);
  r.task_checks={'상품 저장':0};
  assert.match(printer.printableReport(s),/상품 등록 완료\s*0%/);
  delete r.task_checks;
  assert.doesNotMatch(printer.printableReport(s),/상품 등록 완료\s*0%/);
}));


test('screen selection keeps the quote and capture on the same turn and filters unused elements',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),root=dom.window.document.querySelector('#a');
  const actor=s.results[0],screen=s.screens[0];
  s.results=[actor];s.runMeta.review.issues=[];
  actor.act.path=[screen.id];
  actor.act.events=[1,2].map(turn=>({turn,action:'click',target:'다음',screen:screen.id,observations:turn===1?[]:[
    {polarity:'issue',dimension:'이해',element:'다음',note:'무엇이 저장되나요?'}]}));
  s.evidence=[0,1].map(turn=>({turn,persona_id:actor.id,image:'data:image/png;base64,'+turn,
    screen:{...screen,elements:[{id:'x',text:'다음'},{id:'y',text:'취소'}]},action:{target:'x'}}));
  mount('a',s,{compact:true}).showTab('screens');
  const pick=q=>root.querySelector(q);
  assert.equal(pick('.control-comment').dataset.rvRecordTurn,'2');
  assert.equal(pick('.shot-detail').dataset.rvRecordTurn,'2');
  assert.equal(pick('.board img').getAttribute('src'),s.evidence[1].image);
  assert.equal(pick('[data-control="1"]').hidden,true);
  pick('[data-control-mode="all"]').click();
  assert.equal(pick('[data-control="1"]').hidden,false);
  pick('[data-control="1"]').click();
  assert.equal(pick('.control-comment'),null);
  assert.match(pick('.control-focus').textContent,/취소/);
  pick('[data-control-mode="active"]').click();
  assert.equal(pick('.hot').dataset.control,'0');
  assert.match(pick('.control-focus').textContent,/무엇이 저장되나요/);
}));


test('overview presents the app name and recorded ratios without repeating the warning counts',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),review=s.runMeta.review;
  s.product.name='가게 <테스트>';
  s.workflow.revision=4;
  s.workspace={display_name:'수정 회차'};
  review.insights=[
    {kind:'strength',title:'로그인',evidence:'긍정 8 / 10명 · “바로 찾았어요.”'},
    {kind:'segment',issue:review.issues[0].key,title:'누락 항목',trait:'age',evidence:'연령대별 불편 언급 · 40대 1/3명 · 60대 이상 1/4명 · 같은 화면의 입력 경고 인원 40대 1/3명 · 60대 이상 1/4명'},
    {kind:'comparison',title:'3차 대비',comparable:false,evidence:'비교 조건이 달라요.'}
  ];
  const root=dom.window.document.querySelector('#a');
  mount('a',s,{compact:true});
  assert.equal(root.querySelector('.ds-product strong').textContent,s.product.name);
  assert.deepEqual([...root.querySelectorAll('.ri-ratio strong')].map(el=>el.textContent),['8 / 10명','1 / 3명','1 / 4명']);
  assert.doesNotMatch(root.querySelector('.ri-cards').textContent,/입력 경고 인원/);
  assert.match(root.querySelector('.ri-brief').textContent,/3차 대비/);
}));

test('first round ignores copied comparisons and one age band does not generate an age chart',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  s.workflow.revision=1;
  s.personas=s.personas.map(p=>({...p,attributes:{...p.attributes,profile:{...p.attributes.profile,age:26}}}));
  r.insights=[
    {kind:'comparison',title:'3차 대비',comparable:false,evidence:'예전 기록'},
    {kind:'segment',trait:'age',issue:r.issues[0].key,title:'이전 연령대',evidence:'이전 연령대'},
    {kind:'segment',trait:'job',issue:r.issues[0].key,title:'직군 비교',evidence:'직군별 불편 언급 · 판매 1/3명 · 사무 0/3명'}
  ];
  const root=dom.window.document.querySelector('#a');
  const view=mount('a',s,{compact:true});
  assert.match(root.querySelector('.ri-brief').textContent,/첫 회차/);
  assert.doesNotMatch(root.textContent,/3차 대비|이전 연령대/);
  assert.match(root.querySelector('.ri-cards').textContent,/직군별 불편 언급/);
  s.workflow.revision=2;
  r.insights=[{kind:'comparison',title:'1차 대비',comparable:true,evidence:'각 6명 중 자발적 이탈 2→1명 · 불편 언급 3→2명 · 나머지'}];
  view.update(s);
  assert.match(root.querySelector('[data-kind=comparison]').textContent,/1차 대비/);
  assert.match(root.querySelector('.ri-delta').textContent,/2명 → 1명/);
  r.insights=[];
  view.update(s);
  assert.match(root.querySelector('.ri-brief').textContent,/비교한 기록이 없어요/);
}));
test('screen tab resets to the entry page while direct screen links select their target',()=>withReport(async({webSampleStudy,dom,mount,reactions})=>{
  const s=webSampleStudy(),r=s.runMeta.review;
  const root=dom.window.document.querySelector('#a');
  const {visits,byScreen}=reactions(s,r).screens;
  const start=visits.indexOf(byScreen.get(s.results.find(p=>p.act?.path.length).act.path[0]));
  const other=visits.findIndex((v,i)=>i!==start);
  r.insights=[{kind:'strength',title:'확인',page:visits[other].id,evidence:'긍정 2명'}];
  const view=mount('a',s,{compact:true});
  const selected=()=>Number(root.querySelector('[data-screen][aria-pressed=true]').dataset.screen);
  root.querySelector('.ri-cards [data-ri-screen]').click();
  assert.equal(selected(),other);
  root.querySelector('[data-rv-tab=overview]').click();
  root.querySelector('[data-rv-tab=screens]').click();
  assert.equal(selected(),start);
  root.querySelector(`[data-screen="${other}"]`).click();
  assert.equal(selected(),other);
  view.showTab('screens');
  assert.equal(selected(),start);
}));

test('compact interview remembers each persona mode and cites the exact visit',()=>withReport(async({webSampleStudy,dom,mount})=>{
  const s=webSampleStudy(),[first,second]=s.results;
  const root=dom.window.document.querySelector('#a'),event=first.act.events[0];
  const view=mount('a',s,{compact:true,independentInterview:true,canUseLlm:()=>true,
    loadInterview:async id=>({llm_allowed:true,messages:id===first.id?[{
      question:'왜요?',answer:'먼저 찾아봤어요.\n\n로그를 근거로 생성한 AI 응답입니다. 실제 사람의 답변이 아닙니다.',mode:'llm',
      evidence:[{turn:event.turn,screen_id:event.screen,screen_label:'시작',log_id:42}]
    }]:[]})});
  const switchTo=async id=>{
    view.selectPersona(id,'interview');
    await new Promise(resolve=>setTimeout(resolve,0));
    return root.querySelector('[data-rv-mode]');
  };
  assert.equal((await switchTo(first.id)).value,'llm');
  assert.equal(root.querySelector('.id-text').textContent,'먼저 찾아봤어요.');
  const citation=root.querySelector('.id-evc');
  assert.equal(citation.dataset.rvRecordTurn,String(event.turn));
  assert.equal(citation.dataset.rvRecord,String(first.id));
  const pick=await switchTo(second.id);
  assert.equal(root.querySelector('.id-text'),null);
  pick.value='records';
  pick.dispatchEvent(new dom.window.Event('change',{bubbles:true}));
  assert.equal((await switchTo(first.id)).value,'llm');
  assert.equal((await switchTo(second.id)).value,'records');
}));

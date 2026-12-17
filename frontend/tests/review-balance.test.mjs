import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';

test('report distinguishes continued actions, stops, unique mentions and matched cards',async t=>{
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  t.after(()=>server.close());
  const {balance,balanceMarkup,matchedComparison}=await server.ssrLoadModule('/src/mockup/ReviewBalance.ts');
  const event=(turn,action)=>({turn,action,screen:'A',target:'이름'});
  const result=(id,drop_reason='MAX_TURNS')=>({id,persona_id:'P'+id,act:{
    events:[event(1,'fill'),event(2,'fill'),event(3,drop_reason==='MAX_TURNS'?'scroll':'abandon')],
    path:['A'],end:{result:'drop',drop_reason}
  }});
  const list=[result(1),result(2,'UNCLEAR_PURPOSE'),{id:3,act:null}];
  const note={dimension:'이해',turn:2,id:1,polarity:'issue',name:'P',label:'가입',note:'<unsafe>'};
  const rows=[note,note,{...note,polarity:'good'},{...note,id:2},{...note,id:3}];
  const summary=balance(list,rows);
  assert.equal(summary.bands.length,7);
  assert.equal(summary.bands[0].issue,2);
  assert.equal(summary.bands[0].good,1);
  assert.deepEqual(summary.actions,{click:0,fill:4,scroll:1,repeat:2});
  assert.deepEqual([summary.continued,summary.voluntary,summary.system],[1,1,1]);
  assert.doesNotMatch(balanceMarkup({results:list},rows),/<unsafe>/);
  const study=(first,entries)=>({
    screens:[{id:'A',label:'가입'}],results:entries.map((_,i)=>result(first+i)),
    personas:entries.map((key,i)=>({id:first+i,attributes:{source:{library_entry_id:key}}})),
    runMeta:{review:{issues:[],page_by_screen:{A:'A'},page_labels:{A:'가입'}}}
  });
  const prev=study(1,[10,11,12,12]),next=study(22,[10,12,13]);
  assert.match(matchedComparison(prev,next),/공통 페르소나 1명/);
  next.results[0].act=null;
  assert.match(matchedComparison(prev,next),/확인할 수 없어요/);
  const {highlights,journeyMarkup}=await server.ssrLoadModule('/src/mockup/ReviewOverview.ts');
  const {dashboard,evidenceRect}=await server.ssrLoadModule('/src/mockup/ReportDashboard.ts');
  const {reactions}=await server.ssrLoadModule('/src/mockup/ReviewReactions.ts');
  const s=study(1,[10,11]);
  s.product={name:'테스트 <앱>'};
  s.results=list;
  for(const p of list.slice(0,2))p.act.events[1].observations=[note,{...note,polarity:'good'}];
  const path={persona_id:1,turn:2,observation_index:0,later_turn:3,polarity:'issue',principle:'5.4',interpretation:'<안내로 이동>'};
  const r={principles:{'5.4':'학습 용이성'},journeys:[path,{...path,later_turn:20,interpretation:'가짜 연결'}],
    issues:[{priority:'우선 수정',title:'<test>',affected:2,exposed:2,support:'reaction',page:'A',
      evidence:[1,1,2].map(persona_id=>({persona_id,turn:2,screen:'A'}))}]};
  const f=reactions(s,r),stats=highlights(s,r,f);
  assert.deepEqual(stats.endings.map(e=>[e.label,e.rows.length]),[['자발적 중단',1],['행동 한도',1]]);
  assert.equal(stats.continued.length,1);
  assert.equal(stats.strength.good,2);
  assert.equal(stats.members.size,2);
  r.metrics={participants:2,missing:1,reached:0};
  r.evaluation='ready';
  r.issues[0].area='UI';
  const markup=dashboard(s,r,f);
  assert.match(markup,/앱·웹 이름<\/span>\s*<strong[^>]*>테스트 &lt;앱&gt;<\/strong>/);
  assert.doesNotMatch(markup,/<test>|목표 도달/);
  assert.match(markup.replace(/<[^>]*>/g,''),/자발적 이탈률50%1 \/ 2명/);
  assert.doesNotMatch(markup,/TOP 3|[123]위|rd-foot|rd-good/);
  assert.match(markup,/data-rd-key="exit-2"/);
  assert.doesNotMatch(markup,/data-rd-key="exit-1"/);
  assert.match(markup,/&lt;test&gt;/);
  const element={text:'다음',rect:{x:20,y:100,width:40,height:80}};
  const shot={image:'image',screen:{viewport:{width:100,height:200},elements:[element]}};
  assert.equal(evidenceRect(shot,'다음'),'left:20%;top:50%;width:40%;height:40%');
  assert.equal(evidenceRect(shot,'다른 버튼'),'');
  shot.screen.elements.push(element);
  assert.equal(evidenceRect(shot,'다음'),'');
  shot.screen.elements=[{...element,in_view:false}];
  assert.equal(evidenceRect(shot,'다음'),'');
  shot.screen.elements=[{...element,rect:{x:-10,y:160,width:40,height:80}}];
  assert.equal(evidenceRect(shot,'다음'),'left:0%;top:80%;width:30%;height:20%');
  const paths=journeyMarkup(s,r,f);
  assert.match(paths,/&lt;안내로 이동&gt;/);
  assert.doesNotMatch(paths,/가짜 연결/);
  r.excluded_observations=['1:2:0'];
  assert.doesNotMatch(journeyMarkup(s,r,reactions(s,r)),/안내로 이동/);
});

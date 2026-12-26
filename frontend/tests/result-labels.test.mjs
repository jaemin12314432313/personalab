import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
import {createServer} from 'vite';

const person=(id,label)=>({id,attributes:{profile:{age:30,job_group:'직장인'},source:{persona_id:label}}});
const act=end=>({path:['s1'],events:[],end:{screen:'s1',...end}});

test('results use the unique roster number and the roster marks only real exits and missing records',async()=>{
 const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
 const dom=new JSDOM('<section id="stage"></section>');const old=globalThis.document;globalThis.document=dom.window.document;
 let stage;
 try{
  const {withPersonaIds}=await server.ssrLoadModule('/src/studio/model.ts');
  const {suggestedQuestions}=await server.ssrLoadModule('/src/mockup/ReportModel.ts');
  const {mountLiveStage}=await server.ssrLoadModule('/src/mockup/LiveStage.ts');
  const personas=[person(1,'P0133'),person(2,'P0135'),person(3,'P0132'),person(4,'P0136')];
  const raw=[
   {id:1,persona_id:'P001',ask:null,act:act({result:'explored'})},
   {id:2,persona_id:'P001',ask:null,act:{...act({result:'drop',drop_reason:'PRIVACY'}),events:[{turn:1,screen:'s1',action:'abandon',target:null}]}},
   {id:3,persona_id:'E0025',ask:null,act:null},
   {id:4,persona_id:'E0901',ask:null,act:act({result:'drop',drop_reason:'MAX_TURNS'})},
   {id:9,persona_id:'P009',ask:null,act:null},
  ];
  const results=withPersonaIds(raw,personas);
  assert.deepEqual(results.map(r=>r.persona_id),['P0133','P0135','P0132','P0136','P009']);
  assert.equal(raw[0].persona_id,'P001');
  assert.deepEqual(results.slice(0,4).map(suggestedQuestions),[[1,2],[0,1],[0,1],[0,1]]);

  stage=mountLiveStage(document.getElementById('stage'));
  const study={id:'labels',runs:{act:1},status:'done',personas,results,workflow:{source:{kind:'html',preview:'data:image/jpeg;base64,YQ=='},scope:{viewport:'mobile'}},evidence:[]};
  const badges=()=>[...document.querySelectorAll('.studio-roster [data-observe]')].map(b=>b.querySelector('em')?.textContent||'');
  stage.update(study);
  assert.deepEqual(badges(),['','이탈','미완료','']);
  stage.update({...study,status:'running'});
  assert.deepEqual(badges(),['','이탈','','']);
 }finally{stage?.dispose?.();globalThis.document=old;dom.window.close();await server.close();}
});

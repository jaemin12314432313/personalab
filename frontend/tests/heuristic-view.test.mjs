import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';

test('휴리스틱 카드: 평가 없으면 비어 있고, 있으면 기준별 집계와 AI 응답 표기를 보여준다',async()=>{
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  try{
    const {heuristicMarkup}=await server.ssrLoadModule('/src/mockup/HeuristicView.ts');
    const base={personas:[{id:1,attributes:{profile:{age:20,job_group:'대학생'},source:{persona_id:'P001'}}}]};
    assert.equal(heuristicMarkup({...base,heuristic:null}),'');
    const h={rev:'x',criteria:[{key:'h1',name:'상태 파악',description:'지금 어디인지'}],summary:{h1:{나쁨:1}},failed_personas:0,
      results:[{persona_id:1,screens:[],complete:'아니오',criteria:{h1:{label:'나쁨',evidence:'진행 표시가 없다'}},opinions:{suggestion:'단계 표시 추가'}}]};
    const html=heuristicMarkup({...base,heuristic:h});
    assert.ok(html.includes('상태 파악'));assert.ok(html.includes('나쁨 1'));assert.ok(html.includes('진행 표시가 없다'));
    assert.ok(html.includes('Synthetic User Response'));assert.ok(html.includes('단계 표시 추가'));
  }finally{await server.close();}
});

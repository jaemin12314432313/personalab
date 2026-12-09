import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {JSDOM} from 'jsdom';

test('source connection offers an optional test-account form that never autofills or stores the password',async()=>{
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom',logLevel:'silent'});
  try{
    const {sourceMarkup}=await server.ssrLoadModule('/src/mockup/WorkflowView.ts');
    const doc=new JSDOM(sourceMarkup()).window.document;
    const pass=doc.querySelector('#sourceLoginPass'),user=doc.querySelector('#sourceLoginUser');
    assert.ok(pass&&user,'계정 입력칸이 있어야 한다');
    assert.equal(pass.type,'password');                          // 화면에 글자가 보이지 않는다
    assert.equal(pass.getAttribute('autocomplete'),'new-password'); // 브라우저가 비밀번호를 저장·자동완성하지 않게
    assert.ok(doc.querySelector('details.wf-login'));            // 선택 항목이라 접혀 있다
    assert.ok(!doc.querySelector('details.wf-login').hasAttribute('open'));
    assert.match(doc.querySelector('details.wf-login').textContent,/저장하지 않으며/);
  }finally{await server.close();}
});

test('connectWeb sends the login only when an account is given',async()=>{
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom',logLevel:'silent'});
  const sent=[];
  const dom=new JSDOM('',{url:'http://localhost/'});
  Object.defineProperty(globalThis,'window',{value:dom.window,configurable:true,writable:true});
  const original=globalThis.fetch;
  globalThis.fetch=async(url,init)=>{sent.push(JSON.parse(init.body));return new Response('{}',{status:200,headers:{'content-type':'application/json'}});};
  try{
    const api=await server.ssrLoadModule('/src/api/studio.ts');
    await api.connectWeb(1,'https://a.test','desktop','web');
    await api.connectWeb(1,'https://a.test','desktop','web',{username:'u',password:'p'});
    assert.equal('login' in sent[0],false);
    assert.deepEqual(sent[1].login,{username:'u',password:'p'});
  }finally{globalThis.fetch=original;delete globalThis.window;await server.close();}
});

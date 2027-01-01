import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
import {createServer} from 'vite';
const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
const {mountAudienceBuilder,emptyAudience}=await server.ssrLoadModule('/src/mockup/AudienceBuilder.ts');
const {newStudy}=await server.ssrLoadModule('/src/studio/model.ts');
test.after(()=>server.close());
async function until(fn){for(let i=0;i<150;i++){if(fn())return;await new Promise(r=>setTimeout(r,10));}throw new Error('Audience UI timed out');}
const cards=Array.from({length:6},(_,i)=>({id:401+i,panel_id:7,source_persona_id:`P${i}`,profile_hash:'',attributes:{profile:{age:[24,35,48,67,29,53][i],sex:i%2?'여':'남',job_group:i%2?'사무·관리':'자영업',region:'서울'},traits:{digital:['높음','낮음','중간'][i%3],privacy:'중간'},audience_traits:i<2?{privacy_concern:4,learning_ease:'높음',generative_ai_familiarity:i?'앎':'들어봄'}:i===2?{generative_ai_familiarity:'모름'}:{},card_text:'공개 요약 프로필',source:{library_entry_id:401+i}}}));
async function environment(fn){
 const dom=new JSDOM('<div id="host"></div>',{url:'http://localhost/#personas'}),host=dom.window.document.getElementById('host'),study=newStudy();
 let key='own-study',applied,fail=false,late;
 const calls=[],oldFetch=globalThis.fetch,oldMatch=globalThis.matchMedia;
 dom.window.HTMLElement.prototype.scrollIntoView=()=>{};globalThis.matchMedia=()=>({matches:true});
 globalThis.fetch=async(url,options={})=>{const body=options.body?JSON.parse(options.body):undefined;calls.push({url,body});
  if(url.endsWith('/audience/facets'))return new Response(JSON.stringify({max_selection:100,total:6,jobs:['자영업','사무·관리'],regions:['서울'],digital:['높음','중간','낮음']}));
  if(url.endsWith('/audience/search'))return new Response(JSON.stringify({total:6,duplicates_excluded:49,items:cards.slice(body.offset,body.offset+body.limit)}));
  if(url.endsWith('/audience/recommend')){if(late)return new Promise(resolve=>{late.resolve=resolve;});if(fail)return new Response(JSON.stringify({detail:'추천 연결 실패'}),{status:503});return new Response(JSON.stringify({total:cards.length,requested_count:body.count,items:cards.slice(0,body.count)}));}
  const id=Number(String(url).split('/').pop());return new Response(JSON.stringify(cards.find(p=>p.id===id)));
 };
 const builder=mountAudienceBuilder(host,{get:()=>study,key:()=>key,ready:()=>true,draft:a=>{study.audienceDraft=a;},apply:async a=>{applied=a;study.personas=cards.filter(p=>a.entry_ids.includes(p.id)).map(p=>({id:p.id,attributes:p.attributes}));study.workflow={scope:{audience:a}};delete study.audienceDraft;}});
 const d=dom.window.document,click=q=>d.querySelector(q).click(),input=(id,value)=>{const n=d.getElementById(id);n.value=value;n.dispatchEvent(new dom.window.Event('input',{bubbles:true}));};
 try{builder.sync();builder.showPage('personas');await until(()=>!builder.state().loading&&d.querySelector('[data-audience-filter="jobs"]'));await fn({d,host,study,calls,builder,click,input,get applied(){return applied;},fail:()=>{fail=true;},defer:()=>late={},changeKey:()=>{key='other-study';builder.refresh();}});}
 finally{builder.dispose();globalThis.fetch=oldFetch;if(oldMatch===undefined)delete globalThis.matchMedia;else globalThis.matchMedia=oldMatch;dom.window.close();}
}

test('recommendation is the default and exact profiles can be replaced and saved',async()=>{
 await environment(async env=>{const {d,host,study,calls,builder,click,input}=env;
  assert.equal(d.getElementById('audienceManual'),null);assert.ok(!host.textContent.includes('중복 원천'));assert.equal(builder.state().selected,0);
  assert.equal(calls.some(call=>call.url.endsWith('/audience/search')),false);
  assert.equal(host.querySelector('.ab-compose').parentElement,host.querySelector('.ab-results-column').parentElement);
  assert.equal(d.getElementById('audienceCount').closest('.ab-conditions').tagName,'FIELDSET');
  const jobs=host.querySelector('.ab-filter-select');jobs.open=true;await until(()=>jobs.open);jobs.dispatchEvent(new d.defaultView.KeyboardEvent('keydown',{key:'Escape',bubbles:true}));assert.equal(jobs.open,false);assert.equal(d.activeElement,jobs.querySelector('summary'));
  jobs.open=true;d.getElementById('audienceCount').click();assert.equal(jobs.open,false);
  input('audienceDescription','예약을 직접 관리하는 자영업자');input('audienceCount','3');click('[data-audience-action="auto"]');await until(()=>builder.state().selected===3&&!builder.state().loading);
  assert.doesNotMatch(d.querySelector('.ab-compose').textContent,/예약을 직접 관리하는 자영업자|설명은 탐색 맥락/);
  assert.equal(d.getElementById('audienceDescription').value,'예약을 직접 관리하는 자영업자');
  assert.equal(d.querySelectorAll('.ab-review-person').length,3);
  assert.equal(d.querySelector('.ab-results-heading .ab-participant-summary').textContent,'AI 페르소나 3명 · 자영업, 사무·관리 · 24–48세');
  assert.equal(d.querySelector('.ab-selection'),null);
  assert.equal(d.querySelector('.ab-roster-toolbar'),null);
  assert.equal(d.querySelector('[data-audience-action="manual"],[data-audience-action="clear"]'),null);
  const table=d.getElementById('audienceDistribution');
  assert.match(table.querySelector('.studio-age').textContent,/20대 1명.*30대 1명.*40대 1명/);
  const privacy=table.querySelector('[data-trait-distribution="privacy_concern"]');
  assert.equal(table.querySelectorAll('[data-trait-distribution]').length,8);
  const learningHelp=table.querySelector('[data-trait-distribution="learning_ease"] .ab-distribution-help-icon');
  assert.equal(learningHelp.textContent,'?');
  assert.equal(learningHelp.getAttribute('aria-label'),'학습 용이성 설명');
  const learningTooltip=d.getElementById(learningHelp.getAttribute('aria-describedby'));
  assert.equal(learningTooltip.getAttribute('role'),'tooltip');
  assert.equal(learningTooltip.textContent,'새 서비스에 쉽게 익숙해지는 정도');
  assert.equal(table.querySelectorAll('.ab-distribution-header [role="columnheader"]').length,7);
  assert.equal(privacy.querySelectorAll('.ab-distribution-cell').length,5);
  assert.equal(privacy.querySelectorAll('.ab-distribution-empty').length,4);
  assert.match(privacy.querySelector('.ab-distribution-grade[data-grade="4"]').textContent,/2명$/);
  assert.doesNotMatch(privacy.querySelector('.ab-distribution-grade[data-grade="4"]').textContent,/%/);
  const breakdown=privacy.querySelector('.ab-distribution-breakdown');
  assert.equal(breakdown.querySelector('[data-grade="4"]').textContent,'4점 2명 (66.7%)');
  assert.equal(breakdown.querySelector('[data-grade="missing"]').textContent,'미등록 1명 (33.3%)');
  assert.deepEqual([...table.querySelectorAll('.ab-distribution-legend li')].map(entry=>entry.textContent),['매우 낮음','낮음','보통','높음','매우 높음','미등록']);
  assert.equal(table.querySelector('.ab-plot'),null);
  const profile=table.parentElement.querySelector('[data-audience-profile="401"]').parentElement;
  assert.equal(profile.open,false);
  assert.equal(profile.querySelector('summary').textContent,'특성 보기');
  assert.equal(d.querySelector('[data-audience-replace="401"]').textContent,'교체');
  click('[data-audience-profile="401"]');
  assert.equal(profile.open,true);
  assert.equal(profile.closest('article').querySelector('.ab-review-profile small').textContent,'서울특별시 · 자영업');
  assert.equal(profile.querySelectorAll('[data-profile-trait]').length,8);
  assert.equal(profile.querySelector('[data-profile-trait="learning_ease"] dd').textContent,'높음');
  assert.equal(profile.querySelector('[data-profile-trait="privacy_concern"] dd').textContent,'4점');
  assert.equal(profile.querySelector('[data-profile-trait="digital_skills"] dd').textContent,'미등록');
  assert.equal(profile.querySelector('[data-profile-trait="digital_skills"] [data-current]'),null);
  assert.doesNotMatch(profile.textContent,/프로필 요약/);
  click('[data-audience-profile="401"]');
  assert.equal(profile.open,false);
  click('[data-audience-profile="403"]');
  const secondProfile=d.querySelector('[data-audience-profile="403"]').parentElement;
  assert.equal(secondProfile.open,true);
  assert.equal(secondProfile.querySelector('[data-profile-trait="privacy_concern"] dd').textContent,'미등록');
  assert.equal(secondProfile.querySelector('[data-profile-trait="generative_ai_familiarity"] dd').textContent,'몰라요');
  click('[data-audience-profile="401"]');
  click('[data-audience-replace="401"]');await until(()=>!builder.state().loading&&!study.audienceDraft.entry_ids.includes(401));
  // 교체는 후보 목록을 열지 않고, 같은 조건의 다른 사람으로 바로 바뀐다
  assert.equal(study.audienceDraft.entry_ids.length,3);assert.ok(study.audienceDraft.entry_ids.includes(402)&&study.audienceDraft.entry_ids.includes(403));assert.equal(new Set(study.audienceDraft.entry_ids).size,3);
  assert.equal(d.querySelector('[data-audience-profile="404"]').parentElement.open,true);
  assert.equal(d.querySelector('.ab-results-heading .ab-participant-summary').textContent,'AI 페르소나 3명 · 사무·관리, 자영업 · 35–67세');
  assert.equal(d.querySelector('[data-audience-profile="403"]').parentElement.open,true);
  assert.equal(d.querySelector('[data-audience-profile="402"]').parentElement.open,false);
  assert.equal(d.querySelector('#audienceDistribution [data-trait-distribution="privacy_concern"] .ab-distribution-breakdown [data-grade="missing"]').textContent,'미등록 2명 (66.7%)');
  assert.equal(d.querySelector('[data-audience-remove]'),null);assert.equal(await builder.save(),true);assert.deepEqual(env.applied.entry_ids,[404,402,403]);assert.equal(env.applied.requested_count,3);assert.ok(!calls.some(c=>/runs|panel\/generate/.test(c.url)));
 });
});

test('shortfall never silently replaces an existing group or relaxes conditions',async()=>{
 await environment(async({d,study,builder,click,input,calls})=>{
  input('audienceDescription','사용자 맥락');input('audienceCount','2');click('[data-audience-action="auto"]');await until(()=>builder.state().selected===2&&!builder.state().loading);
  input('audienceCount','10');click('[data-audience-action="auto"]');await until(()=>!builder.state().loading&&d.querySelector('[data-audience-action="accept-available"]'));
  assert.deepEqual(study.audienceDraft.entry_ids,[401,402]);assert.ok(d.getElementById('audienceShortfall').textContent.includes('6명만'));
  assert.equal(d.activeElement,d.getElementById('audienceShortfall'));
  assert.ok(d.querySelector('.ab-compose').contains(d.getElementById('audienceShortfall')));
  click('[data-audience-action="accept-available"]');assert.equal(builder.state().selected,6);assert.equal(d.getElementById('audienceCount').value,'6');assert.equal(study.audienceDraft.requested_count,6);
  const reco=calls.filter(c=>c.url.endsWith('/audience/recommend'));assert.equal(reco.length,2);assert.deepEqual(reco[1].body.filters,emptyAudience().filters);
 });
});

test('zero matching trait values offers an explicit retry that keeps other criteria', async () => {
 await environment(async ({d, study, builder, calls, click, input}) => {
  input('audienceAgeMin', '24');
  input('audienceCount', '2');
  const min = d.querySelector('[data-trait-filter="generative_ai_familiarity"] [data-trait-bound="min"]');
  min.value = '3';
  min.dispatchEvent(new d.defaultView.Event('input', {bubbles: true}));
  click('[data-audience-action="auto"]');
  await until(() => d.getElementById('audienceShortfall').textContent.includes('0명'));
  assert.equal(builder.state().selected, 0);
  assert.deepEqual(study.audienceDraft.filters.traits.generative_ai_familiarity, ['이용']);
  const search = calls.findLast(call => call.url.endsWith('/audience/search')).body;
  assert.equal(search.filters.age_min, 24);
  assert.equal(search.filters.traits, undefined);
  assert.equal(calls.filter(call => call.url.endsWith('/audience/recommend')).length, 0);
  click('[data-audience-action="widen-traits"]');
  await until(() => builder.state().selected === 2 && !builder.state().loading);
  const request = calls.findLast(call => call.url.endsWith('/audience/recommend')).body;
  assert.equal(request.filters.traits, undefined);
  assert.equal(request.filters.age_min, 24);
  assert.equal(request.count, 2);
 });
});

test('trait sliders submit, restore and reset audience conditions', async () => {
 await environment(async ({d, study, builder, calls, click, input}) => {
  const details = () => d.getElementById('audienceAdvancedFilters');
  assert.equal(details().open, false);
  click('#audienceAdvancedFilters > summary');
  assert.equal(details().open, true);
  assert.equal(d.querySelectorAll('.ab-compose [data-trait-filter]').length, 8);
  assert.equal(d.querySelectorAll('.ab-compose input[type="range"]').length, 16);
  assert.equal(d.querySelector('[data-audience-filter="digital"]'), null);
  const min = '[data-trait-filter="privacy_concern"] [data-trait-bound="min"]';
  const familiarity = '[data-trait-filter="generative_ai_familiarity"]';
  const aiMin = `${familiarity} [data-trait-bound="min"]`;
  const aiMax = `${familiarity} [data-trait-bound="max"]`;
  assert.deepEqual([...d.querySelectorAll(`${familiarity} .ab-trait-ticks span`)].map(tick => tick.textContent), ['몰라요', '들어봤어요', '알고 있어요', '써봤어요']);
  const handle = d.querySelector(min);
  handle.value = '2';
  handle.dispatchEvent(new d.defaultView.Event('input', {bubbles: true}));
  for (const [selector, value] of [[aiMin, '1'], [aiMax, '2']]) {
   const slider = d.querySelector(selector);
   slider.value = value;
   slider.dispatchEvent(new d.defaultView.Event('input', {bubbles: true}));
  }
  const traits = {privacy_concern: [3, 4, 5], generative_ai_familiarity: ['들어봄', '앎']};
  assert.deepEqual(study.audienceDraft.filters.traits, traits);
  assert.equal(handle.getAttribute('aria-valuetext'), '3점');
  builder.refresh();
  await until(() => !builder.state().loading);
  assert.equal(details().open, false);
  assert.equal(d.querySelector(min).value, '2');
  assert.equal(d.querySelector(aiMin).getAttribute('aria-valuetext'), '들어봤어요');
  assert.equal(d.querySelector(aiMax).getAttribute('aria-valuetext'), '알고 있어요');
  input('audienceCount', '2');
  click('[data-audience-action="auto"]');
  await until(() => builder.state().selected === 2 && !builder.state().loading);
  assert.equal(details().open, false);
  assert.equal(calls.findLast(call => call.url.endsWith('/audience/search')).body.filters.traits, undefined);
  assert.deepEqual(study.audienceDraft.entry_ids, [401, 402]);
  const resetPrivacy = '[data-trait-filter="privacy_concern"] [data-trait-reset]';
  click('#audienceAdvancedFilters > summary');
  click(resetPrivacy);
  assert.equal(d.querySelector(min).value, '0');
  assert.equal(d.querySelector(resetPrivacy).hasAttribute('data-current'), true);
  assert.deepEqual(study.audienceDraft.filters.traits, {generative_ai_familiarity: ['들어봄', '앎']});
  click('[data-audience-action="reset"]');
  assert.equal(details().open, true);
  assert.equal(d.querySelector(min).value, '0');
  assert.equal(d.querySelector(aiMin).value, '0');
  assert.equal(d.querySelector(aiMax).value, '3');
  assert.equal(study.audienceDraft.filters.traits, undefined);
 });
});

test('saved noncontiguous AI familiarity choices persist until the range is edited', async () => {
 await environment(async ({d, study, builder, calls, click, input}) => {
  const legacy = ['이용', '모름'];
  const filter = '[data-trait-filter="generative_ai_familiarity"]';
  study.audienceDraft = emptyAudience();
  study.audienceDraft.filters.traits = {generative_ai_familiarity: legacy};
  builder.refresh();
  await until(() => !builder.state().loading);
  input('audienceCount', '1');
  click('[data-audience-action="auto"]');
  await until(() => builder.state().selected === 1 && !builder.state().loading);
  assert.equal(calls.findLast(call => call.url.endsWith('/audience/search')).body.filters.traits, undefined);
  assert.deepEqual(study.audienceDraft.entry_ids, [403]);
  assert.match(d.querySelector(`${filter} .ab-trait-saved-note`).textContent, /몰라요 · 써봤어요/);
  input('audienceCount', '2');
  assert.deepEqual(study.audienceDraft.filters.traits.generative_ai_familiarity, legacy);
  const min = d.querySelector(`${filter} [data-trait-bound="min"]`);
  min.value = '1';
  min.dispatchEvent(new d.defaultView.Event('input', {bubbles: true}));
  assert.deepEqual(study.audienceDraft.filters.traits.generative_ai_familiarity, ['들어봄', '앎', '이용']);
  assert.equal(d.querySelector(`${filter} .ab-trait-saved-note`), null);
 });
});

test('recommendation failure and replacement cancellation preserve choices; changed conditions require review',async()=>{
 await environment(async({d,study,builder,click,input,fail})=>{
  input('audienceDescription','사용자 맥락');input('audienceCount','2');click('[data-audience-action="auto"]');await until(()=>builder.state().selected===2&&!builder.state().loading);
  click('[data-audience-replace="401"]');await until(()=>!builder.state().loading&&!study.audienceDraft.entry_ids.includes(401));const afterReplace=[...study.audienceDraft.entry_ids];assert.equal(afterReplace.length,2);assert.ok(afterReplace.includes(402));
  fail();click('[data-audience-action="auto"]');await until(()=>!builder.state().loading&&d.getElementById('audienceError').textContent.includes('추천 연결 실패'));assert.deepEqual(study.audienceDraft.entry_ids,afterReplace);
  const conditionsChanged=()=>d.querySelector('.ab-results-heading #audienceConditionsChanged').textContent;
  assert.equal(conditionsChanged(),'');
  input('audienceAgeMin','35');assert.match(conditionsChanged(),/조건이 바뀌었어요/);
  assert.equal(await builder.save(),false);assert.ok(d.getElementById('audienceError').textContent.includes('참여 조건이 바뀌었어요'));assert.equal(builder.state().selected,2);
  input('audienceAgeMin','');assert.equal(conditionsChanged(),'');
 });
});

test('unsaved recommended profiles restore after refresh and late responses cannot overwrite another study',async()=>{
 await environment(async({study,builder,input,click,d,defer,changeKey})=>{
  input('audienceDescription','사용자 맥락');input('audienceCount','6');click('[data-audience-action="auto"]');await until(()=>builder.state().selected===6&&!builder.state().loading);
  builder.refresh();await until(()=>!builder.state().loading&&d.querySelectorAll('.ab-review-person').length===6);assert.ok(d.getElementById('audienceSelectedList').textContent.includes('67세'));
  const delayed=defer();click('[data-audience-action="auto"]');await until(()=>delayed.resolve);study.audienceDraft=emptyAudience();study.personas=[];changeKey();await until(()=>!builder.state().loading);
  delayed.resolve(new Response(JSON.stringify({total:6,requested_count:6,items:cards})));await new Promise(r=>setTimeout(r,20));assert.equal(builder.state().selected,0);
 });
});


test('full region names preserve old selected filters and submit the real canonical condition',async()=>{
 await environment(async({d,study,builder,calls,click,input})=>{
  study.audienceDraft={...emptyAudience(),description:'지역 조건 검증',filters:{...emptyAudience().filters,regions:['서울']}};
  builder.refresh();builder.showPage('personas');await until(()=>!builder.state().loading&&d.querySelector('[data-audience-filter="regions"]'));
  const region=d.querySelector('[data-audience-filter="regions"]');assert.equal(region.value,'서울특별시');assert.equal(region.checked,true);assert.ok(region.closest('label').textContent.includes('서울특별시'));
  assert.equal(region.closest('details').dataset.audienceFacet,'regions');
  input('audienceCount','2');click('[data-audience-action="auto"]');await until(()=>builder.state().selected===2&&!builder.state().loading);
  assert.deepEqual(calls.filter(c=>c.url.endsWith('/audience/recommend')).at(-1).body.filters.regions,['서울특별시']);
  assert.ok(d.querySelector('.ab-review-person').textContent.includes('서울특별시'));
  assert.deepEqual(study.audienceDraft.filters.regions,['서울특별시']);
 });
});

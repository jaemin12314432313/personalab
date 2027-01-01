import {regionOptions} from './RegionNames';
import {portraitMarkup,displayAttributes} from './DisplayPersona';
import {audiencePortraits} from './AudiencePortraits';
import {mountTraitRangePointers,readTraitFilters,resetTraitFilter,traitFiltersMarkup,traitFilterSummary} from './AudienceTraitFilters';
import {audienceTraitDistributionMarkup} from './AudienceTraitDistribution';
import {audienceTraits,traitValueLabel} from './AudienceTraits';
import * as api from '../api/studio';
import type {AudienceDefinition, AudienceFilters, Study} from '../studio/model';
import './audience.css';
const esc=(v:unknown)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
export const emptyAudience=():AudienceDefinition=>({description:'',context:'',filters:{query:'',age_min:null,age_max:null,jobs:[],regions:[],digital:[]},entry_ids:[]});
const PAGE_SIZE=4, REVIEW_SIZE=6, RESTORE_BATCH=4, TRAIT_PAGE_SIZE=100;

export function mountAudienceBuilder(host:HTMLElement,options:{get:()=>Study;key:()=>string;ready:()=>boolean;draft:(a:AudienceDefinition)=>void;apply:(a:AudienceDefinition)=>Promise<void>;changed?:()=>void}){
 let key='',generation=0,loading=false,saving=false,facets:api.AudienceFacets|undefined;
 let known=new Map<number,api.LibraryPersona>(),selected=new Set<number>();
 let appliedFilters='',error='',status='',reviewLimit=REVIEW_SIZE;
 let pendingShortfall:api.AudienceRecommendation|undefined;
 let traitSearch: {key:string;items:api.LibraryPersona[]} | undefined;
 let audience=emptyAudience(),desiredCount=30,currentPage:'people'|'personas'='people';
 const locked=()=>Boolean(options.get().runs?.act||options.get().runs?.ask);
 const valid=(g:number,k:string)=>generation===g&&options.key()===k;
 const filterKey=()=>JSON.stringify(audience.filters);
 const filtersDirty=()=>filterKey()!==appliedFilters;
 function capture(changed?:EventTarget|null){
  const val=(id:string)=>host.querySelector<HTMLInputElement>(`#${id}`)?.value||'';
  const values=(field:string)=>[...host.querySelectorAll<HTMLInputElement>(`[data-audience-filter="${field}"]:checked`)].map(i=>i.value);
  desiredCount=Number(val('audienceCount'));audience.description=val('audienceDescription');audience.context=val('audienceContext');
  const traits=readTraitFilters(host,changed);
  audience.filters={query:val('audienceQuery').trim(),age_min:val('audienceAgeMin')===''?null:Number(val('audienceAgeMin')),age_max:val('audienceAgeMax')===''?null:Number(val('audienceAgeMax')),jobs:values('jobs'),regions:values('regions'),digital:audience.filters.digital,...(Object.keys(traits).length?{traits}:{})};
  audience.entry_ids=[...selected];audience.requested_count=Number.isInteger(desiredCount)&&desiredCount>0&&desiredCount<=(facets?.max_selection||100)?desiredCount:undefined;
 }
 function persist(changed?:EventTarget|null){capture(changed);options.draft(structuredClone(audience));}
 function checkFilters(){const f=audience.filters;if([f.age_min,f.age_max].some(n=>n!==null&&(!Number.isInteger(n)||n<0||n>120)))throw new Error('나이는 0~120 사이의 정수로 입력하세요.');if(f.age_min!==null&&f.age_max!==null&&f.age_min>f.age_max)throw new Error('최소 나이는 최대 나이보다 작아야 해요.');}
 function checkCount(){if(!Number.isInteger(desiredCount)||desiredCount<1||desiredCount>(facets?.max_selection||100))throw new Error(`인원은 1~${facets?.max_selection||100}명으로 입력하세요.`);}
 function facetValue(field:'jobs'|'regions'){const values=audience.filters[field];return values.length===0?'전체':values.length===1?values[0]:`${values[0]} 외 ${values.length-1}개`;}
 function chips(field:'jobs'|'regions',label:string,values:string[]){
  const choices=values.length?values.map(v=>`<label><input type="checkbox" data-audience-filter="${field}" value="${esc(v)}" ${audience.filters[field].includes(v)?'checked':''}><span>${esc(v)}</span></label>`).join(''):'등록된 조건이 없어요.';
  return `<details class="ab-facet ab-filter-select" data-audience-facet="${field}"><summary><span class="ab-filter-name">${label}</span><span class="ab-filter-value" data-audience-selection="${field}">${esc(facetValue(field))}</span></summary><div aria-label="${label} 선택 항목">${choices}</div></details>`;
 }
 function showPage(page:'people'|'personas'){
  currentPage=page;host.dataset.page=page;
  for(const selector of ['.ab-definition','.ab-persona-browser','.ab-source-notice']){const node=host.querySelector<HTMLElement>(selector);if(node)node.hidden=selector==='.ab-definition'?page!=='people':page!=='personas';}
 }
 function validateDescription(){
  capture();if(audience.description.trim()){error='';const alert=host.querySelector<HTMLElement>('#audienceError');if(alert){alert.textContent='';alert.hidden=true;}return true;}
  error='어떤 사용자를 위한 테스트인지 한두 문장으로 적어주세요.';render();host.querySelector<HTMLElement>('#audienceDescription')?.focus();return false;
 }
 function expandedProfileIds(){
  return new Set(Array.from(
   host.querySelectorAll<HTMLElement>('.ab-profile-details[open] > [data-audience-profile]'),
   el=>Number(el.dataset.audienceProfile),
  ));
 }
 function render(
  openProfiles=expandedProfileIds(),
  advancedOpen=host.querySelector<HTMLDetailsElement>('#audienceAdvancedFilters')?.open??false,
 ){
  const a=audience,f=a.filters;
  host.innerHTML=`<p id="audienceError" class="ab-error" role="alert" tabindex="-1" ${error?'':'hidden'}>${esc(error)}</p><div class="ab-layout">
   <section class="ab-definition" id="audienceDefinition" tabindex="-1" aria-label="대상 사용자와 사용 상황"><div class="ab-description-fields">
    <label class="label" for="audienceDescription">대상 사용자 <span class="ab-required">필수</span><small data-length="audienceDescription">${a.description.length} / 1000</small><textarea class="textarea" id="audienceDescription" required maxlength="1000" rows="3" placeholder="예: 매장 운영을 직접 맡는 자영업자">${esc(a.description)}</textarea></label>
    <label class="label" for="audienceContext">사용 상황 <span>선택</span><small data-length="audienceContext">${a.context.length} / 1000</small><textarea class="textarea" id="audienceContext" maxlength="1000" rows="3" placeholder="예: 주로 매장에서 휴대폰으로 업무 정보를 확인해요">${esc(a.context)}</textarea></label>
    </div>
   </section>
   <div class="ab-persona-browser">
    <section class="ab-compose"><div class="ab-compose-heading"><h2>참여 조건</h2><span class="ab-source-label">AI 페르소나</span></div>
     <fieldset class="ab-conditions"><legend class="sr-only">참여 조건과 인원</legend><p id="audienceCriteriaState" class="ab-criteria-state"></p>
      <div class="ab-condition-basics"><div class="ab-age"><label for="audienceAgeMin">나이<input class="input" type="number" min="0" max="120" id="audienceAgeMin" value="${f.age_min??''}" placeholder="최소"></label><span>—</span><label for="audienceAgeMax"><span class="sr-only">최대 나이</span><input class="input" type="number" min="0" max="120" id="audienceAgeMax" value="${f.age_max??''}" placeholder="최대"></label></div><div class="ab-count-field"><label for="audienceCount">참여 인원</label><div><button type="button" data-count-step="-1" aria-label="참여 인원 줄이기">−</button><input class="input" id="audienceCount" type="number" min="1" max="${facets?.max_selection||100}" value="${desiredCount}"><button type="button" data-count-step="1" aria-label="참여 인원 늘리기">+</button></div></div></div>
      <div class="ab-condition-facets">${chips('jobs','직무·생활',facets?.jobs||[])}${chips('regions','거주 지역',facets?.regions||[])}</div>
      <details class="ab-advanced-filters" id="audienceAdvancedFilters" ${advancedOpen?'open':''}>
       <summary class="ab-disclosure">상세 조건</summary>
       ${traitFiltersMarkup(f.traits)}
       ${f.digital.length?`<div class="ab-trait-legacy"><span>기존 디지털 친숙도 조건 · ${esc(f.digital.join(' · '))}</span><button type="button" class="ab-text-button" data-audience-action="clear-legacy-digital">해제</button></div>`:''}
       <label class="label" for="audienceQuery">프로필에 포함된 단어 <span>선택</span><input class="input" id="audienceQuery" maxlength="200" value="${esc(f.query)}" placeholder="예: 예약 온라인"></label><p class="ab-note">입력한 단어가 모두 있는 프로필을 찾아요. 조건은 자동으로 넓히지 않아요.</p>
      </details>
      <div id="audienceShortfall" role="status" tabindex="-1"></div>
      <div class="ab-compose-footer"><button class="ab-text-button" type="button" data-audience-action="reset">조건 초기화</button><button type="button" class="btn solid" data-audience-action="auto">${loading?'구성을 확인하고 있어요…':selected.size?'다시 추천받기 →':'구성 추천받기 →'}</button></div>
     </fieldset>
    </section>
    <div class="ab-results-column"><section class="ab-review" id="audienceCandidatesSection" tabindex="-1">
      <div class="ab-results-heading">
        <div>

          <p class="ab-participant-summary">AI 페르소나 <strong><span id="audienceSelectedCount">${selected.size}</span>명</strong><span id="audienceComposition"></span></p>
        </div>
        <p id="audienceConditionsChanged" role="status"></p>
      </div>
      <div id="audienceDistribution"></div>
      <p id="audienceStatus" class="sr-only" role="status"></p>
      <details class="ab-roster" id="audienceRoster" open><summary id="audienceRosterSummary">참여자 전체 목록 보기</summary><div id="audienceSelectedList" class="ab-review-grid"></div></details>
    </section></div>
   </div>
  </div><p class="ab-source-notice">AI 합성 프로필을 표시용으로 요약했습니다. 사진은 가상 AI 대표 이미지이며 여러 페르소나가 공유할 수 있어요. 원천: <a href="https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea" target="_blank" rel="noreferrer">NVIDIA Nemotron-Personas-Korea</a> · <a href="https://creativecommons.org/licenses/by/4.0/deed.ko" target="_blank" rel="noreferrer">CC BY 4.0</a>, <a href="https://stat.kisdi.re.kr/" target="_blank" rel="noreferrer">한국미디어패널조사(KISDI)</a>. 사진은 별도로 생성한 AI 대표 이미지입니다.</p>`;
  renderSelection(openProfiles);renderShortfall();
  host.querySelectorAll<HTMLInputElement|HTMLButtonElement>('input,textarea,button').forEach(el=>el.disabled=el.disabled||locked()||saving||(loading&&!['audienceDescription','audienceContext'].includes(el.id)));
  host.querySelector<HTMLButtonElement>('[data-audience-action="auto"]')!.disabled=locked()||saving||loading||!options.ready();
  showPage(currentPage);
 }

 function renderSelection(openProfiles=expandedProfileIds()){
  host.querySelector('#audienceSelectedCount')!.textContent=String(selected.size);
  const chosen=[...selected].map(id=>known.get(id)).filter((p):p is api.LibraryPersona=>Boolean(p));
  const selectedPortraits=audiencePortraits(chosen);
  const ages=chosen.map(p=>p.attributes.profile.age).filter(n=>Number.isFinite(n));
  const minAge=Math.min(...ages),maxAge=Math.max(...ages);
  const ageRange=ages.length?(minAge===maxAge?`${minAge}세`:`${minAge}–${maxAge}세`):'';
  const jobs=[...new Set(chosen.map(p=>p.attributes.profile.job_group).filter(Boolean))].join(', ');
  const composition=chosen.length===selected.size?[jobs,ageRange].filter(Boolean):[];
  host.querySelector('#audienceComposition')!.textContent=composition.length?` · ${composition.join(' · ')}`:'';
  const loadingTraits=loading&&(chosen.length<selected.size||chosen.some(p=>!p.attributes.audience_traits));
  host.querySelector('#audienceDistribution')!.innerHTML=selected.size
   ? loadingTraits?'<p class="ab-distribution-note" role="status">참여자 특성을 불러오고 있어요.</p>':audienceTraitDistributionMarkup(chosen.map(p=>p.attributes),selected.size)
   : '';
  const ids=[...selected];
  // 선택이 없을 땐 목록의 시작 안내를 펼친다.
  const roster=host.querySelector<HTMLDetailsElement>('#audienceRoster');
  if(roster){roster.classList.toggle('is-empty',!ids.length);if(!ids.length)roster.open=true;host.querySelector('#audienceRosterSummary')!.textContent=`참여자 명단`;}
  host.querySelector('#audienceSelectedList')!.innerHTML=ids.length?ids.slice(0,ids.length<=12?ids.length:reviewLimit).map(id=>{
   const p=known.get(id),a=p?displayAttributes(p.attributes):undefined;
   const name=a?[p?.source_persona_id,a.profile.age+'세'].filter(Boolean).join('　'):'선택한 프로필을 확인하고 있어요.';
   const location=[a?.profile.region,a?.profile.job_group].filter(Boolean).join(' · ');
   return `<article class="ab-review-person ab-selected-person"><div class="ab-review-profile">${a?portraitMarkup(a,'ab-portrait',selectedPortraits.get(id)):'<span class="ab-initial">AI</span>'}<div><strong>${esc(name)}</strong><small>${esc(location)}</small></div></div><div class="ab-review-controls"><button type="button" data-audience-replace="${id}" ${locked()?'disabled':''}>교체</button></div>${a?profileDetails(a,id,name,openProfiles.has(id)):''}</article>`;
  }).join('')+(ids.length>Math.max(12,reviewLimit)?`<button class="btn ab-review-more" data-audience-action="review-more" type="button">나머지 ${ids.length-reviewLimit}명 더 보기 ↓</button>`:''):'<div class="ab-empty ab-recommend-empty"><strong>어떤 시선이 모일지 확인해보세요.</strong><p>왼쪽에서 조건과 인원을 정한 뒤 추천받으세요.<br>확인 후 필요한 사람만 교체할 수 있어요.</p></div>';
  const f=audience.filters,conditions=[f.age_min!==null||f.age_max!==null?`${f.age_min??'최소'}–${f.age_max??'최대'}세`:'',...f.jobs,...f.regions,...f.digital.map(v=>`친숙도 ${v}`),...traitFilterSummary(f.traits),f.query?`단어: ${f.query}`:''].filter(Boolean);
  for(const field of ['jobs','regions'] as const){const label=host.querySelector(`[data-audience-selection="${field}"]`);if(label)label.textContent=facetValue(field);}
  host.querySelector('#audienceCriteriaState')!.textContent=conditions.length?conditions.join(' · '):'조건 제한 없음';
  const conditionsChanged=selected.size>0&&!locked()&&filtersDirty();
  const conditionsMessage=conditionsChanged?'조건이 바뀌었어요. 다시 추천받으세요.':'';
  const conditionsNotice=host.querySelector('#audienceConditionsChanged')!;
  if(conditionsNotice.textContent!==conditionsMessage)conditionsNotice.textContent=conditionsMessage;
  const resultStatus=host.querySelector('#audienceStatus')!;
  if(!options.ready())resultStatus.textContent='서버 연결을 확인하고 있어요. 대상 사용자 설명은 먼저 작성할 수 있어요.';
  else resultStatus.textContent=conditionsChanged?'':status;
  options.changed?.();
 }
 function profileDetails(a:api.LibraryPersona['attributes'],id:number,name:string,open:boolean){
  const traits=audienceTraits.map(scale=>{
   const value=a.audience_traits?.[scale.key];
   const label=value===undefined?'미등록':traitValueLabel(scale,value);
   const segments=scale.values.map(level=>`<i${level===value?' data-current':''}></i>`).join('');
   return `<div class="ab-profile-trait" data-profile-trait="${scale.key}"><dt>${scale.label}</dt><dd><span class="ab-profile-scale" aria-hidden="true">${segments}</span>${esc(label)}</dd></div>`;
  }).join('');
  return `<details class="ab-profile-details" ${open?'open':''}>
    <summary class="ab-profile-open ab-disclosure" data-audience-profile="${id}" aria-label="특성 보기 · ${esc(name)}">특성 보기</summary>
    <div class="ab-profile-body"><dl>${traits}</dl></div>
   </details>`;
 }
 function renderShortfall(){
  const panel=host.querySelector<HTMLElement>('#audienceShortfall')!;
  const result=pendingShortfall;
  if(!result){panel.replaceChildren();return;}
  const available=result.items.length;
  if(available){
   panel.innerHTML=`<div class="ab-shortfall"><strong>현재 조건에서는 ${available}명만 구성할 수 있어요.</strong><p>요청 인원 ${result.requested_count}명</p><button class="btn" type="button" data-audience-action="accept-available">가능한 ${available}명으로 구성하기 →</button></div>`;
   return;
  }
  const hasTraits=Boolean(Object.keys(audience.filters.traits||{}).length);
  panel.innerHTML=`<div class="ab-shortfall"><strong>현재 조건에 맞는 페르소나가 0명이에요.</strong><p>${hasTraits?'특성 범위를 전체로 열어 다시 추천할 수 있어요.':'나이, 직무·생활, 거주 지역 또는 검색 단어를 조정해 주세요.'}</p>${hasTraits?'<button class="btn" type="button" data-audience-action="widen-traits">특성 범위를 전체로 열고 다시 추천 →</button>':''}</div>`;
 }
 function focusRecommendation(selector:string){
  const target=host.querySelector<HTMLElement>(selector);
  target?.focus({preventScroll:true});
  target?.scrollIntoView({block:'nearest'});
 }
 function dropEmptyTraits(a:AudienceDefinition){if(!Object.keys(a.filters.traits||{}).length)delete a.filters.traits;return a;}
 function isDirty(){const s=options.get(),saved=dropEmptyTraits(structuredClone(s.workflow?.scope.audience||emptyAudience()));return Boolean(s.audienceDraft)&&JSON.stringify(dropEmptyTraits(structuredClone(s.audienceDraft!)))!==JSON.stringify(saved);}
 // The library search API applies profile conditions. Trait ranges use the public grades in its results.
 async function searchTraits(filters:AudienceFilters,g:number,k:string){
  const key=JSON.stringify(filters);
  if(traitSearch?.key===key)return traitSearch.items;
  const {traits,...profileFilters}=filters;
  const conditions=Object.entries(traits||{}).filter(([,values])=>values.length);
  const matching=new Map<number,api.LibraryPersona>();
  const first=await api.searchAudience(profileFilters,0,TRAIT_PAGE_SIZE);
  for(let start=0;start<first.total;start+=TRAIT_PAGE_SIZE){
   const page=start===0?first:await api.searchAudience(profileFilters,start,TRAIT_PAGE_SIZE);
   if(!valid(g,k))return [];
   for(const person of page.items){
    const grades=person.attributes.audience_traits;
    if(grades&&conditions.every(([trait,values])=>values.includes(grades[trait])))matching.set(person.id,person);
   }
  }
  const items=[...matching.values()];
  if(valid(g,k))traitSearch={key,items};
  return items;
 }
 async function searchPage(filters:AudienceFilters,start:number,g:number,k:string){
  if(!Object.keys(filters.traits||{}).length)return api.searchAudience(filters,start,PAGE_SIZE);
  const matches=await searchTraits(filters,g,k);
  return {total:matches.length,items:matches.slice(start,start+PAGE_SIZE)};
 }
 function acceptRecommendation(result:api.AudienceRecommendation){
  for(const p of result.items)known.set(p.id,p);selected=new Set(result.items.map(p=>p.id));audience.entry_ids=[...selected];audience.requested_count=desiredCount;appliedFilters=filterKey();pendingShortfall=undefined;reviewLimit=REVIEW_SIZE;
  options.draft(structuredClone(audience));status=`조건에 맞는 ${selected.size}명의 구성을 만들었어요. 함께할 시선을 확인해 주세요.`;error='';
 }
 async function recommend(){
  if(loading||saving||locked())return;capture();checkFilters();checkCount();pendingShortfall=undefined;
  const g=++generation,k=key,filters=structuredClone(audience.filters),count=desiredCount;loading=true;error='';render();
  try{
   const matches=Object.keys(filters.traits||{}).length?await searchTraits(filters,g,k):undefined;
   const result=matches?{total:matches.length,requested_count:count,items:matches.slice(0,count)}:await api.recommendAudience(filters,count);
   if(!valid(g,k))return;
   if(!Array.isArray(result.items)||result.requested_count!==count)throw new Error('구성 응답을 확인하지 못했어요. 기존 선택을 유지했어요.');
   if(result.items.length<count){pendingShortfall=result;status='';}
   else acceptRecommendation(result);
  }catch(e){if(valid(g,k))error=e instanceof Error?e.message:'구성을 추천하지 못했어요. 기존 선택을 유지했어요.';}
  finally{if(valid(g,k)){loading=false;render();focusRecommendation(pendingShortfall?'#audienceShortfall':error?'#audienceError':'#audienceCandidatesSection');}}
 }
 async function load(){
  if(!options.ready())return;
  const missing=[...selected].filter(id=>!known.get(id)?.attributes.audience_traits);
  if(locked()&&!missing.length)return;
  const g=++generation,k=key;loading=true;render();
  try{
   if(!locked()){
    const value=await api.audienceFacets();if(!valid(g,k))return;facets={...value,regions:regionOptions(value.regions)};
   }
   for(let i=0;i<missing.length;i+=RESTORE_BATCH){const rows=await Promise.all(missing.slice(i,i+RESTORE_BATCH).map(api.getLibraryPersona));if(!valid(g,k))return;for(const p of rows)if(p?.id)known.set(p.id,p);}
  }catch(e){if(valid(g,k))error=e instanceof Error?e.message:'조건과 저장된 프로필을 불러오지 못했어요.';}
  finally{if(valid(g,k)){loading=false;render();}}
 }
 function sync(){
  const next=options.key();if(next===key){if(host.childElementCount)renderSelection();return;}
  key=next;generation++;loading=false;saving=false;error='';status='';facets=undefined;known=new Map();pendingShortfall=undefined;reviewLimit=REVIEW_SIZE;traitSearch=undefined;
  const s=options.get();audience=dropEmptyTraits(structuredClone(s.audienceDraft||s.workflow?.scope.audience||emptyAudience()));audience.filters.regions=regionOptions(audience.filters.regions);desiredCount=audience.requested_count||s.count||30;
  for(const p of s.personas){const id=p.attributes.source.library_entry_id;if(id)known.set(id,{id,panel_id:p.attributes.source.library_panel_id||0,source_persona_id:p.attributes.source.persona_id||`P${p.id}`,profile_hash:'',attributes:p.attributes});}
  if(!s.audienceDraft&&!audience.entry_ids.length)audience.entry_ids=[...known.keys()];selected=new Set(audience.entry_ids);appliedFilters=filterKey();render(new Set(),false);if(options.ready())void load();
 }
 async function save():Promise<boolean>{
  if(locked())return true;if(loading||saving)return false;
  const startedKey=options.key();let focusId='audienceCandidatesSection';
  try{
   capture();checkFilters();checkCount();
   if(filtersDirty())throw new Error('참여 조건이 바뀌었어요. 다시 추천받아 주세요.');
   if(!selected.size)throw new Error('참여 구성을 먼저 추천받아 주세요.');
   if(!audience.description.trim()){focusId='audienceDescription';throw new Error('어떤 사용자를 위한 테스트인지 한두 문장으로 적어주세요.');}
   const g=++generation,k=key;saving=true;error='';render();
   try{await options.apply(structuredClone(audience));if(!valid(g,k))return false;status='선택한 페르소나와 대상 사용자 설정을 저장했어요.';error='';return true;}
   finally{if(valid(g,k)){saving=false;render();}}
  }catch(e){
   if(options.key()!==startedKey)return false;error=e instanceof Error?e.message:'구성을 저장하지 못했어요.';render();const target=host.querySelector<HTMLElement>('#'+focusId);target?.focus({preventScroll:true});target?.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});return false;
  }
 }
 async function click(event:Event){
  const startedKey=options.key(),b=(event.target as HTMLElement).closest<HTMLButtonElement>('button');if(!b||b.disabled||loading||saving||locked())return;
  try{
   const replacement=Number(b.dataset.audienceReplace);
   if(replacement){
     // 교체는 같은 조건의 다른 사람으로 바로 바꾼다(아래에 후보 목록을 따로 열지 않는다)
     capture();if(filtersDirty())throw new Error('조건을 바꿨어요. 새 조건으로 구성을 먼저 확인해 주세요.');
     const g=++generation,k=key;loading=true;error='';render();
     let openProfiles:Set<number>|undefined;
     let focusedId=replacement;
     try{
      const filters=structuredClone(audience.filters);
      const first=await searchPage(filters,0,g,k);if(!valid(g,k))return;
      const span=Math.max(1,first.total-PAGE_SIZE+1),start=Math.floor(Math.random()*span);
      const pool=[...(start?(await searchPage(filters,start,g,k)).items:first.items),...first.items];if(!valid(g,k))return;
      const pick=pool.find(p=>!selected.has(p.id));
      if(!pick){error='같은 조건에서 바꿀 다른 프로필이 없어요. 조건을 넓혀 보세요.';}
      else{
       openProfiles=expandedProfileIds();
       if(openProfiles.delete(replacement))openProfiles.add(pick.id);
       focusedId=pick.id;
       known.set(pick.id,pick);
       selected=new Set([...selected].map(v=>v===replacement?pick.id:v));
       status='다른 사람으로 바꿨어요.';persist();
      }
     }catch(e){if(valid(g,k))error=e instanceof Error?e.message:'교체하지 못했어요. 기존 선택을 유지했어요.';}
     finally{
      if(valid(g,k)){
       loading=false;render(openProfiles);
       host.querySelector<HTMLElement>(`[data-audience-replace="${focusedId}"]`)?.focus({preventScroll:true});
      }
     }
     return;
    }
   if(b.dataset.countStep){
     const count=host.querySelector<HTMLInputElement>('#audienceCount')!;
     count.stepUp(Number(b.dataset.countStep));
     count.dispatchEvent(new host.ownerDocument.defaultView!.Event('input',{bubbles:true}));
     return;
   }
   if(b.hasAttribute('data-trait-reset')){resetTraitFilter(b);return;}
   const action=b.dataset.audienceAction;if(!action)return;
   if(action==='auto'){await recommend();return;}
   if(action==='reset'){capture();audience.filters=emptyAudience().filters;pendingShortfall=undefined;options.draft(structuredClone(audience));render();return;}
   if(action==='clear-legacy-digital'){audience.filters.digital=[];pendingShortfall=undefined;persist();render();return;}
   if(action==='accept-available'&&pendingShortfall){desiredCount=pendingShortfall.items.length;acceptRecommendation(pendingShortfall);render();focusRecommendation('#audienceCandidatesSection');return;}
   if(action==='widen-traits'&&pendingShortfall){capture();delete audience.filters.traits;pendingShortfall=undefined;options.draft(structuredClone(audience));render();await recommend();return;}
   if(action==='review-more'){capture();reviewLimit+=REVIEW_SIZE;render();return;}
  }catch(e){if(options.key()!==startedKey)return;error=e instanceof Error?e.message:'처리하지 못했어요.';render();}
 }
 const closeFilters=(except?:Element)=>host.querySelectorAll<HTMLDetailsElement>('.ab-filter-select[open]').forEach(d=>{if(d!==except)d.open=false;});
 // Native dialog provides keyboard focus management. The inline details remain a fallback.
 const showProfile=(event:Event)=>{
  const target=(event.target as HTMLElement).closest<HTMLElement>('[data-audience-profile],.ab-review-profile');
  const card=target?.closest<HTMLElement>('.ab-review-person');
  if(!card)return;
  const info=card.querySelector<HTMLElement>('.ab-profile-body');
  const dialog=host.ownerDocument.createElement('dialog');
  if(!info||!dialog.showModal)return;
  event.preventDefault();
  dialog.className='studio-profile';
  dialog.setAttribute('aria-label','페르소나 특성');
  dialog.innerHTML='<form method="dialog"><button aria-label="닫기">×</button></form>';
  dialog.append(card.querySelector('.ab-review-profile')!.cloneNode(true),info.cloneNode(true));
  host.append(dialog);
  dialog.onclose=()=>dialog.remove();
  dialog.onclick=e=>{if(e.target===dialog)dialog.close();};
  dialog.showModal();
 };
 host.addEventListener('click',showProfile);
 const toggle=(event:Event)=>{const target=event.target as HTMLDetailsElement;if(target.matches?.('.ab-filter-select')&&target.open)closeFilters(target);};
 const outside=(event:Event)=>{if(!(event.target as Element)?.closest?.('.ab-filter-select'))closeFilters();};
 const filterKeys=(event:KeyboardEvent)=>{if(event.key==='Escape'){const open=host.querySelector<HTMLDetailsElement>('.ab-filter-select[open]');if(open){closeFilters();open.querySelector<HTMLElement>('summary')?.focus();event.stopPropagation();}}};
 host.addEventListener('click',click);host.addEventListener('toggle',toggle,true);host.addEventListener('keydown',filterKeys);host.ownerDocument.addEventListener('click',outside);
 const input=(event:Event)=>{
  if(locked()||saving||(loading&&!['audienceDescription','audienceContext'].includes((event.target as HTMLElement).id)))return;
  const target=event.target as HTMLInputElement;
  if(target.id==='audienceDescription'||target.id==='audienceContext'){
   host.querySelector('[data-length="'+target.id+'"]')!.textContent=target.value.length+' / '+target.maxLength;
  }
  pendingShortfall=undefined;persist(event.target);renderSelection();renderShortfall();
 };host.addEventListener('input',input);
 const disposePointers=mountTraitRangePointers(host);
 return {sync,isDirty,save,showPage,validateDescription,state:()=>({selected:selected.size,description:audience.description.trim(),dirty:isDirty(),loading,saving}),refresh:()=>{key='';sync();},dispose:()=>{generation++;key='';disposePointers();host.removeEventListener('click',click);host.removeEventListener('click',showProfile);host.removeEventListener('input',input);host.removeEventListener('toggle',toggle,true);host.removeEventListener('keydown',filterKeys);host.ownerDocument.removeEventListener('click',outside);host.replaceChildren();}};
}

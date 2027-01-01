import type {Study, SitePage} from '../studio/model';
import * as api from '../api/studio';
import {snapshotGroups,hasCapture} from './SnapshotGroups';
import {featureReviewMarkup,type SourceCheckState} from './SourceRecognition';
import {cleanLabel,escapeText,featureList,filteredItems,loadingView,previewMarkup,sortedItems} from './FeatureReviewView';
import './feature-review.css';

type PanelState={
  key:string; draft:string; checked:Set<string>|null; busy:string;
  error:string; saved:boolean; attempted:boolean; active:string; url:string;
  scroll:number; filter:string; adding:boolean;
};
const blank=(key:string):PanelState=>({
  key,draft:'',checked:null,busy:'',error:'',saved:false,attempted:false,active:'',url:'',scroll:0,filter:'',adding:false,
});
export function createFeatureReview(options:{
  savedPage?:()=>string|undefined;onPage?:(url:string)=>void;
  study:()=>Study;canEdit:()=>boolean;save:()=>void;render:()=>void;
  open:(frames:SitePage[],index:number)=>void;isActive:()=>boolean;refreshNavigation:()=>void;
}){
  let state=blank('');
  let container:HTMLElement|null=null;
  const current=()=>options.study().workflow?.source.site_map?.feature_review;
  let pages:SitePage[]=[];
  const titles=new Map<string,string>();
  let groups:ReturnType<typeof snapshotGroups>=[];
  let restart:HTMLButtonElement|null=null;
  const indexOf=(page:SitePage)=>groups.findIndex(g=>g.frames.some(f=>f.url===page.url||f.image===page.image));
  const selectedPage=()=>pages.find(p=>p.url===state.url);
  function filtered(){
    const review=current();
    return review&&(state.filter||review.recorded)?filteredItems(review,state.checked||new Set(review.selected),state.filter):null;
  }
  function showPage(){
    if(!container)return;
    const preview=container.querySelector<HTMLElement>('.fr-preview');
    const page=selectedPage();
    const items=filtered();
    const index=items?items.findIndex(i=>i.name===state.active):page?Math.max(0,indexOf(page)):-1;
    const named=page&&titles.get(page.url);
    if(preview)preview.innerHTML=previewMarkup(page,index,items?.length??groups.length,named||(items?state.active:''));
    if(restart)preview?.querySelector('.fr-screen-head')?.append(restart);
    for(const button of container.querySelectorAll<HTMLButtonElement>('[data-feature-item]')){
      button.setAttribute('aria-pressed',String(button.dataset.featureItem===state.active));
    }
  }
  function choose(name:string,url:string){
    state.active=name;
    state.url=url;
    options.onPage?.(url);
    showPage();
  }
  function step(direction:number){
    const items=filtered();
    if(items){
      if(!items.length)return;
      const index=items.findIndex(i=>i.name===state.active);
      const item=items[(index+direction+items.length)%items.length];
      choose(item.name,item.url||'');
    }else{
      const page=selectedPage();
      if(!groups.length)return;
      const i=page?indexOf(page):direction===1?-1:0;
      const group=groups[(i+direction+groups.length)%groups.length];
      const item=current()?.items.find(row=>row.url===group.cover.url);
      choose(item?.name||'',group.cover.url);
    }
    container?.querySelector<HTMLButtonElement>(`[data-feature-action="${direction===1?'next':'prev'}"]`)?.focus({preventScroll:true});
    container?.querySelector<HTMLElement>('[data-feature-item][aria-pressed=true]')?.scrollIntoView({block:'nearest'});
  }
  function progress(detail:HTMLElement,restoring:boolean,starting:boolean){
    const study=options.study(),source=study.workflow?.source,job=source?.exploration;
    const key=study.id+'-'+job?.id;
    if(state.key!==key)state=blank(key);
    container=null;
    if(!job||(job.mode!=='snapshot'&&source?.site_map?.mode!=='snapshot'))return false;
    const collecting=starting||['queued','running','pausing'].includes(job.status);
    const auto=!restoring&&!collecting&&options.isActive()&&options.canEdit()&&study.serverId&&
      !state.attempted&&!current()&&['done','limited'].includes(job.status)&&job.version&&
      source?.site_map?.mode==='snapshot'&&source.site_map.pages.some(hasCapture);
    if(auto){
      state.attempted=true;
      void send('analyze');
    }
    if(!restoring&&!collecting&&(current()||!state.busy))return false;
    detail.hidden=false;
    detail.setAttribute('aria-busy','true');
    detail.innerHTML=loadingView(study,restoring?'restore':collecting?'collect':'analyze');
    return true;
  }
  function refreshSelection(){
    if(!container)return;
    const review=current(),selected=state.checked||new Set(review?.selected||[]);
    const all=container.querySelector('[data-feature-action="all"]');
    if(all)all.textContent=review?.items.length===selected.size?'전체 해제':'전체 선택';
    const count=container.querySelector('.fr-count');
    if(count)count.textContent=selected.size+'개 선택';
    const status=container.querySelector('.fr-foot [role=status]');
    if(status)status.textContent=state.error||(state.saved?'탐색 범위에 저장했어요.':'');
  }
  function filterBy(filter:string,reset=true){
    const review=current();
    if(!review)return;
    state.filter=filter;
    if(reset)state.scroll=0;
    const items=filteredItems(review,state.checked||new Set(review.selected),filter);
    const item=items.find(i=>i.name===state.active)||items[0];
    state.active=item?.name||'';
    state.url=item?.url||'';
    if(item)options.onPage?.(state.url);
    refresh();
    container?.querySelector<HTMLButtonElement>('.fr-filters [aria-pressed=true]')?.focus({preventScroll:true});
  }
  function refresh(){
    if(!container||!container.isConnected)return;
    const study=options.study(),review=current(),locked=!options.canEdit();
    const selected=state.checked||new Set(review?.selected||[]);
    const content=review?featureList(review,selected,locked,state.filter):'<h3>주요 기능 확인</h3>';
    container.innerHTML=`<section class="fr-card" aria-label="기능 확인">
      <div class="fr-preview" aria-label="수집한 화면"></div>
      <div class="fr-right">${content}
      ${locked?'':`<div class="fr-input" id="fr-add" ${state.adding?'':'hidden'}>
        <label for="missingFeatures">빠진 기능 알려주기</label>
        <div><textarea id="missingFeatures" rows="2" maxlength="500" placeholder="기능 이름과 어디에서 찾을 수 있는지 알려주세요.">${escapeText(state.draft)}</textarea>
        <button type="button" data-feature-action="search">추가 탐색</button></div>
        <p>입력한 설명과 메뉴 이름을 AI로 분석할 수 있어요. 개인정보는 적지 마세요.</p>
      </div>
      <div class="fr-foot">
        <button type="button" data-feature-action="toggle" aria-controls="fr-add" aria-expanded="${state.adding}">${state.adding?'입력 닫기':'＋ 빠진 기능 알려주기'}</button>
        <span role="status"></span>
        ${review?'<button type="button" id="featureReviewSave" data-feature-action="save">선택 저장</button>':''}
        ${!review||review.engine==='fallback'||review.engine==='rules'&&study.workflow?.source.local_run?'<button type="button" data-feature-action="analyze">기능 다시 확인</button>':''}
      </div>`}
      </div>
    </section>`;
    const grid=container.querySelector('.fr-grid');
    if(grid){
      grid.scrollTop=state.scroll;
      grid.addEventListener('scroll',()=>{state.scroll=grid.scrollTop;});
    }
    showPage();
    refreshSelection();
    if(state.busy)showBusy();
  }
  function showBusy(){
    const right=container?.querySelector('.fr-right');
    if(!right)return;
    right.querySelectorAll<HTMLButtonElement|HTMLInputElement|HTMLTextAreaElement>('[data-feature-action],[data-feature-filter],input,textarea').forEach(e=>e.disabled=true);
    const target=right.querySelector<HTMLButtonElement>(`[data-feature-action="${state.busy}"]`);
    if(target){
      target.setAttribute('aria-busy','true');
      target.innerHTML=`<i class="fr-spin"></i>${state.busy==='save'?'저장 중':state.busy==='search'?'탐색 중':'분석 중'}`;
    }
  }
  async function send(action:string){
    const study=options.study(),job=study.workflow?.source.exploration;
    if(!job||!study.serverId||!options.canEdit()||state.busy)return;
    const review=current(),local=state;
    const query=action==='search'?local.draft.trim():'';
    if(action==='search'&&!query){container?.querySelector('textarea')?.focus();return;}
    const selected=action==='save'?[...(local.checked||review?.selected||[])]:undefined;
    local.error='';local.saved=false;
    local.busy=action;
    showBusy();options.refreshNavigation();
    try{
      const previousSelection=new Set(current()?.selected);
      const notes=(study.workflow?.scope.priorities||[]).filter(name=>!previousSelection.has(name));
      const localRun=study.workflow?.source.local_run;
      const confirmLocal=!!localRun&&!selected&&window.confirm('기능 확인을 위해 수집한 메뉴·버튼 문구와 화면별 관찰 번호'+(query?' 및 추가 요청':'')+'를 OpenAI로 보낼까요? API 비용은 탐색 비용과 별도예요. 취소하면 화면 기록만으로 정리해요.');
      const saved=await api.reviewFeatures(study.serverId,job.id,job.version,query,selected,confirmLocal);
      if(state!==local||options.study()!==study||!study.workflow||!options.canEdit())return;
      const latest=study.workflow.source.exploration;
      if(latest?.id!==job.id||latest.version>job.version)return;
      study.workflow.source={...study.workflow.source,site_map:saved.source.site_map,exploration:saved.source.exploration};
      if(selected){
        study.workflow.scope.priorities=[...new Set([...(saved.scope.priorities||[]),...notes])];
        const field=document.querySelector<HTMLTextAreaElement>('#scopePriorities');
        if(field)field.value=study.workflow.scope.priorities.filter(name=>!selected.includes(name)).join('\n');
        study.workflow.scope.reviewed_exploration_id=saved.scope.reviewed_exploration_id;
        local.checked=null;local.saved=true;
      }else if(query){
        local.draft='';local.filter='';local.adding=false;
        const updated=current();
        local.checked=new Set([...(local.checked||updated?.selected||[]),...(updated?.last_request||[])]);
        local.active='';local.url='';local.scroll=0;
      }
      options.save();
    }catch(e){
      local.error=e instanceof Error?e.message:'기능을 확인하지 못했어요. 다시 시도해 주세요.';
    }finally{
      local.busy='';
      if(state===local&&options.study()===study){options.render();options.refreshNavigation();}
    }
  }
  function mount(detail:HTMLElement,check:SourceCheckState){
    const study=options.study(),source=study.workflow?.source,job=source?.exploration,map=source?.site_map;
    const key=study.id+'-'+job?.id;
    if(state.key!==key)state=blank(key);
    container=null;
    if(check.phase==='loading'||!job||(!study.serverId&&!current()?.recorded)||map?.mode!=='snapshot'||!map.pages.length||
      !['done','limited','paused'].includes(job.status)||(!options.canEdit()&&!current()))return false;
    titles.clear();
    map.pages.forEach((page,i)=>{
      const title=map.feature_review?.screen_names?.[i];
      if(title)titles.set(page.url,title);
    });
    groups=snapshotGroups(map);
    pages=map.pages.filter(hasCapture);
    if(!groups.length)return false;
    const review=current();
    // A confirmed empty selection is intentional. Only preselect an untouched review.
    if(review?.items.length&&options.canEdit()&&state.checked===null&&!state.saved&&
       !review.selected.length&&study.workflow?.scope.reviewed_exploration_id!==job.id){
      state.checked=new Set(review.items.map(item=>item.name));
    }
    if(!state.active&&!selectedPage()&&!state.filter){
      const saved=pages.find(p=>p.url===options.savedPage?.());
      const first=review&&(saved?review.items.find(item=>item.url===saved.url):sortedItems(review)[0]);
      state.active=first?.name||'';
      state.url=saved?saved.url:first?(first.url||''):groups[0].cover.url;
    }
    detail.innerHTML=featureReviewMarkup(study,check);
    restart=detail.querySelector<HTMLButtonElement>('#explorationJob > [data-exploration-action="start"]');
    container=detail.querySelector<HTMLElement>('.fr-layout')!;
    const host=container;
    host.addEventListener('input',e=>{
      const input=e.target as HTMLInputElement;
      if(input.id==='missingFeatures')state.draft=input.value;
    });
    host.addEventListener('change',e=>{
      const box=e.target as HTMLInputElement;
      if(!box.hasAttribute('data-feature-name'))return;
      state.checked??=new Set(current()?.selected||[]);
      if(box.checked)state.checked.add(box.value);else state.checked.delete(box.value);
      state.saved=false;state.error='';
      if(state.filter==='selected')filterBy('selected',false);else refreshSelection();
      options.refreshNavigation();
    });
    host.addEventListener('click',e=>{
      const b=(e.target as HTMLElement).closest('button');
      if(!b||b.disabled)return;
      if(b.dataset.featureFilter!==undefined){filterBy(b.dataset.featureFilter);return;}
      if(b.dataset.featureItem){choose(b.dataset.featureItem,b.dataset.featureScreen||'');return;}
      const action=b.dataset.featureAction;
      if(action==='toggle'){
        state.adding=!state.adding;
        refresh();
        host.querySelector<HTMLElement>(state.adding?'textarea':'[data-feature-action=toggle]')?.focus({preventScroll:true});
        return;
      }
      if(action==='zoom'){
        const page=selectedPage();
        if(!page)return;
        const frames=groups[indexOf(page)]?.frames||[page];
        options.open(frames.map(frame=>({...frame,label:titles.get(frame.url)||cleanLabel(frame.label)})),Math.max(0,frames.findIndex(f=>f.url===page.url||f.image===page.image)));
        return;
      }
      if(action==='prev'||action==='next'){step(action==='prev'?-1:1);return;}
      if(action==='all'){
        const names=current()?.items.map(i=>i.name)||[];
        state.checked=new Set((state.checked?.size??current()?.selected.length)===names.length?[]:names);
        host.querySelectorAll<HTMLInputElement>('[data-feature-name]').forEach(input=>input.checked=state.checked!.has(input.value));
        state.saved=false;state.error='';
        if(state.filter==='selected')filterBy('selected');else refreshSelection();
        options.refreshNavigation();
      }else if(action)void send(action);
    });
    refresh();
    if(review?.recorded)host.querySelector<HTMLElement>('[data-feature-item][aria-pressed=true]')?.scrollIntoView({block:'nearest'});
    return true;
  }
  function unsaved(){
    const checked=state.checked,review=current();
    if(!checked||!review||state.key!==options.study().id+'-'+options.study().workflow?.source.exploration?.id)return false;
    const workflow=options.study().workflow;
    return workflow?.scope.reviewed_exploration_id!==workflow?.source.exploration?.id||
      checked.size!==review.selected.length||review.selected.some(n=>!checked.has(n));
  }
  function busy(){
    if(!state.busy||state.key!==options.study().id+'-'+options.study().workflow?.source.exploration?.id)return '';
    return state.busy==='save'?'탐색 범위를 저장하고 있어요.':state.busy==='search'?'추가 탐색 중이에요.':'기능을 분석하고 있어요.';
  }
  return {mount,progress,unsaved,busy,saveSelection:()=>send('save')};
}

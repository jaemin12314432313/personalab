import type {Study, SitePage} from '../studio/model';
import * as api from '../api/studio';
import {snapshotGroups,hasCapture} from './SnapshotGroups';
import {featureReviewMarkup,type SourceCheckState} from './SourceRecognition';
import {cleanLabel,escapeText,featureList,loadingView,previewMarkup,sortedItems} from './FeatureReviewView';
import './feature-review.css';

type PanelState={
  key:string; draft:string; checked:Set<string>|null; busy:string;
  error:string; saved:boolean; attempted:boolean; active:string; url:string;
  scroll:number;
};
const blank=(key:string):PanelState=>({
  key,draft:'',checked:null,busy:'',error:'',saved:false,attempted:false,active:'',url:'',scroll:0,
});
export function createFeatureReview(options:{
  study:()=>Study;canEdit:()=>boolean;save:()=>void;render:()=>void;
  open:(frames:SitePage[],index:number)=>void;isActive:()=>boolean;refreshNavigation:()=>void;
}){
  let state=blank('');
  let container:HTMLElement|null=null;
  const current=()=>options.study().workflow?.source.site_map?.feature_review;
  let pages:SitePage[]=[];
  let groups:ReturnType<typeof snapshotGroups>=[];
  let restart:HTMLButtonElement|null=null;
  const indexOf=(page:SitePage)=>groups.findIndex(g=>g.frames.some(f=>f.url===page.url||f.image===page.image));
  const selectedPage=()=>pages.find(p=>p.url===state.url);
  function showPage(){
    if(!container)return;
    const preview=container.querySelector<HTMLElement>('.fr-preview');
    const page=selectedPage();
    if(preview)preview.innerHTML=previewMarkup(page,page?Math.max(0,indexOf(page)):-1,groups.length);
    if(restart)preview?.querySelector('.fr-screen-head')?.append(restart);
    for(const button of container.querySelectorAll<HTMLButtonElement>('[data-feature-item]')){
      button.setAttribute('aria-pressed',String(button.dataset.featureItem===state.active));
    }
  }
  function choose(name:string,url:string){
    state.active=name;
    state.url=url;
    showPage();
  }
  function step(direction:number){
    const page=selectedPage();
    if(!groups.length)return;
    const i=page?indexOf(page):direction===1?-1:0;
    const group=groups[(i+direction+groups.length)%groups.length];
    const item=current()?.items.find(row=>row.url===group.cover.url);
    choose(item?.name||'',group.cover.url);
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
    const save=container.querySelector('#featureReviewSave');
    if(save)save.textContent=`선택 ${selected.size}개 · 범위 확정`;
    const status=container.querySelector('.fr-foot [role=status]');
    if(status)status.textContent=state.error||(state.saved?'탐색 범위에 저장했어요.':review?'미확인 기능도 선택하면 실행 중에 확인해요.':'수집한 화면에서 기능을 찾아보세요.');
  }
  function refresh(){
    if(!container||!container.isConnected)return;
    const review=current(),locked=!options.canEdit();
    const selected=state.checked||new Set(review?.selected||[]);
    const content=review?featureList(review,selected,locked):'<h3>주요 기능 확인</h3>';
    container.innerHTML=`<section class="fr-card" aria-label="기능 확인">
      <div class="fr-preview" aria-label="수집한 화면"></div>
      <div class="fr-right">${content}
      ${locked?'':`<div class="fr-input">
        <label for="missingFeatures">빠진 기능 알려주기</label>
        <div><textarea id="missingFeatures" rows="2" maxlength="500" placeholder="예: 상품 등록 후 내 정보에서 재고 관리를 할 수 있어요.">${escapeText(state.draft)}</textarea>
        <button type="button" data-feature-action="search">추가 탐색</button></div>
        <p>입력한 설명과 메뉴 이름을 AI로 분석할 수 있어요. 개인정보는 적지 마세요.</p>
      </div>
      <div class="fr-foot">
        <span role="status"></span>
        ${review?'<button type="button" id="featureReviewSave" data-feature-action="save"></button>':''}
        ${!review||review.engine==='fallback'?'<button type="button" data-feature-action="analyze">기능 다시 확인</button>':''}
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
    right.querySelectorAll<HTMLButtonElement|HTMLInputElement|HTMLTextAreaElement>('[data-feature-action],input,textarea').forEach(e=>e.disabled=true);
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
      const saved=await api.reviewFeatures(study.serverId,job.id,job.version,query,selected);
      if(state!==local||options.study()!==study||!study.workflow||!options.canEdit())return;
      const latest=study.workflow.source.exploration;
      if(latest?.id!==job.id||latest.version>job.version)return;
      study.workflow.source={...study.workflow.source,site_map:saved.source.site_map,exploration:saved.source.exploration};
      if(selected){
        study.workflow.scope.priorities=saved.scope.priorities;
        const field=document.querySelector<HTMLTextAreaElement>('#scopePriorities');
        if(field)field.value=(saved.scope.priorities||[]).join('\n');
        study.workflow.scope.reviewed_exploration_id=saved.scope.reviewed_exploration_id;
        local.checked=null;local.saved=true;
      }else if(query){
        local.draft='';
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
    if(check.phase==='loading'||!job||!study.serverId||map?.mode!=='snapshot'||!map.pages.length||
      !['done','limited','paused'].includes(job.status)||(!options.canEdit()&&!current()))return false;
    groups=snapshotGroups(map);
    pages=map.pages.filter(hasCapture);
    if(!groups.length)return false;
    const review=current();
    // A confirmed empty selection is intentional. Only preselect an untouched review.
    if(review?.items.length&&options.canEdit()&&state.checked===null&&!state.saved&&
       !review.selected.length&&study.workflow?.scope.reviewed_exploration_id!==job.id){
      state.checked=new Set(review.items.map(item=>item.name));
    }
    if(!state.active&&!selectedPage()){
      const first=review&&sortedItems(review)[0];
      state.active=first?.name||'';
      state.url=first?(first.url||''):groups[0].cover.url;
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
      state.saved=false;state.error='';refreshSelection();options.refreshNavigation();
    });
    host.addEventListener('click',e=>{
      const b=(e.target as HTMLElement).closest('button');
      if(!b||b.disabled)return;
      if(b.dataset.featureItem){choose(b.dataset.featureItem,b.dataset.featureScreen||'');return;}
      const action=b.dataset.featureAction;
      if(action==='zoom'){
        const page=selectedPage();
        if(!page)return;
        const frames=groups[indexOf(page)]?.frames||[page];
        options.open(frames.map(frame=>({...frame,label:cleanLabel(frame.label)})),Math.max(0,frames.findIndex(f=>f.url===page.url||f.image===page.image)));
        return;
      }
      if(action==='prev'||action==='next'){step(action==='prev'?-1:1);return;}
      if(action==='all'){
        const names=current()?.items.map(i=>i.name)||[];
        state.checked=new Set((state.checked?.size??current()?.selected.length)===names.length?[]:names);
        host.querySelectorAll<HTMLInputElement>('[data-feature-name]').forEach(input=>input.checked=state.checked!.has(input.value));
        state.saved=false;state.error='';refreshSelection();options.refreshNavigation();
      }else if(action)void send(action);
    });
    refresh();
    return true;
  }
  function unsaved(){
    const checked=state.checked,review=current();
    if(!checked||!review||state.key!==options.study().id+'-'+options.study().workflow?.source.exploration?.id)return false;
    return checked.size!==review.selected.length||review.selected.some(n=>!checked.has(n));
  }
  function busy(){
    if(!state.busy||state.key!==options.study().id+'-'+options.study().workflow?.source.exploration?.id)return '';
    return state.busy==='save'?'탐색 범위를 저장하고 있어요.':state.busy==='search'?'추가 탐색 중이에요.':'기능을 분석하고 있어요.';
  }
  return {mount,progress,unsaved,busy};
}

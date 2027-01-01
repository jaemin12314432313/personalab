import { strFromU8, unzipSync } from 'fflate';
import type { ReportOptions } from './ReportView';
import type { Study, WorkflowSource } from '../studio/model';
import { displayAttributes } from './DisplayPersona';

type Progress = {
  view?:string; featureUrl?:string; evidence?:number;
  tab?:'overview'|'issues'|'screens'|'records'; interview?:number;
  issue?:string; screen?:string; overview?:string;
};
const views=['product','source-review','panel','personas','scope','review','run','report','interview'];
const selectors={issue:'data-issue',screen:'data-screen',overview:'data-rd-key'} as const;
export type Recording = Awaited<ReturnType<typeof loadMarketLogSample>>;

// Keep the original run intact. The later authenticated collection is a supplement
// for the setup preview only, never input to the historical evaluation.
let archive:Promise<Uint8Array>|undefined;
function marketLogArchive(){
  archive??=fetch(new URL('../../samples/marketlog.zip', import.meta.url)).then(async response=>{
    if(!response.ok)throw new Error('샘플을 불러오지 못했어요.');
    return new Uint8Array(await response.arrayBuffer());
  }).catch(error=>{archive=undefined;throw error;});
  return archive;
}

// Read only the JSON for workspace cards and comparison, without decoding photos.
export async function marketLogRecord():Promise<Study>{
  const files=unzipSync(await marketLogArchive(),{filter:file=>['record.json','authenticated.json'].includes(file.name)});
  const study:Study=JSON.parse(strFromU8(files['record.json']));
  if(study.workflow)study.workflow.source.url=JSON.parse(strFromU8(files['authenticated.json'])).url;
  study.screens=[...new Map(study.evidence?.map(e=>[e.screen.id,e.screen])).values()];
  return study;
}

export async function loadMarketLogSample(owner = 'public') {
  const files=unzipSync(await marketLogArchive());
  const study: Study = JSON.parse(strFromU8(files['record.json']));
  const supplement:WorkflowSource=JSON.parse(strFromU8(files['authenticated.json']));
  // The design preview uses a later collection. Keep the original run's
  // priorities, feature checks and evidence unchanged for reporting.
  const collected = await fetch(new URL('../../samples/setup-review.zip',import.meta.url));
  if(!collected.ok)throw new Error('기능 확인 자료를 읽지 못했어요.');
  const setup = unzipSync(new Uint8Array(await collected.arrayBuffer()));
  const cards: {name:string;category:string;description:string;success:string;img:string;status:'related'|'screen'|'control';checked:boolean}[] =
    JSON.parse(strFromU8(setup['items.json']));
  const frames=study.evidence;
  const map=supplement.site_map;
  if(!study.workflow||!frames?.length||!map||!cards.length)throw new Error('샘플 기록이 완전하지 않아요.');
  const pages=cards.map((card,i)=>({url:'sample/feature/'+i,label:card.name,state:'loaded' as const,issues:[],image:card.img}));
  map.pages=pages;
  map.feature_review={
    recorded:true,engine:'ai',selected:cards.filter(c=>c.checked).map(c=>c.name),last_request:[],recheck_failed:false,
    items:cards.map(({name,category,description,success,status},i)=>({
      name,category,description,success,status,url:pages[i].url,label:name,added:false,condition:'',origin:'screen_rule'
    }))
  };
  const imagesPreload=['authenticated/0.jpg','preflight/0.jpg','image.jpg'].map(image=>({image}));
  const images = new Map<string, string>();
  for (const frame of [...frames, ...pages,...imagesPreload]) {
    const path = frame.image!;
    if (!images.has(path)) {
      const bytes = setup[path]??files[path];
      if (!bytes) throw new Error('저장한 화면을 찾지 못했어요.');
      let binary = '';
      for (let i = 0; i < bytes.length; i += 8192) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
      }
      images.set(path, 'data:image/jpeg;base64,' + btoa(binary));
    }
    frame.image = images.get(path)!;
  }
  for (const persona of study.personas) {
    persona.attributes = displayAttributes(persona.attributes);
    persona.attributes.source.library_entry_id=persona.id;
  }
  study.screens = [...new Map(frames.map(e => [e.screen.id, e.screen])).values()];
  const {source,scope}=study.workflow;
  Object.assign(source,supplement,{preview:images.get('authenticated/0.jpg'),
    entry_preview:images.get('preflight/0.jpg'),observed_screen:frames[0].screen});
  scope.reviewed_exploration_id=supplement.exploration?.id;
  if(scope.audience)Object.assign(scope.audience,{
    filters:{query:'',age_min:null,age_max:null,jobs:[],regions:[],digital:[]},
    requested_count:study.count,entry_ids:study.personas.map(p=>p.id),
  });
  const key=study.id+'-'+owner;
  const state:Progress={};
  let chats:ReportOptions['chats']={};
  try { Object.assign(state,JSON.parse(localStorage.getItem(key)||'{}')); } catch { /* volatile */ }
  try { chats=JSON.parse(sessionStorage.getItem(key)||'{}')??{}; } catch { /* volatile */ }
  function save(update:Partial<Progress>){
    Object.assign(state,update);
    try { localStorage.setItem(key,JSON.stringify(state)); } catch { /* volatile */ }
  }
  const first=frames.find(e=>e.persona_id===study.results[0]?.id)??frames[0];
  state.evidence=frames.find(e=>e.id===state.evidence)?.id??first.id;
  if(!['overview','issues','screens','records'].includes(state.tab||''))state.tab='overview';
  function route(){
    const [requested,person,turn]=location.hash.slice(1).split('/');
    const view=views.includes(requested)?requested:state.view&&views.includes(state.view)?state.view:'product';
    const result=study.results.find(r=>r.persona_id===person);
    if(view==='run'&&result){
      const frame=frames!.find(e=>e.persona_id===result.id&&e.turn+1===Number(turn));
      if(frame)state.evidence=frame.id;
    }
    if(view==='interview'&&result)state.interview=result.id;
    if(location.hash!=='#'+view)history.replaceState(null,'','#'+view);
    save({view});
  }
  const report:ReportOptions={
    canUseLlm:()=>false,chats,
    onChats:messages=>{try {sessionStorage.setItem(key,JSON.stringify(messages));}catch{/* volatile */}},
    onSelectPersona:interview=>save({interview}),
    onReplayTurn(id,turn){
      const row=study.results.find(r=>r.id===id);
      if(row)location.hash='#run/'+row.persona_id+'/'+turn;
    },
  };
  function bind(root:HTMLElement){
    const back=root.querySelector<HTMLAnchorElement>('#studioContext a')!;
    const exits=root.querySelectorAll<HTMLAnchorElement>('.studio-brand,.studio-view a[href="#workspace"]');
    if(location.protocol==='file:'){
      back.textContent='마켓로그 샘플';
      back.href='#product';
    }
    else back.href='./#workspace';
    exits.forEach(link=>{
      link.href=back.href;
      link.onclick=back.onclick;
      if(link.classList.contains('studio-brand'))return;
      if(location.protocol==='file:')link.textContent='처음으로';
    });
    bindReport(root);
  }
  function bindReport(root:HTMLElement){
    const host=root.querySelector('#liveReport')!;
    const track=(e:Event)=>{
      for(const [field,attr] of Object.entries(selectors)){
        const value=(e.target as Element).closest('button['+attr+']')?.getAttribute(attr);
        if(value!=null)save({[field]:value});
      }
    };
    host.addEventListener('click',track,true);
    return ()=>host.removeEventListener('click',track,true);
  }
  function restoreReport(host:HTMLElement){
    const field=state.tab==='issues'?'issue':state.tab==='screens'?'screen':state.tab==='overview'?'overview':undefined;
    if(!field||!state[field])return;
    const attr=selectors[field];
    const button=Array.from(host.querySelectorAll<HTMLButtonElement>('button['+attr+']')).find(b=>b.getAttribute(attr)===state[field]);
    if(button&&button.getAttribute('aria-current')!=='true')button.click();
  }
  return {study,state,save,route,report,bind,bindReport,restoreReport,testImage:images.get('image.jpg')};
}

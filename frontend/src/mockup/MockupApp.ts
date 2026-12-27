import type { Recording } from './MarketLogSample';
import { compareSnapshots, snapshotGroups } from './SnapshotGroups';
import type { SitePage } from '../studio/model';
import {executionState} from './ExecutionState';
import {browserSnapshot,displayAttributes,portraitMarkup} from './DisplayPersona';
import {connectStudyStorage,legacyStudyStorage} from './StudyStorage';
import { siteMode } from './SiteCoverage';
import { mountLiveStage } from './LiveStage';
import { createFeatureReview } from './FeatureReview';
import { sourceRecognitionMarkup, sourceDetailsMarkup, explorationMarkup, sourceReview, sourceNeedsReconnect, explorationBlock, snapshotHasPending, type SourceCheckState, type RecognitionSelection, type RecognitionTab } from './SourceRecognition';
import { mountAudienceBuilder, emptyAudience } from './AudienceBuilder';
import { mountWorkspaceManager } from './WorkspaceManager';
import { sourceMarkup, scopeMarkup, overviewMarkup, comparisonMarkup, sameLocation, browserSource, defaultScope, productKindLabel, DEFAULT_BROWSER_TURNS, DEFAULT_SOURCE_VIEWPORT } from './WorkflowView';
import { mountWorkspaceSidebar } from './WorkspaceSidebar';
import { workspaceContent, workspaceSideList, workspaceTable, toggleWorkspaceAskAll, selectWorkspace, selectedWorkspaceKey, shiftCalendar, calendarToday, setWorkspaceTab, getWorkspaceTab, toggleWorkspaceFinished, calendarProjectEntries, calendarNeedsDates, type WorkspaceEntry, type WorkspacePerson, type WorkspaceRound } from './WorkspaceView';
import { demoEnabled, demoEntries } from './WorkspaceDemo';
import { mountReport } from './ReportView';
import template from './template.html?raw';
import { mountDemo } from './DemoExperience';
import { mountPeopleHero } from './PeopleHero';
import { promptPanel, executionPrompt, copyPrompt, downloadPrompt } from './PersonaPrompt';
import { mountScreenEditor } from './ScreenEditor';
import { LANDING_ANCHORS, mountMarketing, updateMarketingAuth } from './Marketing';
import { brandMarkup } from './Brand';
import { outcome, outcomeLabel, recordAnswer } from './ReportModel';
import { withSampleMock } from './SampleMock';
import marketLogStart from '../../samples/marketlog-start.jpg';
import { workspaceHome } from './WorkspaceHome';
import * as api from '../api/studio';
import { DEFAULT_SCREENS, DROP_LABELS, studyTitle, newStudy, percent, personaId, reachable, statistics, validateScreens } from '../studio/model';
import type { Persona, Result, Screen, Study, Revision, BrowserEvidence, AudienceDefinition, WorkflowScope } from '../studio/model';

const STORAGE_PREFIX = 'personalab-connected-mockup-v1';
const SOURCE_CREDENTIALS_KEY = STORAGE_PREFIX + ':source-credentials';
type SourceCredentials = {
  userId: number;
  studyId: string;
  connectedUrl: string;
  url: string;
  username: string;
  password: string;
};
const escape = (value: unknown) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const reason = (code?: string | null) => code ? DROP_LABELS[code] || code : '—';
const panelViews=['panel','personas','scope'];
const DEFAULT_PANEL_COUNT = 30; // 실제로는 한 앱을 3명으로 확인하지 않으므로 기본 인원을 넉넉하게 둔다
const steps = ['product', 'source-review', 'proto', 'panel','personas','scope', 'run', 'report', 'interview', 'overview', 'compare'];
const setupViews = ['product','source-review','proto','panel','personas','scope','run'];
const resultViews = ['overview','report','interview','compare'];
// 이전 버전이 자동으로 붙인 이름의 접미사만 표시할 때 정리한다.
const testName = (value: string) => value === '새 스터디' ? '새 테스트' : value.replace(/ 스터디$/, ' 테스트');

export function mountMockup(root: HTMLElement, recording?:Recording) {
  root.innerHTML = template.replaceAll('{{PERSONALAB_BRAND}}', brandMarkup).replace('{{WORKFLOW_SOURCE}}',sourceMarkup());
  const disposeMarketing = mountMarketing(root);
  const disposePeople = mountPeopleHero(root);
  const disposeDemo = mountDemo(root.querySelector<HTMLElement>('#v-demo')!);
  const el = <T extends HTMLElement = HTMLElement>(id: string) => {
    const node = document.getElementById(id); if (!node) throw new Error(`Missing element: ${id}`); return node as T;
  };
  const input = (id: string) => el<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>(id);
  let KEY = STORAGE_PREFIX + ':guest';
  let studyStorage = legacyStudyStorage;
  let sessionHistory: Study[] | undefined;
  let draftWrite = 0, draftStorageFailed = false;
  let user: api.AuthUser | null = null, authChecked = !!recording, authBusy = false, sessionEpoch = 0;
  let authMode: 'login' | 'register' = 'login', restoreCounter = 0;
  function blankStudy() { const fresh = newStudy(); fresh.count = DEFAULT_PANEL_COUNT; return fresh; }
  let study = recording?.study??blankStudy();
  let revisions:Revision[] = [], comparisonRequest=0;
  let sourceCheck:SourceCheckState={phase:'idle'},sourceCheckKey='',sourceScreenId='';
  let sourceCredentialsStudy='', sourceCredentialsUrl='';
  let recognitionSelection:RecognitionSelection={};
  let explorationPolling=false,explorationBusy=false;
  let autoStartedSourceJob='';
  let reportView: ReturnType<typeof mountReport> | undefined;
  let returnAfterRunCheck:{view:string;id:string;run:number;owner:number}|undefined;
  let capabilities: api.Capabilities | null = null, serverReady = false, busy = false, running = false;
  let libraryPanels: api.LibraryPanel[] = [];
  let promptRequest=0, promptPersonaId=0,panelContinuing=false,runRefresh=0,cancelRequestedRun=0,runRefreshPaused=false;
  let visualPaused = false, playTimer: ReturnType<typeof setTimeout> | undefined;
  let visualQueue: { persona: Persona; screen: string; text: string; state: string; target?: string | null }[] = [];
  const seen = new Set<string>();
  const liveStage=mountLiveStage(el('browserExecution'),{
    get recording(){return !!recording;},onFrame:evidence=>recording?.save({evidence}),
  });
  let rotorPosition = 0, rotorTarget = 0, rotorFrame = 0;
  const media = matchMedia('(prefers-reduced-motion: reduce)');
  let workspaceChecked = false;
  let serverStudies: api.StudyListEntry[] = [];
  let workspaceView='active',workspaceEntries=new Map<string,WorkspaceEntry>();
  let workspaceScreen: 'home' | 'list' | 'trash' | 'testing' = 'home';
  const calendarRounds = new Map<number, WorkspaceRound[] | 'loading' | 'error'>();
  let calendarRequest = 0;
  const features=createFeatureReview({
    savedPage:()=>recording?.state.featureUrl,onPage:featureUrl=>recording?.save({featureUrl}),
    study:()=>study,canEdit:()=>Boolean(user&&!hasExecution()&&!study.workflow?.source.needs_reconnect),
    save:()=>persist(),render:()=>renderSourceDetails(),refreshNavigation:()=>renderWorkflowContext(),
    isActive:()=>shownView==='source-review'&&location.hash==='#source-review'&&sourceCheck.phase==='idle',
    open:(frames,index)=>{captureFrames=frames;showCaptureFrame(index);},
  });
  const audienceBuilder=mountAudienceBuilder(el('audienceBuilder'),{
    get:()=>study,key:()=>`${sessionEpoch}:${study.id}:${Boolean(user&&capabilities?.audience_builder_ready)}:${study.runs?.act||study.runs?.ask||''}`,ready:()=>!!recording||Boolean(user&&serverReady&&capabilities?.audience_builder_ready),
    draft:a=>{if(user&&!study.runs?.act&&!study.runs?.ask){study.audienceDraft=a;persist();}},changed:()=>renderPanelNavigation(),
    apply:async audience=>{
      if(busy||running)throw new Error('현재 작업이 끝난 뒤 저장하세요.');
      const owner=sessionEpoch,draftId=study.id;busy=true;
      try{const id=await ensureDraft();requireSession(owner,draftId);const people=await api.selectAudience(id,audience);requireSession(owner,draftId);
        study.personas=people;study.count=people.length;study.panelSource='library';study.libraryPanelId=undefined;study.results=[];study.status='ready';
        if(!study.workflow)study.workflow={study_id:id,root_study_id:id,revision:1,source:{kind:'manual'},scope:defaultScope()};
        study.workflow.scope.audience=audience;delete study.audienceDraft;persist();renderPanel();renderRoster();renderStudioContext();
      }finally{if(sameSession(owner))busy=false;}
    }
  });
  const workspaceManager=mountWorkspaceManager(root,{entry:key=>workspaceEntries.get(key),session:()=>sessionEpoch,apply:manageWorkspaceEntry});
  const workspaceSidebar = mountWorkspaceSidebar(root, {
    sessionKey: () => user ? sessionEpoch : null,
    panels: () => libraryPanels, studies: () => serverStudies.filter(s=>!s.workspace?.trashed).map(s=>({...s,name:s.workspace?.display_name||s.name})),
    ready: () => serverReady, checked: () => workspaceChecked,
    panelName: libraryLabel,
    openRun: (studyId, runId) => { void task(() => openStudy(undefined, studyId, runId)); },
  });
  function sameSession(epoch: number, id?: string) { return Boolean(user) && sessionEpoch === epoch && (!id || study.id === id); }
  function requireSession(epoch: number, id?: string) { if (!sameSession(epoch, id)) throw new Error('로그인 상태가 변경되었습니다.'); }
  function setUser(value: api.AuthUser | null, storage = legacyStudyStorage) {
    if(!value||(user&&user.id!==value.id)){
      clearSourceCredentials();
      leaveSample(false);
    }
    updateMarketingAuth(root, Boolean(value));
    input('plan').value='';document.getElementById('personalabPrintReport')?.remove();
    const guide=el<HTMLDialogElement>('workflowGuide');if(guide.open)guide.close();
    const capture=el<HTMLDialogElement>('sourceCaptureDialog');if(capture.open)capture.close();el<HTMLImageElement>('sourceCaptureImage').removeAttribute('src');
    sessionEpoch++;returnAfterRunCheck=undefined;runRefreshPaused=false; clearPlayback(); user = value; running = false; busy = false; serverStudies = []; capabilities = null; serverReady = false; workspaceChecked = false;
    libraryPanels = [];
    calendarRequest++;
    calendarRounds.clear();
    input('workspaceSearch').value = ''; input('workspaceSort').value = 'status';input('workspaceFilter').value='all';workspaceView='active';workspaceEntries.clear();workspaceManager.reset();
    closeAccountMenus();
    KEY = value ? `${STORAGE_PREFIX}:user:${value.id}` : STORAGE_PREFIX + ':guest';
    studyStorage = storage;
    sessionHistory = undefined;
    draftWrite++; draftStorageFailed = false;
    resetPasswordVisibility();clearAuthErrors();root.querySelectorAll<HTMLButtonElement>('[data-auth-logout]').forEach(button=>{button.disabled=false;button.textContent='로그아웃';});
    if (!value) { input('authEmail').value = ''; input('authPassword').value = ''; input('authConfirm').value = ''; const dialog = el<HTMLDialogElement>('connectionDetails'); if (dialog.open) dialog.close(); }
    study = blankStudy();revisions=[];comparisonRequest++;
    el("comparisonResult").replaceChildren();el("comparisonControls").replaceChildren();
    if (value) {
      const history = readHistory();
      if (history.length) void saveHistory(history).catch(() => undefined);
      try {
        const saved = studyStorage.read<Study>(KEY);
        if (isCachedStudy(saved)) {
          study = browserSnapshot(saved);
          if (saved.personas.some(person=>Object.hasOwn(person.attributes,'behavior_lines'))) {
            void studyStorage.write(KEY,study);
          }
        }
      } catch { /* 손상된 초안은 자동으로 사용하지 않는다. */ }
    }
    document.querySelectorAll<HTMLElement>('[data-auth-user]').forEach(node => { node.textContent = value?.email || ''; });
    syncInputs(); lockInputs();
    workspaceSidebar.reset(); renderWorkspace();
    notice('');
  }
  async function restoreUser(account: api.AuthUser, requestId: number) {
    const key = `${STORAGE_PREFIX}:user:${account.id}`;
    const storage = await connectStudyStorage([key, `${key}:history`]);
    if (requestId !== restoreCounter) return false;
    setUser(account, storage);
    return true;
  }
  function resetPasswordVisibility() {
    root.querySelectorAll<HTMLButtonElement>('[data-auth-toggle]').forEach(button=>{
      el<HTMLInputElement>(button.dataset.authToggle!).type='password';button.textContent='보기';button.setAttribute('aria-pressed','false');button.setAttribute('aria-label',button.dataset.authToggle==='authConfirm'?'확인 비밀번호 표시':'비밀번호 표시');
    });el('authCapsLock').hidden=true;
  }
  function authFieldError(id:string,text:string) {
    input(id).setAttribute('aria-invalid',String(Boolean(text)));el(id+'Error').textContent=text;el(id+'Error').hidden=!text;
  }
  function clearAuthErrors() { ['authEmail','authPassword','authConfirm'].forEach(id=>authFieldError(id,''));authError(''); }
  function updateAuthBusy() {
    el('authForm').setAttribute('aria-busy',String(authBusy));
    el('authForm').querySelectorAll<HTMLInputElement|HTMLButtonElement>('input,button').forEach(field=>{field.disabled=authBusy;});
    el('authSwitch').setAttribute('aria-disabled',String(authBusy));
    const label=authMode==='register'?'가입하고 시작하기':'로그인';const progress=authMode==='register'?'계정을 만들고 있어요…':'로그인 중…';
    el('authSubmit').textContent=authBusy?progress:label;el('authProgress').textContent=authBusy?progress:'';
  }
  function setAuthMode(mode: 'login' | 'register') {
    if (authMode !== mode) { input('authPassword').value='';input('authConfirm').value='';resetPasswordVisibility();clearAuthErrors(); }
    authMode=mode;const signup=mode==='register';
    el('authTitle').textContent=signup?'회원가입':'로그인';
    el('authDescription').textContent=signup?'이메일로 가입하고 내 워크스페이스를 만드세요.':'로그인하고 내 테스트를 이어서 살펴보세요.';
    el('authConfirmField').hidden=!signup;el<HTMLInputElement>('authConfirm').required=signup;el<HTMLInputElement>('authPassword').autocomplete=signup?'new-password':'current-password';
    el('authSwitchLabel').textContent=signup?'이미 계정이 있으신가요?':'아직 계정이 없으신가요?';
    el<HTMLAnchorElement>('authSwitch').href=signup?'#login':'#register';el('authSwitch').textContent=signup?'로그인하기 →':'이메일로 가입하기 →';updateAuthBusy();
  }
  function authError(text:string,retry=false,existing=false) {
    el('authError').textContent=text;el('authError').hidden=!text;el('authRetry').hidden=!text||!retry;el('authExistingLogin').hidden=!text||!existing;
  }
  async function restoreSession(fromWindowFocus = false) {
    if(authBusy)return;const requestId=++restoreCounter;
    try {
      const account=await api.currentUser();if(requestId!==restoreCounter)return;
      if(!Number.isInteger(account.id)||!account.email)throw new Error('로그인 정보를 확인하지 못했습니다.');
      const sameAccount=user?.id===account.id;
      if(!sameAccount && !await restoreUser(account,requestId))return;
      // Returning from the system file picker can focus the window before its change event.
      const preserveView=fromWindowFocus&&sameAccount&&authChecked&&location.hash==='#'+shownView;
      authChecked=true;
      if(location.hash==='#login'||location.hash==='#register')location.hash='#workspace';
      const saved=window.history.state;
      if(!sameAccount&&saved?.sampleOwner===account.id&&saved.sampleProject&&sampleViews.includes(location.hash.slice(1))){
        await probe();
        const entry=serverStudies.find(s=>s.id===saved.sampleProject&&s.saved_sample==='marketlog'&&!s.workspace?.trashed);
        if(entry){await task(()=>openSample(entry,location.hash.slice(1)));if(sampleContext)return;}
      }
      if(!preserveView)route();
      void probe();
    } catch(error) {
      if(requestId!==restoreCounter)return;authChecked=true;
      if(error instanceof api.ApiError&&error.status===401){
        if(user)setUser(null);
        else{clearSourceCredentials();if(!el('authRetry').hidden)authError('');}
        route();
      }
      else if(user){serverReady=false;renderRunControls();notice('로그인 상태를 확인하지 못했습니다. 연결 상태를 확인한 뒤 다시 시도해 주세요.',true);}
      else{route();authError('로그인 서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.',true);}
    }
  }
  function announceSession() { try { localStorage.setItem(STORAGE_PREFIX + ':auth-sync', crypto.randomUUID()); } catch { /* 쿠키 세션에는 영향을 주지 않는다. */ } }
  function hasDraft(s: Study) { return Boolean(s.product.name || s.product.description || s.serverId || s.personas.length); }
  function isCachedStudy(s: Study | null): s is Study {
    return Boolean(s?.id && s.product && Array.isArray(s.screens) && Array.isArray(s.personas) && Array.isArray(s.results));
  }
  function readHistory(): Study[] {
    if (sessionHistory) return sessionHistory;
    try {
      const history = studyStorage.read<Study[]>(KEY + ':history');
      return Array.isArray(history) ? history.filter(isCachedStudy) : [];
    } catch { return []; }
  }
  function hasServerCopy(s: Study) {
    return serverReady && Boolean(s.serverId && s.runs?.act && !s.audienceDraft &&
      serverStudies.some(entry => entry.id === s.serverId && ['done', 'failed'].includes(entry.status)));
  }
  async function saveHistory(history: Study[], allowSessionFallback = false): Promise<boolean> {
    const snapshots = history.map(browserSnapshot);
    const key = KEY + ':history', storage = studyStorage, owner = sessionEpoch;
    const keep = snapshots.filter(s => !hasServerCopy(s));
    const saved = await storage.write(key, snapshots) || (keep.length < snapshots.length && await storage.write(key, keep));
    if (sameSession(owner)) {
      if (saved) sessionHistory = undefined;
      else if (allowSessionFallback) sessionHistory = snapshots;
    }
    return saved;
  }
  function localStudies(): Study[] {
    if (!user) return [];
    const current = sampleContext?.previous ?? study;
    try { return [current, ...readHistory()].filter(hasDraft).map(browserSnapshot); }
    catch { return hasDraft(current) ? [current] : []; }
  }
  async function archiveCurrent() {
    if (!user || recording || !hasDraft(study)) return;
    const history = [...readHistory().filter(s => s.id !== study.id && hasDraft(s)), study];
    const backedUp = hasServerCopy(study);
    if (!await saveHistory(history, backedUp) && !backedUp) {
      throw new Error('현재 테스트가 이 탭에 열려 있어요. 초안을 저장할 수 있게 된 뒤 다른 테스트를 열어 주세요.');
    }
  }
  function recordRunStatus(target:Study,run:number,value:{status:string;progress?:number}){
    if(!['pending','running','done','failed'].includes(value.status))throw new Error('실행 상태를 확인하지 못했습니다. 다시 확인해 주세요.');
    target.execution={run_id:run,status:value.status as 'pending'|'running'|'done'|'failed',progress:Math.max(0,Math.min(1,value.progress||0))};
    target.status=value.status==='pending'?'running':value.status as Study['status'];
  }
  function hasExecution(s:Study=study){return Boolean(s.runs?.act||s.runs?.ask||s.results.some(r=>r.act||r.ask));}
  function hasActRecords(s:Study=study){return s.results.some(r=>r.act);}
  // 시작 화면과 탐색 범위가 확정되면 나머지 설정은 저장 전에도 살펴볼 수 있다.
  function sourceGate(view:string){
    const issue=navigationIssue(view);
    return issue&&(issue.view==='product'||issue.view==='source-review')?issue:null;
  }
  function navigationIssue(view:string,allowSaving=false):{view:string;message:string;focus?:string}|null{
    if(hasExecution()){
      const state=executionState(study);
      if(['report','interview','compare'].includes(view)&&(!state.canReport||view==='interview'&&!state.canInterview))return {view:'run',message:view==='interview'&&state.partial&&!state.finished?'종료 기록이 있는 페르소나가 있어야 인터뷰를 열 수 있어요.':state.message,focus:'runActionState'};
      return null;
    }
    if(resultViews.includes(view))return {view:resumeSetup(study),message:'설정을 완료하고 탐색을 실행한 뒤 기록을 확인하세요.'};
    const current=location.hash.slice(1),order=['product','source-review','panel','personas','scope','run'];
    if(order.indexOf(view)>order.indexOf(current)&&order.includes(current)&&!allowSaving&&(panelContinuing||audienceBuilder.state().saving))return {view:current,message:'현재 설정을 저장하고 있어요. 저장이 끝나면 다음으로 이동해 주세요.'};
    if(!['source-review','panel','personas','scope','run'].includes(view))return null;
    if(sourceCheck.phase==='loading')return {view:'product',message:'화면을 확인하고 있습니다. 연결이 끝나면 다음 단계로 이동해 주세요.'};
    if(study.workflow?.source.needs_reconnect&&!hasExecution())return {view:'product',message:'살펴볼 화면을 먼저 연결해 주세요.',focus:'recaptureSource'};
    if(sourceNeedsReconnect(study))return {view:'product',message:'선택한 화면 크기로 다시 연결해 주세요. 캡처는 이전 크기입니다.',focus:study.workflow?.source.kind==='html'?'recaptureSource':'connectWeb'};
    if(browserSource(study)&&study.workflow?.source.inspection?.capture_ready===false)return {view:'product',message:'시작 화면 캡처를 새로고침한 뒤 진행해 주세요.',focus:'sourcePreview'};
    if(view!=='source-review'&&features.busy())return {view:'source-review',message:features.busy()};
    if(view!=='source-review'&&features.unsaved())return {view:'source-review',message:'다음 단계로 이동하면 선택한 기능이 저장돼요.',focus:'sourceReviewContinue'};
    if(view!=='source-review'&&browserSource(study)&&explorationBlock(study))return {view:'source-review',message:explorationBlock(study),focus:'explorationJob'};
    if(!study.screens.length)return {view:'product',message:'살펴볼 화면을 먼저 연결해 주세요.',focus:'sourceUrl'};
    if(view==='source-review')return null;
    const audience=audienceBuilder.state();
    if(['personas','scope'].includes(view)&&!audience.description)return {view:'panel',message:'어떤 사용자를 위한 테스트인지 한두 문장으로 적어주세요.',focus:'audienceDescription'};
    if(['scope','run'].includes(view)){
      if(capabilities?.audience_builder_ready&&!audience.description)return {view:'panel',message:'어떤 사용자를 위한 테스트인지 한두 문장으로 적어주세요.',focus:'audienceDescription'};
      if(capabilities?.audience_builder_ready&&audienceBuilder.isDirty())return {view:'personas',message:'변경한 대상 사용자 구성을 먼저 저장해 주세요.',focus:'panelContinue'};
      if(!study.personas.length)return {view:'personas',message:'이번 테스트에 참여할 페르소나를 선택하고 저장해 주세요.',focus:'audienceCandidatesSection'};
      if(view==='run'&&browserSource(study)&&!siteMode(study)&&!study.workflow?.scope.goal_url&&!study.workflow?.scope.goal_text)
        return {view:'scope',message:'사용 흐름을 마쳤을 때만 보이는 완료 화면 문구를 적어 주세요.',focus:'scopeGoalText'};
      if(view==='run'&&!panelScopeReady())return {view:'scope',message:browserSource(study)&&siteMode(study)?`중점 관찰 항목은 한 줄에 ${PRIORITY_MAX_CHARS}자 이내, 최대 ${PRIORITIES_MAX}줄로 적어 주세요.`:'확인할 흐름을 한 줄로 적어 주세요.',focus:browserSource(study)&&siteMode(study)?'scopePriorities':'workflowScope'};
    }
    return null;
  }

  function setupStepKey(s:Study){return `${KEY}:step:${s.serverId?`server:${s.serverId}`:s.id}`;}
  function rememberSetup(view:string){if(user&&!hasExecution()&&setupViews.includes(view)){try{localStorage.setItem(setupStepKey(study),view);localStorage.setItem(`${KEY}:step:${study.id}`,view);}catch{/* 마지막 위치는 선택적인 기록이다. */}}}
  function resumeSetup(s:Study){
    if(!s.screens.length)return 'product';
    let saved: string | null = null;
    try { saved=localStorage.getItem(setupStepKey(s))||localStorage.getItem(`${KEY}:step:${s.id}`); } catch { /* 화면 구성에서 시작 위치를 판단한다. */ }
    if(saved&&setupViews.includes(saved)&&(saved!=='run'||s.personas.length>0)&&(saved!=='proto'||!browserSource(s)))return saved;
    if(s.personas.length)return 'run';
    return browserSource(s)?'source-review':s.product.name&&s.product.description?'proto':'product';
  }
  function resumeView(s: Study) {
    if(!hasExecution(s))return resumeSetup(s);
    if(s.status==='running'||s.status==='failed')return 'run';
    if(s.runs?.act)return executionState(s).final?'report':'run';
    if(s.status==='done'&&s.results.some(r=>r.act))return 'report';
    return 'run';
  }

  function clearPlayback() { clearTimeout(playTimer); playTimer = undefined; visualQueue = []; seen.clear(); el('log').innerHTML = ''; }
  /* 새 테스트: 앱·웹을 고르거나 새로 추가하고, 무엇을 살펴볼지 이름을 붙인다. 수정 회차는 회차 상세만 받는다. */
  let dialogMode: 'new' | 'revision' = 'new', afterRevisionPrepare: (() => Promise<void>) | undefined;
  const NEW_PRODUCT = '__new';
  const PRIORITIES_MAX = 50, PRIORITY_MAX_CHARS = 300; // 백엔드 SITE_SCAN_MAX_PRIORITIES·SITE_SCAN_PRIORITY_MAX_CHARS와 같다
  const DEFAULT_TEST_TITLE = '전반 탐색';
  /** 이미 만든 앱·웹(소속 정보가 있는 것만). 이름·주소가 같다는 이유로 합치지 않는다. */
  function knownProducts(): { id: string; name: string; entry: WorkspaceEntry }[] {
    const seen = new Map<string, { id: string; name: string; entry: WorkspaceEntry }>();
    for (const e of workspaceEntries.values()) if (e.productId && !e.trashed && !e.archived && !seen.has(e.productId)) seen.set(e.productId, { id: e.productId, name: e.name, entry: e });
    return [...seen.values()];
  }
  function syncNewTestFields() {
    if (dialogMode === 'revision') return;
    const picked = input('newTestProduct').value, isNew = picked === NEW_PRODUCT || el('newTestProductField').hidden;
    el('newTestNameField').hidden = !isNew;
    // 새 앱·웹의 첫 테스트는 '전반 탐색'으로 시작하므로 이름을 묻지 않는다. 같은 앱·웹에 테스트를 더할 때만 구분용 이름을 받는다
    el('newTestTitleField').hidden = isNew;
    if (isNew && !input('newTestTestTitle').value) input('newTestTestTitle').value = DEFAULT_TEST_TITLE;
    if (!isNew && input('newTestTestTitle').value === DEFAULT_TEST_TITLE) input('newTestTestTitle').value = '';
  }
  let pendingInterviewPersona=0; // 개요에서 사람을 눌러 인터뷰로 올 때, 그 사람을 미리 고른다
  let stayRevisionServer=0;
  function openNewTestDialog(mode: 'new' | 'revision' = 'new', prepare?: () => Promise<void>, opts: { productId?: string; forceNew?: boolean; stayServer?: number; prevNote?: string } = {}){
    if(!user){location.hash='#login';return;}
    dialogMode=mode;afterRevisionPrepare=prepare;stayRevisionServer=mode==='revision'?opts.stayServer||0:0;
    const dialog=el<HTMLDialogElement>('newTestDialog'),revision=mode==='revision',products=revision?[]:knownProducts();
    el('newTestTitle').textContent=revision?'수정 회차 만들기':'새 앱·웹';
    el('newTestLead').textContent=revision?'이번 회차에서 무엇을 확인하거나 바꿨는지 짧게 적어 주세요. 비워 둬도 돼요.':'앱·웹 이름만 적으면 시작할 수 있어요. 고친 뒤 다시 확인하는 건 수정 회차로 쌓여요.';
    el('newTestSubmit').textContent=revision?'회차 만들기':'만들기';
    el('newTestProductField').hidden=true; // 같은 앱·웹의 다음 확인은 새 테스트가 아니라 '수정 회차'로 쌓는다
    el('newTestNameField').hidden=revision;el('newTestTitleField').hidden=revision;el('newTestNoteField').hidden=!revision;
    const select=el<HTMLSelectElement>('newTestProduct');
    select.innerHTML=products.map(p=>`<option value="${escape(p.id)}">${escape(p.name)}</option>`).join('')+`<option value="${NEW_PRODUCT}">＋ 새 앱·웹 추가</option>`;
    // '새 앱·웹' 버튼은 새 앱·웹으로, 앱·웹 안의 '테스트 추가'는 그 앱·웹으로, 그 밖에는 지금 보던 앱·웹으로 시작한다
    const current=opts.forceNew?NEW_PRODUCT:opts.productId||workspaceEntries.get(selectedWorkspaceKey())?.productId;
    select.value=current===NEW_PRODUCT?NEW_PRODUCT:current&&products.some(p=>p.id===current)?current:products.length?products[0].id:NEW_PRODUCT;
    input('newTestName').value='';input('newTestTestTitle').value='';input('newTestNote').value='';el('newTestError').textContent='';
    { // 수정 회차: 이전 회차에 적은 글을 한 번 눌러 그대로 가져올 수 있게 한다
      const prevNote=(opts.prevNote??study.roundNote??study.workflow?.scope.round_note??'').trim(),reuse=el<HTMLButtonElement>('newTestNoteReuse');
      reuse.hidden=!revision||!prevNote;reuse.dataset.note=prevNote;
      reuse.textContent=prevNote?`이전 회차 글 그대로 쓰기 · ${prevNote.length>40?prevNote.slice(0,40)+'…':prevNote}`:'';
    }
    syncNewTestFields();
    if(!dialog.open)dialog.showModal();
    input(revision?'newTestNote':el('newTestNameField').hidden?'newTestTestTitle':'newTestName').focus();
  }
  function askRevision(prepare?: () => Promise<void>, opts: { stayServer?: number; prevNote?: string } = {}){ openNewTestDialog('revision',prepare,opts); }
  /** 기존 앱·웹의 공통 자료(주소·화면 크기·대상 사용자·설명)를 새 테스트로 이어받는다. 과거 실행은 바꾸지 않는다. */
  async function inheritFromProduct(from: WorkspaceEntry, draftId: string) {
    const owner = sessionEpoch;
    let url = '', viewport = '', kind = '', audience: AudienceDefinition | undefined, description = '';
    const local = localStudies().find(s => s.id === from.local || (from.server && s.serverId === from.server));
    if (local) { url = local.workflow?.source.url || ''; viewport = local.workflow?.scope.viewport || ''; kind = local.workflow?.scope.product_kind || ''; audience = local.workflow?.scope.audience; description = local.product.description; }
    else if (from.server) {
      try { const [wf, detail] = await Promise.all([api.getWorkflow(from.server,false), api.getStudy(from.server)]); url = wf.source.url || ''; viewport = wf.scope.viewport || ''; kind = wf.scope.product_kind || ''; audience = wf.scope.audience; const d = detail.product?.description || ''; description = d.includes('\n') ? d.slice(d.indexOf('\n') + 1) : ''; } catch { return; }
    }
    if (!sameSession(owner, draftId) || study.id !== draftId || hasExecution() || study.screens.length) return;
    study.workflow = { study_id: 0, root_study_id: 0, revision: 1, source: { kind: 'manual' }, scope: { ...defaultScope(), ...(kind ? { product_kind: kind as WorkflowScope['product_kind'] } : {}), ...(viewport ? { viewport: viewport as WorkflowScope['viewport'] } : {}), ...(audience ? { audience } : {}), product_id: study.productId, test_title: study.testTitle, round_note: study.roundNote } };
    if (!study.product.description && description) study.product.description = description;
    persist(); syncInputs();
    if (url && location.hash === '#product') { input('sourceUrl').value = url; notice('이 앱·웹의 이전 연결 주소와 대상 사용자 설정을 가져왔어요. 화면 연결을 눌러 새로 확인하세요.'); }
  }
  async function submitNewTest(){
    const note=input('newTestNote').value.trim();
    if(dialogMode==='revision'){
      el<HTMLDialogElement>('newTestDialog').close();
      if(stayRevisionServer){
        // 워크스페이스 개요에서 만들면 화면을 옮기지 않고, 바로 오른쪽에 새 회차 카드가 생긴다
        const from=stayRevisionServer;stayRevisionServer=0;
        void task(async()=>{const owner=sessionEpoch;const created=await api.createRevision(from,note);requireSession(owner);await probe();renderWorkspace();notice(`새 회차를 만들었어요. 마지막 회차 카드에서 이어서 설정하세요.${created.id?'':''}`);
          // 회차가 많으면 새 카드가 가로 스크롤 오른쪽 밖에 생긴다. 보이는 곳으로 옮기고 잠깐 강조한다. 목록이 늦게 갱신될 수 있어 몇 번 시도한다.
          const reveal=(tries:number)=>{const cards=document.querySelectorAll<HTMLElement>('.ws-rounds-row .ws-round-card:not(.ws-round-add)'),last=cards[cards.length-1];if(!last){if(tries>0)setTimeout(()=>reveal(tries-1),300);return;}last.scrollIntoView({behavior:'smooth',inline:'center',block:'nearest'});last.classList.add('is-new');setTimeout(()=>last.classList.remove('is-new'),2400);};
          reveal(4);});
        return;
      }
      if(afterRevisionPrepare){const prepare=afterRevisionPrepare;void task(async()=>{await prepare();await createStudy(true,note,true);});}
      else createStudy(true,note);
      return;
    }
    const picked=el('newTestProductField').hidden?NEW_PRODUCT:input('newTestProduct').value,existing=knownProducts().find(p=>p.id===picked);
    const name=existing?existing.name:input('newTestName').value.trim();
    const testTitle=input('newTestTestTitle').value.trim()||(existing?'':DEFAULT_TEST_TITLE);
    if(!name){el('newTestError').textContent='앱·웹 이름을 입력해 주세요.';input('newTestName').focus();return;}
    if(!testTitle){el('newTestError').textContent='무엇을 살펴볼지 테스트 이름을 적어 주세요. 예: 가입 흐름';input('newTestTestTitle').focus();return;}
    el<HTMLDialogElement>('newTestDialog').close();
    if(!await createStudy(false))return;
    study.productId=existing?existing.id:crypto.randomUUID();study.testTitle=testTitle;
    study.product={...study.product,name};input('pname').value=name;persist();
    if(existing)void inheritFromProduct(existing.entry,study.id);
  }
  el('newTestProduct').addEventListener('change',syncNewTestFields);
  el('newTestForm').addEventListener('submit',event=>{event.preventDefault();void submitNewTest();});
  el('newTestCancel').addEventListener('click',()=>el<HTMLDialogElement>('newTestDialog').close());
  async function createStudy(copy = false, note = '', fromTask = false): Promise<boolean | void> {
    workspaceView='active';input('workspaceFilter').value='all';
    if (!user) { location.hash = '#login'; return; }
    if(busy&&!fromTask){notice('현재 저장·연결 작업이 끝나면 새 테스트를 열 수 있어요.',true);return;}
    if (running||study.status==='running') { notice('현재 실행이 끝나거나 취소된 뒤 새 테스트를 시작해 주세요.', true); return; }
    if(copy && sampleContext){
      const from=sampleContext.id;
      const create=async()=>{
        const owner=sessionEpoch;
        const created=await api.createRevision(from,note);
        requireSession(owner);
        await probe();
        requireSession(owner);
        await openStudy(undefined,created.id);
        location.hash='#product';
      };
      if(fromTask)return create();
      void task(create);
      return;
    }
    if(copy && study.serverId && capabilities?.workflow_ready){const work=async()=>{const owner=sessionEpoch,id=study.id;const created=await api.createRevision(study.serverId!,note);requireSession(owner,id);await openStudy(undefined,created.id);location.hash='#product';notice('이전 기록을 보존하고 같은 테스트의 새 수정 회차를 만들었습니다.');};if(fromTask)return work();void task(work);return;}
    const owner = sessionEpoch, previousId = study.id;
    if(!fromTask)busy=true;
    try { await archiveCurrent(); }
    catch (error) { if(sameSession(owner,previousId))notice(message(error), true); return; }
    finally { if(!fromTask&&sameSession(owner))busy=false; }
    if(!sameSession(owner,previousId))return;
    input('plan').value='';const previous = study; study = newStudy(); study.count = DEFAULT_PANEL_COUNT; if(note)study.roundNote = note;
    study.screens = structuredClone(copy ? previous.screens : []);revisions=[];
    study.goal = copy ? previous.goal : ''; study.task = copy ? previous.task : '';
    if (copy) { study.product = structuredClone(previous.product); study.conditions = structuredClone(previous.conditions); study.count = previous.count; study.seed = previous.seed; study.panelSource = previous.panelSource; study.libraryPanelId = previous.libraryPanelId; }
    clearPlayback(); persist(); syncInputs(); lockInputs();
    el('askTag').textContent = 'Ask 대기'; el('actTag').textContent = 'Act 대기';
    (el('runBar').firstElementChild as HTMLElement).style.transform = 'scaleX(0)';
    el('startRun').textContent = '실행 시작'; workspaceSidebar.show('tests'); location.hash = '#product'; notice('');
    return true;
  }
  // Boards for tests that only exist on the server: load the selected one on demand with the existing APIs.
  const serverDetail = new Map<number, { people: WorkspacePerson[]; roundList: WorkspaceRound[]; at: number; screens?: number; personas?: number }>();
  const serverDetailLoading = new Set<number>();
  const roundState = (status: string): [WorkspaceRound['state'], string] => status === 'done' ? ['done', '완료'] : status === 'running' || status === 'pending' ? ['running', '실행 중'] : status === 'failed' ? ['failed', '중단'] : status === 'ready' ? ['ready', '준비 완료'] : ['draft', '작성 중'];
  async function ensureCalendarDates(entry: WorkspaceEntry, entries: WorkspaceEntry[]) {
    const pending = calendarProjectEntries(entry, entries).filter(row => calendarNeedsDates(row) && !calendarRounds.has(row.server!));
    if (!pending.length) return;
    const owner = sessionEpoch, request = calendarRequest;
    for (const row of pending) calendarRounds.set(row.server!, 'loading');
    await Promise.all(pending.map(async row => {
      const id = row.server!;
      const dates = await api.getRevisions(id).then(revisions => revisions.map((revision): WorkspaceRound => {
        const [state, stateLabel] = roundState(revision.status);
        return { label: `R${revision.revision}`, state, stateLabel, date: revision.created_at || undefined, dateKind: 'created', studyId: revision.study_id };
      })).catch(() => 'error' as const);
      if (sameSession(owner) && request === calendarRequest) calendarRounds.set(id, dates);
    }));
    if (sameSession(owner) && request === calendarRequest && workspaceScreen === 'testing' && getWorkspaceTab() === 'cal') renderWorkspace();
  }
  function isMarketLog(id:number){
    return serverStudies.some(row=>row.id===id&&row.saved_sample==='marketlog');
  }
  async function ensureServerDetail(key: string) {
    const entry = workspaceEntries.get(key), id = entry?.server;
    const cached = id ? serverDetail.get(id) : undefined;
    // 결과가 바뀔 수 있으므로(실행이 끝난 직후, 인터뷰를 한 뒤) 오래된 정보는 다시 가져온다
    if (!id || entry?.trashed || (entry?.people?.some(p => p.state && p.state !== 'pending') && !cached) || (cached && Date.now() - cached.at < 4000) || serverDetailLoading.has(id) || !serverReady || demoEnabled()) return;
    serverDetailLoading.add(id); const owner = sessionEpoch;
    try {
      const [detail, revisions] = await Promise.all([api.getStudy(id), api.getRevisions(id).catch(() => [] as Revision[])]);
      // 가장 최근 회차가 아직 실행 전이면, 결과가 있는 가장 최근 회차의 사람들을 인터뷰 목록에 쓴다
      let src = detail, srcId = id;
      if (![...(detail.runs || [])].some(run => run.mode === 'act' && run.status === 'done')) {
        const prior = [...revisions].sort((a, b) => b.revision - a.revision).find(r => r.study_id !== id && r.runs.some(x => x.mode === 'act' && x.status === 'done'));
        if (prior) { try { src = await api.getStudy(prior.study_id); srcId = prior.study_id; } catch { /* 이 회차의 사람들로 둔다 */ } }
      }
      const latestAct = [...(src.runs || [])].filter(run => run.mode === 'act').sort((a, b) => b.id - a.id)[0];
      const sampleRound=revisions.find(r=>isMarketLog(r.study_id));
      const saved=sampleRound ? await (await import('./MarketLogSample')).marketLogRecord() : undefined;
      const useSaved=!!saved&&!latestAct&&!src.personas.length;
      if(useSaved)srcId=sampleRound!.study_id;
      const report=useSaved ? {results:saved.results,engine:'llm'}
        : latestAct ? await api.getRunReport(latestAct.id) : await api.getReport(srcId);
      if (!sameSession(owner)) return;
      const screens=useSaved?saved.screens:src.prototype?.screens||[];
      const participants=useSaved?saved.personas:src.personas;
      const people: WorkspacePerson[] = participants.slice(0, 200).map(p => {
        const attributes = displayAttributes(p.attributes), res = report.results.find(r => r.id === p.id), act = res?.act, last = act?.events[act.events.length - 1];
        const lane = act ? (['complete','explored'].includes(act.end.result) ? 2 : 3) : latestAct && ['running', 'pending'].includes(latestAct.status) ? 1 : latestAct?.status === 'failed' ? 3 : 0;
        return { studyId: srcId, pid: p.id, code: act?.end.drop_reason || undefined, state: res?.act ? outcome(res) : 'pending' as const, id: personaId(p), age: attributes.profile.age, job: attributes.profile.job_group, face: portraitMarkup(attributes, 'ws-face-img'), lane: lane as 0 | 1 | 2 | 3, quote: last?.reason || last?.drop_reason || act?.end.drop_reason || '', screen: screens.find(x => x.id === (last?.screen || act?.end.screen))?.label || '', actions: act?.events.length || 0, refs: new Set(act?.events.map(e => e.screen)).size };
      });
      // 회차마다 저장된 결과를 모아 '쌓이는' 추이를 만든다
      const statsOf = async (r: Revision): Promise<WorkspaceRound['stats']> => {
        const act = [...r.runs].filter(x => x.mode === 'act' && x.status === 'done').sort((a, b) => b.id - a.id)[0];
        if(saved && r.study_id===sampleRound?.study_id){
          const review=saved.runMeta?.review;
          if(!review)return undefined;
          const m=review.metrics;
          return {llm:true,total:saved.results.length,complete:m.reached,drop:m.abandoned,
            explored:m.explored,limited:m.limited,system:m.stopped,
            visited:Object.keys(review.page_labels||{}).length,problems:review.issues.length};
        }
        if (!act) return undefined;
        try { const rep = act.id === latestAct?.id ? report : await api.getRunReport(act.id); const rows = rep.results.filter(x => x.act); if (!rows.length) return undefined; const o = rows.map(x => outcome(x)); const issues = new Set(rows.filter(x => outcome(x) === 'drop').map(x => `${x.act!.end.screen}|${x.act!.end.drop_reason}`)); return { llm: rep.engine === 'llm', total: rows.length, complete: o.filter(k => k === 'complete').length, drop: o.filter(k => k === 'drop').length, system: o.filter(k => k === 'system').length, explored:o.filter(k=>k==='explored').length, limited:o.filter(k=>k==='limited').length, visited: new Set(rows.flatMap(x => x.act!.path)).size, problems: issues.size }; } catch { return undefined; }
      };
      // 사람마다 서버에 저장된 인터뷰 대화 개수를 모아 개요에 보여 준다
      if (latestAct) {
        const counts = await Promise.all(people.map((p, i) => i < 24 && p.state && p.state !== 'pending' && p.pid ? api.getInterview(latestAct.id, p.pid).then(r => r.messages.length).catch(() => 0) : Promise.resolve(0)));
        people.forEach((p, i) => { p.asked = counts[i]; });
      }
      const wfScope = await api.getWorkflow(id,false).then(w => w.scope).catch(() => undefined);
      const siteRound = wfScope ? (wfScope.exploration ? wfScope.exploration === 'site' : !(wfScope.goal_url || wfScope.goal_text)) : false;
      const sortedRevisions = [...revisions].sort((a, b) => a.revision - b.revision);
      const allStats = await Promise.all(sortedRevisions.map(statsOf));
      if (!sameSession(owner)) return;
      const roundList: WorkspaceRound[] = sortedRevisions.map((r, i) => { const [state, stateLabel] = roundState(r.status); return { label: `R${i + 1}`, state, stateLabel, date: r.created_at?.slice(0, 10) || undefined, studyId: r.study_id, note: r.note || undefined, stats: allStats[i], site: isMarketLog(r.study_id)||siteRound }; });
      serverDetail.set(id, { people, roundList, at: Date.now(), screens:useSaved?Object.keys(saved.runMeta?.review?.page_labels||{}).length:screens.length, personas:participants.length });
      renderWorkspace();
    } catch { /* leave the board empty; opening the test shows the actual error */ } finally { serverDetailLoading.delete(id); }
  }
  // 회차 하나 삭제: 카드 안에서 한 번 더 확인한 뒤 지운다(1회차는 버튼이 없고, 서버도 거절한다)
  async function roundDeleteAction(button: HTMLElement) {
    const wrap = button.closest<HTMLElement>('.ws-rdel-wrap'); if (!wrap) return;
    if (button.dataset.roundDelete) {
      const id = button.dataset.roundDelete;
      wrap.innerHTML = `<span class="ws-rdel-ask">이 회차의 결과와 기록이 모두 지워져요.</span><button type="button" class="ws-rdel danger" data-round-delete-yes="${id}">삭제</button><button type="button" class="ws-rdel" data-round-delete-cancel>취소</button><em class="ws-rnote-err" role="alert"></em>`;
      return;
    }
    if (button.hasAttribute('data-round-delete-cancel')) { renderWorkspace(); return; }
    const id = Number(button.dataset.roundDeleteYes), err = wrap.querySelector<HTMLElement>('.ws-rnote-err');
    if (!id || busy) return; const owner = sessionEpoch; busy = true; (button as HTMLButtonElement).disabled = true;
    try {
      await api.discardRound(id); requireSession(owner);
      serverStudies = serverStudies.filter(s => s.id !== id); serverDetail.clear();
      if (study.serverId === id) { study = blankStudy(); revisions = []; clearPlayback(); persist(); }
      await saveHistory(readHistory().filter(s => s.serverId !== id), true);
      requireSession(owner);
      await probe(); renderWorkspace(); notice('회차를 삭제했어요.');
    } catch (e) { (button as HTMLButtonElement).disabled = false; if (err) err.textContent = e instanceof Error ? e.message : '삭제하지 못했어요.'; }
    finally { if (sameSession(owner)) busy = false; }
  }
  // 회차 카드의 '바꾼 점' 한두 줄: 카드 안에서 바로 쓰고 저장한다
  async function roundNoteAction(button: HTMLElement) {
    const wrap = button.closest<HTMLElement>('.ws-rnote-wrap, .ws-rnote-editor'); if (!wrap) return;
    if (button.dataset.roundNote) {
      const id = button.dataset.roundNote, text = button.dataset.note || '';
      const editor = document.createElement('div'); editor.className = 'ws-rnote-editor';
      const area = document.createElement('textarea'); area.className = 'ws-rnote-input'; area.maxLength = 200; area.rows = 2; area.value = text; area.placeholder = '예: 약관 동의를 한 화면으로 줄였어요'; area.setAttribute('aria-label', '이 회차에서 바꾼 점');
      const actions = document.createElement('span'); actions.className = 'ws-rnote-actions';
      const save = document.createElement('button'); save.type = 'button'; save.className = 'ws-rnote-edit'; save.dataset.roundNoteSave = id; save.textContent = '저장';
      const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'ws-rnote-edit'; cancel.dataset.roundNoteCancel = ''; cancel.textContent = '취소';
      const err = document.createElement('em'); err.className = 'ws-rnote-err'; err.setAttribute('role', 'alert');
      actions.append(save, cancel, err); editor.append(area, actions); wrap.replaceWith(editor); area.focus(); return;
    }
    if (button.hasAttribute('data-round-note-cancel')) { renderWorkspace(); return; }
    const id = Number(button.dataset.roundNoteSave), area = wrap.querySelector<HTMLTextAreaElement>('textarea'), err = wrap.querySelector<HTMLElement>('.ws-rnote-err');
    if (!area || !id) return; const note = area.value.trim().slice(0, 200); (button as HTMLButtonElement).disabled = true;
    try {
      const wf = await api.getWorkflow(id,false); await api.saveWorkflow(id, { ...wf.scope, round_note: note });
      for (const d of serverDetail.values()) for (const r of d.roundList) if (r.studyId === id) r.note = note || undefined;
      if (study.serverId === id) { study.roundNote = note; if (study.workflow) study.workflow.scope.round_note = note; }
      renderWorkspace();
    } catch (e) { (button as HTMLButtonElement).disabled = false; if (err) err.textContent = e instanceof Error ? e.message : '저장하지 못했어요.'; }
  }
  function renderWorkspace() {
    { const trashed = [...workspaceEntries.values()].filter(e => e.trashed && e.server).length; const btn = el('emptyTrashBtn'); btn.hidden = !(workspaceView === 'trash' && trashed > 0); btn.textContent = `휴지통 비우기 (${trashed})`; }
    const rows = new Map<string, WorkspaceEntry>();
    for (const s of localStudies().sort((a,b)=>(b.workflow?.revision||1)-(a.workflow?.revision||1))) {
      const remote=serverStudies.find(r=>r.id===s.serverId);
      if(s.serverId&&serverReady&&workspaceChecked&&capabilities?.workspace_management_ready&&!remote)continue;
      const root=s.workflow?.root_study_id||remote?.root_study_id||s.serverId;
      const key = root ? `server:${root}` : s.id;
      if(root&&serverStudies.some(r=>(r.root_study_id||r.id)===root&&(r.revision||1)>(s.workflow?.revision||remote?.revision||1)))continue;
      if (rows.has(key)) continue;
      const management=remote?.workspace||s.workspace;
      rows.set(key, {productId:s.productId||remote?.product_id||s.workflow?.scope?.product_id||undefined,testTitle:s.testTitle||remote?.test_title||s.workflow?.scope?.test_title||undefined,note:s.roundNote??remote?.round_note??s.workflow?.scope?.round_note??undefined,key,archived:management?.archived,trashed:management?.trashed,manageable:!s.serverId||Boolean(capabilities?.workspace_management_ready&&serverReady),server:s.serverId,rounds:root?serverStudies.filter(r=>(r.root_study_id||r.id)===root).length||1:1, name: management?.display_name||(remote&&capabilities?.workspace_management_ready?remote.name:s.product.name||testName(s.name)), description: s.task || s.product.description || '제품 소개부터 이어서 작성하세요.', context: s.product.description || undefined, state: ((st: Study['status']) => st === 'draft' && s.personas.length ? 'ready' : st)(remote?.status && remote.status !== 'draft' ? remote.status as Study['status'] : s.status), local: s.id, screens: s.screens.length, personas: s.personas.length, records: s.results.filter(r => r.act).length, personaIds: s.personas.slice(0,3).map(p => personaId(p)), people: s.personas.slice(0, 12).map(p => { const act = s.results.find(r => r.id === p.id)?.act; const last = act?.events[act.events.length - 1]; const lane = act ? (['complete','explored'].includes(act.end.result) ? 2 : 3) : (s.status === 'running' ? 1 : s.status === 'failed' ? 3 : 0); const label = s.screens.find(x => x.id === (last?.screen || act?.end.screen))?.label || ''; return { id: personaId(p), age: p.attributes.profile.age, job: p.attributes.profile.job_group, face: portraitMarkup(p.attributes, 'ws-face-img'), lane: lane as 0 | 1 | 2 | 3, quote: last?.reason || last?.drop_reason || act?.end.drop_reason || '', screen: label, actions: act?.events.length || 0, refs: new Set(act?.events.map(e => e.screen)).size }; }), kind: ({ web: '웹 서비스', ios: 'iOS 앱', android: 'Android 앱' } as Record<string, string>)[s.workflow?.scope?.product_kind || ''] || undefined, created: s.created, startedAt: s.runStartedAt, step: hasExecution(s) ? undefined : Math.max(0, ['product', 'source-review', 'panel', 'personas', 'scope', 'run'].indexOf(({ proto: 'source-review' } as Record<string, string>)[resumeSetup(s)] || resumeSetup(s))), source: s.reportSource === 'local-demo' ? '로컬 가상 예시' : s.reportSource === 'ui-mock' ? 'UI 목데이터' : s.serverId ? '서버에 연결됨' : '이 브라우저에 저장됨' });
    }
    for (const s of [...serverStudies].sort((a,b)=>(b.revision||1)-(a.revision||1))) if (!rows.has(`server:${s.root_study_id||s.id}`)) rows.set(`server:${s.root_study_id||s.id}`, { productId:s.product_id||undefined,testTitle:s.test_title||undefined,note:s.round_note||undefined,key:`server:${s.root_study_id||s.id}`,archived:s.workspace?.archived,trashed:s.workspace?.trashed,manageable:Boolean(capabilities?.workspace_management_ready&&serverReady),rounds:serverStudies.filter(r=>(r.root_study_id||r.id)===(s.root_study_id||s.id)).length,name:s.workspace?.display_name||testName(s.name), ...(s.saved_sample==='marketlog'
        ? {description:'마켓로그 샘플 · 전반 탐색',personas:10,records:10}
        : {description:'서버에 저장된 테스트입니다. 열어서 화면과 탐색 기록을 확인하세요.'}), state: s.status, server: s.id, source: '서버에 저장됨' });
    for (const row of rows.values()) {
      const extra = row.server ? serverDetail.get(row.server) : undefined;
      if (extra) { if (extra.people.length) { row.people = extra.people; row.records = extra.people.filter(p => p.state && p.state !== 'pending').length; } if (extra.roundList.length) row.roundList = extra.roundList; if (extra.screens) row.screens = extra.screens; if (extra.personas) row.personas = extra.personas; }
      if (!row.roundList?.length) { const date = row.startedAt || row.created; if (date) { const [state, stateLabel] = roundState(row.state === 'pending' ? 'running' : row.state); row.roundList = [{ label: `R${row.rounds || 1}`, state, stateLabel, date, dateKind: row.startedAt ? 'started' : 'created' }]; } }
      else if (row.startedAt) { const last = row.roundList[row.roundList.length - 1]; last.date = row.startedAt; last.dateKind = 'started'; }
    }
    if (demoEnabled()) demoEntries().forEach(e => rows.set(e.key!, e)); // 실제 테스트는 그대로 두고 예시를 뒤에 덧붙인다
    const query = input('workspaceSearch').value.trim().toLocaleLowerCase('ko-KR');
    workspaceEntries=rows;
    const activeTests=[...rows.values()].filter(r=>!r.archived&&!r.trashed);
    el('workspaceCount').textContent=String(activeTests.length);el('workspaceNavCount').textContent=String(new Set(activeTests.map(r=>r.productId||r.key)).size);
    root.querySelectorAll<HTMLElement>('[data-wm-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.wmView===workspaceView)));
    el('workspaceSideList').innerHTML = workspaceSideList([...rows.values()], query, input('workspaceSort').value, workspaceView, input('workspaceFilter').value, !workspaceChecked);
    const listScreen = workspaceScreen === 'list' || workspaceScreen === 'trash';
    el('v-workspace').dataset.workspaceScreen = workspaceScreen;
    el('workspaceHome').hidden = workspaceScreen !== 'home'; el('workspaceList').hidden = !listScreen; el('workspaceStudies').hidden = listScreen || workspaceScreen === 'home';
    if (workspaceScreen === 'home') el('workspaceHome').innerHTML = workspaceHome([...rows.values()], !workspaceChecked);
    el('workspaceListTitle').textContent = workspaceScreen === 'trash' ? 'Trash' : '프로젝트';
    input('workspaceListView').hidden = workspaceScreen === 'trash';
    root.querySelector<HTMLElement>('.ws-list-create')!.hidden = workspaceScreen === 'trash';
    el('workspaceListRows').innerHTML = workspaceTable([...rows.values()], query, input('workspaceSort').value, workspaceView, !workspaceChecked, user?.email);
    const projects = [...rows.values()];
    const projectDetail = el('workspaceStudies');
    const focused = projectDetail.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    const tabFocus = focused?.dataset.wsTab;
    const calFocus = focused?.dataset.wsCal;
    const readCalendar = workspaceScreen === 'testing' && getWorkspaceTab() === 'cal' && serverReady && !demoEnabled();
    projectDetail.innerHTML = workspaceContent(projects, query, input('workspaceSort').value, serverReady, !workspaceChecked,workspaceView,input('workspaceFilter').value, readCalendar ? calendarRounds : undefined);
    if (tabFocus) projectDetail.querySelector<HTMLElement>(`[data-ws-tab="${tabFocus}"]`)?.focus({preventScroll:true});
    if (calFocus) projectDetail.querySelector<HTMLElement>(`[data-ws-cal="${calFocus}"]`)?.focus({preventScroll:true});
    const projectKey = projectDetail.querySelector<HTMLElement>('[data-project-test-key]')?.dataset.projectTestKey;
    const project = projectKey ? rows.get(projectKey) : undefined;
    if (readCalendar && project) void ensureCalendarDates(project, projects);
    const shown = root.querySelector<HTMLElement>('.ws-it.sel')?.dataset.wsSelect;
    if (shown && !readCalendar) void ensureServerDetail(shown);
    workspaceSidebar.render();
    const onTestsPage = !el('workspaceTestsPanel').hidden;
    root.querySelectorAll<HTMLElement>('[data-ws-home], [data-ws-list], [data-ws-testing], [data-ws-trash]').forEach(b => {
      const active = onTestsPage && ((b.hasAttribute('data-ws-home') && workspaceScreen === 'home') || (b.hasAttribute('data-ws-list') && (workspaceScreen === 'list' || workspaceScreen === 'testing')) || (b.hasAttribute('data-ws-testing') && workspaceScreen === 'testing') || (b.hasAttribute('data-ws-trash') && workspaceScreen === 'trash'));
      if (active) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
  }
  function trackServerDraft(id:number){if(!serverStudies.some(s=>s.id===id))serverStudies.push({id,name:study.product.name||study.name,status:'draft',root_study_id:id,revision:1,product_id:study.productId,test_title:study.testTitle,round_note:study.roundNote,workspace:study.workspace});}
  async function manageWorkspaceEntry(entry:WorkspaceEntry,action:api.ManagementAction,fields:{name?:string;confirmation?:string}) {
    const owner=sessionEpoch;requireSession(owner);if(busy)throw new Error('진행 중인 요청이 끝난 뒤 다시 시도하세요.');busy=true;
    try{
      let result:api.ManagementResult|undefined;
      if(entry.server){
        if(!serverReady||!capabilities?.workspace_management_ready)throw new Error('서버에 다시 연결한 뒤 관리할 수 있습니다.');
        result=await api.manageStudy(entry.server,action,fields);requireSession(owner);
        try{localStorage.setItem(KEY+':management-sync',crypto.randomUUID());}catch{/* 다른 탭 알림 실패가 서버 결과를 바꾸지 않는다. */}
      }else if(['running','pending'].includes(entry.state)&&action!=='rename')throw new Error('실행이 끝난 뒤 관리할 수 있습니다.');
      const matches=(s:Study)=>result?Boolean(s.serverId&&result!.affected_study_ids.includes(s.serverId)):s.id===entry.local;
      const all=[...new Map(localStudies().map(s=>[s.id,s])).values()];
      if(action==='duplicate'){
        if(result?.duplicate_id){await probe();requireSession(owner);await openStudy(undefined,result.duplicate_id);}
        else{
          const original=all.find(matches);if(!original)throw new Error('복제할 초안이 없습니다.');
          await archiveCurrent();requireSession(owner);const fresh=newStudy();const copy=structuredClone(original);
          study={...copy,id:fresh.id,created:fresh.created,serverId:undefined,status:'draft',runs:undefined,results:[],evidence:[],workspace:{display_name:entry.name.slice(0,195)+' 복사본',archived:false,trashed:false},workflow:copy.workflow?{...copy.workflow,study_id:0,root_study_id:0,revision:1}:undefined};
          persist();syncInputs();lockInputs();location.hash='#product';
        }
        workspaceView='active';renderWorkspace();return;
      }
      const next=result?.workspace||{...all.find(matches)?.workspace};
      if(!result){if(action==='rename')next.display_name=fields.name;if(action==='archive'||action==='unarchive')next.archived=action==='archive';if(action==='trash')next.trashed=true;if(action==='restore'){next.trashed=false;next.archived=false;}}
      const affectedCurrent=matches(study),remove=action==='delete';
      const updated=all.filter(s=>!remove||!matches(s)).map(s=>matches(s)?{...s,workspace:next}:s);
      const clearCurrent=affectedCurrent&&(remove||action==='trash'||action==='archive');
      const history=updated.filter(s=>clearCurrent||s.id!==study.id);
      if (!await saveHistory(history, Boolean(result)) && !result) throw new Error('이 테스트의 변경사항을 저장하지 못했어요.');
      requireSession(owner);
      if(result){serverStudies=serverStudies.filter(s=>!remove||!result!.affected_study_ids.includes(s.id)).map(s=>result!.affected_study_ids.includes(s.id)?{...s,workspace:next}:s);}
      // 같은 루트의 과거 회차도 갱신해 캐시에서 다시 나타나지 않게 한다.
      if(remove)try{for(const old of all.filter(matches)){localStorage.removeItem(`${KEY}:step:${old.id}`);localStorage.removeItem(setupStepKey(old));}}catch{/* 저장된 테스트 상태에는 영향을 주지 않는다. */}
      if(clearCurrent){study=blankStudy();revisions=[];clearPlayback();comparisonRequest++;el('comparisonResult').replaceChildren();}
      else if(affectedCurrent)study={...study,workspace:next};
      persist();syncInputs();lockInputs();workspaceSidebar.reset();renderWorkspace();
    }finally{if(sameSession(owner))busy=false;}
  }
  async function openStudy(localId?: string, serverId?: number, runId?: number) {
    const owner = sessionEpoch; requireSession(owner);
    if (running) throw new Error('현재 실행이 끝난 뒤 다른 테스트를 열어 주세요.');
    const sample=serverId && serverStudies.find(s=>s.id===serverId && s.saved_sample==='marketlog');
    if(sample){
      if(sample.workspace?.trashed)throw new Error('휴지통에서 먼저 복원하세요.');
      await openSample(sample);
      return;
    }
    leaveSample();
    const cached = localId ? localStudies().find(s => s.id === localId) : undefined;
    if (localId && !cached) throw new Error('이 브라우저에서 테스트를 찾지 못했습니다.');
    let restored: Study;
    if (cached) {restored=structuredClone(cached);if(restored.workspace?.trashed)throw new Error('휴지통에서 먼저 복원하세요.');if(restored.serverId&&serverReady&&capabilities?.workspace_management_ready){const detail=await api.getStudy(restored.serverId);requireSession(owner);restored.workspace=detail.workspace;}}
    else {
      if (!serverId) return;
      const [detail, initialReport] = await Promise.all([api.getStudy(serverId), api.getReport(serverId)]);
      const latestAct = runId ? detail.runs?.find(run => run.id === runId && run.mode === 'act') : [...(detail.runs || [])].filter(run => run.mode === 'act').sort((a,b) => b.id - a.id)[0];
      if (runId && !latestAct) throw new Error('이 테스트의 UI·UX 실행 기록을 찾지 못했습니다.');
      const report=latestAct ? await api.getRunReport(latestAct.id) : initialReport;
      requireSession(owner);
      restored = newStudy(); restored.serverId = serverId; restored.name = detail.name;restored.workspace=detail.workspace;
      if (detail.product) { const parts = detail.product.description.split('\n'); restored.product = { name: parts.length > 1 ? parts.shift()! : detail.name, description: parts.join('\n'), features: detail.product.features, price: detail.product.price }; }
      restored.screens = detail.prototype?.screens || []; restored.goal = detail.task?.goal_screen_id || ''; restored.task = detail.task?.description || '';
      restored.personas = detail.personas.map(p=>({...p,attributes:displayAttributes(p.attributes)})); restored.count = detail.personas.length || DEFAULT_PANEL_COUNT; restored.results = report.results; restored.runMeta = report.meta ?? null; restored.heuristic = report.heuristic ?? null; restored.prescriptions = report.prescriptions ?? []; restored.reportSource=report.source==='local-demo'?'local-demo':undefined;
      restored.libraryPanelId = detail.personas[0]?.attributes.source.library_panel_id;
      restored.panelSource = restored.libraryPanelId ? 'library' : detail.personas.length ? 'engine' : 'library';
      restored.runs = Object.fromEntries([...(detail.runs || [])].sort((a,b) => a.id - b.id).map(run => [run.mode, run.id]));
      if (runId && latestAct) restored.runs.act = latestAct.id;
      restored.status = latestAct ? latestAct.status==='done'?'done':latestAct.status==='failed'?'failed':'running' : detail.personas.length?'ready':'draft';
      if (runId && latestAct) restored.status = latestAct.status === 'done' ? 'done' : latestAct.status === 'failed' ? 'failed' : 'running';
      if(latestAct)recordRunStatus(restored,latestAct.id,latestAct);
    }
    if(cached && restored.serverId && restored.runs?.act){const state=await api.getRun(restored.runs.act);requireSession(owner);recordRunStatus(restored,restored.runs.act,state);}
    if(restored.serverId && capabilities?.workflow_ready) await hydrateWorkflow(restored);
    requireSession(owner); await archiveCurrent(); requireSession(owner); study = restored;runRefreshPaused=false; clearPlayback(); persist(); syncInputs(); lockInputs();
    el('startRun').textContent = study.runs?.ask || study.runs?.act ? '실행 상태 확인' : '실행 시작';
    workspaceSidebar.show('tests');
    const destination='#'+resumeView(study);
    if(location.hash===destination)route();
    else location.hash=destination;
    notice('');
    if(study.runs?.act&&study.status==='running')void refreshStoredRun();
  }
  let noticeTimer=0;
  function notice(text: string, error = false, warningTitle?: string) {
    const n = el('liveNotice');
    window.clearTimeout(noticeTimer);
    if (text) noticeTimer = window.setTimeout(() => { n.hidden = true; n.textContent = ''; }, error ? 12000 : 5000);
    if (warningTitle) {
      n.innerHTML = `<span class="notice-warning-icon" aria-hidden="true">!</span><div><strong>${escape(warningTitle)}</strong><p>${escape(text)}</p></div>`;
    } else {
      n.textContent = text;
    }
    n.classList.toggle('error', error);
    n.classList.toggle('notice-warning', Boolean(warningTitle));
    n.setAttribute('role', error ? 'alert' : 'status');
    n.hidden = !text || !(steps.includes(location.hash.slice(1)) || location.hash === '#workspace');
  }
  function persist() {
    renderStudioContext();renderPanelNavigation();
    if (!user || recording) return;
    const owner = sessionEpoch, id = study.id, request = ++draftWrite;
    const saved = (ok: boolean) => {
      if (!sameSession(owner, id) || request !== draftWrite) return;
      if (ok) rememberSetup(location.hash.slice(1));
      const failed = !ok && hasDraft(study) && !hasServerCopy(study);
      if (failed !== draftStorageFailed) {
        draftStorageFailed = failed;
        renderStudioContext();
      }
    };
    const write = studyStorage.write(KEY, browserSnapshot(study));
    if (typeof write === 'boolean') saved(write); else void write.then(saved);
  }
  const message = (error: unknown) => error instanceof Error ? error.message : String(error);
  async function task(work: () => Promise<void>) { if (!user) return; if (busy) { notice('이전 작업이 끝나는 중이에요. 잠시 뒤 다시 눌러 주세요.', true); return; } const owner = sessionEpoch; busy = true; try { await work(); } catch (error) { if (sameSession(owner)) notice(message(error), true); } finally { if (sameSession(owner)) busy = false; } }
  function syncInputs() {
    fillProductFromScreens();
    input('pname').value = study.product.name; input('roundNote').value = study.roundNote ?? study.workflow?.scope.round_note ?? ''; input('pdesc').value = study.product.description;
    input('pfeat').value = study.product.features.join('\n'); input('pprice').value = study.product.price;
    input('task').value = study.task;
    const countSelect = el<HTMLSelectElement>('panelCount');
    if (![...countSelect.options].some(option => option.value === String(study.count))) { const option = document.createElement('option'); option.value = String(study.count); option.textContent = `${study.count}명 · 저장된 패널`; countSelect.add(option); }
    input('panelCount').value = String(study.count);
    input('panelPreset').value = study.conditions.preset; input('panelPrice').value = study.conditions.price[0] || '';
    input('screenJson').value = JSON.stringify(study.screens, null, 2);
    el('goal').innerHTML = study.screens.map(s => `<option value="${escape(s.id)}">${escape(s.id)} ${escape(s.label)}</option>`).join(''); input('goal').value = study.goal;
    input('panelSource').value = study.panelSource || (study.personas.length && !study.personas[0]?.attributes.source.library_panel_id ? 'engine' : 'library');
    renderLibraryControls(); renderScreens(); renderPanel(); renderReport(); renderRoster(); buildPhones();syncWorkflow();renderStudioContext();
  }
  function readInputs() {
    if(hasExecution())return;
    study.roundNote = input('roundNote').value.trim();
    study.product = { name: input('pname').value.trim(), description: input('pdesc').value.trim(), features: input('pfeat').value.split('\n').map(v => v.trim()).filter(Boolean), price: input('pprice').value.trim() };
    study.name = study.product.name ? `${study.product.name} 테스트` : '새 테스트';
    if(!browserSource(study)){study.task = input('task').value.trim(); study.goal = input('goal').value;}
    readScope();
    if(!capabilities?.audience_builder_ready){study.count = Number(input('panelCount').value); const preset = input('panelPreset').value;
    study.conditions = { preset, age: preset === 'univ' ? '20-29' : preset === '30s_office' ? '30-39' : preset === '60plus' ? '60-' : '40-49', price: input('panelPrice').value ? [input('panelPrice').value] : [] };
    study.panelSource = input('panelSource').value === 'engine' ? 'engine' : 'library';
    study.libraryPanelId = Number(input('libraryPanel').value) || study.libraryPanelId;}
    persist();
  }
  function validate() {
    readInputs();if(!study.screens.length)throw new Error('먼저 살펴볼 화면을 연결해 주세요.');
    if(root.querySelector<HTMLInputElement>('#scopeLocationEnabled')?.checked&&!study.workflow?.scope.test_location){
      const settings=root.querySelector<HTMLDetailsElement>('#scopeAdvancedSettings');
      if(settings)settings.open=true;
      throw new Error('가상 위치의 위도와 경도를 확인해 주세요.');
    }
    fillProductFromScreens();
    if(!study.product.features.length)study.product.features=[study.workflow?.scope.scenario||study.task||'화면 이해와 주요 경로 탐색'];
    if(browserSource(study)){if(!study.screens.length)throw new Error('먼저 화면을 연결하세요.');return;}
    validateScreens(study.screens); if (!study.task || !study.goal || !reachable(study.screens, study.goal)) throw new Error('사용 흐름과 도달 가능한 목표 화면을 설정해 주세요.');
  }
  async function prepare() { const owner = sessionEpoch, draftId = study.id; requireSession(owner); validate(); const id = await api.prepareStudy(study, value => { if (sameSession(owner, draftId)) { study.serverId = value;trackServerDraft(value);persist(); } }); requireSession(owner, draftId); study.serverId = id;if(capabilities?.workflow_ready){study.workflow=await api.getWorkflow(id);requireSession(owner,draftId);}persist();return id; }
  async function probe() {
    if (!user) return;
    const owner = sessionEpoch;
    try {
      const [cap, panels] = await Promise.all([api.getCapabilities(), api.listLibraryPanels()]);
      const list=await api.listStudies(Boolean(cap.workspace_management_ready));
      if (!sameSession(owner)) return;
      workspaceChecked = true; capabilities = cap; serverStudies = list; libraryPanels = Array.isArray(panels) ? panels : []; serverReady = true;
      const reviewingDraft=['#product','#source-review','#scope','#run'].includes(location.hash)&&!busy&&!running&&!hasExecution()&&sourceCheck.phase==='idle';
      if(study.serverId&&browserSource(study)&&(!study.workflow?.source.preview||(reviewingDraft&&study.workflow.source.exploration?.id)))await restoreSavedPreview();
      const ownRemote=serverStudies.find(r=>r.id===study.serverId);if(ownRemote?.workspace)study.workspace=ownRemote.workspace;
      if(cap.workspace_management_ready&&study.serverId&&!busy&&!running&&(!ownRemote||ownRemote.workspace?.trashed)){
        const cached=localStudies().filter(s=>s.id!==study.id||Boolean(ownRemote)).map(s=>s.id===study.id?{...s,workspace:ownRemote?.workspace}:s);
        const currentId=study.id;
        await saveHistory(cached,true);
        if(!sameSession(owner))return;
        if(sameSession(owner,currentId)&&!busy&&!running){study=blankStudy();revisions=[];clearPlayback();persist();syncInputs();lockInputs();if(steps.includes(location.hash.slice(1)))location.hash='#workspace';}
      }
      if(study.runs?.act&&!study.execution&&!running&&!runRefreshPaused)await refreshStoredRun();
      renderLibraryControls(); renderTransmissionState();renderStudioContext();renderFigmaConnection();
      if(location.hash==='#product'||panelViews.includes(location.hash.slice(1)))void loadCarry();
      const localModel=study.workflow?.source.local_run?.model;
      el('engineStatus').textContent = localModel ? '웹 탐색·평가 · '+localModel : (libraryPanels.length || capabilities.persona_ready) && capabilities.agent_engine === 'rule' ? '새 실행은 규칙 기반 · 비용 없음' : (libraryPanels.length || capabilities.persona_ready) && capabilities.llm_ready ? cap.persona_transmission_allowed === false ? '연결됨 · 카드 전송 보류' : '엔진 연결됨' : '서버 연결 · 준비 필요';
      el('connectionContents').innerHTML = `<p>서버와 DB 연결 확인</p><p>페르소나 보관함 ${libraryPanels.reduce((n,p) => n+p.count,0)}명 · ${escape(cap.provider)} · ${escape(cap.model || '서버 설정 모델')}</p>${localModel?'<p>이번 웹 탐색·평가 · '+escape(localModel)+'</p>':cap.browser_run_profile==='sol-lite1'&&cap.browser_run_model?'<p>웹 탐색·평가 · '+escape(cap.browser_run_model)+' (sol-lite1)</p>':''}<ul>${cap.missing.map(m => `<li>${escape(m)}</li>`).join('') || '<li>저장된 페르소나와 LLM이 연결되어 있습니다.</li>'}</ul><p>웹 탐색 기본 상한은 페르소나당 ${DEFAULT_BROWSER_TURNS}회입니다. 한도에 도달한 기록은 사용자 이탈과 구분합니다.</p>`;
    } catch (error) {
      if (!sameSession(owner)) return;
      workspaceChecked = true; serverReady = false; capabilities = null; libraryPanels = [];
      el('engineStatus').textContent = '서버 연결 필요'; el('connectionContents').textContent = message(error);
      renderLibraryControls(); renderTransmissionState();renderFigmaConnection();
    }
    renderWorkspace();
  }
  function renderTransmissionState() {
    renderRunControls();
  }
  let photoPreview:{study:string;url:string;image:string}|undefined;
  function renderRunControls() {
    const executed=hasExecution(),records=hasActRecords(),hasRun=Boolean(study.runs?.act),state=executionState(study);
    el('v-run').classList.toggle('execution-started',executed);
    const runActions=executed&&browserSource(study)?el('browserExecution').querySelector<HTMLElement>('.ls-follow-controls'):el('runHeaderActions');
    runActions?.append(el('cancelRun'),el('pauseBtn'));
    const issue=navigationIssue('run');
    const unavailable=!serverReady?'실행 서버에 연결하지 못했습니다. 연결 상태를 확인해 주세요.':!hasRun&&capabilities?.agent_engine!=='rule'&&capabilities?.persona_transmission_allowed===false?'실제 페르소나 카드의 외부 전송이 보류되어 있어요. 설정을 저장하고 기존 결과를 살펴볼 수 있습니다.':!hasRun&&capabilities?.agent_engine!=='rule'&&!capabilities?.llm_ready?'새 탐색을 시작하려면 모델 연결이 필요합니다. 연결 상태를 확인해 주세요.':'';
    const local=study.workflow?.source.local_run;
    const reason=recording?'':hasRun?unavailable:issue?.message||(local&&serverReady?'':unavailable);
    el('transmissionStatus').hidden=!reason;
    // 규칙 기반 엔진이면 비용이 없다는 것과 결과가 체험용이라는 것을 실행 전에 알린다
    el('engineNotice').hidden=Boolean(local)||capabilities?.agent_engine!=='rule'||running||executed;
    const showModelNotice=Boolean(capabilities?.llm_ready&&(local||capabilities.agent_engine!=='rule')&&!executed&&!reason);
    const modelNotice=el('llmNotice');
    modelNotice.hidden=!showModelNotice;
    if(showModelNotice){
      const provider=capabilities?.provider==='openai'?'OpenAI':capabilities?.provider==='gemini'?'Google':'모델 제공사';
      const webRun=['web','html'].includes(study.workflow?.source?.kind||'');
      const profile=local?`웹 탐색·평가 ${local.model} · 추정 비용 $${local.limit} 도달 시 추가 요청 중단. `:webRun&&capabilities?.browser_run_profile==='sol-lite1'&&capabilities.browser_run_model
        ? `웹 탐색·평가 ${capabilities.browser_run_model} · 추정 비용 $${capabilities.browser_estimate_stop_usd} 도달 시 추가 요청 중단. ` : '';
      modelNotice.textContent=profile+`실행 시 페르소나 카드와 화면 캡처가 ${provider}에 전송되며, 모델 사용료가 발생할 수 있어요.`;
    }else{
      modelNotice.textContent='';
    }
    el('transmissionStatus').textContent=reason;
    const button=el<HTMLButtonElement>('startRun');button.disabled=running||Boolean(reason);
    button.textContent=running?'실행 상태 확인 중…':hasRun?'상태 새로고침':'탐색 시작 →';button.classList.toggle('solid',!records);button.hidden=hasRun&&state.canReport;
    const actionTitle=el('runActionTitle');
    actionTitle.hidden=!executed;
    actionTitle.textContent=state.partial?'부분 실행 기록':state.final?'탐색 종료':'실행 관찰';
    const actionState=el('runActionState');
    actionState.textContent=recording?'저장된 행동을 재생합니다. 새로운 AI 실행 비용은 들지 않아요.':reason||(runRefreshPaused?'서버 실행 상태를 다시 확인하세요. 연결 지연으로 완료 여부를 판단하지 않습니다.':'')||(executed?state.message:'');
    actionState.hidden=!actionState.textContent;
    el('runTitle').textContent=!executed?'테스트 설정을 확인하세요.':study.status==='failed'?'실행 상태를 확인해 주세요.':'테스트 실행';
    el('runDescription').textContent=!executed?'수정할 항목을 선택하면 해당 단계로 돌아가요.':study.status==='running'?'저장된 행동과 화면이 순서대로 쌓입니다. 화면을 나가도 서버 실행은 계속됩니다.':study.status==='failed'?'완료하지 못한 실행입니다. 남은 기록을 확인하고, 다시 탐색하려면 수정 회차를 만들어 주세요.':records?'페르소나가 어떤 화면에서 무엇을 보고 어떻게 행동했는지 살펴보세요.':'실행은 종료됐지만 저장된 탐색 기록이 없습니다. 연결 상태를 확인하거나 수정 회차에서 다시 시작하세요.';
    const resultLink=el('runResultLink');
    resultLink.hidden=!executed;
    resultLink.setAttribute('aria-disabled',String(!state.canReport));
    resultLink.textContent=state.canReport?'리포트 보기 →':'탐색 종료 후 리포트 보기';
    el('runBackLink').textContent='← 이전 · 탐색 설정';el('runBackLink').hidden=executed&&!recording;
    if(recording){
      const confirm=location.hash==='#review';
      el<HTMLAnchorElement>('runBackLink').href=confirm?'#scope':'#review';
      el('runBackLink').textContent=confirm?'← 이전 · 탐색 설정':'← 이전 · 최종 확인';
      resultLink.setAttribute('href',confirm?'#run':'#report');
      if(confirm){
        el('runTitle').textContent='테스트 설정을 확인하세요.';
        el('runDescription').textContent='샘플 설정을 확인하고 저장된 실행을 살펴보세요.';
        resultLink.textContent='샘플 실행하기 →';
      }
    }
    el('runPreparation').classList.toggle('is-compact',executed);
    const chip=el('runStateChip'),recorded=study.results.filter(r=>r.act).length,people=study.personas.length;
    const live=study.status==='running';
    const interrupted=study.status==='failed';
    const runLabel=live?'탐색 중':interrupted?'탐색 중단':state.partial?'일부 실행 미완료':records?'탐색 종료':'종료 기록 없음';
    chip.hidden=!executed;
    chip.dataset.kind=live?'run':interrupted||state.partial?'bad':records?'ok':'empty';
    const summary=executed?`<b>${runLabel}</b>${people?`<span>종료 기록 ${recorded} / ${people}명</span>`:''}${live?'<em>이 화면을 나가도 탐색은 계속돼요.</em>':''}`:'';
    if(chip.innerHTML!==summary)chip.innerHTML=summary;
    el('cancelRun').hidden=!capabilities?.workflow_ready||!hasRun||study.status!=='running';
    el<HTMLButtonElement>('cancelRun').disabled=cancelRequestedRun===study.runs?.act;
    el('cancelRun').textContent=cancelRequestedRun===study.runs?.act?'취소 요청됨':'실행 취소';
    root.querySelectorAll<HTMLButtonElement>('[data-create-revision],#newConnectedStudy').forEach(b=>b.disabled=(b.id==='newConnectedStudy'?!study.serverId&&!sampleContext:!executed)||running||state.phase==='running'||state.phase==='checking');
    if(browserSource(study))liveStage.update(study);
  }
  function libraryLabel(panel: api.LibraryPanel) {
    const labels: Record<string,string> = {
      univ:'20대 대학생', '30s_office':'30대 사무·관리직', '40s_all':'40대 전체', '60plus':'60세 이상',
      extra_19_29:'19~29세 · 학생 제외', extra_30_39:'30대 · 학생과 사무·관리직 제외',
      extra_40_49:'40대 · 학생 제외', extra_50_59:'50대 · 학생 제외', extra_60_120:'60세 이상 · 학생 제외'
    };
    const key = Object.keys(labels).find(key => panel.panel_key.startsWith(`panel_${key}_`));
    return key ? labels[key] : panel.panel_key;
  }
  function renderLibraryControls() {
    const custom=Boolean(capabilities?.audience_builder_ready);el('audienceBuilder').hidden=false;el('legacyPanelSetup').hidden=true;audienceBuilder.sync();if(custom)return;
    const fromLibrary = input('panelSource').value !== 'engine';
    const select = el<HTMLSelectElement>('libraryPanel');
    const matching = libraryPanels.find(p => p.panel_key.startsWith(`panel_${study.conditions.preset}_`));
    const desired = study.libraryPanelId || Number(select.value) || matching?.id || libraryPanels[0]?.id;
    select.innerHTML = libraryPanels.length ? libraryPanels.map(p => `<option value="${p.id}">${escape(libraryLabel(p))} · ${p.count}명</option>`).join('') : '<option value="">보관함 패널이 없습니다</option>';
    if (desired && libraryPanels.some(p => p.id === desired)) select.value = String(desired);
    el('libraryControls').hidden = !fromLibrary; el('engineControls').hidden = fromLibrary;
    el('libraryAvailability').textContent = libraryPanels.length ? `${libraryPanels.length}개 패널 · 총 ${libraryPanels.reduce((n,p) => n+p.count,0)}명의 원본 카드` : serverReady ? '등록된 패널이 없습니다.' : '서버 연결 상태를 확인해 주세요.';
    el('samplePanel').textContent = fromLibrary ? '선택한 페르소나 가져오기' : '새 조건으로 패널 생성';
    el('panelMethodNote').textContent = fromLibrary ? '원본 카드와 특성을 유지해 이번 테스트의 패널로 저장합니다.' : '원본 조사와 NVIDIA 데이터로 새로 샘플링합니다. 최초 실행에는 데이터 다운로드가 필요할 수 있습니다.';
  }
  function renderScreens() {
    const isExample=JSON.stringify(study.screens)===JSON.stringify(DEFAULT_SCREENS);el('prototypeSourceNote').hidden=!isExample;el('prototypeSourceNote').textContent='일정메이트 예시 화면 구조입니다. 내 화면에 맞게 문구와 연결을 편집하거나 Figma에서 가져오세요.';
    screenEditor.render();
    el('screens').innerHTML = study.screens.map(s => `<div class="scr-card"><div class="mini-phone" aria-hidden="true"><span class="bar w80"></span><span class="bar w60"></span><span class="fld"></span><span class="cta"></span></div><div><span class="sid">${escape(s.id)}</span> <span class="snm">${escape(s.label)}</span>${s.id === study.goal ? '<span class="goal">목표</span>' : ''}</div><div class="btns">${s.elements.map(e => `[${escape(e.text)} → ${escape(e.to || '현재 화면')}]`).join(' ') || '버튼 없음'}</div></div>`).join('');
  }
  function closePersonaPrompt() {
    promptRequest++; el('personaPromptDetail').hidden=true;el('personaPromptDetail').innerHTML='';
    el('tickets').querySelectorAll<HTMLElement>('[data-persona-prompt]').forEach(button=>button.setAttribute('aria-expanded','false'));
  }
  function renderPanel() {
    audienceBuilder.sync();
    closePersonaPrompt();el('workflowScope').innerHTML=scopeMarkup(study);renderScopeTestPhoto();
    el('tickets').innerHTML = study.personas.length ? study.personas.map(p => {
      const profile = p.attributes.profile;
      const fromLibrary = Boolean(p.attributes.source.library_entry_id);
      return `<div class="ticket"><div class="photo">${portraitMarkup(p.attributes,'ticket-portrait')}</div><div><div class="no">${escape(personaId(p))}</div><div class="nm">${[profile.age+'세',profile.sex,profile.job_group,profile.region].filter(Boolean).map(escape).join(' · ')}</div><p class="card-text">${escape(p.attributes.card_text)}</p><p class="hint">${study.reportSource==='local-demo' ? '로컬 점검용 가상 카드' : fromLibrary ? '보관함에서 선택' : '엔진 샘플링'} · AI 페르소나 · 요약 프로필</p><button class="btn sm ticket-prompt-button" type="button" data-persona-prompt="${p.id}" aria-controls="personaPromptDetail" aria-expanded="false">프로필 보기 ↗</button></div></div>`;
    }).join('') : '<div class="live-empty">저장된 패널과 인원을 선택한 뒤 페르소나를 가져오세요.</div>';
    el('panelSummary').textContent = study.personas.length ? `이번 테스트에 참여하는 AI 페르소나 ${study.personas.length}명` : '선택한 원본 카드가 여기에 표시됩니다.';
  }
  function renderRoster() {
    el('roster').innerHTML = study.personas.length ? study.personas.map(p => { const r = study.results.find(r => r.id === p.id); const status = r?.act ? (r.act.end.result === 'complete' ? '완료' : r.act.end.result==='drop'?reason(r.act.end.drop_reason):outcomeLabel(r)) : study.evidence?.some(e=>e.persona_id===p.id)?study.status==='running'?'탐색 중':'기록 있음':'대기'; return `<div data-roster="${p.id}"><span class="rid">${escape(personaId(p))}</span><span>${p.attributes.profile.age}세 ${escape(p.attributes.profile.job_group)}</span><span class="st ${r?.act?.end.result === 'complete' ? 'done' : r?.act ? 'quit' : 'wait'}">${escape(status)}</span></div>`; }).join('') : '<div class="live-empty">패널을 먼저 생성해 주세요.</div>';
  }
  function buildPhones() {
    const stage = el('prototypePhones');
    stage.innerHTML = study.screens.map(s => `<article class="prototype-phone" data-screen="${escape(s.id)}"><div class="prototype-phone-bezel"><div class="prototype-phone-status"><span>9:41</span><i></i><span>▰</span></div><header class="prototype-phone-header"><strong>${escape(study.product.name || '프로토타입')}</strong><span>${escape(s.id)}</span></header><div class="prototype-phone-body dynamic-screen">${s.image?`<img class="registered-screen-image" src="${escape(s.image)}" alt="${escape(s.label)} 등록 시안">`:""}<span class="phone-product-kicker">${escape(s.label)}</span><h3>${escape(s.label)}</h3><p>${escape(s.description).replace(/\n/g, '<br>')}</p>${s.elements.map(e => `<span class="phone-button" data-target="${escape(e.text)}">${escape(e.text)} →</span>`).join('')}</div><div class="prototype-home-indicator"></div></div></article>`).join('');
    rotorPosition = 0; rotorTarget = 0; cancelAnimationFrame(rotorFrame); drawRotor(0);
    el('prototypeSceneCode').textContent = study.screens[0]?.id || '—'; el('prototypeSceneName').textContent = study.screens[0]?.label || '화면 없음';
  }
  function drawRotor(position: number) {
    const phones = [...el('prototypePhones').querySelectorAll<HTMLElement>('.prototype-phone')]; const width = el('prototypeStage').clientWidth;
    phones.forEach((phone, i) => { const angle = (i - position) * Math.PI * 2 / Math.max(phones.length, 1); const front = (Math.cos(angle) + 1) / 2; phone.style.transform = `translateX(-50%) translate3d(${Math.sin(angle) * Math.min(325, Math.max(110, width * .38))}px,0,${(Math.cos(angle) - 1) * 235}px) rotateY(${-Math.sin(angle) * 48}deg)`; phone.style.opacity = String(.33 + .67 * front); phone.style.zIndex = String(Math.round(front * 100)); });
  }
  function showScreen(id: string, state: string, target?: string | null) {
    const next = study.screens.findIndex(s => s.id === id); if (next < 0) return;
    el('prototypeSceneCode').textContent = id; el('prototypeSceneName').textContent = study.screens[next].label; el('runCarousel').dataset.state = state;
    [...el('prototypePhones').querySelectorAll<HTMLElement>('.prototype-phone')].forEach((p, i) => { p.classList.toggle('run-screen-active', i === next); p.querySelectorAll<HTMLElement>('[data-target]').forEach(b => b.classList.toggle('run-button-picked', i === next && Boolean(target) && b.dataset.target === target)); });
    cancelAnimationFrame(rotorFrame); const from = rotorPosition, start = performance.now(); rotorTarget = next;
    const tick = (now: number) => { const progress = media.matches ? 1 : Math.min(1, (now - start) / 600); rotorPosition = from + (rotorTarget - from) * (1 - Math.pow(1 - progress, 4)); drawRotor(rotorPosition); if (progress < 1) rotorFrame = requestAnimationFrame(tick); }; rotorFrame = requestAnimationFrame(tick);
  }
  function play() {
    if (visualPaused || playTimer || !visualQueue.length || location.hash !== '#run') return;
    const event = visualQueue.shift()!; showScreen(event.screen, event.state, event.target);
    el('nowWho').textContent = `${personaId(event.persona)} · ${event.persona.attributes.profile.age}세 ${event.persona.attributes.profile.job_group}`;
    el('think').innerHTML = `<span class="lab">수신된 실행 기록 · Synthetic User Response</span>${escape(event.text)}`;
    el('roster').querySelectorAll<HTMLElement>('[data-roster]').forEach(row => row.classList.toggle('now', row.dataset.roster === String(event.persona.id)));
    playTimer = setTimeout(() => { playTimer = undefined; play(); }, media.matches ? 300 : 1000);
  }
  function ingest(results: Result[], runId: number) {
    study.results = results; persist(); renderRoster(); renderReport();
    for (const r of results) {
      const p = study.personas.find(p => p.id === r.id); if (!p) continue;

      if (r.act && !browserSource(study)) { const key = `${runId}:${r.id}:act`; if (!seen.has(key)) { seen.add(key); for (const event of r.act.events) visualQueue.push({ persona: p, screen: event.screen, text: event.reason || '', state: event.action === 'abandon' ? 'quit' : 'go', target: event.target }); visualQueue.push({ persona: p, screen: r.act.end.screen || study.screens[0]?.id || '', text: r.act.end.result === 'complete' ? '목표 화면에 도달했습니다.' : `탐색 종료 · ${reason(r.act.end.drop_reason)}`, state: r.act.end.result === 'complete' ? 'done' : 'quit' }); addLog(`${personaId(p)} · Act ${r.act.end.result === 'complete' ? '완료' : '중단'}`, r.act.events.at(-1)?.reason || reason(r.act.end.drop_reason)); } }
    }
    play();
  }
  function addLog(title: string, text: string) { const li = document.createElement('li'); li.innerHTML = `<b>${escape(title)}</b><span class="q">${escape(text)}</span>`; el('log').prepend(li); while (el('log').childElementCount > 60) el('log').lastElementChild?.remove(); }
  async function execute() {
    if (running) return;
    if(study.runs?.act){await refreshStoredRun();return;}
    const issue=navigationIssue('run');if(issue){location.hash=`#${issue.view}`;notice(issue.message,true);return;}
    const owner = sessionEpoch, draftId = study.id;
    await probe(); requireSession(owner, draftId);
    if (!study.runs?.act && !study.workflow?.source.local_run && capabilities?.agent_engine !== 'rule' && capabilities?.persona_transmission_allowed === false) throw new Error('실제 페르소나 카드의 외부 전송이 보류되어 있습니다.');
    if (!study.runs?.act && !study.runs?.ask) await prepare();
    requireSession(owner, draftId); if (!serverReady || (!study.runs?.act&&capabilities?.agent_engine!=='rule'&&!capabilities?.llm_ready)) throw new Error('실제 실행 서버와 LLM 키를 준비해 주세요. 상단 연결 상태에서 확인할 수 있습니다.');
    if (!study.serverId || !study.personas.length) throw new Error('실제 페르소나 패널을 먼저 생성해 주세요.');
    const local=study.workflow?.source.local_run;
    if(local&&!study.runs?.act&&!window.confirm(`이번 탐색에서 가상 프로필·화면·행동 기록을 OpenAI ${local.model}에 전송할까요? 추정 비용 $${local.limit}에서 추가 요청을 멈추며 실제 청구액은 달라질 수 있어요.`))return;
    running = true; el<HTMLButtonElement>('startRun').disabled = true; notice('');
    try {
      requireSession(owner,draftId);
      const modes: ('ask' | 'act')[] = ['act'];
      for (const mode of modes) {
        let id = study.runs?.[mode];
        if (id && (await api.getRun(id)).status === 'failed') throw new Error('이 실행은 실패로 종료됐습니다. 저장된 근거를 확인하거나 수정안으로 새 테스트를 만드세요.');
        requireSession(owner, draftId);
        if (!id) { id = (await api.startRun(study.serverId, mode, Boolean(local))).id; requireSession(owner, draftId); study.status='running'; study.runs = { ...study.runs, [mode]: id }; if (mode === 'act') study.runStartedAt = new Date().toISOString(); persist(); lockInputs(); }
        while (true) {
          const [status, report] = await Promise.all([api.getRun(id), api.getRunReport(id)]);
          requireSession(owner, draftId);
          await refreshEvidence();requireSession(owner,draftId);
          recordRunStatus(study,id,status);
          ingest(report.results, id); el(mode === 'ask' ? 'askTag' : 'actTag').textContent = mode==='act'&&status.status!=='done'&&status.progress>=1?'UX 분석과 리포트 정리 중…':`탐색 ${Math.round(status.progress * study.personas.length)}/${study.personas.length}`;
          el('runBar').setAttribute('aria-valuenow', String(Math.round(status.progress * 100))); (el('runBar').firstElementChild as HTMLElement).style.transform = `scaleX(${status.progress})`;
          if (status.status === 'failed') {const detail=capabilities?.workflow_ready?await api.getRunControl(id):null;throw new Error(detail?.error||'실행을 완료하지 못했습니다. 저장된 기록을 확인하세요.');}
          if (status.status === 'done') break;
          await new Promise(resolve => setTimeout(resolve, 1800));
        }
      }
      const report = await currentReport(); requireSession(owner, draftId); study.results = report.results; study.runMeta = report.meta ?? null; study.heuristic = report.heuristic ?? null; study.prescriptions = report.prescriptions ?? []; study.status = 'done'; if (study.serverId) serverDetail.delete(study.serverId); persist(); renderReport(); notice('실행 기록이 서버에 저장되었습니다. 보고서에서 확인하세요.');if(capabilities?.workflow_ready)await loadRevisions();
    } catch (error) { if (sameSession(owner, draftId)) { if(!study.runs?.act)study.status='ready';else if(study.status==='running')runRefreshPaused=true;persist(); } throw error; }
    finally { if (sameSession(owner, draftId)) { running = false; renderStudioContext(); lockInputs(); } }
  }
  async function refreshStoredRun(){
    if(recording)return;
    const owner=sessionEpoch,draftId=study.id,run=study.runs?.act,request=++runRefresh;
    if(!run||running)return;
    runRefreshPaused=false;
    el<HTMLButtonElement>('startRun').disabled=true;el('startRun').textContent='상태 확인 중…';
    try{
      const [status,report]=await Promise.all([api.getRun(run),api.getRunReport(run)]);
      requireSession(owner,draftId);if(request!==runRefresh)return;
      if(!['pending','running','done','failed'].includes(status.status))throw new Error('실행 상태를 확인하지 못했습니다. 다시 새로고침해 주세요.');
      recordRunStatus(study,run,status);study.results=report.results;study.runMeta=report.meta??null;study.heuristic=report.heuristic??null;study.prescriptions=report.prescriptions??[];
      let evidenceWarning='';try{await refreshEvidence();}catch{requireSession(owner,draftId);evidenceWarning='일부 화면 이미지를 불러오지 못했어요. 저장된 종료 기록과 리포트는 확인할 수 있습니다.';}requireSession(owner,draftId);if(request!==runRefresh)return;
      persist();renderRoster();renderReport();renderOverview();
      const destination=returnAfterRunCheck;if(destination&&destination.id===study.id&&destination.run===run&&destination.owner===sessionEpoch){returnAfterRunCheck=undefined;if(location.hash==='#run'&&!navigationIssue(destination.view)){location.hash='#'+destination.view;route();}}
      const progress=Math.max(0,Math.min(1,status.progress||0));el('runBar').setAttribute('aria-valuenow',String(Math.round(progress*100)));(el('runBar').firstElementChild as HTMLElement).style.transform=`scaleX(${progress})`;
      el('actTag').textContent=study.status==='running'?progress>=1?'UX 분석과 리포트 정리 중…':`탐색 ${Math.round(progress*study.personas.length)}/${study.personas.length}`:study.status==='failed'?'실행 종료 · 확인 필요':'탐색 완료';
      if(evidenceWarning)notice(evidenceWarning,true);
      if(study.status==='failed'&&capabilities?.workflow_ready){try{const control=await api.getRunControl(run);requireSession(owner,draftId);if(request!==runRefresh)return;notice(control.error||'실행을 완료하지 못했습니다. 저장된 기록을 확인하거나 수정 회차를 만들어 주세요.',true);}catch{requireSession(owner,draftId);notice('실행은 중단됐어요. 상세 오류 설명을 불러오지 못했지만 저장된 부분 기록은 확인할 수 있습니다.',true);}}
    }catch(error){if(sameSession(owner,draftId)&&request===runRefresh){runRefreshPaused=true;delete study.execution;notice(message(error),true);}}
    finally{if(sameSession(owner,draftId)&&request===runRefresh){lockInputs();renderStudioContext();}}
  }
  function currentReport() { const owner=sessionEpoch,draftId=study.id;return (study.runs?.act ? api.getRunReport(study.runs.act) : api.getReport(study.serverId!)).then(report=>{requireSession(owner,draftId);study.reportSource=report.source==='local-demo'?'local-demo':undefined;if(!study.reportSource&&!report.meta?.review){const m=withSampleMock(study,report.results);if(m.mocked){study.reportSource='ui-mock';return {...report,results:m.results};}}return report;}); }
  function lockInputs() { const locked = Boolean(study.runs?.ask || study.runs?.act); document.querySelectorAll<HTMLInputElement>('#v-product input,#v-product textarea,#v-product button:not([data-source-zoom]):not([data-recognition-tab]):not([data-recognition-page]):not([data-recognition-open]):not([data-recognition-state]):not([data-exploration-show]):not([data-exploration-action]),#v-proto input,#v-proto textarea,#v-proto select,#screenEditor button:not([data-edit-screen]),#screenJson,#v-panel select,#workflowScope input,#workflowScope textarea').forEach(i => { i.disabled = locked || Boolean(sourceCheck.phase==='loading'&&i.closest('#v-product')); }); if(sampleContext)sampleButton.disabled=false; el<HTMLButtonElement>('samplePanel').disabled = locked; el<HTMLButtonElement>('applyScreens').disabled = locked; renderTransmissionState(); renderFigmaConnection(); }
  function replayReport() {
    if (!study.results.some(r=>r.act)) { notice('재생할 기록이 없습니다.',true); return; }
    if(browserSource(study)){liveStage.replay();location.hash='#run';return;}
    clearPlayback(); visualPaused=false; el('pauseBtn').textContent='화면 일시정지'; location.hash='#run'; ingest(study.results,study.runs?.act||0);
  }
  function renderStudioContext() {
    renderWorkflowContext();
    const title=studyTitle(study);
    el('studioTestName').textContent=title;el('studioContextName').textContent=title+((study.testTitle??study.workflow?.scope.test_title)?` · ${study.testTitle??study.workflow?.scope.test_title}`:'')+((study.workflow?.revision||1)>1?` · ${study.workflow!.revision}차`:'')+((study.roundNote??study.workflow?.scope.round_note)?` · ${study.roundNote??study.workflow?.scope.round_note}`:'');
    el('studioSaveState').hidden=!recording&&!draftStorageFailed;
    el('studioSaveState').textContent=recording?(location.hash==='#interview'?'샘플 · 기록 기반 인터뷰':'마켓로그 샘플 · 읽기 전용'):draftStorageFailed?'이 탭에서만 유지 중':study.runs?.act?'실행 기록 보관 중':study.serverId?'자동 저장됨':'임시 저장';
    el('studioReadonly').hidden=!!recording||!['product','source-review','proto',...panelViews].includes(location.hash.slice(1))||!hasExecution();
    renderRunPreparation();
  }
  function renderRunPreparation(){
    const workflow=study.workflow,source=workflow?.source,scope=workflow?.scope;
    const audience=scope?.audience;
    const connected=study.screens.length>0;
    const reviewed=connected&&!explorationBlock(study);
    const web=browserSource(study),site=siteMode(study);
    const screenCount=source?.site_map?.mode==='snapshot'
      ?snapshotGroups(source.site_map).length
      :source?.preflight?.states.length||source?.site_map?.pages.filter(page=>page.state==='loaded').length||study.screens.length;
    const filters=audience?.filters;
    const minimum=filters?.age_min,maximum=filters?.age_max;
    const age=minimum!=null&&maximum!=null?`${minimum}~${maximum}세`
      :minimum!=null?`${minimum}세 이상`:maximum!=null?`${maximum}세 이하`:'';
    const tracked=new Set(source?.site_map?.feature_review?.selected);
    const notes=recording?[]:(scope?.priorities||[]).filter(name=>!tracked.has(name));
    const priorities=notes.length;
    const scopeDetails=[
      web&&!site?scope?.scenario:'',
      priorities?`중점 관찰 ${priorities}개`:'',
      source?.test_photo?'테스트 사진 준비됨':'',
      scope?.test_location?'가상 위치 사용':'',
    ].filter(Boolean).join(' · ');
    const checks=[
      {label:'화면 연결',ok:connected,value:connected?study.product.name||source?.title||'화면 연결됨':'화면 연결 필요',detail:web&&connected?productKindLabel(study)+(source?.inspection?.authenticated?' · 로그인 전부터 시작':''):'',href:'product'},
      {label:'기능 확인',ok:reviewed,value:reviewed?(source?.site_map?.feature_review?`선택한 기능 ${source.site_map.feature_review.selected.length}개`:`화면 ${screenCount}개 확인`):'기능 확인 필요',detail:'',href:'source-review'},
      {label:'대상 사용자',ok:Boolean(audience?.description),value:audience?.description||'대상 사용자 설명 없음',detail:audience?.context,href:'panel'},
      {label:'참여 구성',ok:Boolean(study.personas.length),value:`페르소나 ${study.personas.length}명`,detail:[age,...(filters?.jobs||[])].filter(Boolean).join(' · '),href:'personas'},
      {label:'탐색 설정',ok:panelScopeReady(),value:web?(site?'전반 탐색':'특정 목표 탐색'):study.task||'확인할 흐름 설정 필요',detail:scopeDetails,href:'scope'},
    ];
    const executed=hasExecution();
    const review=source?.site_map?.feature_review;
    const groups=new Map<string,string[]>();
    for(const item of review?.items||[]){
      if(!review?.selected.includes(item.name))continue;
      const category=item.category||'기능';
      if(!groups.has(category))groups.set(category,[]);
      groups.get(category)!.push(item.name);
    }
    const features=Array.from(groups,([category,names])=>`<div class="confirm-category">
      <b>${escape(category)} <small>${names.length}</small></b>
      <ul>${names.map(name=>`<li>${escape(name)}</li>`).join('')}</ul></div>`).join('');
    const image=source?.entry_preview||source?.preview||study.screens[0]?.image;
    const portraits=study.personas.slice(0,12).map(p=>portraitMarkup(displayAttributes(p.attributes),'confirm-portrait')).join('');
    const extra:Record<string,string>={
      product:image?`<img class="confirm-preview" src="${escape(image)}" alt="시작 화면">`:'',
      'source-review':(recording?`<p>나중에 수집한 기능 목록이에요. 리포트는 최초 실행에서 추적한 ${study.runMeta?.review?.feature_checks?.length||0}개 기능을 기준으로 해요.</p>`:'')+features,
      personas:`<div class="confirm-people">${portraits}</div>`,
      scope:[scope?.goal_text,recording?'':scope?.focus,...notes].filter(Boolean).map(v=>`<p>${escape(v)}</p>`).join('')
    };
    const rows=checks.map(({label,ok,value,detail,href})=>`
      <a href="#${href}" data-confirm="${href}" class="${ok?'is-ready':''}">
        <span>${label}</span>
        <div><strong>${escape(value)}</strong>${detail?`<p>${escape(detail)}</p>`:''}</div>
        <small>${executed?'설정 보기':ok?'수정':'설정하기'} ↗</small>
        ${extra[href]||''}
      </a>`).join('');

    const turns=scope?.max_turns;
    const replay=hasActRecords()?'<button type="button" class="btn sm" data-replay-records>저장된 기록 재생 ▷</button>':'';
    el('runPreparation').innerHTML=`<div class="studio-run-checks">${rows}</div>
      ${replay?`<div class="studio-run-meta">${turns?`<span>페르소나당 최대 ${turns}회 행동</span>`:''}${replay}</div>`:''}`;
  }
  function renderReport() {
    if (reportView) reportView.update(study);
    else reportView=mountReport(el('liveReport'),study,{independentInterview:true,compact:true,
      onTabChange:tab=>{
        if(recording&&['overview','issues','screens','records'].includes(tab))recording.save({tab:tab as 'overview'|'issues'|'screens'|'records'});
        const next=tab==='interview'?'#interview':'#report';if(location.hash!==next)location.hash=next;},
      ...(recording?recording.report:{
      canUseLlm:()=>capabilities?.persona_transmission_allowed===true&&capabilities?.interview_llm_ready===true&&study.reportSource!=='local-demo'&&study.reportSource!=='ui-mock',
      loadInterview:async id=>{const owner=sessionEpoch,draftId=study.id,run=study.runs?.act;if(!run||study.reportSource==='ui-mock')return [];const response=await api.getInterview(run,id);requireSession(owner,draftId);return response;},
      askInterview:async(id,question,mode='records')=>{if(study.reportSource==='ui-mock')return {question,answer:recordAnswer(study,id,question),mode:'records' as const};const owner=sessionEpoch,draftId=study.id,run=study.runs?.act;if(!run)throw new Error('탐색 기록을 먼저 저장해 주세요.');if(mode==='llm'&&(capabilities?.persona_transmission_allowed!==true||!capabilities?.interview_llm_ready))throw new Error('이 실행은 새 AI 답변 전송이 허용되지 않았습니다.');const answer=await api.askInterview(run,id,question,mode);requireSession(owner,draftId);return answer;},
      }),
    });
  }
  let shownView = '';
  function setStudioSidebar(open: boolean) {
    root.classList.toggle('studio-sidebar-open', open);
    el('studioSidebar').hidden = !open;
    root.querySelector<HTMLElement>('.studio-sidebar-backdrop')!.hidden = !open;
    root.querySelector<HTMLElement>('[data-studio-sidebar-toggle]')!.setAttribute('aria-expanded', String(open));
    if (open) el('studioSidebar').querySelector<HTMLElement>('[data-studio-sidebar-close]')?.focus();
  }
  // The active draft stays in its own storage slot. Recording IDs belong only
  // to the archive and must never become live run or study API identifiers.
  type ConnectionDraft={url:string;figma:string;tab:'web'|'figma'};
  let sampleContext:{id:number;previous:Study;form:ConnectionDraft;detach:()=>void}|undefined;
  const sampleViews=['product','source-review','panel','personas','scope','review','run','report','interview'];
  const sampleButton=el<HTMLButtonElement>('connectSample');
  const sampleLabel=sampleButton.innerHTML;
  function leaveSample(sync=true){
    if(!sampleContext)return;
    const {form}=sampleContext;
    if(window.history.state?.sampleProject)window.history.replaceState(null,'',location.href);
    sampleContext.detach();
    study=sampleContext.previous;
    sampleContext=undefined;
    recording=undefined;
    reportView?.dispose();reportView=undefined;
    liveStage.pause();
    root.classList.remove('studio-recording');
    sampleButton.innerHTML=sampleLabel;
    if(sync){
      clearPlayback();syncInputs();
      input('sourceUrl').value=form.url;
      input('sourceFigmaUrl').value=form.figma;
      switchSource(form.tab);
      lockInputs();
    }
  }
  async function openSample(existing?:api.StudyListEntry,view='report'){
    if(!user||running||sourceCheck.phase==='loading')return;
    const owner=sessionEpoch, accountId=user.id, previous=sampleContext?.previous??study, start=location.hash;
    const registering=!existing;
    sampleButton.disabled=true;
    try{
      const {loadMarketLogSample}=await import('./MarketLogSample');
      requireSession(owner);
      const next=await loadMarketLogSample(String(accountId));
      requireSession(owner);
      if(location.hash!==start)return;
      const registered=existing??await api.registerMarketLog();
      const entry=serverStudies.find(s=>s.id===registered.id&&s.saved_sample==='marketlog')??registered;
      requireSession(owner);
      if(!entry.id||entry.saved_sample!=='marketlog')throw new Error('마켓로그 샘플을 등록하지 못했어요.');
      serverStudies=[...serverStudies.filter(s=>s.id!==entry.id),entry];
      if(location.hash!==start){renderWorkspace();return;}
      sampleContext?.detach();
      const form:ConnectionDraft=sampleContext?.form??{
        url:input('sourceUrl').value,figma:input('sourceFigmaUrl').value,
        tab:root.querySelector('[data-source-tab="figma"][aria-pressed="true"]')?'figma':'web',
      };
      sampleContext={id:entry.id,previous,form,detach:next.bindReport(root)};
      reportView?.dispose();reportView=undefined;
      recording=next;
      study=next.study;
      study.productId=entry.product_id;study.testTitle=entry.test_title;
      study.product.name=entry.workspace?.display_name||entry.name;
      study.product.description='전통시장 상인이 점포를 등록하고 상품을 판매하는 모바일 웹이에요.';
      revisions=[];clearPlayback();
      root.classList.add('studio-recording');
      sampleButton.querySelector('small')!.textContent='내 프로젝트에 1회차로 등록됐어요.';
      sampleButton.querySelector('b')!.textContent='원래 화면으로 돌아가기';
      syncInputs();
      const destination=registering?'product':view;
      if(location.hash==='#'+destination)route();
      else location.hash='#'+destination;
    }finally{sampleButton.disabled=false;}
  }
  function route() {
    if(sampleContext&&!sampleViews.includes(location.hash.slice(1).split('/')[0]))leaveSample();
    recording?.route();
    if(sampleContext&&user)window.history.replaceState({...window.history.state,sampleProject:sampleContext.id,sampleOwner:user.id},'');
    closeAccountMenus();
    const key = location.hash.slice(1) || 'landing';
    const landingAnchor = LANDING_ANCHORS.includes(key);
    let view = recording&&key==='review'?'run':landingAnchor ? 'landing' : key === 'register' ? 'login' : panelViews.includes(key)?key:el('root').querySelector(`#v-${CSS.escape(key)}`) ? key : 'landing';
    if ((steps.includes(view) || view === 'workspace') && !authChecked) view = 'auth-loading';
    else if ((steps.includes(view) || view === 'workspace') && !user && !recording) view = 'login';
    // 설정 중에 잠긴 탭(실행·리포트 등)을 누르면 비어 있는 단계로 끌고 가지 않고, 지금 단계에 머물며 먼저 할 일만 알려 준다
    const stay=shownView&&setupViews.includes(shownView)&&steps.includes(view)&&shownView!==view?shownView:'';
    const stepName=(v:string)=>({product:'화면 연결','source-review':'기능 확인',panel:'대상 사용자',personas:'참여 구성',scope:'탐색 설정'} as Record<string,string>)[v]||'';
    if(user&&resultViews.includes(view)&&!hasExecution()){
      const go=resumeSetup(study);
      if(stay){notice(go==='run'?'아직 열 수 없어요. 탐색을 실행하고 나면 열려요.':go===stay?'아직 열 수 없어요. 지금 단계를 먼저 마쳐 주세요.':`아직 열 수 없어요. 먼저 ‘${stepName(go)||'설정'}’ 단계를 마쳐 주세요.`,true);view=stay;}else view=go;
      window.history.replaceState(null,'',`#${view}`);
    }
    const blocked=user?(setupViews.includes(view)?sourceGate(view):navigationIssue(view)):null;
    if(blocked){
      if(resultViews.includes(view)&&executionState(study).phase==='checking'&&study.runs?.act)returnAfterRunCheck={view,id:study.id,run:study.runs.act,owner:sessionEpoch};
      if(stay&&setupViews.includes(view)&&blocked.view!==stay&&blocked.view!==view){notice(`아직 열 수 없어요. ${stepName(blocked.view)?`‘${stepName(blocked.view)}’ 단계: `:''}${blocked.message}`,true);view=stay;window.history.replaceState(null,'',`#${view}`);blocked.focus=undefined;}
      else{view=blocked.view;window.history.replaceState(null,'',`#${view}`);notice(blocked.message,true);}
    }
    if (!steps.includes(view) || !steps.includes(shownView)) setStudioSidebar(false);
    shownView=view;
    // 화면마다 탭 제목이 같으면 여러 탭을 열었을 때 구분이 안 된다
    { const names:Record<string,string>={workspace:'워크스페이스',product:'화면 연결','source-review':'기능 확인',panel:'대상 사용자',personas:'참여 구성',scope:'탐색 설정',run:'실행',report:'리포트',interview:'1대1 인터뷰',compare:'회차 비교',login:'로그인',sample:'샘플 결과',demo:'체험'};
      if(names[view])document.title=`${names[view]} · Persona Studio`;else if(view==='landing')document.title='Persona Studio — 화면은 같아도, 경험은 다르니까'; }
    if(returnAfterRunCheck&&!['run',returnAfterRunCheck.view].includes(view))returnAfterRunCheck=undefined;
    if (view === 'login') { if (user) { location.hash = '#workspace'; return; } setAuthMode(authBusy?authMode:key === 'register' ? 'register' : 'login'); }
    if (view !== 'workspace') workspaceSidebar.close();
    document.querySelectorAll<HTMLElement>('.view').forEach(v => v.classList.toggle('on', v.id === `v-${panelViews.includes(view)?'panel':view}`)); el('apphead').hidden = !steps.includes(view);el('studioContext').hidden=!steps.includes(view);root.classList.toggle('studio-active',steps.includes(view));renderStudioContext();
    el('liveNotice').hidden = !(steps.includes(view)||view==='workspace') || !el('liveNotice').textContent;
    if(view!=='workspace')el('workspaceToast').hidden=true;
    rememberSetup(view);
    if (view === 'workspace') { renderWorkspace(); void probe(); }
    if(view==='product')void loadCarry();
    if(view==='overview'){renderOverview();void loadRevisions();}
    if(view==='compare'){void loadComparison();}
    if(view==='source-review'){renderSourceDetails();el('sourceReviewTitle').focus({preventScroll:true});}
    if(panelViews.includes(view)){audienceBuilder.sync();el('workflowScope').innerHTML=scopeMarkup(study);renderScopeTestPhoto();
      if(recording)el('workflowScope').querySelectorAll<HTMLInputElement>('input,textarea,select,button').forEach(control=>control.disabled=true);
      renderPanelNavigation();void loadCarry();}
    renderWorkflowContext();
    if(recording&&view==='run')renderRunControls();
    if (view === 'run'&&recording&&key!=='review')renderBrowserEvidence(recording.state.evidence);
    else if(recording)liveStage.pause();
    if (view === 'run') {drawRotor(rotorPosition); play(); if (!running && !visualQueue.length && !playTimer) el('think').textContent = study.results.some(r=>r.act) ? '저장된 기록 재생을 누르면 탐색 경로를 다시 볼 수 있습니다.' : '페르소나를 선택하고 실행하면 탐색 경로가 여기에 나타납니다.'; }
    if (view === 'report'||view === 'interview') { const target=view==='interview'?el('interviewReportSlot'):el('v-report').querySelector<HTMLElement>('.rv-live-page')!;target.append(el('liveReport'));renderReport();
      if(recording && view==='report'){
        reportView?.showTab(recording.state.tab||'overview');
        recording.restoreReport(el('liveReport'));
      }else if(recording && view==='interview'){
        const selected=pendingInterviewPersona||recording.state.interview||study.results[0].id;
        pendingInterviewPersona=0;
        reportView?.selectPersona(selected,'interview');
      }else if(view==='interview'){reportView?.showTab('interview');if(pendingInterviewPersona){reportView?.selectPersona(pendingInterviewPersona,'interview');pendingInterviewPersona=0;}}else if(el('liveReport').querySelector('[data-report-tab="interview"]'))reportView?.showTab('records'); if (study.serverId && !running) { const owner = sessionEpoch, draftId = study.id; void currentReport().then(r => { if (!sameSession(owner, draftId)) return; study.results = r.results; persist(); renderReport(); }).catch(error => { if (sameSession(owner, draftId)) notice(message(error), true); }); } }
    lockInputs();
    if(blocked?.focus){const target=document.getElementById(blocked.focus);target?.focus({preventScroll:true});target?.scrollIntoView({block:'center'});}
    if (landingAnchor) el(key).scrollIntoView({ behavior: media.matches ? 'auto' : 'smooth', block: 'start' }); else if(!blocked?.focus)window.scrollTo(0,0);
  }
  root.addEventListener('input', event => { if ((event.target as HTMLElement).closest('#v-product,#task,#workflowScope')) { readInputs(); } });
  function openWorkspaceTab(tab: string) {
    if (tab === 'cal' && getWorkspaceTab() !== 'cal') {
      calendarRequest++;
      calendarRounds.clear();
    }
    setWorkspaceTab(tab);
    renderWorkspace();
  }
  const pickWorkspace = (event: Event) => {
    const target = event.target as HTMLElement;
    const key = event.type === 'keydown' ? (event as KeyboardEvent).key : undefined;
    const tabButton = target.closest<HTMLElement>('[data-ws-tab]');
    if (key && tabButton && ['ArrowRight','ArrowLeft','Home','End'].includes(key)) {
      const tabs = [...(tabButton.parentElement?.querySelectorAll<HTMLElement>('[data-ws-tab]') || [])];
      const at = tabs.indexOf(tabButton);
      const next = tabs[key==='Home'?0:key==='End'?tabs.length-1:(at + (key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      if (next?.dataset.wsTab) {
        event.preventDefault();
        openWorkspaceTab(next.dataset.wsTab);
        root.querySelector<HTMLElement>(`[data-ws-tab="${next.dataset.wsTab}"]`)?.focus();
      }
      return;
    }
    if (key && (key !== 'Enter' && key !== ' ' || target.closest('button,a,input,select'))) return;
    if (tabButton?.dataset.wsTab) { openWorkspaceTab(tabButton.dataset.wsTab); return; }
    if (target.closest('[data-ws-only]')) { toggleWorkspaceFinished(); renderWorkspace(); return; }
    const cal = target.closest<HTMLElement>('[data-ws-cal]');
    if (cal) { if (cal.dataset.wsCal === 'today') calendarToday(); else shiftCalendar(cal.dataset.wsCal === 'next' ? 1 : -1); renderWorkspace(); return; }
    if (target.closest('.wm-menu,button,a,input,select')) return;
    const item = target.closest<HTMLElement>('[data-ws-select]'); if (!item?.dataset.wsSelect) return;
    if (key) event.preventDefault();
    selectWorkspace(item.dataset.wsSelect); workspaceScreen='testing'; setWorkspaceTab('overview'); workspaceSidebar.show('tests'); renderWorkspace();
    const backdrop = root.querySelector<HTMLElement>('.ws-sidebar-backdrop'); if (backdrop && !backdrop.hidden) backdrop.click();
    root.querySelector<HTMLElement>(`[data-ws-select="${CSS.escape(item.dataset.wsSelect)}"]`)?.focus();
  };
  for (const id of ['workspaceTestsPanel', 'workspaceSideList']) { el(id).addEventListener('click', pickWorkspace); el(id).addEventListener('keydown', pickWorkspace); }
  root.querySelector<HTMLElement>('[data-ws-home]')?.addEventListener('click', () => { workspaceScreen = 'home'; workspaceView = 'active'; input('workspaceSearch').value = ''; setWorkspaceTab('overview'); workspaceSidebar.show('tests'); renderWorkspace(); });
  root.querySelector<HTMLElement>('[data-studio-sidebar-toggle]')?.addEventListener('click', () => setStudioSidebar(true));
  root.querySelectorAll<HTMLElement>('[data-studio-sidebar-close]').forEach(button => button.addEventListener('click', () => { setStudioSidebar(false); root.querySelector<HTMLElement>('[data-studio-sidebar-toggle]')?.focus(); }));
  root.querySelectorAll<HTMLElement>('[data-studio-nav]').forEach(button => button.addEventListener('click', () => {
    const selectors: Record<string, string> = {home:'[data-ws-home]', library:'[data-ws-page="library"]', list:'[data-ws-list]', testing:'[data-ws-testing]', trash:'[data-ws-trash]', history:'[data-ws-page="history"]'};
    const selector = selectors[button.dataset.studioNav || ''];
    if (selector) root.querySelector<HTMLElement>(selector)?.click();
    setStudioSidebar(false);
    location.hash = '#workspace';
  }));
  root.addEventListener('keydown', event => { if (event.key === 'Escape' && !el('studioSidebar').hidden) { setStudioSidebar(false); root.querySelector<HTMLElement>('[data-studio-sidebar-toggle]')?.focus(); } });
  root.querySelector<HTMLElement>('[data-ws-testing]')?.addEventListener('click', () => { workspaceScreen = 'testing'; workspaceView = 'active'; input('workspaceSearch').value = ''; setWorkspaceTab('overview'); workspaceSidebar.show('tests'); renderWorkspace(); });
  el('workspaceHome').addEventListener('click', event => {
    const target=(event.target as HTMLElement).closest<HTMLElement>('[data-home-nav], [data-home-project]'); if (!target) return;
    if(target.dataset.homeProject){selectWorkspace(target.dataset.homeProject);workspaceScreen='testing';workspaceView='active';input('workspaceSearch').value='';setWorkspaceTab('overview');renderWorkspace();return;}
    const selector:Record<string,string>={projects:'[data-ws-list]',personas:'[data-ws-page="library"]'};
    const next=selector[target.dataset.homeNav||''];if(next)root.querySelector<HTMLElement>(next)?.click();
  });
  root.querySelector<HTMLElement>('[data-ws-list]')?.addEventListener('click', () => { workspaceScreen = 'list'; workspaceView = 'active'; input('workspaceListView').value = 'active'; input('workspaceSearch').value = ''; input('workspaceListSearch').value = ''; workspaceSidebar.show('tests'); renderWorkspace(); });
  root.querySelector<HTMLElement>('[data-ws-trash]')?.addEventListener('click', () => { workspaceScreen = 'trash'; workspaceView = 'trash'; input('workspaceSearch').value = ''; input('workspaceListSearch').value = ''; workspaceSidebar.show('tests'); renderWorkspace(); });
  input('workspaceListSearch').addEventListener('input', () => { input('workspaceSearch').value = input('workspaceListSearch').value; renderWorkspace(); });
  input('workspaceListView').addEventListener('change', () => { workspaceView = input('workspaceListView').value; renderWorkspace(); });
  el('workspaceListRows').addEventListener('click', event => { const button = (event.target as HTMLElement).closest<HTMLElement>('[data-ws-list-open]'); if (!button?.dataset.wsListOpen) return; selectWorkspace(button.dataset.wsListOpen); workspaceScreen = 'testing'; input('workspaceSearch').value = ''; setWorkspaceTab('overview'); renderWorkspace(); });
  el('workspaceSearch').addEventListener('input', renderWorkspace);
  el('workspaceSort').addEventListener('change', renderWorkspace);
  el('workspaceFilter').addEventListener('change',renderWorkspace);
  root.addEventListener('click',event=>{const b=(event.target as HTMLElement).closest<HTMLElement>('button');if(!b)return;if(b.dataset.wmView){workspaceView=b.dataset.wmView;input('workspaceFilter').value='all';input('workspaceSearch').value='';renderWorkspace();}if(b.hasAttribute('data-wm-reset')){input('workspaceFilter').value='all';input('workspaceSearch').value='';renderWorkspace();input('workspaceSearch').focus();}if(b.hasAttribute('data-wm-refresh'))void probe();});
  function closeAccountMenus() { root.querySelectorAll<HTMLDetailsElement>('.c10-account,.studio-account').forEach(account=>{account.open=false;}); }
  function workspaceKeys(event: KeyboardEvent) {
    const account=root.querySelector<HTMLDetailsElement>('.c10-account[open],.studio-account[open]');
    if(event.key==='Escape'&&account){account.open=false;account.querySelector('summary')?.focus();return;}
    if(location.hash!=='#workspace'||!user)return;
    if(event.ctrlKey||event.metaKey||event.altKey||event.isComposing||event.repeat||document.querySelector('dialog[open]')||(event.target as HTMLElement)?.closest('input,textarea,select,button,a,summary,[contenteditable]'))return;
    if(el<HTMLDialogElement>('workspaceManageDialog').open)return;
    if(event.key==='/'){event.preventDefault();input('workspaceSearch').focus();}
    if(event.key.toLowerCase()==='n'){event.preventDefault();openNewTestDialog();}
  }
  function closeWorkspaceAccount(event: MouseEvent) {
    const target=event.target as HTMLElement;
    root.querySelectorAll<HTMLDetailsElement>('.c10-account,.studio-account').forEach(account=>{
      if(!account.contains(target)||target.closest('.c10-account-menu button,.c10-account-menu a,.studio-account-menu button,.studio-account-menu a'))account.open=false;
    });
  }
  root.addEventListener('click',closeWorkspaceAccount);document.addEventListener('keydown',workspaceKeys);
  el('authForm').addEventListener('input',event=>{
    const id=(event.target as HTMLElement).id;if(['authEmail','authPassword','authConfirm'].includes(id)){authFieldError(id,'');authError('');}
  });
  for(const id of ['authPassword','authConfirm']){
    const caps=(event:KeyboardEvent)=>{el('authCapsLock').hidden=!event.getModifierState('CapsLock');};
    input(id).addEventListener('keyup',event=>caps(event as KeyboardEvent));input(id).addEventListener('keydown',event=>caps(event as KeyboardEvent));input(id).addEventListener('blur',()=>{el('authCapsLock').hidden=true;});
  }
  el('authForm').addEventListener('submit',event=>{
    event.preventDefault();if(authBusy)return;clearAuthErrors();
    const email=input('authEmail').value.trim(),password=input('authPassword').value;input('authEmail').value=email;
    const errors:[string,string][]=[];
    if(!email||!el<HTMLInputElement>('authEmail').checkValidity())errors.push(['authEmail','올바른 이메일 주소를 입력해 주세요.']);
    if([...password].length<4||[...password].length>128)errors.push(['authPassword','비밀번호는 4자 이상, 128자 이하로 입력해 주세요.']);
    if(authMode==='register'&&(!input('authConfirm').value||password!==input('authConfirm').value))errors.push(['authConfirm','비밀번호를 동일하게 한 번 더 입력해 주세요.']);
    if(errors.length){errors.forEach(([id,text])=>authFieldError(id,text));input(errors[0][0]).focus();return;}
    authBusy=true;const requestId=++restoreCounter;updateAuthBusy();const signup=authMode==='register';
    void (signup?api.register:api.login)(email,password).then(async account=>{
      if(requestId!==restoreCounter||!await restoreUser(account,requestId))return;
      authChecked=true;input('authPassword').value='';input('authConfirm').value='';announceSession();location.hash='#workspace';route();void probe();
    }).catch(error=>{
      if(requestId!==restoreCounter)return;const status=error instanceof api.ApiError?error.status:0;
      authError(status===0?'로그인 서버에 연결하지 못했습니다. 연결을 확인하고 다시 시도해 주세요.':message(error),status===0,signup&&status===409);
    }).finally(()=>{if(requestId===restoreCounter){authBusy=false;updateAuthBusy();}});
  });
  root.addEventListener('change', event => {
    const target = event.target as HTMLElement;
    if(target.closest('#audienceBuilder'))return;
    if(target.id==='scopeTestPhoto'){
      const picker=target as HTMLInputElement;
      const file=picker.files?.[0];
      picker.value='';
      if(file)void task(()=>setScopeTestPhoto(file));
      return;
    }
    if(target.closest('#workflowScope')){readScope();persist();return;}
    if (target.closest('#v-panel')) {
      const before = JSON.stringify([study.count, study.conditions,study.panelSource,study.libraryPanelId]); readInputs();renderLibraryControls();
      if (before !== JSON.stringify([study.count, study.conditions,study.panelSource,study.libraryPanelId]) && !study.runs?.ask && !study.runs?.act) {
        study.personas = []; study.results = []; study.status = 'draft'; persist(); renderPanel(); renderRoster(); renderReport();
        notice('패널 조건이 바뀌었습니다. 새 조건으로 페르소나 패널을 다시 생성해 주세요.');
      }
    } else if (target.closest('#goal')) { readInputs(); renderScreens();renderStudioContext(); }
  });
  root.addEventListener('click', event => {
    const button = (event.target as HTMLElement).closest<HTMLElement>('a,button'); if (!button) return;
    if(button.hasAttribute('data-workspace-home')&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey){event.preventDefault();workspaceSidebar.show('tests');if(location.hash==='#workspace'){renderWorkspace();el('workspace-title').focus({preventScroll:true});}else location.hash='#workspace';return;}
    if(button.closest('#personaPromptDetail')) {
      if(button.hasAttribute('data-prompt-close')) closePersonaPrompt();
      if(button.hasAttribute('data-prompt-copy')) void copyPrompt(el('personaPromptDetail'));
      if(button.hasAttribute('data-prompt-download')) downloadPrompt(el('personaPromptDetail'),study.personas.find(p=>p.id===promptPersonaId)?.attributes.source.persona_id || String(promptPersonaId));
      return;
    }
    if(button.hasAttribute('data-open-guide')){event.preventDefault();el<HTMLDialogElement>('workflowGuide').showModal();return;}
    if(button.hasAttribute('data-close-guide')){el<HTMLDialogElement>('workflowGuide').close();return;}
    if(button.dataset.personaPrompt) {
      if(busy || !user)return;
      const p=study.personas.find(p=>p.id===Number(button.dataset.personaPrompt));if(!p || !study.serverId)return;
      closePersonaPrompt();const owner=sessionEpoch,draftId=study.id,request=++promptRequest;
      promptPersonaId=p.id;button.setAttribute('aria-expanded','true');
      const panel=el('personaPromptDetail');panel.hidden=false;panel.innerHTML=promptPanel(p,'',{loading:true});
      panel.scrollIntoView({behavior:media.matches?'auto':'smooth',block:'nearest'});
      void task(async()=>{
        try {
          const preview=await api.getPersonaPrompt(study.serverId!,p.id);requireSession(owner,draftId);
          if(request!==promptRequest)return;
          if(preview.persona_id!==p.id)throw new Error('요청한 페르소나와 프롬프트가 일치하지 않습니다.');
          panel.innerHTML=promptPanel(p,executionPrompt(preview),{screen:preview.screen_id});
          panel.querySelector<HTMLElement>('h2')?.focus({preventScroll:true});
        } catch(error) {if(sameSession(owner,draftId)&&request===promptRequest)panel.innerHTML=promptPanel(p,'',{error:message(error)});throw error;}
      });
      return;
    }
    if(button.id==='authSwitch'||button.id==='authExistingLogin'){if(authBusy)event.preventDefault();return;}
    if(button.id==='authRetry'){if(authBusy)return;const retry=button as HTMLButtonElement;retry.disabled=true;retry.textContent='연결 확인 중…';void restoreSession().finally(()=>{retry.disabled=false;retry.textContent='연결 다시 확인';});return;}
    if(button.hasAttribute('data-auth-logout')){
      if(authBusy)return;authBusy=true;const requestId=++restoreCounter;
      root.querySelectorAll<HTMLButtonElement>('[data-auth-logout]').forEach(b=>{b.disabled=true;b.textContent='로그아웃 중…';});
      void api.logout().then(()=>{if(requestId!==restoreCounter)return;setUser(null);authChecked=true;announceSession();location.hash='#login';route();})
        .catch(error=>{if(requestId===restoreCounter)notice('로그아웃하지 못했습니다. '+message(error),true);})
        .finally(()=>{if(requestId===restoreCounter){authBusy=false;updateAuthBusy();root.querySelectorAll<HTMLButtonElement>('[data-auth-logout]').forEach(b=>{b.disabled=false;b.textContent='로그아웃';});}});return;
    }
    if (button.dataset.roundDelete || button.dataset.roundDeleteYes || button.hasAttribute('data-round-delete-cancel')) { void roundDeleteAction(button); return; }
    if (button.dataset.roundNote || button.dataset.roundNoteSave || button.hasAttribute('data-round-note-cancel')) { void roundNoteAction(button); return; }
    if (button.hasAttribute('data-create-study')) { openNewTestDialog('new', undefined, { productId: button.dataset.product, forceNew: button.hasAttribute('data-new-product') }); return; }
    if (button.hasAttribute('data-workspace-connection')) { el<HTMLDialogElement>('connectionDetails').showModal(); void probe(); return; }
    { const reviseServer = Number(button.dataset.wsReviseServer) || (button.dataset.wsReviseLocal ? [...workspaceEntries.values()].find(e => e.local === button.dataset.wsReviseLocal)?.server || 0 : 0); if (reviseServer && capabilities?.workflow_ready) { askRevision(undefined, { stayServer: reviseServer, prevNote: workspaceEntries.get(selectedWorkspaceKey())?.note }); return; } }
    if (button.dataset.wsReviseLocal || button.dataset.wsReviseServer) { askRevision(() => openStudy(button.dataset.wsReviseLocal || undefined, button.dataset.wsReviseServer ? Number(button.dataset.wsReviseServer) : undefined)); return; }
    if (button.dataset.openLocal || button.dataset.openServer) { const then = button.dataset.thenHash, thenPersona = Number(button.dataset.thenPersona) || 0; void task(async () => { await openStudy(button.dataset.openLocal, button.dataset.openServer ? Number(button.dataset.openServer) : undefined); if (thenPersona) pendingInterviewPersona = thenPersona; if (then) location.hash = '#' + then; }); return; }
    if (button.id === 'engineStatus') { el<HTMLDialogElement>('connectionDetails').showModal(); void probe(); }
    if (button.id === 'closeConnection') el<HTMLDialogElement>('connectionDetails').close();
    if (button.id === 'retryConnection') void probe();
    if (button.id === 'newConnectedStudy' || button.hasAttribute('data-copy-study')) { askRevision(); return; }
    if (button.id === 'samplePanel') void task(async () => {
      const owner = sessionEpoch, draftId = study.id;
      await probe(); requireSession(owner, draftId); readInputs();
      const fromLibrary = study.panelSource !== 'engine';
      if (!serverReady) throw new Error('실행 서버에 연결할 수 없습니다.');
      if (fromLibrary && !libraryPanels.some(p => p.id === study.libraryPanelId)) throw new Error('보관함 패널을 선택해 주세요.');
      if (!fromLibrary && !capabilities?.persona_ready) throw new Error('페르소나 엔진의 원본 데이터를 먼저 준비해 주세요.');
      const id = await prepare(); el<HTMLButtonElement>('samplePanel').disabled = true;
      try {
        notice(fromLibrary ? '보관함에서 이번 테스트의 패널을 가져오고 있습니다.' : '실제 페르소나 엔진에서 샘플링하고 있습니다.');
        const panel = fromLibrary ? await api.importLibraryPanel(id, study.libraryPanelId!, study.count, study.seed) : await api.generatePanel(id, study);
        requireSession(owner, draftId);
        if (!panel.length || panel.some(p => p.attributes.source?.stub || p.attributes.source?.stand_in)) throw new Error('유효한 원본 패널을 받지 못했습니다.');
        study.personas = panel; study.results = []; study.status = 'ready'; persist(); renderPanel(); renderRoster();
        notice(`${panel.length}명의 페르소나를 이번 테스트에 저장했습니다.`);
      } finally { if (sameSession(owner, draftId)) el<HTMLButtonElement>('samplePanel').disabled = false; }
    });
    if(button.dataset.authToggle){if(authBusy)return;const field=el<HTMLInputElement>(button.dataset.authToggle),show=field.type==='password';field.type=show?'text':'password';button.textContent=show?'숨기기':'보기';button.setAttribute('aria-pressed',String(show));button.setAttribute('aria-label',`${button.dataset.authToggle==='authConfirm'?'확인 비밀번호':'비밀번호'} ${show?'숨기기':'표시'}`);return;}
    if(button.hasAttribute('data-replay-records')){replayReport();return;}
    if(button.hasAttribute('data-create-revision')){askRevision();return;}
    if(button.dataset.carryApply){applyCarry(button.dataset.carryApply);return;}
    if(button.dataset.openRevision){void task(()=>openStudy(undefined,Number(button.dataset.openRevision)));return;}
    if (button.hasAttribute('data-marketlog-preview')) {
      if(sampleContext){
        window.history.replaceState(null,'','#product');
        leaveSample();route();
      }else if(user&&location.hash==='#product')void task(()=>openSample());
      return;
    }
    if(button.id==='cancelRun'){
      const owner=sessionEpoch,id=study.id,run=study.runs?.act;
      if(recording||!user||!run||study.status!=='running'||cancelRequestedRun===run)return;
      cancelRequestedRun=run;
      renderRunControls();
      void api.cancelRun(run).then(()=>{
        if(sameSession(owner,id))notice('취소를 요청했습니다. 진행 중인 행동이 끝나면 기록을 보존하고 멈춥니다.');
      }).catch(error=>{
        if(!sameSession(owner,id))return;
        cancelRequestedRun=0;
        renderRunControls();
        notice(message(error),true);
      });
      return;
    }
    if (button.id === 'startRun') void task(execute);
    if (button.id === 'pauseBtn') { visualPaused = !visualPaused; button.textContent = visualPaused ? '화면 이어보기' : '화면 일시정지'; if (!visualPaused) play(); }
    if (button.id === 'applyScreens') { try { if (study.runs?.ask || study.runs?.act) throw new Error('실행한 테스트의 화면은 변경할 수 없습니다.'); const parsed = JSON.parse(input('screenJson').value); const screens = Array.isArray(parsed) ? parsed : parsed.screens; validateScreens(screens); setManualSource();study.screens = screens; study.results = []; if (!screens.some((s: Screen) => s.id === study.goal)) study.goal = screens.at(-1).id; persist(); syncInputs(); notice(`${screens.length}개 화면의 연결을 적용했습니다.`); } catch(error) { notice(message(error), true); } }
    if (button.dataset.person) el(`result-${button.dataset.person}`).scrollIntoView({ behavior: media.matches ? 'auto' : 'smooth' });
    if (button.dataset.importContext === 'text') { input('pdesc').value = input('plan').value; if (!input('pname').value) input('pname').value = input('plan').value.match(/\[(?:서비스 기획서|서비스 제품 소개|제품 소개)\]\s*(.*)/)?.[1] || ''; if (!input('pfeat').value) input('pfeat').value = input('plan').value.split('\n').filter(l => l.startsWith('- ')).map(l => l.slice(2)).join('\n'); readInputs(); notice('제품 소개를 가져왔습니다. 위의 입력 내용을 확인하고 수정하세요.'); }
    if (button.dataset.importContext === 'file') { const owner=sessionEpoch,draftId=study.id;const file = document.createElement('input'); file.type = 'file'; file.accept = '.txt,.md'; file.onchange = () => { const selected = file.files?.[0]; if (selected && selected.size>2*1024*1024){notice('제품 소개 파일은 2MB 이하로 올려주세요.',true);return;}if (selected) void selected.text().then(text => { if(!sameSession(owner,draftId))return;input('plan').value = text; notice('제품 소개를 불러왔습니다. 내용 가져오기를 누르고 제품 정보를 확인하세요.'); }).catch(error => notice(message(error), true)); }; file.click(); }
    if(button.hasAttribute('data-pick-test-photo')){
      el<HTMLInputElement>('scopeTestPhoto').click();
      return;
    }
    if(button.hasAttribute('data-remove-test-photo')){
      void task(()=>setScopeTestPhoto(null));
      return;
    }
    if(button.hasAttribute('data-figma-import')){
      const link=button.parentElement?.querySelector<HTMLInputElement>('input');
      if(link)void task(()=>importFigmaSource(link));
      return;
    }
    const href = button.getAttribute('href');
    if(button.id==='sourceReviewContinue'&&location.hash==='#source-review'&&features.unsaved()){
      event.preventDefault();
      if(features.busy())return;
      const before=study;
      void task(async()=>{
        await features.saveSelection();
        if(study!==before||location.hash!=='#source-review'||features.unsaved())return;
        const issue=navigationIssue('panel');
        if(issue){notice(issue.message,true);return;}
        await ensureDraft();
        if(study===before&&location.hash==='#source-review'){location.hash='#panel';notice('');}
      });
      return;
    }
    if(href?.startsWith('#')&&button.closest('#workflowProgress')){
      const gate=sourceGate(href.slice(1));
      if(gate){
        event.preventDefault();
        notice(gate.message,true);
        if(gate.focus&&location.hash==='#'+gate.view)document.getElementById(gate.focus)?.focus({preventScroll:true});
      }
      return;
    }
    if(href?.startsWith('#')&&(button.closest('#stepper')||resultViews.includes(href.slice(1)))){const issue=navigationIssue(href.slice(1));if(issue){event.preventDefault();notice(issue.message,true);if(issue.view!==location.hash.slice(1)){location.hash='#'+issue.view;route();}if(issue.focus)el(issue.focus).focus({preventScroll:true});return;}}
    if((href==='#source-review'||href==='#panel')&&['product','proto','source-review'].includes(location.hash.slice(1))&&!hasExecution()){
      event.preventDefault();if(href===location.hash)return;const destination=href==='#source-review'||['product','proto'].includes(location.hash.slice(1))?'source-review':'panel';const issue=navigationIssue(destination);
      if(issue){if(location.hash!=='#'+issue.view){location.hash='#'+issue.view;route();}notice(issue.message,true);if(issue.focus){const field=document.getElementById(issue.focus);field?.focus({preventScroll:true});field?.scrollIntoView({block:'center'});}return;}
      const from=location.hash;void task(async()=>{await ensureDraft();if(location.hash===from){location.hash='#'+destination;notice('');}});return;
    }
    if(href==='#scope'&&location.hash==='#personas'&&!hasExecution()){event.preventDefault();void continuePanel();return;}
    if(href==='#run'&&panelViews.includes(location.hash.slice(1))&&!hasExecution()){event.preventDefault();if(location.hash==='#scope')void continuePanel();else{const issue=navigationIssue('run');location.hash=issue?`#${issue.view}`:'#scope';if(issue)notice(issue.message,true);}return;}
  });

  async function setScopeTestPhoto(file:File|null){
    const owner=sessionEpoch,draftId=study.id,serverId=study.serverId,source=study.workflow?.source;
    if(!serverId||!source?.url||!source.test_photo_allowed||hasExecution()){
      throw new Error('실행 전, 허용된 테스트 웹 주소를 먼저 연결해 주세요.');
    }
    let image:string|null=null;
    if(file){
      if(file.size>2*1024*1024||!['image/jpeg','image/png','image/webp'].includes(file.type)){
        throw new Error('2MB 이하의 JPG, PNG, WebP 사진을 선택해 주세요.');
      }
      image=await new Promise<string>((resolve,reject)=>{
        const reader=new window.FileReader();
        reader.onload=()=>typeof reader.result==='string'?resolve(reader.result):reject(new Error('사진을 읽지 못했어요.'));
        reader.onerror=()=>reject(new Error('사진을 읽지 못했어요.'));
        reader.readAsDataURL(file);
      });
    }
    requireSession(owner,draftId);
    const result=await api.setTestPhoto(serverId,source.url,image);
    requireSession(owner,draftId);
    if(study.workflow?.source.url!==source.url)return;
    study.workflow.source.test_photo=result.test_photo;
    photoPreview=image?{study:draftId,url:source.url,image}:undefined;
    renderScopeTestPhoto();
    persist();
    notice(result.test_photo?'테스트 사진을 준비했어요.':'테스트 사진을 제거했어요.');
  }


  function renderScopeTestPhoto(){
    const thumb=root.querySelector<HTMLImageElement>('.studio-test-image');
    if(thumb){
      const current=photoPreview;
      const src=recording?.testImage||(current&&current.study===study.id&&current.url===study.workflow?.source.url?current.image:'');
      thumb.hidden=!src||!study.workflow?.source.test_photo;
      if(src)thumb.src=src;
      else thumb.removeAttribute('src');
    }
    const photo=study.workflow?.source.test_photo;
    const status=root.querySelector('#scopeTestPhotoStatus');
    const remove=root.querySelector<HTMLElement>('[data-remove-test-photo]');
    const summary=root.querySelector<HTMLElement>('#scopePhotoReady');
    if(status)status.textContent=photo?`${photo.name} · 사진 준비됨`:'';
    if(remove)remove.hidden=!photo;
    if(summary)summary.hidden=!photo;
  }

  function readScope(){
    if(hasExecution())return;
    if(!study.workflow && root.querySelector('#scopeFocus'))study.workflow={study_id:study.serverId||0,root_study_id:study.serverId||0,revision:1,source:{kind:'manual'},scope:defaultScope()};
    if(!study.workflow)return;
    const scope=study.workflow.scope;
    const explorationMode=root.querySelector<HTMLInputElement>('[name="explorationMode"]:checked');
    if(explorationMode){
      scope.exploration=explorationMode.value==='journey'?'journey':'site';
      const general=scope.exploration==='site';
      const follow=root.querySelector<HTMLInputElement>('#verifyAfterExit');
      if(follow){
        el('verificationScope').hidden=!general;
        scope.verify_after_exit=general&&follow.checked;
      }
      el('siteScopeInfo').hidden=!general;
      el('journeyScopeInfo').hidden=general;
      el('journeyScopeFields').hidden=general;
    }
    const locationEnabled=root.querySelector<HTMLInputElement>('#scopeLocationEnabled');
    if(locationEnabled){
      const locationFields=root.querySelector<HTMLElement>('#scopeLocationFields');
      const latitude=root.querySelector<HTMLInputElement>('#scopeLatitude');
      const longitude=root.querySelector<HTMLInputElement>('#scopeLongitude');
      if(locationFields)locationFields.hidden=!locationEnabled.checked;
      scope.test_location=locationEnabled.checked&&latitude?.value&&longitude?.value&&
        latitude.checkValidity()&&longitude.checkValidity()
        ?{latitude:latitude.valueAsNumber,longitude:longitude.valueAsNumber}:null;
    }
    const priorities=document.getElementById('scopePriorities') as HTMLTextAreaElement|null;if(priorities){
      // The API stores chosen features and free-form observations in one array.
      const selected=study.workflow.source.site_map?.feature_review?.selected||[];
      const notes=priorities.value.split('\n').map(v=>v.trim()).filter(Boolean);
      scope.priorities=[...new Set([...selected,...notes])];
    }
    const focus=document.getElementById('scopeFocus') as HTMLTextAreaElement|null;
    if(focus && scope.focus !== focus.value.trim()){
      scope.focus=focus.value.trim();
      scope.mode=scope.focus?'focused':'general';
    }
    const purpose=document.getElementById('scopePurpose') as HTMLInputElement|null;
    if(purpose){
      const goalText=document.getElementById('scopeGoalText') as HTMLInputElement|null;
      const general=siteMode(study);
      if(goalText)scope.goal_text=general?'':goalText.value.trim();
      scope.scenario=general?'':purpose.value.trim();
      study.task=general?'사이트 전반의 화면 이해와 사용 경로 탐색':scope.scenario||'주요 화면을 살펴보세요.';
    }
  }
  function fillProductFromScreens(){
    if(!study.screens.length)return;
    const observed=study.workflow?.source.observed_screen||study.screens[0];
    if(!study.product.name)study.product.name=study.workflow?.source.title||observed.label||'새 테스트';
    // 설명은 사용자가 직접 쓴다. 연결한 페이지에서 긁어온 문구(오류 안내·메뉴 글자 등)를 자동으로 넣지 않는다.
    input('pname').value=study.product.name;input('pdesc').value=study.product.description;
  }
  function renderSourceRecognition(){
    if(sourceCheckKey!==study.id){sourceCheckKey=study.id;sourceCheck={phase:'idle'};sourceScreenId='';recognitionSelection={};}
    el('sourcePreview').innerHTML=sourceRecognitionMarkup(study,sourceCheck,sourceScreenId);
    el('sourcePreview').dataset.viewport=study.workflow?.scope.viewport||'mobile';
    el('resetConnection').hidden=hasExecution()||!!study.screens.length||!!study.workflow?.source.url;
    renderSourceDetails();
    el('sourceRecognition').setAttribute('aria-busy',String(sourceCheck.phase==='loading'));
    const disabled=sourceCheck.phase==='loading'||Boolean(study.runs?.act||study.runs?.ask);
    root.querySelectorAll<HTMLInputElement|HTMLButtonElement>('.wf-source-panel input,.wf-source-panel textarea,.wf-source-panel button').forEach(n=>n.disabled=disabled);
    renderFigmaConnection();
  }
  let captureFrames:SitePage[]=[];
  let captureIndex=0;
  function showCaptureFrame(index:number){
    const page=captureFrames[index];
    if(!page?.image)return;
    captureIndex=index;
    const dialog=el<HTMLDialogElement>('sourceCaptureDialog');
    const image=el<HTMLImageElement>('sourceCaptureImage');
    image.src=page.image;
    image.alt=page.label+' 화면 캡처';
    el('sourceCaptureTitle').textContent=page.label;
    el('captureFrames').hidden=captureFrames.length<2;
    el('capturePosition').textContent=`${index+1} / ${captureFrames.length}`;
    el<HTMLButtonElement>('previousCapture').disabled=index===0;
    el<HTMLButtonElement>('nextCapture').disabled=index===captureFrames.length-1;
    if(!dialog.open)dialog.showModal();
    dialog.scrollTop=0;
  }
  el('sourceCaptureDialog').addEventListener('close',()=>{
    captureFrames=[];
    el<HTMLImageElement>('sourceCaptureImage').removeAttribute('src');
  });
  function renderSourceDetails(){
    const detail=el('sourceDetails');
    if (!study.screens.length && !study.workflow?.source.preview && sourceCheck.phase === 'idle') {
      detail.innerHTML=`<div class="sr-example"><div class="sr-example-head"><div><span class="sr-example-badge">화면 구성 예시</span><h2>연결한 화면을 이렇게 확인해요</h2><p>아직 연결된 화면이 없어 예시를 보여드리고 있어요. 화면을 연결하면 실제 수집 내용으로 바뀝니다.</p></div><a href="#product">화면 연결하기 →</a></div><div class="sr-example-body"><div class="sr-example-preview"><div class="sr-example-browser"><span></span><span></span><span></span><small>마켓로그 · 모바일</small></div><img src="${marketLogStart}" alt="마켓로그 판매자 로그인 화면"></div><div class="sr-example-info"><span>미리보기</span><h3>시작 화면</h3><p>연결한 첫 화면의 모습과 메뉴, 이동할 수 있는 영역을 이곳에서 확인할 수 있어요.</p><div><span>판매자</span><span>로그인</span><span>회원가입</span></div><small>위 내용은 이해를 돕기 위한 예시이며 이 프로젝트에서 수집한 화면이 아닙니다.</small></div></div></div>`;
      detail.hidden=false;detail.setAttribute('aria-busy','false');return;
    }
    const source=study.workflow?.source;
    const map=source?.site_map;
    const job=source?.exploration;
    const awaitingCollection=job?.status==='ready'||
      (job?.status==='done'&&map?.mode==='snapshot'&&snapshotHasPending(map));
    const starting=Boolean(shownView==='source-review'&&location.hash==='#source-review'&&user&&study.serverId&&job&&awaitingCollection&&
       !hasExecution()&&!explorationBusy&&autoStartedSourceJob!==job.id&&!navigationIssue('source-review'));
    if(starting&&job){
      autoStartedSourceJob=job.id;
      void controlExploration('begin').catch(error=>{
        if(study.workflow?.source.exploration?.id===job.id)notice(message(error),true);
      });
    }
    if(features.progress(detail,sourceCheck.phase==='loading',starting||Boolean(explorationBusy&&awaitingCollection)))return;
    if(map?.mode==='snapshot'&&location.hash==='#source-review'&&
       !['running','queued','pausing'].includes(source?.exploration?.status||'')){
      void compareSnapshots(map).then(changed=>{
        if(changed&&study.workflow?.source.site_map===map&&location.hash==='#source-review'&&root.isConnected){
          renderSourceDetails();
        }
      });
    }
    const history=detail.querySelector<HTMLDetailsElement>('.snapshot-actions[open]');
    const leavingProgress=Boolean(detail.querySelector('.fr-loading'));
    const scrollTop=history?.querySelector('ul')?.scrollTop||0;
    if(!features.mount(detail,sourceCheck)){
      detail.innerHTML=sourceDetailsMarkup(study,sourceCheck,sourceScreenId,recognitionSelection);
    }
    detail.hidden=!detail.innerHTML;
    if(leavingProgress)detail.querySelector('.fr-layout')?.classList.add('fr-reveal');
    if(history){
      const current=detail.querySelector<HTMLDetailsElement>('.snapshot-actions');
      if(current){
        current.open=true;
        current.querySelector('ul')!.scrollTop=scrollTop;
      }
    }
    detail.setAttribute('aria-busy',String(sourceCheck.phase==='loading'));
  }
  function selectRecognitionTab(tab:RecognitionTab,scroll=false){
    const issue=navigationIssue('source-review');if(issue){notice(issue.message,true);return;}
    recognitionSelection={...recognitionSelection,tab};if(location.hash!=='#source-review'){location.hash='#source-review';route();}renderSourceDetails();el('sourceDetails').querySelector<HTMLElement>('[data-recognition-tab="'+tab+'"]')?.focus({preventScroll:true});
    if(scroll)el('sourceDetails').scrollIntoView({block:'start',behavior:media.matches?'auto':'smooth'});
  }
  function syncWorkflow(){
    const source=study.workflow?.source;
    const webUrl=source?.kind==='web'?source.url||'':'';
    if(recording){
      input('sourceLoginUser').value='';input('sourceLoginPass').value='';
      sourceCredentialsStudy='';sourceCredentialsUrl='';
      setSourceUrl(webUrl);
    }else if(user&&sourceCredentialsStudy!==study.id){
      if(sourceCredentialsStudy)clearSourceCredentials();
      sourceCredentialsStudy=study.id;
      setSourceUrl(webUrl);
      restoreSourceCredentials(webUrl);
    }else{
      setSourceUrl(webUrl);
    }
    const figmaUrl=source?.kind==='figma'?source.url||'':'';
    input('sourceFigmaUrl').value=figmaUrl;
    input('editorFigmaUrl').value=figmaUrl;
    syncSourceViewport();
    renderSourceRecognition();
    el('workflowScope').innerHTML=scopeMarkup(study);renderScopeTestPhoto();
    const kind=source?.kind;
    switchSource(kind==='figma'||(kind==='manual'&&study.screens.length>0)?'figma':'web');
    renderOverview();renderBrowserEvidence();
  }
  function panelScopeReady(){if((study.workflow?.scope.priorities||[]).length>PRIORITIES_MAX||(study.workflow?.scope.priorities||[]).some(p=>p.length>PRIORITY_MAX_CHARS))return false;return browserSource(study)?(siteMode(study)||Boolean(study.workflow?.scope.goal_url||study.workflow?.scope.goal_text)):Boolean(study.task&&study.goal&&reachable(study.screens,study.goal));}
  function renderPanelNavigation(){
    const state=audienceBuilder.state(),locked=hasExecution();
    const page=panelViews.includes(location.hash.slice(1))?location.hash.slice(1):'panel';
    const pageInfo:Record<string,{title:string;description:string;eyebrow:string;back:string;backLabel:string;next:string}>={
      panel:{title:'누구의 경험을 살펴볼까요?',description:'테스트할 사용자와 사용 상황을 알려주세요.',eyebrow:'03 / YOUR AUDIENCE',back:'source-review',backLabel:'기능 확인',next:'참여 구성'},
      personas:{title:'어떤 페르소나가 참여할까요?',description:'조건을 바꾸고 다시 추천받거나, 한 명씩 교체할 수 있어요.',eyebrow:'04 / BUILD YOUR GROUP',back:'panel',backLabel:'대상 사용자',next:'탐색 설정'},
      scope:{title:'어떻게 탐색할까요?',description:browserSource(study)?'페르소나의 탐색 방식과 테스트 환경을 설정하세요.':'확인할 흐름과 목표 화면을 살펴보세요.',eyebrow:'05 / EXPLORATION SCOPE',back:'personas',backLabel:'참여 구성',next:'최종 확인'},
    };const info=pageInfo[page];
    el('panelPageTitle').textContent=info.title;el('panelPageDescription').textContent=info.description;el('panelPageEyebrow').textContent=info.eyebrow;
    el<HTMLAnchorElement>('panelBackLink').href='#'+info.back;el('panelBackLink').textContent='← 이전 · '+info.backLabel;
    el('audienceBuilder').hidden=page==='scope';audienceBuilder.showPage(page==='personas'?'personas':'people');el('workflowScope').hidden=page!=='scope';
    el('panelActionSelection').textContent=page==='panel'?'3 대상 사용자':page==='personas'?`4 참여 구성 ${state.selected}명`:'5 탐색 설정';
    el('panelActionState').textContent=panelContinuing||state.saving?'설정을 저장하고 있어요.':locked?'실행한 회차의 설정입니다.':page==='panel'?'작성한 설명은 이전 화면으로 이동해도 유지돼요.':page==='personas'?state.loading?'조건과 구성을 확인하고 있어요.':!state.selected?'참여 조건과 인원을 정하고 구성을 추천받으세요.':state.dirty?'선택한 구성을 저장하고 다음으로 이동합니다.':'선택한 페르소나로 탐색 방식을 설정하세요.':!panelScopeReady()?'선택한 탐색 방식과 핵심 확인 항목을 확인해 주세요.':'탐색 범위를 지정하고 실행 화면으로 이동합니다.';
    const button=el<HTMLButtonElement>('panelContinue');button.disabled=panelContinuing||state.saving||(page==='personas'&&state.loading);
    button.textContent=panelContinuing||state.saving?'저장 중…':info.next+' →';renderRunControls();renderCarryOffer();
  }
  /* 수정 회차는 새 앱·웹처럼 비어 있게 시작한다. 이전 회차에 적어 둔 내용은 버튼을 눌러야만 가져온다 */
  let carrySource:{key:string;prev?:{revision:number;scope:WorkflowScope;url?:string}}|undefined;
  const carryKey=()=>`${sessionEpoch}:${study.id}`;
  const scopeHasContent=(s:WorkflowScope)=>Boolean(s.focus||s.scenario||s.goal_url||s.goal_text||s.mode==='focused');
  async function loadCarry(){
    const rev=study.workflow?.revision||1,key=carryKey();
    if(!study.serverId||rev<2||hasExecution()||!capabilities?.workflow_ready){carrySource=undefined;renderCarryOffer();return;}
    if(carrySource?.key===key){renderCarryOffer();return;}
    carrySource={key};
    try{
      const list=await api.getRevisions(study.serverId);
      const prev=[...list].filter(r=>r.revision<rev).sort((a,b)=>b.revision-a.revision)[0];
      if(prev&&carryKey()===key){
        const flow=await api.getWorkflow(prev.study_id,false);
        const tracked=new Set(flow.source?.site_map?.feature_review?.selected);
        let scope={...flow.scope,priorities:(flow.scope.priorities||[]).filter(item=>!tracked.has(item))};
        let url=flow.source?.kind==='web'?flow.source.url:undefined;
        if(isMarketLog(prev.study_id)||flow.source?.saved_sample==='marketlog'){
          const saved=await (await import('./MarketLogSample')).marketLogRecord();
          const original=saved.workflow;
          if(original){
            // Use library IDs resolved on this server, never IDs from the recorded run.
            const audience={...(flow.scope.audience??emptyAudience()),description:original.scope.audience?.description||'',context:original.scope.audience?.context||''};
            scope={...scope,focus:original.scope.focus,audience};
            if(capabilities?.local_tools_enabled&&original.source.url?.startsWith('/rehearsal.html?')){
              url=new URL(original.source.url,'http://localhost:3000').href;
            }
          }
        }
        if(carryKey()===key)carrySource={key,prev:{revision:prev.revision,scope,url}};
      }
    }catch{if(carryKey()===key)carrySource=undefined;}
    renderCarryOffer();
  }
  function renderCarryOffer(){
    const box=document.getElementById('carryOffer');if(!box)return;
    const page=location.hash.slice(1),prev=carrySource?.key===carryKey()?carrySource.prev:undefined;
    const connection=el('carryConnection');
    const reuseAddress=page==='product'&&!!prev?.url&&!hasExecution()&&!study.workflow?.source.url&&!study.screens.length;
    connection.hidden=!reuseAddress;
    sampleButton.closest<HTMLElement>('.wf-sample')!.hidden=reuseAddress;
    if(reuseAddress){
      connection.querySelector('span')!.textContent=prev.revision+'회차 시작 주소';
      const button=connection.querySelector('button')!;
      button.disabled=!!input('sourceUrl').value.trim();
      button.textContent=input('sourceUrl').value===prev.url?'입력 완료':'이전 주소 그대로 입력';
    }
    const reuseLocation=root.querySelector<HTMLButtonElement>('[data-carry-apply="location"]');
    const history=root.querySelector<HTMLElement>('#scopeLocationHistory');
    if(reuseLocation&&history){
      const previous=page==='scope'&&!hasExecution()&&study.workflow?.source.test_location_allowed?prev?.scope.test_location:null;
      const matches=Boolean(previous&&sameLocation(previous,study.workflow?.scope.test_location));
      reuseLocation.hidden=!previous||matches;
      reuseLocation.textContent=prev?`R${prev.revision} 위치 가져오기`:'';
      history.hidden=!matches;
      history.textContent=matches?`R${prev!.revision}과 동일`:'';
    }
    const a=prev?.scope.audience,cur=study.audienceDraft||study.workflow?.scope.audience;
    const current=study.workflow?.scope;
    const selected=new Set(study.workflow?.source.site_map?.feature_review?.selected);
    const notes=current?.priorities?.filter(name=>!selected.has(name));
    const offer=page==='panel'&&(a?.description?.trim()||a?.context?.trim())&&!cur?.description?.trim()&&!cur?.context?.trim()
      ?'대상 사용자와 사용 상황'
      :page==='personas'&&a?.entry_ids?.length&&!cur?.entry_ids?.length&&!study.personas.length
      ?'참여 구성 '+a.entry_ids.length+'명'
      :page==='scope'&&prev&&(scopeHasContent(prev.scope)||prev.scope.priorities?.length)&&!notes?.length&&(!current||!scopeHasContent(current))
      ?'탐색 설정':'';
    box.hidden=!offer||!prev||hasExecution();
    box.innerHTML=box.hidden?'':`<span>${prev!.revision}회차 · ${offer}</span><button type="button" class="btn" data-carry-apply="${page}">이전 회차 그대로 입력</button>`;
  }
  function applyCarry(part:string){
    const prev=carrySource?.key===carryKey()?carrySource.prev:undefined;
    if(!prev||hasExecution())return;
    if(part==='product'){
      if(location.hash!=='#product'||!prev.url||input('sourceUrl').value.trim())return;
      setSourceUrl(prev.url);
      renderCarryOffer();
      input('sourceUrl').focus({preventScroll:true});
      return;
    }
    const locationValue=study.workflow?.source.test_location_allowed?prev.scope.test_location:null;
    if(part==='location'){
      if(!locationValue||location.hash!=='#scope')return;
      el<HTMLInputElement>('scopeLocationEnabled').checked=true;
      el<HTMLInputElement>('scopeLatitude').valueAsNumber=locationValue.latitude;
      el<HTMLInputElement>('scopeLongitude').valueAsNumber=locationValue.longitude;
      readScope();persist();
      notice(`R${prev.revision}의 가상 위치를 가져왔어요.`);
      return;
    }
    const a=prev.scope.audience,base=structuredClone(study.audienceDraft||study.workflow?.scope.audience||emptyAudience());
    if(part==='panel'||part==='personas'){
      study.audienceDraft=part==='panel'?{...base,description:a?.description||'',context:a?.context||''}:{...base,filters:structuredClone(a?.filters||base.filters),entry_ids:[...(a?.entry_ids||[])],requested_count:a?.requested_count};
      persist();audienceBuilder.refresh();
    }else if(part==='scope'&&study.workflow){
      const p=prev.scope;
      if(locationValue&&!study.workflow.scope.test_location&&!root.querySelector<HTMLInputElement>('#scopeLocationEnabled')?.checked){
        study.workflow.scope.test_location={...locationValue};
      }
      const selected=study.workflow.source.site_map?.feature_review?.selected||[];
      const priorities=[...new Set([...selected,...(study.workflow.scope.priorities||[]),...(p.priorities||[])])];
      Object.assign(study.workflow.scope,{mode:p.mode,exploration:p.exploration,priorities,focus:p.focus||'',goal_url:p.goal_url||'',goal_text:p.goal_text||'',scenario:p.scenario||''});
      persist();el('workflowScope').innerHTML=scopeMarkup(study);renderScopeTestPhoto();
      const advanced=root.querySelector<HTMLDetailsElement>('#scopeAdvancedSettings');
      if(advanced&&p.focus)advanced.open=true;
    }
    renderPanelNavigation();notice(`R${prev.revision}의 내용을 가져왔어요. 필요하면 고쳐 쓰세요.`);
  }
  async function continuePanel(){
    if(busy||panelContinuing)return;const from=location.hash;
    if(hasExecution()){location.hash=from==='#panel'?'#personas':from==='#personas'?'#scope':recording?'#review':'#run';return;}
    if(from==='#panel'){if(audienceBuilder.validateDescription()){location.hash='#personas';notice('');}return;}
    panelContinuing=true;renderPanelNavigation();
    try{
      readInputs();
      if(from==='#personas'){
        if(capabilities?.audience_builder_ready){if((audienceBuilder.isDirty()||!study.personas.length)&&!await audienceBuilder.save())return;}
        else if(!study.personas.length){notice('페르소나를 먼저 선택해 주세요.',true);return;}
        if(location.hash===from){location.hash='#scope';notice('');}return;
      }
      const issue=navigationIssue('run',true);
      if(issue){
        location.hash='#'+issue.view;notice(issue.message,true);
        const target=document.getElementById(issue.focus||'workflowScope');
        const settings=target?.closest('details');
        if(settings)settings.open=true;
        target?.focus({preventScroll:true});target?.scrollIntoView({block:'center'});return;
      }
      await task(async()=>{
        await prepare();
        if(location.hash===from){location.hash='#run';notice('');}
      });
    }finally{panelContinuing=false;renderPanelNavigation();}
  }
  function renderWorkflowContext(){
    const view=location.hash.slice(1),executed=hasExecution(),setup=!!recording&&view==='review'||(!executed||!!recording&&view!=='run')&&setupViews.includes(view);
    const source=study.workflow?.source;
    const resizeSavedHtml=source?.kind==='html'&&sourceNeedsReconnect(study);
    el('recaptureBox').hidden=executed||!(source?.needs_reconnect||resizeSavedHtml);
    el('stepper').hidden=false; // 실행 전에도 같은 메뉴를 보여 주고, 아직 못 가는 곳은 잠금으로 표시한다
    const state=executionState(study),settings=['product','source-review','proto','panel','personas','scope'];
    for(const a of root.querySelectorAll<HTMLAnchorElement>('#stepper a')){
      const destination=a.hash.slice(1),issue=navigationIssue(destination),badge=a.querySelector<HTMLElement>('[data-stage-status]');
      a.hidden=false;a.setAttribute('aria-disabled',String(Boolean(issue)));if(issue)a.title=issue.message;else a.removeAttribute('title');
      const active=destination==='product'?settings.includes(view)||setup&&(view==='run'||view==='review'):destination===view&&!setup||destination==='report'&&['overview','compare'].includes(view);
      a.classList.toggle('is-current',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
      if(badge)badge.textContent=destination==='product'?executed?'확인':'':destination==='run'?state.phase==='running'?'진행 중':state.final?'종료':state.partial?'중단':issue?'잠금':'':destination==='report'?state.partial?'부분 기록':issue?'잠금':state.final?'완료':'':issue?'잠금':'';
    }
    root.querySelector<HTMLElement>('.wf-sidebar-settings')!.hidden=true;
    const hasNewRound=sampleContext&&serverStudies.some(s=>s.root_study_id===sampleContext?.id&&(s.revision||1)>1);
    const revise=el<HTMLButtonElement>('newConnectedStudy');
    revise.hidden=!executed||Boolean(recording&&(!sampleContext||hasNewRound));
    revise.disabled=(!study.serverId&&!sampleContext)||state.phase==='running'||state.phase==='checking';
    root.querySelector<HTMLElement>('.studio-test-label')!.textContent='현재 테스트';
    for(const a of root.querySelectorAll<HTMLAnchorElement>('#v-report .report-document-actions a[href="#interview"]')){a.setAttribute('aria-disabled',String(!state.canInterview));if(!state.canInterview)a.title='종료 기록이 있는 페르소나가 있어야 인터뷰를 열 수 있어요.';else a.removeAttribute('title');}
    el('workflowProgress').hidden=!setup;
    el('workflowProgress').innerHTML=[['product','화면 연결'],['source-review','기능 확인'],['panel','대상 사용자'],['personas','참여 구성'],['scope','탐색 설정'],[recording?'review':'run','최종 확인']].map(([id,label],i,all)=>{const current=all.findIndex(([x])=>x===view||x==='product'&&view==='proto'),done=current>=0&&i<current;return `<a href="#${id}" class="${done?'done':''}" ${i===current?'aria-current="step"':''}><b aria-hidden="true">${done?'✓':i+1}</b><span>${label}</span></a>`;}).join('');
    for(const a of root.querySelectorAll<HTMLAnchorElement>('#workflowProgress a')){
      const gate=sourceGate(a.hash.slice(1));
      if(gate){a.setAttribute('aria-disabled','true');a.title=gate.message;}
    }
    const connectIssue=navigationIssue('source-review'),reviewIssue=navigationIssue('panel');
    root.querySelectorAll<HTMLAnchorElement>('#v-product [data-step-next],#v-proto [data-step-next]').forEach(a=>{
      a.href='#source-review';
      a.setAttribute('aria-disabled',String(Boolean(connectIssue)));
      a.textContent='다음 · 기능 확인 →';
    });
    el('sourceContinueHint').textContent=executed?'실행 당시 연결한 화면입니다.':connectIssue?.message||
      (study.workflow?.source.exploration?.status==='ready'?'기능 확인으로 이동하면 수집을 시작해요.':'다음 단계에서 연결한 화면을 확인하세요.');
    el('sourceReviewContinue').setAttribute('aria-disabled',String(Boolean(reviewIssue&&reviewIssue.focus!=='sourceReviewContinue')));
    el('sourceReviewContinueHint').textContent=recording?'로그인 전후 수집 화면과 기존 실행 기록을 함께 표시해요.':executed?'실행 당시 탐색 자료입니다.':reviewIssue?.message||'';
    renderPanelNavigation();
    el('v-run').classList.toggle('wf-browser-mode',browserSource(study));
    el('v-run').classList.toggle('wf-no-execution',!executed);
    el('v-run').classList.toggle('studio-preview-confirm',view==='review');
    el('pauseBtn').hidden=browserSource(study)||!hasActRecords();
  }
  function renderOverview(){el('workflowOverview').innerHTML=overviewMarkup(study,revisions);}
  async function ensureDraft(){
    const owner=sessionEpoch,draft=study.id;requireSession(owner,draft);readInputs();
    if(!study.serverId){const saved=await api.createDraft(study.product.name||'새 테스트');requireSession(owner,draft);study.serverId=saved.id;trackServerDraft(saved.id);persist();
      // 연결만 하고 나가도 앱·웹 소속과 테스트 이름이 서버에 남도록 범위를 먼저 저장한다(연결은 이 범위를 이어받는다)
      if(study.productId||study.testTitle||study.roundNote){try{await api.saveWorkflow(saved.id,{...(study.workflow?.scope||defaultScope()),round_note:study.roundNote??'',product_id:study.productId??'',test_title:study.testTitle??''});}catch{/* 이후 단계 저장 때 다시 저장한다 */}}
    }
    return study.serverId;
  }
  async function hydrateWorkflow(target:Study){
    const owner=sessionEpoch;
    const workflow=await api.getWorkflow(target.serverId!);requireSession(owner);
    if(workflow?.root_study_id){
      const stored=target.workflow?.scope.audience, saved=workflow.scope.audience;
      if(saved&&!saved.filters.traits&&stored?.filters.traits&&stored.entry_ids.join(',')===saved.entry_ids.join(',')){
        saved.filters.traits=stored.filters.traits;
      }
      target.workflow=workflow;
    }
    if(target.runs?.act){const evidence=await api.getEvidence(target.runs.act);requireSession(owner);target.evidence=evidence;mergeEvidenceScreens(target);}
  }
  function mergeEvidenceScreens(target:Study){
    const screens=new Map((browserSource(target)&&target.evidence?.length?[]:target.screens).map(s=>[s.id,s]));
    for(const e of target.evidence||[])screens.set(e.screen.id,e.screen);
    target.screens=[...screens.values()];
  }
  async function loadRevisions(){
    if(!study.serverId||!capabilities?.workflow_ready){revisions=[];renderOverview();return;}
    const owner=sessionEpoch,id=study.id;
    try{const list=await api.getRevisions(study.serverId);requireSession(owner,id);revisions=list;renderOverview();}
    catch(error){if(sameSession(owner,id))notice(message(error),true);}
  }
  async function refreshEvidence(){
    if(!study.runs?.act||!capabilities?.workflow_ready)return;
    const owner=sessionEpoch,id=study.id;
    const items=await api.getEvidence(study.runs.act,study.evidence?.at(-1)?.id||0);requireSession(owner,id);
    study.evidence=[...new Map([...(study.evidence||[]),...items].map(e=>[e.id,e])).values()].sort((a,b)=>a.id-b.id);mergeEvidenceScreens(study);renderBrowserEvidence();
  }
  function renderBrowserEvidence(selected?:number){
    liveStage.update(study,selected??recording?.state.evidence);
    if(browserSource(study))for(const record of study.evidence||[]){
      const key=`evidence:${study.runs?.act}:${record.id}`;if(seen.has(key))continue;seen.add(key);
      const p=study.personas.find(p=>p.id===record.persona_id);
      addLog(`${p?personaId(p):record.persona_id} · ${record.turn+1}번째 행동`,record.action.reason||record.screen.label);
    }
  }
  function setManualSource(kind:'manual'|'figma'='manual',url?:string){
    sourceCheck={phase:'idle'};sourceScreenId='';
    const old=study.workflow;study.workflow={study_id:study.serverId||0,root_study_id:old?.root_study_id||study.serverId||0,revision:old?.revision||1,source:{kind,url},scope:{...(old?.scope||defaultScope()),goal_url:'',goal_text:'',scenario:''}};
  }
  function switchSource(kind:'web'|'figma'){
    el('sourceWeb').hidden=kind!=='web';
    el('sourceFigma').hidden=kind!=='figma';
    for(const tab of root.querySelectorAll<HTMLElement>('[data-source-tab]')){
      tab.setAttribute('aria-pressed',String(tab.dataset.sourceTab===kind));
    }
  }
  function renderFigmaConnection(){
    const ready=capabilities?.figma_ready===true;
    const locked=hasExecution()||sourceCheck.phase==='loading';
    const statusText=ready?'':capabilities
      ?'이 서버에 Figma 연동이 설정되어 있지 않아요.'
      :workspaceChecked?'서버 연결을 확인해 주세요.':'Figma 연결 상태를 확인하고 있어요.';
    for(const button of root.querySelectorAll<HTMLButtonElement>('[data-figma-import]')){
      button.disabled=!ready||locked;
    }
    for(const status of root.querySelectorAll<HTMLElement>('[data-figma-status]')){
      if(status.textContent!==statusText)status.textContent=statusText;
      status.hidden=!statusText;
    }
  }

  function clearSourceCredentials(){
    input('sourceLoginUser').value='';
    input('sourceLoginPass').value='';
    sourceCredentialsUrl='';
    try { window.sessionStorage.removeItem(SOURCE_CREDENTIALS_KEY); } catch { /* Storage may be disabled. */ }
  }

  function saveSourceCredentials(){
    if(!user||hasExecution())return;
    const username=input('sourceLoginUser').value;
    const password=input('sourceLoginPass').value;
    const source=study.workflow?.source;
    const connectedUrl=source?.kind==='web'?source.url||'':'';
    const url=input('sourceUrl').value.trim();
    const entry:SourceCredentials={userId:user.id,studyId:study.id,connectedUrl,url,username,password};
    try {
      if(username||password)window.sessionStorage.setItem(SOURCE_CREDENTIALS_KEY,JSON.stringify(entry));
      else window.sessionStorage.removeItem(SOURCE_CREDENTIALS_KEY);
    } catch { /* The form remains usable if tab storage is disabled. */ }
  }

  function restoreSourceCredentials(connectedUrl:string){
    try {
      const raw=window.sessionStorage.getItem(SOURCE_CREDENTIALS_KEY);
      if(!raw)return;
      const entry=JSON.parse(raw) as Partial<SourceCredentials>;
      if(!entry||entry.userId!==user?.id||entry.studyId!==study.id||
         entry.connectedUrl!==connectedUrl||typeof entry.url!=='string'||
         typeof entry.username!=='string'||typeof entry.password!=='string'||hasExecution()){
        clearSourceCredentials();
        return;
      }
      input('sourceUrl').value=entry.url;
      sourceCredentialsUrl=entry.url;
      input('sourceLoginUser').value=entry.username;
      input('sourceLoginPass').value=entry.password;
    } catch { clearSourceCredentials(); }
  }

  function selectedSourceViewport():WorkflowScope['viewport']{
    return root.querySelector<HTMLInputElement>('[name="sourceViewport"]:checked')?.value==='desktop'
      ?'desktop':DEFAULT_SOURCE_VIEWPORT;
  }

  function syncSourceViewport(){
    const viewport=study.workflow?.scope.viewport||DEFAULT_SOURCE_VIEWPORT;
    root.querySelectorAll<HTMLInputElement>('[name="sourceViewport"]').forEach(option=>{
      option.checked=option.value===viewport;
    });
  }

  function setSourceUrl(url:string){
    if(sourceCredentialsUrl&&url!==sourceCredentialsUrl)clearSourceCredentials();
    input('sourceUrl').value=url;
  }

  async function importFigmaSource(link:HTMLInputElement){
    const owner=sessionEpoch,draftId=study.id;
    if(hasExecution())throw new Error('실행한 테스트의 화면은 변경할 수 없습니다.');
    if(capabilities?.figma_ready!==true)throw new Error('Figma 연결 상태를 확인해 주세요.');
    const url=link.value.trim();
    if(!url){
      link.focus();
      throw new Error('Figma 파일 링크를 입력해 주세요.');
    }
    sourceCheckKey=draftId;
    sourceCheck={phase:'loading'};
    renderSourceRecognition();
    notice('Figma의 화면과 클릭 연결을 가져오고 있어요.');
    try{
      const id=await ensureDraft();
      requireSession(owner,draftId);
      const imported=await api.importFigma(id,url);
      requireSession(owner,draftId);
      validateScreens(imported.screens);
      setManualSource('figma',url);
      study.screens=imported.screens;
      study.goal=[...imported.screens].reverse().find(screen=>reachable(imported.screens,screen.id))!.id;
      study.task='주요 기능을 찾아 목표 화면까지 이동하세요';
      study.results=[];
      study.status=study.personas.length?'ready':'draft';
      persist();
      syncInputs();
      lockInputs();
      notice(`${study.screens.length}개 화면을 가져왔어요. 시작·목표 화면과 연결을 확인하세요. ${imported.warnings.join(' ')}`.trim());
    }finally{
      if(sameSession(owner,draftId)&&sourceCheck.phase==='loading'){
        sourceCheck={phase:'idle'};
        renderSourceRecognition();
      }
    }
  }

  async function connectSource(kind:'web'|'recapture'){
    const owner=sessionEpoch,id=study.id;
    if(study.runs?.act||study.runs?.ask)throw new Error('수정 회차를 만든 뒤 연결하세요.');
    sourceCheckKey=study.id;sourceCheck={phase:'loading'};renderSourceRecognition();
    try{
      const productKind=study.workflow?.scope.product_kind||'web';
      const url=input('sourceUrl').value.trim();
      const viewport=selectedSourceViewport();
      if(kind==='web'){try{const parsed=new URL(url);if(!['http:','https:'].includes(parsed.protocol))throw new Error();}catch{throw new Error('HTTP(S) 웹 주소를 입력하세요.');}}
      const loginUser=root.querySelector<HTMLInputElement>('#sourceLoginUser'),loginPass=root.querySelector<HTMLInputElement>('#sourceLoginPass');
      if(kind==='web'&&Boolean(loginUser?.value.trim())!==Boolean(loginPass?.value)){
        throw new Error('테스트 계정 아이디와 비밀번호를 모두 입력해 주세요. 로그인 없이 연결하려면 두 칸을 모두 비워 주세요.');
      }
      const login=kind==='web'&&loginUser?.value.trim()&&loginPass?.value
        ?{username:loginUser.value.trim(),password:loginPass.value}
        :undefined;
      if(login)sourceCredentialsUrl=url;
      if(kind==='web')saveSourceCredentials();
      const server=await ensureDraft();
      requireSession(owner,id);
      notice(login?'테스트 계정으로 로그인해 시작 화면을 확인하고 있어요.':'시작 화면을 연결하고 있어요.');
      let result;
      if(kind==='recapture'){
        const workflow=study.workflow;
        if(workflow&&(workflow.scope.viewport!==viewport||workflow.source.viewport!==viewport)){
          await api.saveWorkflow(server,{...workflow.scope,viewport});
          requireSession(owner,id);
        }
        result=await api.recaptureSource(server);
      }else{
        result=await api.connectWeb(server,url,viewport,productKind,login);
      }
      if(login&&(result.source.inspection?.authenticated!==true||
        result.source.observed_screen?.elements.some(element=>element.type==='password'))){
        throw new Error('로그인 후 화면을 확인하지 못했어요. 테스트 계정을 확인하고 다시 연결해 주세요.');
      }
      requireSession(owner,id);
      study.workflow=result;study.screens=result.screens;study.evidence=[];study.task=result.scope.scenario||'주요 화면을 살펴보세요.';study.goal='__browser_goal__';study.status='draft';
      if(result.scope.audience?.entry_ids.length)audienceBuilder.refresh();
      if(kind==='web')saveSourceCredentials();
      fillProductFromScreens();if(!study.product.features.length)study.product.features=[study.task];
      sourceCheck={phase:'idle'};sourceScreenId='';recognitionSelection={};persist();syncInputs();lockInputs();notice(result.source.local_marketlog&&!result.source.inspection?.authenticated?'로그인 전 화면만 연결됐어요. 판매자 기능을 찾으려면 테스트 계정을 입력하고 다시 연결하세요.':'시작 화면이 연결됐어요. 기능 확인으로 이동하면 수집을 시작해요.');
    }catch(error){if(sameSession(owner,id)){sourceCheck={phase:'error',error:message(error)};renderSourceRecognition();}throw error;}
  }



  async function restoreSavedPreview(){
    if(!study.serverId)return;const owner=sessionEpoch,id=study.id,initialJob=study.workflow?.source.exploration?.id;
    const initialPhoto=study.workflow?.source.test_photo;
    sourceCheck={phase:'loading'};renderSourceRecognition();
    try{
      const serverId=study.serverId;
      const oldUrl=study.workflow?.source.url;let saved=await api.getWorkflow(serverId);
      if(!sameSession(owner,id)||!saved?.source?.observed_screen)return;
      if(!hasExecution()&&saved.source.inspection?.capture_ready!==true){
        const fresh=await api.refreshSourceCapture(serverId,saved.source.exploration?.id);
        if(fresh?.source?.preview)saved=fresh;
      }
      if(sameSession(owner,id)&&location.hash==='#product'&&!hasExecution()&&
        saved.source.inspection?.authenticated&&!saved.source.entry_preview){
        try{
          const entry=await api.refreshSourceCapture(serverId,saved.source.exploration?.id,true);
          if(entry.source.entry_preview)saved=entry;
        }catch{/* Keep the saved connection and let the user retry the entry capture. */}
      }
      if(!sameSession(owner,id)||study.workflow?.source.exploration?.id!==initialJob)return;
      const reconnected=saved.source.exploration?.id&&saved.source.exploration.id!==initialJob&&!hasExecution();
      const previousScope=study.workflow?.scope;
      const previousSource=study.workflow?.source;
      if(previousSource?.url===saved.source.url&&previousSource?.test_photo!==initialPhoto){
        saved.source.test_photo=previousSource?.test_photo;
      }
      if(saved.source.exploration&&previousSource?.exploration?.id===saved.source.exploration.id&&
         previousSource.exploration.version>saved.source.exploration.version){
        saved.source={...saved.source,exploration:previousSource.exploration,site_map:previousSource.site_map};
      }
      const scope={...saved.scope,...previousScope};
      // The saved run limit takes precedence over older drafts cached by this browser.
      if(saved.scope.max_turns!=null)scope.max_turns=saved.scope.max_turns;
      study.workflow={...saved,scope:reconnected?{...scope,viewport:saved.scope.viewport,product_kind:saved.scope.product_kind}:scope};
      if(location.hash==='#scope'&&(
        previousSource?.test_location_allowed!==saved.source.test_location_allowed||
        previousSource?.test_photo_allowed!==saved.source.test_photo_allowed||
        (previousScope?.test_location===undefined&&saved.scope.test_location)
      )){
        el('workflowScope').innerHTML=scopeMarkup(study);renderScopeTestPhoto();
      }
      renderScopeTestPhoto();
      if(reconnected||!study.screens.length)study.screens=[saved.source.observed_screen!];
      if(reconnected){
        sourceScreenId='';recognitionSelection={};
        syncSourceViewport();
      }
      if(!input('sourceUrl').value||input('sourceUrl').value===oldUrl)setSourceUrl(saved.source.url||'');
      persist();sourceCheck={phase:'idle'};renderSourceRecognition();renderStudioContext();
    }catch(error){if(sameSession(owner,id))notice('저장된 시작 화면을 불러오지 못했어요. 캡처 새로고침으로 다시 확인하세요.',true);}
    finally{if(sameSession(owner,id)&&study.workflow?.source.exploration?.id===initialJob){sourceCheck={phase:'idle'};renderSourceRecognition();renderStudioContext();}}
  }
  async function refreshCapture(){
    if(!study.serverId||hasExecution())return;const owner=sessionEpoch,id=study.id;
    const entryOnly=study.workflow?.source.inspection?.authenticated===true;
    sourceCheck={phase:'loading'};renderSourceRecognition();
    try{const result=await api.refreshSourceCapture(study.serverId,study.workflow?.source.exploration?.id,entryOnly);requireSession(owner,id);
      const scope=study.workflow?.scope||result.scope;study.workflow={...result,scope};study.screens=result.screens;
      sourceCheck={phase:'idle'};persist();renderSourceRecognition();notice('시작 화면을 다시 캡처했어요. 구조 탐색 기록은 유지됩니다.');
    }catch(error){if(sameSession(owner,id)){sourceCheck={phase:'error',error:message(error)};renderSourceRecognition();}throw error;}
  }
  async function reviewExploration(){
    const job=study.workflow?.source.exploration;if(!study.serverId||!job)return;const owner=sessionEpoch,id=study.id;
    const saved=await api.reviewExploration(study.serverId,job.id);requireSession(owner,id);
    study.workflow!.scope.reviewed_exploration_id=saved.scope.reviewed_exploration_id;persist();renderSourceDetails();notice('현재 확인한 탐색 범위를 저장했어요. 다음 단계로 이동할 수 있어요.');
  }

  async function refreshExploration(force=false){
    const job=study.workflow?.source.exploration;
    if(explorationPolling||!user||!study.serverId||sourceCheck.phase==='loading'||!job||(!force&&!['queued','running','pausing'].includes(job.status)))return;
    const owner=sessionEpoch,id=study.id,jobId=job.id,serverId=study.serverId;explorationPolling=true;
    try{
      const update=await api.getExploration(serverId,force?-1:job.version);
      if(!sameSession(owner,id)||study.workflow?.source.exploration?.id!==jobId)return;
      if(!update.job||update.job.id!==jobId){const progress=document.getElementById('explorationJob');if(progress&&!progress.querySelector('.ex-connection-error'))progress.insertAdjacentHTML('beforeend','<p class="ex-connection-error" role="alert">저장된 연결이 이 화면의 자료와 달라요. 주소를 다시 연결해 최신 탐색을 시작해 주세요.</p>');return;}
      if(update.job.version<study.workflow.source.exploration.version)return;
      if(update.source){
        const before=study.workflow.source.preflight?.states.length||0;
        study.workflow.source={...study.workflow.source,...update.source,exploration:update.job};persist();
        const panel=el('sourceDetails'),active=document.activeElement;
        if(update.job.mode==='snapshot'||!before||!active||!panel.contains(active)){const held=active&&panel.contains(active)&&(active as HTMLElement).dataset.explorationAction;renderSourceDetails();if(held)el('sourceDetails').querySelector<HTMLElement>('[data-exploration-action]')?.focus({preventScroll:true});}
        else{const progress=document.getElementById('explorationJob');if(progress){const held=progress.contains(active),action=(active as HTMLElement).dataset.explorationAction;progress.innerHTML=explorationMarkup(study);if(held)(progress.querySelector<HTMLElement>(action?'[data-exploration-action]':'[data-exploration-show]'))?.focus({preventScroll:true});}}
      }
    }catch(error){if(sameSession(owner,id)){const progress=document.getElementById('explorationJob');if(progress&&!progress.querySelector('.ex-connection-error'))progress.insertAdjacentHTML('beforeend','<p class="ex-connection-error" role="status">진행 상태 연결이 지연되고 있어요. 저장한 결과는 유지하며 다시 확인합니다.</p>');}}
    finally{explorationPolling=false;}
  }
  async function controlExploration(action:api.ExplorationAction){
    if(explorationBusy||!study.serverId||study.runs?.act||study.runs?.ask)return;
    const owner=sessionEpoch,id=study.id;explorationBusy=true;
    const previousJobId=study.workflow?.source.exploration?.id;
    const buttons=root.querySelectorAll<HTMLButtonElement>('[data-exploration-action]');buttons.forEach(b=>b.disabled=true);
    try{
      const update=await api.controlExploration(study.serverId,action,previousJobId);requireSession(owner,id);
      if(!study.workflow||!update.job)return;
      const currentJob=study.workflow.source.exploration;
      if(currentJob?.id!==previousJobId||
         (currentJob?.id===update.job.id&&currentJob.version>update.job.version))return;
      if(currentJob?.id!==update.job.id){
        delete study.workflow.source.site_map;
        delete study.workflow.source.preflight;
      }
      study.workflow.source={...study.workflow.source,...update.source,exploration:update.job};
      persist();
    }finally{explorationBusy=false;if(sameSession(owner,id))renderSourceDetails();}
  }

  function clearComparisonResult(){
    comparisonRequest++;
    el('comparisonResult').replaceChildren();
  }
  el('comparisonControls').addEventListener('change',clearComparisonResult);
  async function loadComparison(){
    clearComparisonResult();
    el('comparisonControls').replaceChildren();
    if(!study.serverId||!capabilities?.workflow_ready){el('comparisonResult').textContent='서버에 저장된 두 회차가 있어야 비교할 수 있습니다.';return;}
    await loadRevisions();
    const options=revisions.filter(r=>isMarketLog(r.study_id)||r.runs.some(x=>x.mode==='act'&&x.status==='done'));
    if(options.length<2){el('comparisonControls').innerHTML='';el('comparisonResult').textContent='완료된 실행이 있는 두 회차를 선택하면 비교할 수 있습니다.';return;}
    const select=(id:string,index:number)=>`<label>${id==='compareBefore'?'이전 회차':'이후 회차'}<select class="select" id="${id}">${options.map((r,i)=>`<option value="${r.study_id}" ${i===index?'selected':''}>${r.revision}차 · ${escape(r.name)}</option>`).join('')}</select></label>`;
    const current=options.findIndex(r=>r.study_id===study.serverId);
    const after=current>=0&&current+1<options.length?current:0;
    el('comparisonControls').innerHTML=select('compareBefore',after+1)+select('compareAfter',after)+'<button type="button" class="btn solid" id="compareRounds">결과 비교</button>';
  }
  async function compareRounds(){
    const owner=sessionEpoch,id=study.id,request=++comparisonRequest;
    const before=Number(input('compareBefore').value),after=Number(input('compareAfter').value);
    if(before===after){el('comparisonResult').textContent='서로 다른 회차를 선택하세요.';return;}
    el('comparisonResult').textContent='각 회차의 기록과 조건을 불러오고 있습니다.';
    const load=async(sid:number)=>{
      if(isMarketLog(sid))return (await import('./MarketLogSample')).marketLogRecord();
      const [detail,report,workflow]=await Promise.all([api.getStudy(sid),api.getReport(sid),api.getWorkflow(sid,false)]);const s=newStudy();s.serverId=sid;s.workflow=workflow;s.task=detail.task?.description||'';s.goal=detail.task?.goal_screen_id||'';s.product.description=detail.product?.description||'';s.screens=detail.prototype?.screens||[];s.personas=detail.personas;s.results=report.results;s.runMeta=report.meta??null;s.heuristic=report.heuristic??null;s.prescriptions=report.prescriptions??[];s.runs={act:report.act_run_id||undefined};if(s.runs.act){s.evidence=await api.getEvidence(s.runs.act);mergeEvidenceScreens(s);}return s;};
    try{const [a,b]=await Promise.all([load(before),load(after)]);requireSession(owner,id);if(request===comparisonRequest)el('comparisonResult').innerHTML=comparisonMarkup(a,b);}
    catch(error){if(sameSession(owner,id)&&request===comparisonRequest)el('comparisonResult').textContent=message(error);}
  }
  root.addEventListener('click',event=>{
    const target=(event.target as HTMLElement).closest<HTMLElement>('button');if(!target)return;
    if(target.dataset.recognitionTab){selectRecognitionTab(target.dataset.recognitionTab as RecognitionTab);return;}
    if(target.dataset.recognitionOpen){selectRecognitionTab(target.dataset.recognitionOpen as RecognitionTab,true);return;}
    if(target.hasAttribute('data-capture-refresh')){void task(refreshCapture);return;}
    if(target.hasAttribute('data-exploration-review')){void task(reviewExploration);return;}
    if(target.dataset.explorationAction){void task(()=>controlExploration(target.dataset.explorationAction as api.ExplorationAction));return;}
    if(target.hasAttribute('data-exploration-show')){recognitionSelection={tab:'pages'};renderSourceDetails();el('sourceDetails').querySelector<HTMLElement>('#sr-panel')?.focus({preventScroll:true});return;}
    if(target.dataset.recognitionState){recognitionSelection={tab:'pages',stateId:target.dataset.recognitionState};renderSourceDetails();const card=el('sourceDetails').querySelector<HTMLElement>('[data-preflight-state="'+CSS.escape(target.dataset.recognitionState)+'"]');card?.focus({preventScroll:true});card?.scrollIntoView({block:'center',behavior:media.matches?'auto':'smooth'});return;}
    if(target.hasAttribute('data-recognition-page')){
      recognitionSelection={...recognitionSelection,stateId:undefined,page:Math.max(0,Number(target.dataset.recognitionPage)),tab:'pages'};
      renderSourceDetails();
      const panel=el('sourceDetails').querySelector<HTMLElement>('#sr-panel');
      panel?.focus({preventScroll:true});
      panel?.querySelector('.snapshot-grid')?.scrollIntoView({block:'start'});
      return;
    }
    if(target.id==='panelContinue'){void continuePanel();return;}
    if(target.hasAttribute('data-snapshot-url')){
      const groups=snapshotGroups(study.workflow?.source.site_map);
      const selected=groups.find(group=>group.cover.url===target.dataset.snapshotUrl);
      if(selected){
        captureFrames=selected.frames;
        showCaptureFrame(0);
      }
      return;
    }
    if(target.id==='previousCapture'){showCaptureFrame(captureIndex-1);return;}
    if(target.id==='nextCapture'){showCaptureFrame(captureIndex+1);return;}
    if(target.hasAttribute('data-source-zoom')){
      const image=el('sourcePreview').querySelector<HTMLImageElement>('.ri-capture img');
      if(image){
        el('captureFrames').hidden=true;
        el('sourceCaptureTitle').textContent='연결한 화면 캡처';
        el<HTMLImageElement>('sourceCaptureImage').src=image.src;
        el<HTMLImageElement>('sourceCaptureImage').alt=image.alt;
        el<HTMLDialogElement>('sourceCaptureDialog').showModal();
      }
      return;
    }
    if(target.id==='closeSourceCapture'){el<HTMLDialogElement>('sourceCaptureDialog').close();el<HTMLImageElement>('sourceCaptureImage').removeAttribute('src');return;}
    if(target.dataset.sourceTab==='web'||target.dataset.sourceTab==='figma')switchSource(target.dataset.sourceTab);
    if(target.id==='newTestNoteReuse'){const box=input('newTestNote');box.value=target.dataset.note||'';box.focus();return;}
    if(target.id==='recaptureSource')void task(()=>connectSource('recapture'));
    if(target.id==='resetConnection'&&!hasExecution()&&!study.screens.length&&!study.workflow?.source.url){
      clearSourceCredentials();
      setSourceUrl('');
      input('sourceFigmaUrl').value='';
      if(study.workflow)study.workflow.scope.viewport=DEFAULT_SOURCE_VIEWPORT;
      syncSourceViewport();
      switchSource('web');
      sourceCheck={phase:'idle'};
      renderSourceRecognition();
      readInputs();persist();
      input('sourceUrl').focus({preventScroll:true});
      return;
    }
    if(target.id==='connectWeb')void task(()=>connectSource('web'));
    if(target.id==='connectTeam'&&import.meta.env.VITE_MARKETLOG_URL){
      input('sourceUrl').value=import.meta.env.VITE_MARKETLOG_URL;
      input('pname').value||='마켓로그';
      input('sourceLoginUser').value='';
      input('sourceLoginPass').value='';
      root.querySelector<HTMLInputElement>('input[name="sourceViewport"][value="mobile"]')?.click();
      void task(()=>connectSource('web'));
    }
    if(target.dataset.browserEvidence)renderBrowserEvidence(Number(target.dataset.browserEvidence));
    if(target.id==='compareRounds')void task(compareRounds);
  });
  root.addEventListener('change',event=>{
    const target=event.target as HTMLInputElement;
    if(target.id==='sourceScreenSelect'){sourceScreenId=target.value;renderSourceRecognition();return;}
    if(target.name==='sourceViewport'&&!hasExecution()){
      if(!study.workflow)readScope();
      if(study.workflow)study.workflow.scope.viewport=selectedSourceViewport();
      persist();renderSourceRecognition();renderStudioContext();return;
    }
  });
  input('sourceUrl').addEventListener('input',()=>{
    renderCarryOffer();
    if(sourceCredentialsUrl&&input('sourceUrl').value.trim()!==sourceCredentialsUrl)clearSourceCredentials();
    else saveSourceCredentials();
  });
  for(const field of ['sourceLoginUser','sourceLoginPass']){
    input(field).addEventListener('input',()=>{
      sourceCredentialsUrl=input('sourceUrl').value.trim();
      saveSourceCredentials();
    });
  }

  root.addEventListener('keydown',event=>{
    const tab=(event.target as HTMLElement).closest<HTMLElement>('[data-recognition-tab]');
    if(!tab?.parentElement||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    const tabs=Array.from(tab.parentElement.querySelectorAll<HTMLElement>('[data-recognition-tab]'));
    const current=tabs.indexOf(tab);
    const offset=event.key==='ArrowRight'?1:-1;
    const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:(current+offset+tabs.length)%tabs.length;
    event.preventDefault();
    selectRecognitionTab(tabs[next].dataset.recognitionTab as RecognitionTab);
  });
  el('think').textContent = '실제 실행을 기다립니다.';
  const resizeObserver = new ResizeObserver(() => drawRotor(rotorPosition));
  resizeObserver.observe(el('prototypeStage'));
  media.addEventListener('change', () => { cancelAnimationFrame(rotorFrame); rotorPosition = rotorTarget; drawRotor(rotorPosition); });
  window.addEventListener('hashchange', route);
  const sessionExpired = () => { restoreCounter++; authBusy=false;updateAuthBusy(); setUser(null); authChecked = true; location.hash = '#login'; route(); authError('로그인이 만료되었습니다. 다시 로그인해 주세요.'); };
  const sessionSync = (event: StorageEvent) => { if (event.key === STORAGE_PREFIX + ':auth-sync') void restoreSession();else if(user&&event.key===KEY+':management-sync'&&!busy)void probe(); };
  const focusSession = () => { void restoreSession(true); };
  if(!recording){
    window.addEventListener('personalab:session-expired', sessionExpired);
    window.addEventListener('storage', sessionSync);
    window.addEventListener('focus', focusSession);
  }
  const screenEditor = mountScreenEditor(el('screenEditor'), () => ({screens:study.screens,locked:Boolean(study.runs?.ask || study.runs?.act)}), screens => {
    setManualSource();study.screens = screens; study.results = []; study.status = study.personas.length?'ready':'draft';
    if (!screens.some(s => s.id === study.goal)) study.goal = screens.at(-1)!.id;
    persist(); syncInputs(); lockInputs();
  }, notice);
  const explorationWatcher=setInterval(()=>{void refreshExploration();},2000);
  // 휴지통 비우기: 휴지통의 모든 테스트를 영구 삭제한다(되돌릴 수 없어 확인 문구를 받는다)
  root.addEventListener('click', event => {
    const t = event.target as HTMLElement;
    if (t.closest('[data-ws-ask-more]')) { toggleWorkspaceAskAll(); renderWorkspace(); return; }
    if (t.closest('#emptyTrashBtn')) {
      const n = [...workspaceEntries.values()].filter(e => e.trashed && e.server).length;
      el('emptyTrashLead').textContent = `휴지통에 있는 테스트 ${n}개의 설정, 실행 기록, 인터뷰 대화가 모두 영구 삭제돼요. 되돌릴 수 없어요.`;
      input('emptyTrashInput').value = ''; el('emptyTrashError').textContent = '';
      const dlg = el<HTMLDialogElement>('emptyTrashDialog'); if (!dlg.open) dlg.showModal(); input('emptyTrashInput').focus();
    } else if (t.closest('#emptyTrashCancel')) el<HTMLDialogElement>('emptyTrashDialog').close();
  });
  el<HTMLFormElement>('emptyTrashForm').addEventListener('submit', event => {
    event.preventDefault();
    if (input('emptyTrashInput').value.trim() !== '휴지통 비우기') { el('emptyTrashError').textContent = '확인 문구를 정확히 입력해 주세요.'; return; }
    el<HTMLDialogElement>('emptyTrashDialog').close();
    void task(async () => {
      const owner = sessionEpoch; const result = await api.emptyTrash('휴지통 비우기'); requireSession(owner);
      serverStudies = serverStudies.filter(s => !result.study_ids.includes(s.id)); result.study_ids.forEach(id => serverDetail.delete(id));
      await probe(); renderWorkspace();
      notice(result.skipped ? `${result.deleted}개를 삭제했어요. 실행 중인 ${result.skipped}개는 건너뛰었어요.` : `${result.deleted}개를 영구 삭제했어요.`);
    });
  });
  const storedRunWatcher=setInterval(()=>{if(user&&!busy&&!running&&!runRefreshPaused&&study.runs?.act&&(!study.execution||study.status==='running')&&['run','report','interview'].includes(location.hash.slice(1)))void task(refreshStoredRun);},1800);
  if(recording){
    recording.bind(root);
    recording.route();
    root.classList.add('studio-recording');
    root.querySelectorAll<HTMLElement>('.studio-account,[data-studio-sidebar-toggle],.wf-sample').forEach(node=>node.style.setProperty('display','none','important'));
    root.querySelector<HTMLElement>('#v-source-review .qdesc')!.textContent='기능을 선택하면 수집한 화면이나 실행 당시의 장면을 볼 수 있어요.';
  }
  syncInputs(); lockInputs(); route();
  if(!recording)void restoreSession();
  return () => { liveStage.dispose();clearInterval(storedRunWatcher);clearInterval(explorationWatcher); audienceBuilder.dispose();workspaceManager.dispose();workspaceSidebar.dispose(); root.removeEventListener('click', closeWorkspaceAccount); document.removeEventListener('keydown', workspaceKeys); reportView?.dispose(); disposePeople(); disposeMarketing(); disposeDemo(); screenEditor.dispose(); restoreCounter++; sessionEpoch++; user = null; clearTimeout(playTimer); visualQueue = []; cancelAnimationFrame(rotorFrame); resizeObserver.disconnect(); window.removeEventListener('hashchange', route); window.removeEventListener('personalab:session-expired', sessionExpired); window.removeEventListener('storage', sessionSync); window.removeEventListener('focus', focusSession); };
}

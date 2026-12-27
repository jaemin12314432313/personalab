import { siteMode } from './SiteCoverage';
import { compareScreenFunnels } from './ScreenFunnel';
import { compareProductFunnels } from './ProductFunnel';
import { comparePrincipleRadars } from './PrincipleRadar';
import { studyTitle } from '../studio/model';
import type { Study, Revision, WorkflowScope } from '../studio/model';
import { analyzeReport } from './ReportModel';
const esc=(v:unknown)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
export const productKindLabel=(s:Study)=>s.workflow?.scope.product_kind==='ios'?'iOS 앱':s.workflow?.scope.product_kind==='android'?'Android 앱':s.workflow?.scope.viewport==='mobile'?'모바일 웹':'데스크톱 웹';
export const DEFAULT_SOURCE_VIEWPORT='mobile';
export const DEFAULT_BROWSER_TURNS=80;
export const defaultScope=():WorkflowScope=>({exploration:'site',priorities:[],max_turns:DEFAULT_BROWSER_TURNS,product_kind:'web',mode:'general',focus:'',goal_url:'',goal_text:'',viewport:DEFAULT_SOURCE_VIEWPORT,scenario:''});
export const browserSource=(s:Study)=>s.workflow?.source.kind==='web'||s.workflow?.source.kind==='html';
export function sourceMarkup(){
  return `<div class="wf-connect">

    <div id="recaptureBox" class="wf-recapture" hidden>
      <div><strong>저장된 화면 가져오기</strong><p>이전에 연결했던 주소나 파일에서 화면을 다시 받아 와요.</p></div>
      <button type="button" class="btn solid" id="recaptureSource">다시 연결 →</button>
    </div>
    <div class="wf-source-tabs" role="group" aria-label="연결 방식">
      <strong>시작 주소</strong><button type="button" data-source-tab="web" aria-pressed="true">웹 주소</button>
      <button type="button" data-source-tab="figma" aria-pressed="false">Figma</button>
    </div>
    <div id="sourceWeb" class="wf-source-input">
      <label for="sourceUrl">살펴볼 웹·프로토타입 주소</label>
      <div>
        <input id="sourceUrl" class="input" type="url" placeholder="https://your-product.com" autocomplete="url">
        <button type="button" class="btn solid" id="connectWeb">연결하기 →</button>
      </div>
      ${import.meta.env.VITE_MARKETLOG_URL?'<div class="wf-carry-offer"><span>판매자 계정 · 기능 17개 · 참여자 3명</span><button type="button" class="btn" id="connectTeam">마켓로그 실험 연결 →</button></div>':''}
      <fieldset class="wf-login" aria-describedby="sourceLoginHint">
        <legend>화면 확인용 테스트 계정 <span>(선택)</span></legend>
        <p id="sourceLoginHint" class="wf-login-hint">로그인이 필요한 화면을 확인할 때만 입력하세요. 페르소나는 로그인 전부터 시작해요.</p>
        <div class="wf-login-fields">
          <input id="sourceLoginUser" class="input" type="text" aria-label="테스트 계정 아이디" placeholder="아이디" autocomplete="off" spellcheck="false">
          <input id="sourceLoginPass" class="input" type="password" aria-label="테스트 계정 비밀번호" placeholder="비밀번호" autocomplete="new-password">
        </div>
      </fieldset>
      <div class="wf-carry-offer" id="carryConnection" hidden>
        <span></span><button type="button" class="btn" data-carry-apply="product">이전 주소 그대로 입력</button>
      </div>
      <p class="wf-sample"><button type="button" id="connectSample" data-marketlog-preview><span class="sample-mark">M</span><span>마켓로그 샘플<small>이미 실행한 테스트로 전체 흐름을 둘러보세요.</small></span><b>샘플로 체험하기 →</b></button></p>
    </div>
    <div id="sourceFigma" class="wf-source-input" hidden>
      <label for="sourceFigmaUrl">Figma 파일 링크</label>
      <div>
        <input id="sourceFigmaUrl" class="input" type="url" placeholder="https://www.figma.com/design/…"
          aria-describedby="sourceFigmaHint sourceFigmaStatus" autocomplete="url">
        <button type="button" class="btn solid" data-figma-import disabled>불러오기</button>
      </div>
      <p id="sourceFigmaHint">화면 텍스트와 클릭 연결을 가져와요.</p>
      <p id="sourceFigmaStatus" data-figma-status role="status" hidden></p>
      <a class="wf-figma-edit" href="#proto">화면 편집 열기 →</a>
    </div>
    <div class="wf-device" role="group" aria-labelledby="sourceViewportLabel">
      <span id="sourceViewportLabel">테스트 화면 크기</span>
      <label><input type="radio" name="sourceViewport" value="mobile" checked> 모바일</label>
      <label><input type="radio" name="sourceViewport" value="desktop"> 데스크톱 웹</label>
    </div>
  </div>`;
}
export function previewMarkup(s:Study){const src=s.workflow?.source;const preview=src?.preview||s.screens[0]?.image;if(!src?.kind)return '<div class="wf-empty-source"><span>01</span><strong>내 화면에서 시작하세요.</strong><p>화면을 연결하면 시작 지점과 탐색할 흐름을 확인할 수 있어요.</p></div>';return `<div class="wf-preview-head"><span>${esc(productKindLabel(s))} · ${esc(src.kind==='html'?'HTML 프로토타입':src.kind==='web'?'웹·프로토타입 링크':'화면 구조')}</span><strong>${esc(src.title||s.product.name)}</strong><small>${esc(src.url||src.entry||'')}</small></div>${preview?`<img src="${esc(preview)}" alt="연결 시점에 확인한 시작 화면" loading="lazy">`:''}<p>${s.workflow?.scope.product_kind&&s.workflow.scope.product_kind!=='web'&&browserSource(s)?'앱용 프로토타입을 모바일 브라우저에서 확인한 화면입니다. 실제 설치 앱/OS 실행 결과가 아닙니다.':'연결 시점의 시작 화면입니다. 실행 중 관찰한 화면은 실행 기록에 따로 보관합니다.'}</p>`;}
export function scopeMarkup(s:Study){
 const sc=s.workflow?.scope||defaultScope(),general=siteMode(s);
 const source=s.workflow?.source;
 const photo=source?.test_photo;
 const location=sc.test_location;
 const tracked=new Set(source?.site_map?.feature_review?.selected);
 const notes=source?.site_map?.feature_review?.recorded?[]:(sc.priorities||[]).filter(name=>!tracked.has(name));
 const focusField=`<div class="scope-text"><div class="scope-text-head"><label class="label" for="scopeFocus">추가로 알려줄 내용 <span>선택</span></label></div><textarea id="scopeFocus" class="textarea" rows="4" maxlength="4000" placeholder="특히 주의해서 볼 부분, 서비스 배경, 사용 상황 등을 자유롭게 적어 주세요.">${esc(sc.focus)}</textarea></div>`;
 const photoPicker=source?.test_photo_allowed?`
 <section class="scope-resource" aria-labelledby="scopePhotoTitle">
  <div class="scope-resource-head">
   <img class="studio-test-image" alt="테스트 이미지 미리보기" hidden>
   <h3 id="scopePhotoTitle">테스트 이미지</h3>
   <div class="scope-resource-actions">
    <button type="button" class="btn sm" data-pick-test-photo>사진 선택</button>
    <button type="button" class="btn sm" data-remove-test-photo ${photo?'':'hidden'}>사진 제거</button>
   </div>
  </div>
  <input type="file" id="scopeTestPhoto" aria-labelledby="scopePhotoTitle" accept="image/jpeg,image/png,image/webp" hidden>
  <p class="hint">사이트에서 사진을 요청하면 선택한 파일을 첨부해요.</p>
  <p class="hint">JPG·PNG·WebP 1장 · 최대 2MB</p>
  <p class="hint" id="scopeTestPhotoStatus" role="status">${photo?`${esc(photo.name)} · 사진 준비됨`:''}</p>
 </section>`:'';
 const locationPicker=source?.test_location_allowed?`
 <section class="scope-resource" aria-labelledby="scopeLocationTitle">
  <div class="scope-resource-head">
   <h3 id="scopeLocationTitle">가상 위치</h3>
   <label class="scope-location-toggle"><input role="switch" id="scopeLocationEnabled" type="checkbox" aria-label="가상 위치 사용" ${location?'checked':''}></label>
   <button type="button" class="btn sm" data-carry-apply="location" hidden></button>
   <span class="hint" id="scopeLocationHistory" hidden></span>
  </div>
  <p class="hint">사이트에서 현재 위치를 요청하면 여기서 정한 위치를 알려줘요.</p>
  <div id="scopeLocationFields" class="scope-location-coordinates" ${location?'':'hidden'}>
   <label class="label" for="scopeLatitude">위도 <input id="scopeLatitude" class="input" type="number" min="-90" max="90" step="any" value="${esc(location?.latitude??'')}" placeholder="37.5665"></label>
   <label class="label" for="scopeLongitude">경도 <input id="scopeLongitude" class="input" type="number" min="-180" max="180" step="any" value="${esc(location?.longitude??'')}" placeholder="126.9780"></label>
  </div>
 </section>`:'';
 if(!browserSource(s)){
  return `<div class="wf-section-heading"><div><h2>탐색 방식</h2></div></div>
   <p class="wf-scope-summary">${esc(s.task||'화면 편집에서 사용 흐름과 목표 화면을 정해 주세요.')}</p>
   <a class="wf-text-link" href="#proto">화면 연결과 목표 수정 ↗</a>
   ${focusField}`;
 }
 return `<fieldset class="scope-mode">
  <legend>탐색 방식</legend>
  <div class="scope-mode-options">
   <label><input type="radio" name="explorationMode" value="site" ${general?'checked':''}><span>전반 탐색<small>선택한 기능을 자유롭게 둘러봐요.</small></span></label>
   <label><input type="radio" name="explorationMode" value="journey" ${general?'':'checked'} aria-controls="journeyScopeFields"><span>특정 목표 탐색<small>입력한 목표를 따라 탐색해요.</small></span></label>
  </div>
  <p id="siteScopeInfo" class="scope-mode-hint" ${general?'':'hidden'}>페르소나가 사이트의 주요 화면과 기능을 둘러봐요.</p>
  <p id="journeyScopeInfo" class="scope-mode-hint" ${general?'hidden':''}>같은 과제를 수행할 때 페르소나마다 어떤 경로를 택하고 어디서 불편을 겪는지 살펴봐요.</p>
 </fieldset>
 <div id="journeyScopeFields" ${general?'hidden':''}>
   <div><label class="label" for="scopePurpose">확인할 흐름</label>
    <input id="scopePurpose" class="input" maxlength="500" value="${esc(general?'':sc.scenario||'')}" placeholder="예: 상품 사진을 첨부하고 판매 목록에 등록하기"></div>
   <div><label class="label" for="scopeGoalText">완료 화면 문구</label>
    <input id="scopeGoalText" class="input" maxlength="200" value="${esc(general?'':sc.goal_text||'')}" aria-describedby="scopeGoalHint" placeholder="예: 상품이 등록되었습니다">
    <p class="hint" id="scopeGoalHint">${sc.goal_url?'이 문구가 보이거나 저장된 완료 주소에 도달하면 끝나요.':'이 문구가 보이면 과제를 완료한 것으로 기록해요.'}</p></div>
 </div>
  <div class="scope-text scope-priorities">
   <div class="scope-text-head"><label class="label" for="scopePriorities">중점 관찰 항목 <span>선택</span></label></div>
   <textarea id="scopePriorities" class="textarea" rows="2" maxlength="16000" aria-describedby="scopePrioritiesHint" placeholder="예: 처음 사용하는 사람이 다음 단계로 넘어가는 버튼을 쉽게 찾는지">${esc(notes.join('\n'))}</textarea>
   <p class="hint" id="scopePrioritiesHint">항목이 여러 개라면 한 줄에 하나씩 적어 주세요.</p>
  </div>
 <details id="scopeAdvancedSettings" open>
  <summary><strong>추가 설정</strong> <small>선택</small>
   <span id="scopePhotoReady" ${photo?'':'hidden'}>테스트 사진 준비됨</span>
  </summary>
  ${source?.test_controls_allowed?`<section class="scope-resource" id="verificationScope" ${general?'':'hidden'}>
    <label class="scope-location-toggle"><input type="checkbox" id="verifyAfterExit" ${sc.verify_after_exit?'checked':''}> 이탈 후 기능 확인</label>
    <p class="hint">길 찾기나 절차 문제로 중단하면 남은 행동 한도에서 AI가 기능을 추가로 확인해요. 추가 사용량이 발생할 수 있어요. 결과는 이탈률과 분리해요.</p>
  </section>`:''}
  ${photoPicker||locationPicker?`<div class="scope-resources">${photoPicker}${locationPicker}</div>`:''}
  ${sc.focus&&!source?.site_map?.feature_review?.recorded?focusField:''}
 </details>`;
}
export function overviewMarkup(s:Study,revisions:Revision[]){const model=analyzeReport(s);const revision=s.workflow?.revision||1;const running=s.status==='running';const completed=s.results.some(r=>r.act);const next=running||s.status==='failed'?'run':completed?'report':s.personas.length?'run':s.screens.length?'panel':'product';return `<div class="wf-heading"><div><span class="wf-eyebrow">TEST OVERVIEW · ${revision}차${(s.roundNote??s.workflow?.scope.round_note)?' · '+esc(s.roundNote??s.workflow?.scope.round_note):''}</span><h1>${esc(studyTitle(s))}</h1><p>${esc(s.product.description||'화면을 연결하고 첫 탐색을 시작하세요.')}</p></div><a class="btn solid" href="#${next}">${running?'실행 확인':s.status==='failed'?'실행 상태 확인':completed?'보고서 보기':s.personas.length?'실행 전 확인':'이어서 설정'} →</a></div><section class="wf-overview-grid"><article class="wf-overview-target"><div class="wf-section-heading"><h2>살펴보는 화면</h2><a href="#product" class="wf-text-link">설정 보기 ↗</a></div>${previewMarkup(s)}</article><div class="wf-overview-aside"><article class="wf-summary-card"><span class="wf-eyebrow">THIS ROUND</span><h2>${esc(s.workflow?.scope.scenario||s.task||'탐색 범위를 정해 주세요.')}</h2><dl><div><dt>제품 유형</dt><dd>${esc(productKindLabel(s))}</dd></div><div><dt>페르소나</dt><dd>${s.personas.length}명</dd></div><div><dt>수집된 결과</dt><dd>${model.records.length}명</dd></div><div><dt>탐색 방식</dt><dd>${browserSource(s)?'실제 브라우저':'화면 설명·연결'}</dd></div></dl>${s.workflow?.scope.audience?.description?`<p>대상 사용자 · ${esc(s.workflow.scope.audience.description)}</p>`:''}${s.workflow?.scope.audience?.context?`<p>사용 상황 · ${esc(s.workflow.scope.audience.context)}</p>`:''}${s.workflow?.scope.focus?`<p>집중 확인 · ${esc(s.workflow.scope.focus)}</p>`:''}<a href="#panel" class="wf-text-link">페르소나·범위 확인 ↗</a></article><article class="wf-next-action"><span class="wf-eyebrow">NEXT DECISION</span><h2>${completed?'발견한 문제에서, 다음 수정으로.':running?'탐색 기록을 기다리고 있어요.':'실행이 끝난 지점을 확인하세요.'}</h2><p>${completed?`${model.findings.length}개 발견 사항의 화면과 행동을 확인하고, 해당 페르소나에게 더 물어보세요.`:running?'행동과 이유가 저장되면 보고서와 인터뷰를 열 수 있어요.':'기록이 없는 상태입니다. 실행 상태를 확인하고 필요하면 수정 회차에서 다시 시작하세요.'}</p><a href="#${completed?'interview':'run'}">${completed?'1대1 인터뷰':'실행 상태 확인'} →</a></article></div></section><section class="wf-history"><div class="wf-section-heading"><div><span class="wf-eyebrow">ITERATIONS</span><h2>수정하며 쌓이는 기록</h2></div></div>${revisions.length?`<div class="wf-revision-list">${revisions.map(r=>`<article class="${r.study_id===s.serverId?'is-current':''}"><span class="wf-revision-number">${r.revision.toString().padStart(2,'0')}</span><div><strong>${r.revision}차${r.note?' · '+esc(r.note):''} ${r.study_id===s.serverId?'· 현재 회차':''}</strong><p>${r.runs.length?`${r.runs.filter(x=>x.mode==='act').length}개 탐색 실행`:'실행 전 · 입력을 수정할 수 있어요'}</p></div><span class="wf-round-state">${({done:'완료',running:'실행 중',failed:'종료 · 확인 필요',pending:'대기',draft:'작성 중',ready:'실행 전'})[r.status]||'저장됨'}</span><button type="button" class="wf-text-link" data-open-revision="${r.study_id}">열기 ↗</button></article>`).join('')}</div>${revisions.filter(r=>r.runs.some(x=>x.mode==='act'&&x.status==='done')).length>=2?'<a class="btn" href="#compare">회차별 결과 비교 →</a>':''}`:'<div class="wf-history-empty">첫 실행부터 화면, 결과와 인터뷰가 회차별로 보관됩니다.</div>'}</section>`;}
export function sameLocation(a:WorkflowScope['test_location'],b:WorkflowScope['test_location']){
  return a?.latitude===b?.latitude&&a?.longitude===b?.longitude;
}

export function comparisonMarkup(a:Study,b:Study){
  return compareScreenFunnels(a,b)+compareProductFunnels(a,b)+comparePrincipleRadars(a,b);
}

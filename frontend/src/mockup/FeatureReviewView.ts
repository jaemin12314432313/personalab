import type {FeatureReview, SitePage, Study} from '../studio/model';
import {explorationProgress} from './SourceRecognition';

export const escapeText=(v:string)=>v.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const statusText={screen:'화면 확인',control:'버튼만 확인',related:'관련 화면',unknown:'미확인'};
const icon=(path:string,size=17)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
const tick=icon('M5 12l5 5L20 7',15);
const zoom=icon('M8 4H4v4m12-4h4v4M4 16v4h4m8 0h4v-4');
export const cleanLabel=(v:string)=>(v||'')
  .replace(/\b(?:keyboard_arrow_\w+|expand_more|expand_less|chevron_right|chevron_left|arrow_forward_ios)\b/g,'')
  .replace(/[（(]\s*\d+\s*[)）]/g,'')
  .replace(/\s+/g,' ').trim()||v;

export function loadingView(study:Study,stage:'restore'|'collect'|'analyze'){
  const job=study.workflow?.source.exploration;
  const collecting=stage==='collect',paused=job?.status==='pausing';
  const progress=collecting&&job?.status==='running'?explorationProgress(study):null;
  const pct=progress?.percent===100?null:progress?.percent;
  const steps=['시작 화면 확인','화면과 이동 경로 수집','주요 기능 분석'];
  const active=stage==='restore'?0:collecting?1:2;
  const title=stage==='restore'?'저장된 화면을 불러오고 있어요':paused?'수집을 멈추고 있어요':'서비스의 주요 기능을 분석하고 있어요';
  const count=job?.states||0;
  return `<div id="explorationJob" tabindex="-1" class="fr-loading">
    <div class="fr-progress">
      <div class="fr-pulse">${icon('M10 3c0 6-2 9-8 9 6 0 8 3 8 9 0-6 2-9 8-9-6 0-8-3-8-9ZM19 2v6m-3-3h6',28)}</div>
      <h2 role="status">${title}</h2>
      <div class="fr-track" role="progressbar" aria-label="${steps[active]}" aria-valuemin="0" aria-valuemax="100" ${pct==null?'':`aria-valuenow="${pct}"`}>
        <i ${pct==null?'':`style="width:${pct}%"`}></i>
      </div>
      <ol>${steps.map((s,i)=>`<li class="${i<active?'finished':i===active?'now':''}" ${i===active?'aria-current="step"':''}>
        <i>${i<active?tick:''}</i>${s}
        ${i===1&&count?`<small>${count}개 화면</small>`:''}
        ${i===1&&pct!=null?`<strong>${pct}%</strong>`:i===active?'<strong>진행 중</strong>':''}
      </li>`).join('')}</ol>
      <p>${collecting?'현재까지 발견한 화면과 경로를 기준으로 계산해요.':'AI가 연결돼 있으면 기능 분석에 토큰을 사용해요.'}</p>
      ${collecting&&job&&['queued','running','pausing'].includes(job.status)?`<button type="button" data-exploration-action="pause" ${paused?'disabled':''}>${paused?'저장 중…':'잠시 멈추기'}</button>`:''}
    </div>
  </div>`;
}

export function previewMarkup(page:SitePage|undefined,index:number,total:number,feature=''){
  const title=feature|| (page?cleanLabel(page.label)||'수집한 화면':'확인된 화면 없음');
  const disabled=total===0||(total===1&&index>=0);
  return `<div class="fr-screen-head"><h3 aria-live="polite">${escapeText(title)}</h3>
    <button type="button" data-feature-action="zoom" ${page?'':'disabled'}>${zoom} 확대</button></div>
    ${page?`<button type="button" class="fr-photo" data-feature-action="zoom" aria-label="${escapeText(title)} 확대 보기"><img src="${escapeText(page.image!)}" alt="${escapeText(title)} 화면"></button>`:
    total?'<div class="fr-empty"><b>이 기능의 화면을 찾지 못했어요.</b>진입 메뉴나 필요한 조건을 알려 주세요.</div>':'<div class="fr-empty">기능을 선택하면 관련 화면이 보여요.</div>'}
    <div class="fr-pages">
      <button type="button" data-feature-action="prev" aria-label="이전 화면" ${disabled?'disabled':''}>${icon('M15 5l-7 7 7 7')}</button>
      <span><b>${index>=0?index+1:'–'}</b> / ${total}</span>
      <button type="button" data-feature-action="next" aria-label="다음 화면" ${disabled?'disabled':''}>${icon('M9 5l7 7-7 7')}</button>
    </div>`;
}

export function sortedItems(review:FeatureReview) {
  const recent=new Set(review.last_request);
  const order=[...new Set(review.items.map(i=>i.category))];
  return [...review.items].sort((a,b)=>Number(recent.has(b.name))-Number(recent.has(a.name))||order.indexOf(a.category)-order.indexOf(b.category));
}

export function filteredItems(review:FeatureReview,selected:Set<string>,filter:string){
  return sortedItems(review).filter(item=>!filter||(filter==='selected'
    ?selected.has(item.name):filter==='category:'+item.category));
}

export function featureList(review:FeatureReview,selected:Set<string>,locked:boolean,filter=''){
  const items=filteredItems(review,selected,filter);
  const categories=[...new Set(review.items.map(item=>item.category).filter((s):s is string=>!!s))];
  const chip=(key:string,label:string)=>`<button type="button" data-feature-filter="${escapeText(key)}" aria-pressed="${filter===key}">${escapeText(label)}</button>`;
  const matched=review.items.some(item=>item.origin==='screen_rule');
  const engine=review.engine==='reference'?'실험 기준 기능':review.recorded||matched?'확인한 기능':review.engine==='ai'?'AI가 정리한 기능':'수집한 화면과 버튼';
  const rows=items.map(item=>{
    const need=item.condition||item.requires;
    const name=escapeText(item.name);
    const display=escapeText(cleanLabel(item.name));
    const summary=item.description??(item.success?((need?'선행 조건　'+need+' · ':'')+item.success):'');
    return `<div class="fr-item">
      <label><input type="checkbox" data-feature-name value="${name}" aria-label="${display} 범위에 포함" ${selected.has(item.name)?'checked':''} ${locked?'disabled':''}></label>
      <button type="button" data-feature-screen="${escapeText(item.url||'')}" data-feature-item="${name}" aria-pressed="false">
        <span><b>${display}</b>${item.added?'<small>직접 추가</small>':''}
        ${summary?`<span class="fr-proof">${escapeText(summary)}</span>`:''}</span>
        <span class="fr-status" data-kind="${item.status}">${statusText[item.status]}</span>
        ${icon('m9 6 6 6-6 6',16)}
      </button>
    </div>`;
  }).join('');
  return `<header><div><h3>${engine} <b>${review.items.length}</b></h3><span class="fr-count" aria-live="polite">${selected.size}개 선택</span></div>
    ${locked?'':'<button type="button" data-feature-action="all">전체 선택</button>'}</header>
    <div class="fr-filters" role="group" aria-label="기능 분류">
      ${chip('','전체')}${categories.map(c=>chip('category:'+c,c)).join('')}${chip('selected','선택한 기능')}
    </div>
    ${review.engine==='fallback'?'<p>AI 응답을 받지 못해 수집한 화면 이름을 표시해요.</p>':''}
    ${review.recheck_failed?'<p role="alert">화면을 다시 열지 못했어요. 연결과 테스트 계정을 확인해 주세요.</p>':''}
    <div class="fr-grid">${rows||(filter?'<p>선택한 기능이 없어요.</p>':'<p>수집한 화면에서 기능 이름을 찾지 못했어요. 아는 기능을 직접 추가해 주세요.</p>')}</div>`;
}

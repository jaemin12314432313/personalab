import type {Study,UXReview,ReviewIssue} from '../studio/model';
import type {Feedback} from './ReportAnalysis';
import {screenName} from './ReportAnalysis';
import type {Visit} from './ReviewScreens';

export const esc=(s:unknown)=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const paths={
  right:'m9 5 7 7-7 7',flag:'M5 21V4c4-4 10 4 15 0v10c-5 4-11-4-15 0',
  zoom:'M4 9V4h5M15 4h5v5M4 15v5h5M15 20h5v-5',tick:'m5 12 4 4L19 6',
  info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5m0-9v.4',
  screen:'M3 4h18v13H3zM8 21h8M12 17v4',down:'m6 10 6 6 6-6',
  group:'M16 21a7 7 0 0 0-14 0M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M16 3a4 4 0 0 1 0 8m1 3q5 1 5 7',
  time:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  exit:'M11 3H6q-2 0-2 2v14q0 2 2 2h5M9 12h13m-5 5 5-5-5-5'
};
export const icon=(k:keyof typeof paths,n=17)=>`<svg width="${n}" height="${n}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
export const hint=(s:string)=>`<div class="hint">${icon('info',16)}${esc(s)}</div>`;
export const meter=(n:number,total:number,color='var(--blue)')=>`<span class="bar" aria-hidden="true"><b style="width:${total?Math.min(100,100*n/total):0}%;background:${color}"></b></span>`;
export const heading=(title:string,count:string,aside='')=>`<div class="headline"><h2>${title}<em>${count}</em></h2><div class="aside">${aside}</div></div>`;
export const visitName=(f:Feedback,v:Visit)=>esc(screenName(v,f.screens.visits));
export function visitor(s:Study,id:number){
  const age=s.personas.find(p=>p.id===id)?.attributes.profile?.age;
  return `<b>${esc(s.results.find(q=>q.id===id)?.persona_id||id)}</b>${age?`<small>${esc(age)}세</small>`:''}`;
}
// Shorten display copy only. Matching and counts always use the recorded label.
export function shortLabel(source:string){
  if(source==='close')return '닫기';
  const label=source.replace(/\s*\(\d+\)(?=\s|$)/g,'')
    .replace(/\s+클릭 시 .+$/,'')
    .replace(/\s+(?:파일 드래그|AI 스캔으로|\(예[:시]).*$/,'')
    .replace(/^클릭하여\s+/,'').trim();
  return label.length>27?label.slice(0,26)+'…':label||source;
}

export function visibleIssue(q:ReviewIssue,r:UXReview){
  if(q.fix_status==='withheld'&&q.fix)q={...q,fix:null};
  if(!r.excluded_observations?.length)return q;
  const evidence=q.evidence.filter(e=>e.observation_index==null||!r.excluded_observations!.includes(`${e.persona_id}:${e.turn}:${e.observation_index}`));
  return evidence.length===q.evidence.length?q:{...q,evidence};
}

export function reviewAudit(r:UXReview){
  const c=r.audit_counts;
  if(!c)return [];
  const line=(keys:Record<string,string>)=>Object.entries(keys)
    .filter(([key])=>c[key]>0).map(([key,label])=>`${label} ${c[key]}건`).join(' · ');
  const coverage=line({eligible_observations:'불편 발언',confirmed_observations:'문제에 연결',
    pending_observations:'추가 확인',...(c.excluded_observations===undefined
      ? {omitted_observations:'미반영'} : {excluded_observations:'검토 후 제외'})});
  return [coverage,line({candidates:'평가 후보',checked:'대조',unchecked:'대조 못 함',merged:'중복 통합',excluded:'후보 제외'}),
    line({removed_refs:'관찰 근거 제외',unrelated_quotes:'무관한 인용 제외',removed_guides:'평가 가이드 제외',removed_fix_guides:'제안 가이드 제외'}),line({fix_checked:'개선안 대조',fix_rechecked:'개선안 재검토'})].filter(Boolean);
}

export function proposalStatus(q:ReviewIssue){
  switch(q.fix_status){
    case 'withheld':return '';
    case 'evidence_pending':return '문제의 근거를 확인하고 있어요.';
    case 'unchecked':return '제안 생성 또는 최종 검증을 마치지 못했습니다.';
    default:return '저장된 개선안 없음';
  }
}

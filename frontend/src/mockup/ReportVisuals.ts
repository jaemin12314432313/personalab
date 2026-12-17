import {personaId,type BrowserEvidence,type Study} from '../studio/model';
import {controlStats,reactionGrid,type ControlStats} from './ElementAnalysis';
import {outcome} from './ReportModel';
import {screenName,type Feedback} from './ReportAnalysis';
import type {Visit} from './ReviewScreens';
import './report-visuals.css';

const esc=(x:unknown)=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const qty=(n:number)=>n?`<b>${n}</b>`:'<span class="vx-zero">0</span>';
const icons=new Map([['notifications','알림'],['storefront','점포'],['add_a_photo','사진 추가'],['photo_camera','카메라'],['chevron_right','다음'],['arrow_back','뒤로'],['home','홈'],['close','닫기'],['edit','수정']]);
function displayName(text:string,max=55){
  if(text.startsWith('클릭하여 AI 스캔 실행 '))return 'AI 스캔 실행';
  const label=icons.get(text)||text;
  return label.length>max?label.slice(0,max-1)+'…':label;
}
type ShotElement=BrowserEvidence['screen']['elements'][number];

// 좌표가 실제 캡처 안에 있을 때만 강조한다. 이미지 비율은 보존한다.
export function elementImage(shot:BrowserEvidence|undefined,el?:ShotElement){
  const b=el?.rect,v=shot?.screen.viewport;
  if(!shot?.image||el?.in_view===false||!v||!b||!(v.width>0&&v.height>0))return;
  const left=Math.max(0,b.x),top=Math.max(0,b.y);
  const w=Math.min(v.width,b.x+b.width)-left,h=Math.min(v.height,b.y+b.height)-top;
  if(!(w>0&&h>0)||![left,top,w,h,v.width,v.height].every(Number.isFinite))return;
  const mark=`<i class="vx-outline" style="left:${100*left/v.width}%;top:${100*top/v.height}%;width:${100*w/v.width}%;height:${100*h/v.height}%"></i>`;
  const cw=Math.min(v.width,Math.max(w+20,Math.min(200,v.width*.6),h*2));
  const ch=Math.min(v.height,Math.max(Math.min(h+20,cw*.48),cw*.2));
  const x=Math.max(0,Math.min(v.width-cw,left+(w-cw)/2));
  const y=Math.max(0,Math.min(v.height-ch,top+(h-ch)/2));
  const crop=`<button type="button" data-rd-zoom class="rd-crop vx-crop" aria-label="선택 영역 확대" style="aspect-ratio:${cw}/${ch};--vx-ratio:${cw/ch}"><img src="${esc(shot.image)}" alt="" style="width:${100*v.width/cw}%;height:${100*v.height/ch}%;left:${-100*x/cw}%;top:${-100*y/ch}%"></button>`;
  return {mark,crop};
}

function elementTable(stats:ControlStats,total:number,selected:number,print:boolean){
  const extra=stats.data.some(x=>x.other);
  const rows=stats.data.map((row,i)=>{
    const name=displayName(row.label);
    const title=print?esc(name):`<button type="button" data-vx-element="${i}" data-rv-focus="vx-element-${i}" title="${esc(row.label)}" aria-pressed="${selected===i}">${esc(name)}</button>`;
    const bar=`<span class="vx-volume"><i style="--pct:${100*row.used.size/Math.max(1,total)}%"></i>${row.used.size}명</span>`;
    return `<tr class="${i===selected?'vx-current':''}"><th scope="row">${title}</th>
      <td>${bar}</td><td>${qty(row.count)}</td><td>${qty(row.inputs)}</td>${extra?`<td>${qty(row.other)}</td>`:''}
      <td>${qty(row.repeated)}</td>
      <td class="vx-negative">${stats.reactions?qty(row.friction.size):'—'}</td>
      <td class="vx-positive">${stats.reactions?qty(row.positive.size):'—'}</td></tr>`;
  }).join('');
  return `<div class="vx-scroll" role="region" aria-label="요소별 행동 표" tabindex="0"><table class="vx-table vx-elements" aria-label="요소별 행동 분석">
    <thead><tr><th scope="col">화면 요소</th><th scope="col">사용 인원</th><th scope="col">클릭<small>회</small></th><th scope="col">입력<small>회</small></th>${extra?'<th scope="col">기타<small>회</small></th>':''}
    <th scope="col">반복 클릭<small>명</small></th><th scope="col">불편<small>명</small></th><th scope="col">긍정<small>명</small></th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

export function elementsView(s:Study,f:Feedback,v:Visit,index=0,print=false){
  const stats=controlStats(s,f,v);
  const label=screenName(v,f.screens.visits);
  const selected=stats.data[index]?index:0;
  const row=stats.data[selected];
  if(!row&&print)return '';
  const point=row?.action||row?.sample;
  const shot=point?.shot||v.capture;
  const zoom=elementImage(shot,point?.target);
  const preview=shot?.image&&!print?`<figure>
    <button type="button" class="vx-shot" data-ur-zoom aria-label="${esc(label)} 전체 화면 확대">
     <span class="vx-frame"><img src="${esc(shot.image)}" alt="${esc(label)} 화면">${zoom?.mark||''}</span>
     <span>확대 ↗</span></button>
    <figcaption>${point?row.action?'조작 직전 화면':'수집 화면':'대표 화면'}${point&&!zoom?' · 위치 정보 없음':''}</figcaption>
  </figure>`:'';
  const notes=[
    '같은 화면의 동일 명칭 합산','반복 클릭은 2회 이상 클릭한 인원',
    stats.reactions?'요소명이 일치하는 반응만 집계':'— 요소에 연결된 반응 없음',
    stats.unlinked?`대상 미확인 행동 ${stats.unlinked}회 제외`:'',
    stats.unmatched?`요소 미연결 반응 ${stats.unmatched}건 별도 집계`:''
  ];
  const total=v.analyzed.size;
  const select=print?`<span>${esc(label)}</span>`:`<select aria-label="분석할 화면" data-ar-select data-rv-focus="ar-flow">${f.screens.visits.map((item,i)=>`<option value="${i}" ${item===v?'selected':''}>${esc(screenName(item,f.screens.visits))}</option>`).join('')}</select>`;
  return `<section class="vx vx-control">
    <header><h3>요소별 행동 분석 ${select}</h3><div>분석 ${total}명 · 사용 요소 <b>${stats.used} / ${stats.data.length}개</b></div></header>
    <div class="vx-work${preview?' vx-preview':''}">${preview}<div>
     ${row?elementTable(stats,total,print?-1:selected,print):'<p class="vx-empty">이 화면에 연결된 요소 기록이 없습니다.</p>'}
     ${row&&!print?`<div class="vx-inspect">${zoom?.crop||''}<div><strong>${esc(displayName(row.label,90))}</strong>
       <div>조작 ${row.actions}회 · 사용 ${row.used.size}명${row.seen.size?' · 화면에 표시된 기록 '+row.seen.size+'명':''}</div>
       ${row.action?`<button type="button" data-rv-record="${row.action.shot.persona_id}" data-rv-record-turn="${row.action.shot.turn+1}">행동 근거 ↗</button>`:''}</div></div>`:''}
    </div></div>
    ${row?`<p class="vx-note">${notes.filter(Boolean).join(' · ')}</p>`:''}
  </section>`;
}

const states={positive:'긍정',negative:'불편',both:'긍정·불편',neutral:'언급 없음',absent:'미방문',unknown:'기록 없음'};
export function reactionMap(s:Study,f:Feedback,print=false){
  const rows=reactionGrid(s,f);
  const labels=new Map(s.personas.map(p=>[p.id,personaId(p)]));
  const {visits}=f.screens;
  if(!visits.length||!rows.length)return '';
  const size=print?6:visits.length;
  const parts=[];
  for(let start=0;start<visits.length;start+=size){
    const screens=visits.slice(start,start+size);
    const headers=screens.map((v,i)=>{
      const text=esc(screenName(v,visits));
      return `<th scope="col">${print?text:`<button type="button" data-ri-screen="${start+i}">${text} ↗</button>`}</th>`;
    });
    const body=rows.map(({id,result,cells})=>{
      const name=esc(labels.get(id)||result?.persona_id);
      const end=outcome(result);
      const codes=cells.slice(start,start+size).map(({state,last,turn,v})=>{
        const dropped=last&&end==='drop';
        const label=states[state as keyof typeof states];
        const text=state==='absent'?'—':state==='unknown'?'?':state==='neutral'?'·':label;
        const attr=`class="vx-cell vx-${state}${dropped?' vx-exit':''}" aria-label="${name} · ${esc(screenName(v,visits))} · ${label}${dropped?' · 자발적 이탈':''}"`;
        const value=`${text}${dropped?'<small>이탈</small>':''}`;
        return `<td>${turn!=null&&!print?`<button type="button" ${attr} data-rv-record="${id}" data-rv-record-turn="${turn}">${value}</button>`:`<span ${attr}>${value}</span>`}</td>`;
      });
      return `<tr><th scope="row">${name}</th>${codes.join('')}</tr>`;
    });
    parts.push(`<div class="vx-scroll" role="region" aria-label="화면별 반응 비교" tabindex="0"><table class="vx-table vx-map" aria-label="페르소나별 화면 반응">
    <thead><tr><th scope="col">페르소나</th>${headers.join('')}</tr></thead><tbody>${body.join('')}</tbody></table></div>`);
  }
  return `<section class="vx vx-reactions">
    <header><h3>페르소나별 화면 반응</h3><div>${rows.length}명 × ${visits.length}개 화면</div></header>
    <div class="vx-key"><span class="vx-positive">긍정</span><span class="vx-negative">불편</span><span class="vx-both">긍정·불편</span><b>이탈</b> · 언급 없음　— 미방문　? 기록 없음</div>
    ${parts.join('')}
    <p class="vx-note">이탈은 마지막 화면에 별도 표시합니다.${print?'':' 화면 이름을 누르면 요소별 분석으로, 반응을 누르면 해당 행동 기록으로 이동합니다.'}</p>
  </section>`;
}

// 사전 수집 목록과 별도로 실제 테스트 장면에 남은 요소만 비교한다.
export function elementCoverage(s:Study,f:Feedback,print=false){
  const visits=f.screens.visits;
  const rows=visits.flatMap((v,i)=>{
    const {used,data}=controlStats(s,f,v);
    if(!data.length)return [];
    const label=esc(screenName(v,visits));
    const remaining=data.filter(r=>!r.used.size);
    const rate=Math.round(100*used/data.length);
    const examples=remaining.map(r=>esc(displayName(r.label,25)));
    const link=print?label:`<button type="button" data-ri-screen="${i}">${label} ↗</button>`;
    return [`<tr><th scope="row">${link}</th><td>${used} / ${data.length}개</td>
      <td><span class="vx-volume"><i style="--pct:${rate}%"></i>${rate}%</span></td>
      <td>${examples.length?examples.join(' · '):'<span class="vx-zero">—</span>'}</td></tr>`];
  });
  if(!rows.length)return '';
  return `<section class="vx vx-reach"><header><h3>화면별 요소 사용 범위</h3><div>실제 탐색에서 확인한 ${rows.length}개 화면</div></header>
    <div class="vx-scroll" tabindex="0" role="region" aria-label="화면별 요소 사용 범위">
      <table class="vx-table"><thead><tr><th scope="col">화면</th><th scope="col">사용 / 확인</th><th scope="col">사용 비율</th><th scope="col">조작 기록이 없는 요소</th></tr></thead>
      <tbody>${rows.join('')}</tbody></table>
    </div><p class="vx-note">표시 또는 조작 기록이 있는 요소 중 한 번 이상 조작한 비율입니다. 같은 이름은 한 번만 세며, 사이트 전체 기능의 테스트 완료율과는 다릅니다.</p>
  </section>`;
}

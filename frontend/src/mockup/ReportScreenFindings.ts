import { personaId, type Study } from '../studio/model';
import { ageBand, checkHypothesis, dropLabel, screenTitle, type ActRecord, type analyzeReport } from './ReportModel';
import type { ButtonSignal, buttonActionsReport } from './ReportButtonActions';
import { adviceForDrop, adviceForObservation } from './ReportAdvice';
import { pageKey } from './SiteCoverage';

type Model = ReturnType<typeof analyzeReport>;
type Evaluation = Model['evaluation'][number];
type Departure = Model['findings'][number];
type Evidence = { record: ActRecord; turn?: number };
type ScreenFinding = { id: string; title: string; path: string; visitors: Set<number>; observations: Evaluation[]; departures: Departure[]; signals: ButtonSignal[] };
type ButtonReport = ReturnType<typeof buttonActionsReport>;

const esc = (value: string) => value.replace(/[&<>"']/g, char =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!,
);
const severity: Record<string, string> = { blocking: '막힘', moderate: '보통', minor: '가벼움' };
const byDimension: Record<string, string> = {
  '이해': '화면 제목과 주요 버튼의 목적이 바로 드러나도록 문구를 다듬어 보세요.',
  '길찾기': '다음에 갈 화면과 현재 위치를 메뉴와 버튼에서 확인할 수 있게 해 보세요.',
  '시각': '중요한 문구와 주요 버튼의 대비와 배치를 확인해 보세요.',
  '입력·피드백': '필수 입력과 다음 단계를 먼저 안내하고, 오류가 나면 해결 방법을 보여 주세요.',
  '신뢰': '정보가 필요한 이유와 사용 범위를 입력하기 전에 안내해 보세요.',
  '조작성': '주요 버튼을 쉽게 찾고 누를 수 있도록 위치와 크기를 확인해 보세요.',
};

function collectedScreens(study: Study, model: Model, { visits, signals }: ButtonReport) {
  const screens = new Map<string, ScreenFinding>();
  const paths = new Map((study.evidence ?? []).map(({ screen }) => [screen.id, (screen.url ?? '').replace(/^https?:\/\/[^/]+/i, '')]));
  function entry(id: string) {
    const item = screens.get(id) ?? {
      id, title: screenTitle(study, id), path: paths.get(id) ?? '', visitors: new Set(visits.get(id)),
      observations: [], departures: [], signals: [],
    };
    screens.set(id, item);
    return item;
  }
  for (const observation of model.evaluation) entry(observation.screen).observations.push(observation);
  for (const departure of model.findings) {
    const item = entry(departure.screen);
    item.departures.push(departure);
    for (const record of departure.records) item.visitors.add(record.id);
  }
  for (const signal of signals) entry(signal.screen).signals.push(signal);
  return [...screens.values()];
}

function comparableGroups(study: Study, records: ActRecord[]) {
  const profiles = new Map(study.personas.map(person => [person.id, person.attributes.profile]));
  const groupsWith = (field: 'age' | 'job_group') => {
    const groups = new Map<string, number[]>();
    for (const { id } of records) {
      const profile = profiles.get(id);
      const title = field === 'age' ? ageBand(profile?.age) : profile?.job_group?.trim();
      const label = title || '정보 없음';
      const ids = groups.get(label) ?? [];
      ids.push(id);
      groups.set(label, ids);
    }
    return [...groups].sort(([a], [b]) => a.localeCompare(b, 'ko', { numeric: true }));
  };
  const ages = groupsWith('age');
  const jobs = ages.length < 2 ? groupsWith('job_group') : [];
  return jobs.length > 1 ? { label: '직업군', groups: jobs } : { label: '연령대', groups: ages };
}

function groupComparison(study: Study, model: Model, screens: ScreenFinding[]) {
  const { label, groups } = comparableGroups(study, model.records);
  const rows = screens.flatMap(screen => {
    const issues = new Set(screen.observations.filter(item => item.polarity === 'issue').flatMap(item => item.people.map(({ record }) => record.id)));
    const dropped = new Set(screen.departures.flatMap(item => item.records.map(record => record.id)));
    return [
      { screen, metric: '불편 관찰', people: issues },
      { screen, metric: '자발적 이탈', people: dropped },
      ...screen.signals.map(signal => ({ screen, metric: `‘${signal.label}’ 클릭`, people: signal.people })),
    ].filter(row => row.people.size > 0);
  });
  const table = rows.length ? `<div class="rc-findings-table" role="region" aria-label="그룹별 관찰 표" tabindex="0">
    <table><thead><tr><th scope="col">화면 · 관찰 항목</th>${groups.map(([group, ids]) => `<th scope="col">${esc(group)}<small>${ids.length}명</small></th>`).join('')}</tr></thead>
    <tbody>${rows.slice(0, 8).map(({ screen, metric, people }) => `<tr><th scope="row">${esc(screen.title)}<small>${esc([screen.path, metric].filter(Boolean).join(' · '))}</small></th>
      ${groups.map(([, ids]) => {
        const visited = ids.filter(id => screen.visitors.has(id));
        const count = visited.filter(id => people.has(id)).length;
        return `<td data-observed="${count > 0}">${visited.length ? `${count}/${visited.length}명` : '미방문'}</td>`;
      }).join('')}</tr>`).join('')}</tbody></table></div>` : '<p class="rc-none">그룹별로 볼 수 있는 불편·이탈·클릭 기록이 없어요.</p>';
  return `<section class="rc-card rc-wide rc-finding-groups" aria-label="그룹별 관찰 차이">
    <h3>그룹별 관찰 차이</h3>
    <p class="rc-sub">${label} 기준으로 비교해요. <strong>기록이 있는 인원 / 화면 방문 인원</strong> 순서로 읽으면 돼요.${groups.length < 2 ? ' 이번 회차는 한 그룹의 기록이에요.' : ' 인원이 적은 그룹은 참고용으로 읽어 주세요.'}${rows.length > 8 ? ' 화면별 세부 근거는 아래 카드에서 볼 수 있어요.' : ''}</p>
    ${table}
  </section>`;
}

function signalEvidence(model: Model, signal: ButtonSignal): Evidence | undefined {
  const record = model.records.find(item => signal.people.has(item.id));
  const event = record?.act.events.find(item => item.screen === signal.screen && item.action === 'click' &&
    item.target?.trim().replace(/\s+/g, ' ') === signal.label);
  return record ? { record, turn: event?.turn } : undefined;
}

function recordButton(evidence: Evidence) {
  const { record, turn } = evidence;
  return `<button type="button" class="rv-text-link" data-rv-record="${record.id}"${turn === undefined ? '' : ` data-rv-record-turn="${turn}"`}>탐색 기록 보기</button>`;
}

function screenEvidence(study: Study, model: Model, screens: ScreenFinding[]) {
  const labels = new Map(study.personas.map(person => [person.id, personaId(person)]));
  const quote = ({ record, note, turn }: Evaluation['people'][number]) =>
    `<blockquote><p>“${esc(note)}”</p><footer><span>${esc(labels.get(record.id) ?? record.persona_id)} · AI 관찰</span>${recordButton({ record, turn })}</footer></blockquote>`;
  const cards = screens.map((screen, index) => {
    const { id, title, path, observations, departures, signals, visitors } = screen;
    const incident = new Set(observations.filter(item => item.polarity === 'issue').flatMap(item => item.people.map(({ record }) => record.id)));
    const exitIds = new Set(departures.flatMap(item => item.records.map(record => record.id)));
    const tags = [
      incident.size ? `불편 ${incident.size}명` : '',
      exitIds.size ? `이탈 ${exitIds.size}명` : '',
      signals.length ? `클릭 근거 ${signals.length}건` : '',
      observations.some(item => item.polarity === 'good') ? '잘 된 점' : '',
    ].filter(Boolean);
    const firstSignal = signals[0] ? signalEvidence(model, signals[0]) : undefined;
    const preferred = observations[0]?.people[0] ?? firstSignal;
    const capture = study.evidence?.find(item => item.screen.id === id && item.image &&
      item.persona_id === preferred?.record.id && item.turn + 1 === preferred.turn) ??
      study.evidence?.find(item => item.screen.id === id && item.image);
    const registered = study.screens.find(item => item.id === id);
    const image = capture?.image || registered?.image;
    const elements = capture?.screen.elements?.length ?? registered?.elements.length;
    const quoted = observations.map(item => `<div class="rc-finding-evidence-item">
      <div class="rc-finding-meta"><b>${esc(item.dimension)}</b><span>${item.polarity === 'good' ? '잘 된 점' : '불편 · ' + (severity[item.severity ?? ''] ?? '심각도 미기록')}</span><span>${item.people.length}명 기록</span>${['시각','인상'].includes(item.dimension) ? '<span>AI 인상 · 확인 필요</span>' : ''}</div>
      ${item.people.slice(0, 2).map(quote).join('')}
      ${item.people.length > 2 ? `<details class="rc-finding-quotes"><summary>다른 AI 관찰 ${item.people.length - 2}건</summary>${item.people.slice(2).map(quote).join('')}</details>` : ''}
      <button type="button" class="rv-text-link" data-rv-interview="${item.people[0].record.id}">이 사람에게 물어보기</button></div>`).join('');
    const exiting = departures.map(({ code, records }) => {
      const record = records[0], last = record.act.events.at(-1);
      const reason = last?.action === 'abandon' && last.reason ? quote({ record, note: last.reason, turn: last.turn }) : recordButton({ record, turn:last?.turn });
      return `<div class="rc-finding-evidence-item"><b>${esc(dropLabel(code))}</b><p>이 화면에서 ${records.length}명이 스스로 이탈했어요.</p>${reason}</div>`;
    }).join('');
    const clicked = signals.map(signal => {
      const evidence = signalEvidence(model, signal);
      return `<div class="rc-finding-evidence-item"><b>‘${esc(signal.label)}’ · ${signal.count}회 클릭</b>
        <p>방문 ${visitors.size}명 중 ${signal.people.size}명이 선택했어요. ${signal.mapped ? '같은 이름의 링크가' : '클릭 후 도착한 화면이'} ${signal.targetCount}곳으로 나뉘어요.</p>${evidence ? recordButton(evidence) : ''}</div>`;
    }).join('');
    return `<details class="rc-table rc-finding-screen"${index === 0 ? ' open' : ''}>
      <summary><span><b>${esc(title)}</b>${path ? `<small>${esc(path)}</small>` : ''}</span><span class="rc-finding-tags">${tags.map(tag => `<span>${tag}</span>`).join('')}<span>방문 ${visitors.size}명</span></span></summary>
      <div class="rc-finding-screen-body${image ? ' has-capture' : ''}">
        ${image ? `<figure><img src="${esc(image)}" alt="${esc(title)}" loading="lazy"><figcaption>${capture ? '탐색 중 캡처' : '등록된 화면'}${elements === undefined ? '' : ` · 조작 요소 ${elements}개`}</figcaption></figure>` : ''}
        <div class="rc-finding-evidence">${quoted}${exiting}${clicked}</div>
      </div></details>`;
  }).join('');
  return `<section class="rc-card rc-wide rc-finding-screens" aria-label="화면별 발견과 근거">
    <h3>화면별 발견과 근거</h3><p class="rc-sub">근거가 있는 화면 ${screens.length}개예요. 화면을 펼쳐 캡처와 기록을 확인하고, ‘탐색 기록 보기’로 해당 단계에 바로 갈 수 있어요.</p>
    ${cards || '<p class="rc-none">이 회차에는 화면별 관찰이나 클릭 근거가 없어요.</p>'}
  </section>`;
}

function goalClickBaseline(study: Study, model: Model, signal: ButtonSignal, urls: Map<string, string>) {
  const goal = study.workflow?.scope.goal_url;
  if (!goal || !signal.mapped || ![...signal.targets].some(target => pageKey(target) === pageKey(goal))) return '';
  const destinations = model.records.flatMap(({ act }) => {
    const first = act.events.find(event => event.screen === signal.screen && event.action === 'click');
    const url = first?.to ? urls.get(first.to) : undefined;
    return url ? [pageKey(url)] : [];
  });
  if (!destinations.length) return '';
  const direct = destinations.filter(url => url === pageKey(goal)).length;
  return `이번 회차 첫 클릭 직후 목표에 도달한 인원 ${direct}/${destinations.length}명. 첫 클릭의 도착 주소가 저장된 인원 기준이에요.`;
}

function nextImprovements(study: Study, model: Model, signals: ButtonSignal[]) {
  const urls = new Map((study.evidence ?? []).map(({ screen }) => [screen.id, screen.url ?? '']));
  const location = (id: string) => [screenTitle(study, id), urls.get(id)?.replace(/^https?:\/\/[^/]+/i, '')].filter(Boolean).join(' · ');
  const findRx = (scr: string, code?: string | null, dim?: string | null) =>
    study.prescriptions?.find(p => p.screen === scr && ((code && p.code === code) || (dim && p.dimension === dim)));
  const rxCitationMarkup = (rx?: NonNullable<Study['prescriptions']>[number]) =>
    rx?.references?.length
      ? `<ul class="rc-rag-refs">${rx.references.map(ref => `<li><b>[${esc(ref.id)}] ${esc(ref.citation)}</b> — ${esc(ref.excerpt)}</li>`).join('')}</ul>`
      : '';
  const stop = model.findings.slice(0, 3).map(({ screen, code, records }) => {
    const rx = findRx(screen, code, null);
    const adv = adviceForDrop(code);
    return {
      title: rx ? rx.summary : checkHypothesis(code),
      where: location(screen),
      detail: `${dropLabel(code)}로 ${records.length}명이 이탈했어요.`,
      change: rx ? rx.summary : adv.change,
      verify: adv.verify,
      ragHtml: rxCitationMarkup(rx),
      evidence: { record: records[0], turn: records[0].act.events.at(-1)?.turn },
    };
  });
  const seen = new Set<string>();
  const observations = model.evaluation.filter(item => item.polarity === 'issue').flatMap(item => {
    const key = JSON.stringify([item.screen, item.dimension]);
    if (seen.has(key)) return [];
    seen.add(key);
    const rx = findRx(item.screen, null, item.dimension);
    const adv = adviceForObservation(item.dimension);
    return [{
      title: rx ? rx.summary : (byDimension[item.dimension] ?? '관찰 원문에서 지적한 화면 요소를 먼저 검토해 보세요.'),
      where: location(item.screen),
      detail: `${item.dimension} 관련 불편을 ${item.people.length}명이 남겼어요. “${item.people[0].note}”`,
      change: rx ? rx.summary : adv.change,
      verify: adv.verify,
      ragHtml: rxCitationMarkup(rx),
      evidence: item.people[0],
    }];
  });
  const labels = [...signals].sort((a, b) => b.people.size - a.people.size || b.count - a.count).map(signal => {
    const generic = /^(?:자세히\s*보기|더\s*보기|보기|more|read\s*more)$/i.test(signal.label);
    const baseline = goalClickBaseline(study, model, signal, urls);
    return {
      title: `‘${signal.label}’에 목적지가 드러나는 이름을 붙여 보세요.`,
      where: location(signal.screen),
      detail: `페르소나 ${signal.people.size}명이 총 ${signal.count}회 클릭했고, ${signal.mapped ? '같은 이름의 링크가' : '클릭 후 도착한 화면이'} ${signal.targetCount}곳으로 나뉘어요.`,
      change: generic
        ? `‘${signal.label}’ 대신 각 카드 제목을 포함한 이름을 쓰세요. 예를 들어 게시물 링크는 ‘[게시물 제목] 보기’처럼 표시하고, 제목과 버튼이 같은 상세 페이지로 이어지도록 맞추세요.`
        : '동일한 이름이 붙은 항목의 도착 화면을 먼저 확인하세요. 콘텐츠가 다르면 목적지에 맞게 이름을 구체화하고, 같은 콘텐츠로 이어지는 경로라면 대표 링크로 통일해 보세요.',
      verify: baseline
        ? '같은 과제와 참여 구성으로 다시 실행해 첫 클릭 직후 목표에 도달한 인원을 비교하세요. 엉뚱한 페이지로 들어갔다가 돌아온 경로가 줄었는지도 확인하세요.'
        : '같은 시작 화면에서 원하는 목적지를 찾는 과제를 다시 실행하세요. 목적지에 바로 이어진 첫 클릭과 다른 페이지를 거쳐 돌아온 경로를 비교하세요.',
      baseline,
      ragHtml: '',
      evidence: signalEvidence(model, signal),
    };
  });
  const items = [...stop, ...observations, ...labels].slice(0, 3);
  return `<section class="rc-card rc-wide rc-finding-next" aria-label="다음 수정 제안">
    <h3>다음 수정 제안</h3><p class="rc-sub">이탈 이유, 불편 관찰, 클릭 근거 순으로 정리했어요. 한국형 4대 UI·UX 표준(KRDS · 토스 · 당근 SEED · 라인 LDS) 근거를 함께 매칭합니다.</p>
    ${items.length ? `<ol>${items.map(item => `<li>
      <header><div><h4>${esc(item.title)}</h4><p>${esc(item.where)}</p></div>${item.evidence ? recordButton(item.evidence) : ''}</header>
      <dl class="rc-advice-details">
        <div><dt>확인된 근거</dt><dd>${esc(item.detail)}</dd></div>
        <div><dt>수정 방법</dt><dd>${esc(item.change)}${item.ragHtml || ''}</dd></div>
        <div><dt>다음 회차에서 확인</dt><dd>${esc(item.verify)}${'baseline' in item && item.baseline ? `<p class="rc-advice-baseline">${esc(item.baseline)}</p>` : ''}</dd></div>
      </dl></li>`).join('')}</ol>`
      : '<p class="rc-none">수정 우선순위를 정할 수 있는 기록이 아직 없어요.</p>'}
  </section>`;
}

export function reportScreenFindings(study: Study, model: Model, buttons: ButtonReport) {
  const screens = collectedScreens(study, model, buttons);
  return groupComparison(study, model, screens) + screenEvidence(study, model, screens) + nextImprovements(study, model, buttons.signals);
}

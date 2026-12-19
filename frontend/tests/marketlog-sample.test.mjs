import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { unzipSync, strFromU8 } from 'fflate';

const files = unzipSync(readFileSync(new URL('../samples/marketlog.zip', import.meta.url)));
const raw = strFromU8(files['record.json']);
const sample = JSON.parse(raw);
const review = sample.runMeta.review;
const byStep = new Map(sample.evidence.map(frame => [frame.persona_id + '/' + (frame.turn + 1), frame]));

test('로그인 후 수집과 실행 근거가 원래 테스트의 중점 확인 항목과 연결된다', () => {
  const data = strFromU8(files['authenticated.json']);
  const {inspection, exploration, site_map: map} = JSON.parse(data);
  assert.equal(inspection.authenticated, true);
  assert.equal(exploration.pages_checked, 11);
  assert.equal(exploration.pages_failed, 0);
  assert.equal(map.feature_review.items.length, 14);
  assert.deepEqual(map.feature_review.selected, sample.workflow.scope.priorities);
  const pages = new Map(map.pages.map(p => [p.url, p]));
  assert.equal(pages.size, 5 + 11 + 2 + 4);
  for (const {image} of pages.values()) assert.deepEqual([...files[image].slice(0,2)], [255,216]);
  const items = new Map(map.feature_review.items.map(item => [item.name,pages.get(item.url)]));
  assert.equal(items.size,14);
  for (const page of items.values()) assert.ok(page?.image);
  for (const name of map.feature_review.selected) assert.ok(items.has(name));
  assert.equal(items.get('상인 홈 사진으로 상품 등록').image,'authenticated/2.jpg');
  for (const [name,turn] of [['시장 선택',12],['내 정보 점포 위치 등록',15],['내 정보 점포 정보 수정',20],['상인 홈 등록 상품 확인',39]]) {
    assert.equal(items.get(name).image,byStep.get('8881/'+turn).image);
  }
  assert.doesNotMatch(data, /localhost|\/api\/|Bearer |"(?:api_key|token|cookie|password|test_location|credentials)":/i);
});

test('마켓로그 3549 회차의 10명과 303개 캡처가 하나의 실행에 연결된다', () => {
  assert.equal(sample.runs.act, 3549);
  assert.equal(sample.personas.length, 10);
  assert.equal(sample.results.length, 10);
  assert.equal(sample.evidence.length, 303);
  assert.equal(byStep.size, 303);
  for (const person of sample.personas) {
    const result = sample.results.find(r => r.id === person.id);
    assert.equal(person.attributes.source.persona_id, result.persona_id);
    for (const event of result.act.events) {
      const frame = byStep.get(person.id + '/' + event.turn);
      assert.equal(frame.screen.id, event.screen);
      assert.equal(frame.action.action, event.action);
    }
  }
  for (const frame of sample.evidence) {
    assert.match(frame.image, /^frames\/[a-f0-9]{20}\.jpg$/);
    assert.deepEqual([...files[frame.image].slice(0, 2)], [255, 216]);
  }
  assert.doesNotMatch(raw, /\/api\/|localhost|Bearer |sk-[A-Za-z0-9]{16}|"(?:api_key|token|cookie|password|test_location)":/i);
});

test('문제 19건의 모든 근거가 올바른 사람의 해당 화면으로 이동한다', () => {
  assert.equal(review.issues.length, 19);
  assert.equal(review.issues.filter(i => i.fix_status === 'withheld').length, 5);
  for (const issue of review.issues) {
    assert.ok(issue.evidence.length);
    for (const ref of issue.evidence) {
      const frame = byStep.get(ref.persona_id + '/' + ref.turn);
      assert.equal(frame.screen.id, ref.screen);
    }
  }
});

test('로그인 전 수집 자료와 실행 중 확인된 다섯 기능을 구분한다', () => {
  const snapshot = JSON.parse(strFromU8(files['preflight.json']));
  assert.equal(snapshot.authenticated, false);
  assert.equal(snapshot.actions.length, 9);
  assert.deepEqual(snapshot.pages.map(p => p.label), ['판매자 로그인','일반 고객','회원가입','아이디 찾기','비밀번호 찾기']);
  for (const {image} of snapshot.pages) {
    assert.deepEqual([...files[image].slice(0,2)], [255,216]);
  }
  assert.deepEqual(review.feature_checks.map(c => c.preflight), ['screen','unknown','unknown','unknown','unknown']);
  assert.deepEqual(review.feature_checks.map(c => c.name), sample.workflow.scope.priorities);
  const seller = sample.results.find(r => r.persona_id === 'E0083');
  const labels = [2,15,20,27,39].map(n => byStep.get(seller.id + '/' + n).screen.label);
  assert.deepEqual(labels, ['회원가입','지도 · 위치 선택','점포 정보 수정','상인 홈','상품 상세']);
});

test('새 설정 시안의 19개 기능은 캡처에 연결되고 과거 실행의 5개 기능과 구분된다', () => {
  const setup=unzipSync(readFileSync(new URL('../samples/setup-review.zip',import.meta.url)));
  const items=JSON.parse(strFromU8(setup['items.json']));
  assert.equal(new Set(items.map(item=>item.name)).size,19);
  assert.equal(items.filter(item=>item.checked).length,19);
  for(const item of items){
    assert.ok(item.description && item.category);
    assert.ok(setup[item.img]?.length>0);
  }
  assert.equal(review.feature_checks.length,5);
});

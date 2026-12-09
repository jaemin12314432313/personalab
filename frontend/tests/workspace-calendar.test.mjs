import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { createServer } from 'vite';

const server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
const { setWorkspaceTab, selectWorkspace, workspaceContent } = await server.ssrLoadModule('/src/mockup/WorkspaceView.ts');
test.after(() => server.close());

const entry = (id, productId, testTitle, date, trashed = false) => ({
  key: `server:${id}`, server: id, productId, testTitle, name: '앱·웹',
  state: 'done', description: '설명', source: '서버', trashed,
  roundList: date ? [{ label: 'R1', studyId: id, state: 'done', stateLabel: '완료', date, dateKind: 'created' }] : undefined,
});

test('project calendar combines rounds only within the selected project', () => {
  const entries = [
    entry(1, 'first', '가입', '2026-11-01'),
    entry(2, 'first', '검색', '2026-11-10'),
    entry(3, 'second', '결제', '2026-11-12'),
    entry(4, 'first', '삭제한 테스트', '2026-11-12', true),
  ];
  selectWorkspace('server:1');
  setWorkspaceTab('cal');
  const dom = new JSDOM(workspaceContent(entries, '', 'status', true));
  try {
    const document = dom.window.document;
    assert.equal(document.querySelector('[role=tab][aria-selected=true]').textContent, '캘린더');
    assert.deepEqual([...document.querySelectorAll('.ws-cal-list .ws-cal-r strong')].map(node => node.textContent), ['가입', '검색']);
    assert.ok(document.querySelector('.ws-cal-list [data-open-server="2"]'));
  } finally { dom.window.close(); }
});

test('legacy projects use their own dates and calendars load missing server revisions', () => {
  const first = entry(11, undefined, '첫 테스트');
  const other = entry(12, undefined, '다른 테스트', '2026-11-06');
  selectWorkspace(first.key);
  setWorkspaceTab('cal');
  assert.match(workspaceContent([first, other], '', 'status', true, false, 'active', 'all', new Map()), /불러오는 중/);
  const stored = entry(11, undefined, '첫 테스트', '2026-10-07').roundList;
  const dom = new JSDOM(workspaceContent([first, other], '', 'status', true, false, 'active', 'all', new Map([[11, stored]])));
  try {
    assert.match(dom.window.document.querySelector('.ws-cal-bar b').textContent, /2026년 10월/);
    assert.deepEqual([...dom.window.document.querySelectorAll('.ws-cal-list .ws-cal-r strong')].map(node => node.textContent), ['첫 테스트']);
  } finally { dom.window.close(); }
});

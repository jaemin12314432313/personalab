# 마켓로그 10명 샘플

마켓로그 판매자 테스트 한 회차를 저장한 기록입니다. 새 테스트나 API 키 없이 실행과 리포트를 같이 수정할 수 있습니다.

## 시작하기

Node.js 22.12 이상에서 frontend 폴더를 열고 아래 명령을 실행하세요.

```sh
npm ci
npm run dev
```

터미널에 표시된 로컬 주소 뒤에 원하는 경로를 붙이세요.

- [마켓로그 체험](http://127.0.0.1:5173/?sample=marketlog#product)에서 화면 연결, 기능 확인, 대상 사용자, 참여 구성, 탐색 범위를 차례로 보거나 원하는 단계를 선택할 수 있습니다.
- [실행 재생](http://127.0.0.1:5173/?sample=marketlog#run)에서 페르소나 선택, 이전·다음, 이어서 재생, 화면 확대를 확인할 수 있습니다.
- [리포트](http://127.0.0.1:5173/?sample=marketlog#report)에서 종합 결과, 문제 및 개선안, 화면별 분석, 페르소나별 분석, PDF 출력을 확인할 수 있습니다.
- [등록 오류 장면](http://127.0.0.1:5173/?sample=marketlog#run/E0083/34)은 E0083의 34번째 행동입니다. 리포트의 행동 근거를 누르면 해당 장면으로 이동합니다. 브라우저 뒤로 가기로 리포트에 복귀할 수 있습니다.
- [가입 중단 장면](http://127.0.0.1:5173/?sample=marketlog#run/E0021/2)은 휴대폰 번호를 왜 받는지 확인하기 어려웠던 사례입니다.

직접 링크로 연 샘플에서는 서버 로그인 없이 설정 여섯 단계와 실행 기록, 리포트를 확인할 수 있습니다. [1대1 인터뷰](http://127.0.0.1:5173/?sample=marketlog#interview)는 기록 조회만 지원합니다. 로그인한 워크스페이스의 화면 연결에서 마켓로그 샘플을 선택하면 샘플 프로젝트를 등록해 수정 회차를 만들 수 있습니다. 새 AI 실행과 인터뷰는 [서버 설정](../../README.md)을 확인하세요.

## 자동 저장

- 샘플 창을 다시 열면 같은 브라우저의 마지막 단계, 선택한 캡처, 참여자, 행동, 리포트 탭으로 돌아갑니다. [이어서 보기](http://127.0.0.1:5173/?sample=marketlog#resume)는 로그인 없는 공개 샘플의 마지막 위치를 엽니다.
- 샘플의 기록 기반 인터뷰는 현재 브라우저 탭의 세션에만 보관합니다. 사용자별 체험과 로그인 없는 공개 예시는 분리됩니다. 브라우저의 사이트 저장소를 비우면 위치와 대화가 초기화되며 원본 기록은 유지됩니다.
- 실행 조건과 결과는 저장된 한 회차의 기록입니다. 실제 테스트 초안이나 서버 계정에 덮어쓰지 않습니다.

## 수정할 곳

| 항목 | 파일 |
| --- | --- |
| 샘플 진입과 전환 | src/main.tsx, src/mockup/MarketLogSample.ts |
| 설정 여섯 단계 | src/mockup/MockupApp.ts, src/mockup/WorkflowView.ts, src/mockup/FeatureReview.ts, src/mockup/AudienceBuilder.ts |
| 공통 실행 화면 | src/mockup/LiveStage.ts, src/mockup/live-stage-layout.css |
| 리포트 탭과 종합 결과 | src/mockup/ReportView.ts, src/mockup/ReportDashboard.ts |
| 상세 분석 | src/mockup/IssueBrowser.ts, src/mockup/ReportDetailViews.ts |
| PDF 내보내기 | src/mockup/ReportPrint.ts |

샘플과 실제 테스트는 mountMockup을 공유합니다. 화면을 수정하면 양쪽 모두에 반영됩니다.

## 기록 기준

- samples/marketlog.zip 안의 record.json과 frames 폴더가 한 세트입니다. 사전 수집은 preflight.json과 preflight 폴더에 별도로 보관합니다. 로그인 전 캡처 5장과 버튼 기록 9건이 있습니다. authenticated.json에는 별도로 로그인한 뒤 수집한 11개 화면 상태, 직접 확인한 2개 화면과 연결 정보가 있습니다. 기존 보조 자료의 14개 기능과 별도로 현재 설정 화면은 setup-review.zip에 있는 19개 기능과 캡처를 표시합니다. 시장 선택, 지도 위치 선택, 점포 정보 수정, 등록 상품 상세는 E0083의 12, 15, 20, 39번째 행동을 사용합니다. 중복과 로딩 화면은 미리보기에서 제외합니다. 보완 수집은 원래 평가 결과나 중점 확인 5개를 바꾸지 않습니다. 원본 서버 경로나 로그인 쿠키는 필요하지 않습니다.
- AI 페르소나 10명 중 8명은 사진 첨부, 상품 저장, 등록한 상품의 상세 확인까지 진행했고 2명은 가입 중 자발적으로 이탈했습니다. 실행 오류는 0건입니다.
- 종료 포함 303개 기록입니다. 같은 이미지는 한 번만 저장하고 회원가입 폼의 입력값은 가렸습니다. 계정 화면에 표시되는 시연상인 이름과 아이디, 010-0000으로 시작하는 번호는 실험용으로 생성한 값입니다. 점포와 상품은 시연용입니다.
- 문제 19건 중 개선안 채택 14건, 보류 5건입니다. 가상 페르소나의 관찰이므로 실제 이용자의 이탈률로 해석하지 마세요.
- evidence의 turn은 0부터, 리포트와 주소의 행동 번호는 1부터 시작합니다. persona_id는 evidence에서 내부 숫자 ID이고 results에서 표시용 코드입니다.
- `node --test tests/marketlog-sample.test.mjs`와 `npm run typecheck`로 데이터 연결과 타입을 확인할 수 있습니다.

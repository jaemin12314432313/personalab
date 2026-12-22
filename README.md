# PersonaLab

**팀 버전 업데이트** · 코딩 AI는 업데이트 후 [AGENTS.md](AGENTS.md) 첫 절에 따라 [스토리지 기기 등록](AUTO-UPLOAD.md)을 확인하세요. 처음 사용하는 PC에서는 관리자에게 전달할 64자리 해시를 표시합니다.

## 일반 웹에서 마켓로그 새 실험 시작하기

1. [개발 환경 세팅](#개발-환경-세팅)을 한 번 마치고 루트 `.env`에 본인의 `LLM_API_KEY`를 입력하세요. 기본 DB를 쓰면 별도 모델 설정과 패널 가져오기는 필요 없습니다.
2. [마켓로그 판매자 시연 서버](https://github.com/jaemin12314432313/marketlog/blob/74e163b55bea7874900d73be24a74d3ff399c14b/REHEARSAL.md)를 실행하세요. 스튜디오는 평소처럼 `backend`에서 `uvicorn app.main:app --reload`, `frontend`에서 `npm run dev`로 실행하세요.
3. [워크스페이스](http://127.0.0.1:5173/)에 로그인하고 **새 앱·웹**을 만드세요. 모바일 화면에서 아래 주소와 시연 계정(`demo`, 마켓로그에서 설정한 비밀번호)을 입력한 후 **연결하기**를 누르세요.

   ```text
   http://localhost:3000/rehearsal.html?role=merchant&ux=before
   ```

4. 기능 확인 → 대상 사용자 → 참여 구성 → 탐색 설정 → 최종 확인 순으로 진행하세요. 이전 실험에서는 기능 17개와 E0832·E0030·P042를 선택했습니다. 새로 발견하는 기능 수는 화면에 따라 달라집니다. **탐색 시작**을 누른 뒤 이번 실행에 동의하면 새 테스트가 시작됩니다.

탐색 시작 시 가상 프로필·화면·행동 기록이 OpenAI에 전송되고 비용이 발생합니다. 탐색과 평가는 `gpt-6.2-sol` 접근 권한이 필요합니다. 추정 $3에 이르면 새 호출을 중지하며 실제 청구액은 달라질 수 있습니다. 기능 확인에 동의하면 이번에 수집한 메뉴·버튼 문구와 화면별 관찰 번호를 모델로 보냅니다. 기능 확인과 인터뷰 비용은 별도입니다. 기존 `.env`는 `LLM_MODEL=gpt-6.2-sol`로 변경하고 서버를 다시 켜세요.

[실험 조건과 기존 설정 확인](docs/MARKETLOG17.md) · [기타 웹 테스트의 수동 설정](docs/SOL_LITE.md)

AI 페르소나 기반 UI·UX 탐색과 후속 인터뷰 플랫폼

> 화면은 같아도, 경험은 다르니까.

다양한 AI 페르소나가 프로토타입을 탐색하며 UI·UX의 불편을 찾고,
같은 페르소나와의 1대1 인터뷰로 그 이유를 더 살펴보는 서비스를 만듭니다.
기본 방향은 전반 탐색이며, 특별히 확인하고 싶은 부분을 선택적으로 추가합니다.

## 마켓로그 샘플 바로 보기

Node.js 22.12 이상을 준비하고 저장소 루트에서 실행하세요.

```sh
cd frontend
npm ci
npm run dev
```

[샘플 시작](http://127.0.0.1:5173/?sample=marketlog#product) · [실행 재생](http://127.0.0.1:5173/?sample=marketlog#run) · [테스트 리포트](http://127.0.0.1:5173/?sample=marketlog#report) · [기록 조회](http://127.0.0.1:5173/?sample=marketlog#interview)

터미널에 다른 포트가 표시되면 링크의 5173을 해당 포트로 바꾸세요. 샘플은 로그인이나 API 키 없이 AI 페르소나 10명의 저장된 화면과 행동을 보여줍니다. 샘플에서 설정을 바꿔도 재생할 기록은 같습니다. [샘플 구성과 기록 기준](frontend/samples/README.md)

## 다른 사이트의 새 테스트와 AI 인터뷰

1. 아래 DB 명령으로 PostgreSQL을 먼저 시작하세요. 백엔드 설정에서 루트의 `.env.example`을 `.env`로 복사하고 DB 주소와 계정 정보를 맞추세요.
2. 새 AI 실행을 원하면 `LLM_PROVIDER=openai`, `LLM_API_KEY`, `LLM_MODEL`, `AGENT_ENGINE=llm`을 설정하세요. 프로필·화면과 행동 기록을 모델에 보내도 되는 테스트에서만 `ALLOW_PERSONA_TRANSMISSION=true`로 설정하세요. 호출 비용은 해당 키 계정에 청구됩니다. 개인 키는 각 PC의 `.env`에만 보관하세요.
3. 백엔드 설치, DB 마이그레이션, Chromium 설치와 기본 패널 가져오기를 마치고 프론트와 백엔드를 각각 실행하세요. [서버 상태](http://127.0.0.1:8000/capabilities)에서 `library_count`, `persona_transmission_allowed`, `interview_llm_ready`를 확인하세요.
4. [워크스페이스](http://127.0.0.1:5173/)에서 로컬 계정을 만들고 테스트할 앱의 접속 가능한 URL을 연결하세요. 마켓로그를 새로 탐색하려면 마켓로그 앱 서버도 따로 필요합니다. 저장된 10명 샘플에는 실제 앱 서버와 로그인 계정이 포함되지 않습니다.
5. 새 테스트를 완료한 뒤 페르소나를 선택하고 1대1 인터뷰에서 ‘AI와 대화’를 고르세요. 같은 실행의 프로필, 방문 기록, 최근 문답을 바탕으로 답변합니다. 기존 팀원의 로컬 DB와 개인 대화는 복사되지 않습니다.

---

## 문서

개발 시작 전 **[UI·UX 서비스 정의와 전체 워크플로우](docs/UX_WORKFLOW.md)**와 **[개발계획서의 방향 변경 항목](docs/DEVELOPMENT_PLAN.md)**을 먼저 읽으세요. 아래 장 번호는 이전 구현을 확인할 때의 참고입니다.

| 역할 | 반드시 읽을 장 |
| --- | --- |
| 전원 | 1~3장 (무엇을·왜·사용자 흐름), 12~13장 (역할·로드맵) |
| AI / Data | 6~8장 (Persona·Ask·Act), 11장 (검증 지표) |
| 기획 / 백엔드 | 9~10장 (DB·API), 11장 (검증 설계·라벨링) |
| 프론트 | 4~5장 (화면·리포트) |

`CLAUDE.md` 에 코드 규칙과 **변경 금지 항목**이 있습니다. Claude Code를 쓴다면 자동으로 읽힙니다.

---

## 개발 환경 세팅

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 최초 설정 때만 .env.example을 복사하고 위 안내대로 값을 채우세요.
# 기존 .env가 있다면 그대로 사용하세요.
python -m playwright install chromium
alembic upgrade head
# 일반 패널이 필요한 경우만 실행합니다. 마켓로그 17개 실험은 이 명령을 건너뛰세요.
python scripts/import_persona_library.py --directory ../data/persona_engine/outputs --source-commit 9d64262608388f794abb765d8400ad1c34a2c71f
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

### DB

```bash
docker run -d --name personalab-db \
  -e POSTGRES_USER=personalab \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=personalab \
  -p 5432:5432 postgres:15
```

### 받아서 처음 실행할 때 알아둘 것

기본 패널 4개 파일과 뷰어가 포함돼 있어 초기 400명을 가져올 수 있습니다. 추가로 구축한 로컬 패널은 별도로 준비하세요. 기본 패널을 교체했다면 가져오기 명령에 해당 데이터의 커밋 ID와 실제 인원수(`--expected-total`)를 지정하세요. AI 호출 없이 개발할 때는 `AGENT_ENGINE=rule`을 사용할 수 있습니다.

---

## 브랜치 규칙

```
main              항상 동작하는 상태. 직접 push 금지
feat/<작업명>      기능 개발
fix/<작업명>       버그 수정
chore/<작업명>     설정·문서
```

PR로만 머지하고, **리뷰 1명 승인 필수**입니다.

### 브랜치 이름 예시

```
feat/study-api
feat/persona-engine
feat/agent-loop
feat/participant-view
fix/figma-parsing
```

---

### 작업 흐름

```bash
git clone https://github.com/jaemin12314432313/personalab.git   # 처음 한 번
git checkout main && git pull                                    # 작업 시작 전 최신화
git checkout -b feat/study-api                                   # 작업 브랜치
# ... 작업 · 커밋 ...
git push -u origin feat/study-api
gh pr create --base main                                         # PR 생성 → 팀장 승인 후 머지
```

머지는 팀장(`@jaemin12314432313`)이 리뷰 후 진행합니다. PR 작성자가 직접 머지하지 않습니다.

### Claude Code / Codex로 작업할 때

- Claude Code는 `CLAUDE.md`, Codex는 `AGENTS.md`를 자동으로 읽습니다. 둘 다 위 흐름대로 브랜치 → PR까지만 하도록 적혀 있습니다
- Claude Code는 `git commit`·`push`·`gh` 실행 전에 승인을 묻도록 설정되어 있습니다 (`.claude/settings.json`). **끄지 마세요**
- AI가 만든 코드도 PR 올리기 전에 본인이 한 번 읽고 올립니다

---

## 커밋 메시지

한국어로 써도 됩니다. 앞에 타입만 붙여주세요.

```
feat: 스터디 생성 API 추가
fix: Agent Loop 무한 반복 차단
chore: alembic 초기 마이그레이션
docs: 개발계획서 9장 스키마 수정
```

---

## 팀

| 코드 | 담당 |
| --- | --- |
| D1 | 데이터 파이프라인 · Persona Engine |
| D2 | 프롬프트 · Agent Loop |
| D3 | 검증 · 분석 · 라벨링 기준 |
| P1 | 백엔드 코어 (팀장) |
| P2 | Figma 연동 · 참가자 뷰 API · 리포트 API |
| P3 | 기획 · 리서치 · 참가자 운영 |
| F1 | 입력 플로우 · 참가자 화면 |
| F2 | 리포트 화면 |

---

## 주의

⚠️ **아래는 임의로 바꾸면 안 됩니다.** 자세한 내용은 `CLAUDE.md` 참조.

- 이탈 이유 카테고리 8개 (6주차 이후 동결)
- DB 스키마 (계획서 9장 기준)
- Agent Loop 종료 조건 4가지
- 가격 문항은 금액 직접 응답 방식

⚠️ **`.env` 는 절대 커밋하지 마세요.** API 키가 들어갑니다.

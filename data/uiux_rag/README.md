# 한국형 4대 UI·UX 표준 처방 지식베이스 (RAG)

PersonaLab 리포트의 구체적인 수정 처방(`ReportOut.prescriptions`)과 휴리스틱 평가(`backend/app/services/heuristic.py`)에 주입되는 4대 공식 UI·UX 디자인 가이드라인 RAG 데이터셋 및 구축 스크립트입니다.

공개본의 원자료와 검색 데이터에서는 연락처, 예시 인증값, 일부 긴 식별 문자열을 가렸습니다. 원문 대조가 필요하면 각 항목의 공식 출처를 확인하세요.

## 1. 수집·정제된 4대 표준 현황 (총 2,552개 처방 규칙 청크)

| 출처 ID | 공식 문서 / 디자인 시스템 | 원천 수집량 | 정제 처방 청크 수 | 주요 커버리지 |
| --- | --- | --- | --- | --- |
| `krds` | **행정안전부 디지털 정부서비스 UI/UX 가이드라인 (2025.08 PDF)** | 1,181쪽 원본 PDF | **900개** (`p.XX` 쪽수 보존) | 색상·명도 대비(4.5:1), 타이포, 레이아웃, 핵심 컴포넌트, 기본 패턴(동의·오류·입력폼), 서비스 패턴(검색·로그인·신청서 작성) *(공공기관 전용 배너·상징 제외)* |
| `toss` | **토스 Apps in Toss UI/UX 가이드 · TDS · Toss Tech 라이팅** | 43개 공식 마크다운/아티클 | **290개** | UX 라이팅 8원칙(해요체·능동형·결과 중심 CTA), 다크패턴 방지 정책, 모바일 해상도 및 TDS 컴포넌트 기준 |
| `daangn_seed` | **당근 SEED Design System (`llms.txt` 공식 마크다운)** | 83개 공식 문서 | **645개** | Action Button 강조 위계(High/Medium/Low), 상태 피드백, Safe Area, 로딩, 파운데이션 및 컴포넌트 스펙 |
| `line_lds` | **라인 디자인 시스템 (LINE Design System LDSM · LDSG)** | 103개 공식 문서 (한국어 우선) | **717개** | Text Input(실시간 에러·플레이스홀더 오용 금지), Checkbox, Popup vs Snackbar 등 컴포넌트별 Do & Don't |

- 최종 인덱스 파일: `backend/app/data/uiux_rag_corpus.json`
- 런타임 검색 모듈: `backend/app/services/uiux_rag.py` (메모리 BM25 역색인 + 이탈코드·휴리스틱·화면 요소 신호 가중치 + 4대 출처 다양성 재순위화)

## 2. 재구축 방법

```powershell
$env:PYTHONUTF8="1"
$py = "C:\personalab-main\personalab-main\.localtools\personalab\venv\Scripts\python.exe"

# 1) 온라인 3사(토스 · 당근 SEED · 라인 LDS) 최신 공개 문서 전량 수집
& $py data\uiux_rag\collect_online_sources.py

# 2) KRDS PDF(C:\personalab-main\디지털 정부서비스 UIUX 가이드라인(2025.08).pdf) 파싱 및 통합 코퍼스 생성
& $py data\uiux_rag\build_rag_corpus.py
```

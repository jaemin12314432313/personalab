import shutil
from pathlib import Path

PNG = Path("C:/personalab-main/personalab-main/frontend/public/concepts/persona-ppt/png")
OUT = PNG.parent / "final"
if OUT.exists():
    shutil.rmtree(OUT)           # 이 폴더(final)만 지운다. 매번 새로 만든다
OUT.mkdir()

# (쪽수, 파일, 소제목, 제목) — 발표 순서
ORDER = [
    (39, "01a_nvidia_slide", "페르소나 엔진", "사용 데이터 ① NVIDIA"),
    (40, "01b_media_slide", "페르소나 엔진", "사용 데이터 ② 한국미디어패널조사"),
    (41, "02a_process_flow", "페르소나 엔진", "데이터 처리 · 생성 순서"),
    (42, "03a_scoring_method", "페르소나 엔진", "특성 점수화 · 산출 방식"),
    (43, "03b_scoring_traits", "페르소나 엔진", "특성 점수화 · 9개 특성"),
    (44, "03c_process_match", "페르소나 엔진", "데이터 처리 · 인구통계 매칭"),
    (45, "04a_card_evidence", "페르소나 엔진", "카드 생성 · 데이터 근거 문장"),
    (46, "04b_card_rules", "페르소나 엔진", "카드 생성 · 설계 가설 · 행동 규칙"),
    (47, "04c_card_final", "페르소나 엔진", "카드 생성 · 최종 카드"),
    (48, "05a_distribution", "페르소나 엔진", "품질 검증 · 설문 분포와 카드 분포"),
    (49, "05a2_other_checks", "페르소나 엔진", "품질 검증 · 그 밖의 점검"),
    (50, "05b_experiment", "페르소나 엔진", "품질 검증 · AI 행동 변화 실험"),
    (51, "05c_scope", "페르소나 엔진", "품질 검증 · 검증 범위"),
    (52, "ag01_structure", "에이전트", "구성 · 탐색 에이전트와 평가 에이전트"),
    (53, "ag02_prompts", "에이전트", "구성 · 프롬프트 3종"),
    (54, "ag03_prompt_io", "에이전트", "프롬프트 구성 · 입력 5가지와 출력"),
    (55, "ag06_observe", "에이전트", "화면 관찰 · 관찰 데이터"),
    (56, "ag07_scope", "에이전트", "화면 관찰 · 범위와 안전"),
    (57, "ag08_actions", "에이전트", "행동 판단 · 행동 4가지"),
    (58, "ag10_observations", "에이전트", "행동 판단 · 관찰 기록과 응답 검증"),
    (59, "ag11_log", "에이전트", "탐색 기록 · 기록 항목과 이탈 이유 코드"),
    (60, "ag12_end", "에이전트", "탐색 기록 · 종료 조건"),
    (61, "ex1_agent_example", "에이전트", "탐색 기록 · 실행 예시 (P003)"),
    (62, "ex1b_agent_example_p004", "에이전트", "탐색 기록 · 실행 예시 (P004)"),
    (63, "ag13b_judge_input", "에이전트", "평가 에이전트 · 프롬프트"),
    (64, "ag14_eval_criteria", "에이전트", "평가 에이전트 · 기준 7개"),
    (65, "ex3_judge_result", "에이전트", "평가 에이전트 · 실행 예시 (7개 기준)"),
    (66, "ex4_judge_gap", "에이전트", "평가 에이전트 · 완주 판단과 실제 행동 (2명)"),
    (67, "ag15b_report_core", "리포트 지표", "핵심 5개"),
    (68, "ag15c_report_target", "리포트 지표", "타겟별 이탈"),
    (69, "ag15d_report_extra", "리포트 지표", "보조 3개와 구현 현황"),
    (70, "ag15e_report_basis", "리포트 지표", "근거와 한계"),
    (71, "ag16_verify_axes", "에이전트", "에이전트 검증 · 4개 축"),
    (72, "ag17_verify_results", "에이전트", "에이전트 검증 · 현재까지의 결과"),
    (73, "ag18_verify_plan", "에이전트", "에이전트 검증 · 외부 타당성 계획"),
    ("A1", "ax1_auto_checks", "부록", "자동 점검 6가지 상세"),
    ("A2", "ax3_experiment_design", "부록", "실험 설계 상세"),
    ("A3", "ax4_experiment_result", "부록", "실험 결과 · 표현 세기별"),
    ("A4", "ag13_meta_report", "부록", "실행 메타와 리포트에 쓰는 것"),
    ("A5", "ag15_eval_output", "부록", "평가 에이전트 결과 형식"),
]
missing = [f for _, f, _, _ in ORDER if not (PNG / f"{f}.png").exists()]
assert not missing, missing
rows = []
for n, f, sec, title in ORDER:
    tag = f"{n:03d}" if isinstance(n, int) else n
    shutil.copy2(PNG / f"{f}.png", OUT / f"{tag}_{f}.png")
    rows.append(f"{tag}\t{sec}\t{title}\t{f}.png")
(OUT / "목차.txt").write_text("쪽\t구분\t내용\t원본 파일\n" + "\n".join(rows) + "\n", encoding="utf-8")
print(len(ORDER), "slides ->", OUT)

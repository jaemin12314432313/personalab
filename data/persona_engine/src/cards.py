import re

import pandas as pd

from . import config as C

APP_KW = ["앱", "어플", "애플리케이션", "스마트폰", "유튜브", "넷플릭스", "웹툰", "게임", "SNS", "인스타",
          "온라인", "배달", "쇼핑", "구독", "스트리밍", "커뮤니티", "영상", "OTT", "결제", "검색",
          "메신저", "카카오", "네이버", "틱톡"]
MONEY = re.compile(r"\d[\d,.]*\s*(원|만원|천원|%|퍼센트)")      # 금액·비율 숫자가 든 문장은 쓰지 않는다
HEALTH = re.compile(C.HEALTH_PATTERN)                          # 건강 서술 문장도 쓰지 않는다

# 카드 문장 표 (v0.3). 평가 · 인터뷰 프롬프트와 공유하므로 바꾸면 config.SCORING_VERSION을 올린다.
# 가격 민감도 · OTT 결제 방식 문장은 v0.2부터 카드에 쓰지 않는다 (제품이 가격을 묻지 않음).
LEARN_S = {"높음": "새 앱에 금방 익숙해지고 사용법을 따로 찾아보지 않는다.",
           "중간": "새 앱은 익숙한 화면이면 바로 쓰고, 낯선 화면에서는 한두 번 헤맨 뒤 익힌다.",
           "낮음": "낯선 화면이 나오면 어디를 눌러야 할지 자주 망설인다."}
INFO_S = {"높음": "처음 보는 서비스는 출처와 근거를 확인하고, 광고처럼 보이는 문구는 의심한다.",
          "중간": "안내 문구는 믿고 따르지만, 결제나 개인정보 같은 중요한 내용은 한 번 더 확인한다.",
          "낮음": "화면에 나온 안내와 문구를 그대로 믿는다."}
TX_S = {"높음": "온라인 쇼핑 · 예약 · 간편결제가 익숙해 가입과 결제 절차를 빠르게 넘긴다.",
        "중간": "온라인 쇼핑과 예약은 해 봤지만, 처음 보는 절차는 천천히 확인한다.",
        "낮음": "온라인으로 결제하거나 예약하는 일이 드물어, 절차가 길면 부담스러워한다."}
AI_S = {"이용": "생성형 AI 서비스를 직접 써 봤다.",
        "앎": "생성형 AI가 무엇인지는 알지만 직접 써 보지는 않았다.",
        "들어봄": "생성형 AI는 들어 봤지만 잘 모른다.",
        "모름": "생성형 AI가 무엇인지 잘 모른다."}
SKILL_S = {"낮음": "스마트폰 설정을 바꾸거나 앱을 설치하는 일은 혼자 하기 어려워한다.",
           "중간": "스마트폰으로 자주 하는 일은 하지만, 설정을 바꾸는 일은 서툴다.",
           "충분": "스마트폰 설정을 바꾸거나 앱을 설치하는 일은 혼자 능숙하게 한다."}   # v0.3.3: 9개 특성 모두 문장으로 쓴다
# 표시용: NVIDIA province 약칭 -> 자연스러운 약칭
PROVINCE_DISPLAY = {"경상남": "경남", "경상북": "경북", "충청남": "충남", "충청북": "충북",
                    "전라남": "전남", "전라북": "전북"}
NO_FIELD = {"해당없음", ""}                                    # 전공 계열 없음 (전문대 등)

NOVELTY_LEVEL = {"높음": "신제품이나 새 기능이 나오면 구매를 서두르는 편이다.",     # 문항(소비자 혁신성: 신제품 구매)에 맞춘 표현 (v0.3.2)
                 "중간": "신제품이나 새 기능이 나와도 필요하다고 느낄 때 사는 편이다.",     # v0.3.3: 중간·낮음도 문장으로 쓴다
                 "낮음": "신제품이나 새 기능이 나와도 바로 사지는 않는 편이다."}
NOVELTY_S = NOVELTY_LEVEL["높음"]
# v0.3: 막혔을 때 도움을 받을 수 있는가 (기술 수용도 문항). 포기 여부를 정하지 않고 상황만 적는다
HELP_S = {"높음": "화면에서 막히면 주변에 물어볼 사람이 있다.",
          "중간": "화면에서 막히면 직접 찾아보거나 주변에 물어보기도 한다.",
          "낮음": "화면에서 막혀도 도와줄 사람이 마땅치 않아 혼자 해결해야 한다."}
APP_PREFIX = "평소 "                                           # 자주 쓰는 앱 문장의 시작 (뷰어가 행동 문장으로 가른다)


def app_sentence(habit) -> str:
    if not isinstance(habit, str) or not habit.strip():
        return ""
    return f"{APP_PREFIX}{habit} 앱을 주로 써서, 그 앱들의 화면 방식에 익숙하다."


def learn_line(le: str, ds: str, ns: str) -> str:
    """학습 용이성 문장. 낮음일 때 다른 특성과 어긋나 보이지 않게 한 문장으로 잇는다 (v0.3.1)."""
    if le != "낮음":
        return LEARN_S[le]
    lead = []
    if ds == "충분":
        lead.append("스마트폰 조작은 익숙하고")
    if ns == "높음":
        lead.append("신제품이나 새 기능에는 관심이 많지만")
    if not lead:
        return LEARN_S["낮음"]
    return " ".join(lead) + ", 낯선 화면에서는 어디를 눌러야 할지 자주 망설인다."


def tx_line(ot: str, le: str) -> str:
    """온라인 거래 문장. 낯선 화면에서 망설이는 사람은 '익숙한 절차'만 빠르게 넘긴다고 쓴다 (v0.3.1)."""
    if ot == "높음" and le == "낮음":
        return "익숙한 온라인 쇼핑 · 예약 · 간편결제 절차는 빠르게 넘긴다."
    return TX_S[ot]


def privacy_line(pc, ot: str, ic: str) -> str:
    """개인정보 문장. 앞 문장과 어긋나 보이면 '다만'으로 잇는다 (v0.3.1)."""
    base = privacy_sentence(pc)
    if int(pc) >= 5 and (ic == "낮음" or ot == "높음"):
        return "다만 " + base
    return base


def privacy_sentence(v) -> str:
    v = int(v)
    # 문항: 가입 시 개인정보 요구(d23003)에 더해 인터넷 프라이버시, 신원 불명자, 남은 정보, 도용 걱정 5개의 평균 (v0.3.2)
    if v >= 5:
        return "온라인에서 개인정보가 새거나 도용될까 걱정이 크고, 가입할 때 개인정보를 많이 요구하면 특히 불안하다."
    if v == 4:
        return "온라인에서 개인정보가 걱정되어, 가입 때 묻는 개인정보가 많으면 불편하다."
    if v == 3:
        return "온라인 개인정보는 보통 수준으로 걱정하고, 가입 때 입력은 보통 넘긴다."
    return "온라인 개인정보를 크게 걱정하지 않고, 가입 때 입력도 크게 신경 쓰지 않는다."


def sentences(text) -> list:
    if not isinstance(text, str):
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip() and not MONEY.search(s) and not HEALTH.search(s)]


def job_phrase(p) -> str:
    if p["job_group"] == "학생":
        return "대학원생" if p["school"] == "대학원" else "대학생" if p["school"] == "대졸" else "학생"
    if p["job_group"] == "무직·기타":
        return "현재 일을 하고 있지 않은 사람"
    return re.sub(r"^그 외\s+", "", str(p["occupation"]))      # KSCO '그 외 ○○' -> '○○' 


# v0.4: 화면에서의 행동 규칙 (설계 가설). 데이터가 아니라 설계자가 쓴 "화면 상황 -> 행동" 문장이다.
# 어떤 규칙이 붙는지는 특성 등급(데이터에서 계산)이 정하지만, 규칙의 내용은 가설이다 (docs/PERSONA_RULE_EVIDENCE.md).
# 효과 실험 7차의 B 구성(단정형 표현 + 데이터 문장 유지, 5/18 대 0/18)과 같은 문장이다.
RULE_HEADER = "화면에서의 행동 규칙(설계 가설):"
RULES = {
    "privacy": {5: "이유 설명 없이 휴대폰 번호·주소 같은 민감한 항목을 요구하면 크게 불안해하며 그만둔다.",
                4: "휴대폰 번호·주소 같은 민감한 항목을 요구하면 망설이고, 이유가 보이면 계속한다.",
                3: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다.",
                2: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다.",
                1: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다."},
    "le_grade": {"낮음": "처음 보는 화면에서 무엇을 눌러야 할지 안내가 없으면 두세 번 헤매다 그만둔다.",
                 "중간": "처음 보는 화면은 안내가 있으면 따라 하고, 없으면 한두 번 더 눌러 본다.",
                 "높음": "처음 보는 화면도 안내 없이 스스로 눌러 보며 익힌다."},
    "help_grade": {"낮음": "막혀도 도움말이나 문의가 보이지 않으면 오래 붙잡지 않고 그만둔다.",
                   "중간": "막히면 도움말을 찾아보거나 한두 번 더 시도한다.",
                   "높음": "막히면 도움말이나 주변에 물어보며 계속한다."},
    "ic_grade": {"높음": "출처가 없는 광고성 문구나 과장된 약속은 믿지 않고 다른 곳에서 확인하려 한다.",
                 "중간": "안내 문구는 믿고 따르되 결제·개인정보 같은 중요한 내용은 한 번 더 확인한다.",
                 "낮음": "일반 안내 문구는 그대로 믿고 진행한다."},
    "ot_grade": {"낮음": "입력·결제·예약 단계가 길어지면 부담을 느끼고 그만둘 수 있다.",
                 "중간": "처음 보는 절차는 천천히 확인한다.",
                 "높음": "익숙한 결제·예약 절차는 빠르게 넘긴다."},
    "ds_level": {"낮음": "인증·설치·설정 같은 단계가 나오면 혼자 하기 어렵다고 느끼고 멈춘다.",
                 "중간": "설정이나 인증이 나오면 천천히 따라 하며 한 번 더 확인한다."},     # '충분'은 규칙 없음
}


def rules_for(p) -> list:
    """카드에 붙는 행동 규칙. 개인정보·학습 용이성·도움·정보 확인·온라인 거래는 항상, 디지털 활용은 낮음·중간일 때만."""
    out = [RULES["privacy"][max(1, min(5, int(round(float(p["privacy_concern"])))))],
           RULES["le_grade"][p["le_grade"]], RULES["help_grade"][p["help_grade"]],
           RULES["ic_grade"][p["ic_grade"]], RULES["ot_grade"][p["ot_grade"]]]
    if p.get("ds_level") in RULES["ds_level"]:
        out.append(RULES["ds_level"][p["ds_level"]])
    return out


def build_card(p: pd.Series, with_rules: bool = True) -> str:
    L = [f"{int(p['age'])}세 {'남자' if p['sex'] == '남' else '여자'} {job_phrase(p)}이고 {PROVINCE_DISPLAY.get(p['province'], p['province'])} 지역에 산다."]
    bf = p.get("bachelors_field")
    if p["school"] in ("대졸", "대학원") and isinstance(bf, str) and bf.strip() not in NO_FIELD:
        L.append(f"전공 계열은 {bf.strip()}이다.")
    sent = sentences
    if p["job_group"] == "학생":                              # 학생 카드에는 구직자 서술을 넣지 않는다
        sent = lambda x: [s for s in sentences(x) if not re.search(C.JOBSEEK_PATTERN, s)]
    L += sent(p.get("persona"))[:1]
    hs = sent(p.get("hobbies_and_interests"))
    hit = [s for s in hs if any(k in s for k in APP_KW)]
    L += (hit or hs[:1])[:2]
    L.append(learn_line(p["le_grade"], p.get("ds_level"), p["ns_grade"]))
    # 디지털 활용 능력 (v0.3.3부터 충분도 쓴다). 낮음 + 충분은 학습 문장 앞머리에 이미 녹였다
    if p.get("ds_level") in SKILL_S and not (p.get("ds_level") == "충분" and p["le_grade"] == "낮음"):
        L.append(SKILL_S[p["ds_level"]])
    L.append(tx_line(p["ot_grade"], p["le_grade"]))
    L.append(INFO_S[p["ic_grade"]])
    L.append(privacy_line(p["privacy_concern"], p["ot_grade"], p["ic_grade"]))
    L.append(AI_S[p["ai_familiarity"]])
    if p.get("help_grade") in HELP_S:
        L.append(HELP_S[p["help_grade"]])
    habit = app_sentence(p.get("app_habit"))
    if habit:
        L.append(habit)
    if not (p["ns_grade"] == "높음" and p["le_grade"] == "낮음"):   # 학습 낮음 + 새것 높음은 학습 문장에 이미 녹였다
        L.append(NOVELTY_LEVEL[p["ns_grade"]])
    if with_rules:                                            # v0.4: 설계 가설 블록 (데이터 문장 뒤에 붙인다)
        L += [RULE_HEADER, *rules_for(p)]
    return "\n".join(L)


def add_cards(panel: pd.DataFrame, with_rules: bool = True) -> pd.DataFrame:
    panel = panel.copy()
    panel["card_text"] = panel.apply(lambda r: build_card(r, with_rules), axis=1)
    return panel


def _all_behavior() -> set:
    out = set(LEARN_S.values()) | set(INFO_S.values()) | set(TX_S.values()) | set(AI_S.values())
    out |= set(SKILL_S.values()) | set(HELP_S.values()) | set(NOVELTY_LEVEL.values())
    for pc in range(1, 6):
        for ot in ("낮음", "중간", "높음"):
            for ic in ("낮음", "중간", "높음"):
                out.add(privacy_line(pc, ot, ic))
    for le in ("낮음", "중간", "높음"):
        for ds in ("낮음", "중간", "충분"):
            for ns in ("낮음", "중간", "높음"):
                out.add(learn_line(le, ds, ns))
        for ot in ("낮음", "중간", "높음"):
            out.add(tx_line(ot, le))
    return out


ALL_BEHAVIOR = _all_behavior()

"""화면 수집 단계에서만 쓰는 버튼 판별, 재생 및 읽기 전용 미리보기."""

import hashlib
import json
import re
from collections import Counter

from app.core import config as c
from app.services import browser

SKIP = re.compile(
    r"로그아웃|탈퇴|재설정|초대|공유|로그인|카메라|촬영|다운로드|취소|닫기|뒤로|위치\s*(허용|공유)|"
    r"photo_camera|arrow_back|\b(?:log\s*out|sign\s*out|sign\s*in|log\s*in|invite|share|reset|"
    r"download|camera|close|cancel|back)\b",
    re.I,
)
DELETE = re.compile(r"삭제|\b(?:delete|remove)\b", re.I)
SUBMIT = re.compile(
    r"저장|완료|확정|가입|등록하기|올리기|업로드|\b(?:save|submit|confirm|upload|post)\b", re.I
)
# 텍스트가 같은 행이라도 다른 입력값·선택 항목을 표시하는 화면을 구별한다.
VIEW = r"""() => {
 const root = [...document.querySelectorAll('dialog[open],[role=dialog],[aria-modal=true]')]
   .filter(e=>e.getClientRects().length).at(-1) || document.body;
 const selector = 'input:not([type=password]):not([type=hidden]),select,textarea';
 const fields = [...root.querySelectorAll(selector)]
   .filter(e=>e.getClientRects().length).map(e=>[e.value,e.checked]);
 return [root.innerText, fields, [...root.querySelectorAll('img')].map(e=>e.getAttribute('src'))];
}"""
SCROLL = r"""({part,minimum}) => {
 const modal = [...document.querySelectorAll('dialog[open],[role=dialog],[aria-modal=true]')]
   .filter(e=>e.getClientRects().length).at(-1);
 const root = modal || document.body;
 const containers = [root, ...root.querySelectorAll('*')].filter(e=>{
   if(e.clientHeight < minimum || e.scrollHeight-e.clientHeight < minimum)return false;
   if(!['scroll','auto'].includes(getComputedStyle(e).overflowY))return false;
   const r=e.getBoundingClientRect();
   return r.bottom>0 && r.top<innerHeight && r.right>0 && r.left<innerWidth;
 });
 if(!modal && document.scrollingElement.scrollHeight-innerHeight>=minimum)
   containers.push(document.scrollingElement);
 const el=containers.sort((a,b)=>b.clientWidth*b.clientHeight-a.clientWidth*a.clientHeight)[0];
 if(!el)return false;
 const step=Math.floor(el.clientHeight*.85);
 const max=el.scrollHeight-el.clientHeight;
 if(part && (part-1)*step>=max)return false;
 el.scrollTo({top:Math.min(max,step*part),behavior:'instant'});
 return true;
}"""


async def observe(page):
    return await page.evaluate(
        browser.OBSERVE,
        {
            "snapshot": True,
            "max": c.BROWSER_MAX_ELEMENTS,
            "textLimit": c.BROWSER_MAX_TEXT,
        },
    )


async def fingerprint(page, screen):
    elements = [
        (e["kind"], e["text"], e["expanded"], e["selected"], e["pressed"])
        for e in sorted(screen["elements"], key=lambda item: item["order"])
        if not screen["dialog_description"] or e["dialog"]
    ]
    raw = json.dumps([await page.evaluate(VIEW), elements], ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def label_for(text):
    parts = text.strip().splitlines()
    if (
        len(parts) > 1
        and re.fullmatch(r"[a-z][a-z_]+", parts[0])
        and ("_" in parts[0] or re.search("[가-힣]", parts[1]))
    ):
        parts.pop(0)
    return " ".join(" ".join(parts).split())[:80] or "화면"


def policy(element, trusted):
    text = element["text"] + " " + (element.get("title") or "")
    if SKIP.search(text) or element["type"] in ("file", "reset"):
        return "skip"
    if browser.SENSITIVE.search(DELETE.sub("", text)):
        return "skip"
    if DELETE.search(text) or SUBMIT.search(text) or element["form_submit"]:
        return "preview" if trusted else "skip"
    if (
        trusted
        or element["navigation"]
        or element["kind"] == "summary"
        or (element["controls"] or element["popup"] or element["expanded"] == "false")
    ):
        return "open"
    return "skip"


def priority(element, mode):
    """일반 버튼이 많아도 주요 메뉴, 편집창, 내부 탭, 제출 경계를 먼저 확인한다."""
    if element["navigation"] or element["controls"] or element["popup"] or element["form_submit"]:
        return 0
    if element["dialog"] or mode == "preview" or element["expanded"] == "false":
        return 1
    return 2


def preview_outcome(before, screen):
    """저장 결과처럼 보이는 로컬 변경은 버리고, 대화상자와 새 양식만 표시한다."""
    new_controls = targets(screen, True).keys() - before.keys()
    if screen["dialog_description"] or any(
        label.lower() in ("취소", "cancel", "아니요", "no") for label in new_controls
    ):
        return "confirmation"
    if new_controls and any(
        e["kind"] in ("input", "textarea", "select") for e in screen["elements"]
    ):
        return "form"
    return "protected"


def targets(screen, trusted):
    counts = Counter()
    result = {}
    modal = any(e["dialog"] for e in screen["elements"])
    for e in sorted(screen["elements"], key=lambda item: item["order"]):
        if e["href"] or (modal and not e["dialog"]):
            continue
        if not (
            e["kind"] in ("button", "summary")
            or e["role"] in ("button", "tab", "menuitem", "link")
            or e["type"] in ("submit", "button", "image")
            or e["clickable"]
            and e["kind"] not in ("input", "textarea", "select")
        ):
            continue
        label = label_for(e["text"])
        counts[label] += 1
        if counts[label] > 1:
            label += f" ({counts[label]})"
        result[label] = (e, policy(e, trusted))
    return result


async def scroll_part(page, part):
    moved = await page.evaluate(SCROLL, {"part": part, "minimum": c.SNAPSHOT_SCROLL_MIN_PX})
    if moved:
        await page.wait_for_timeout(c.SNAPSHOT_SCROLL_WAIT_MS)
    return moved


async def isolate_submission(page):
    # 경로마다 별도 컨텍스트를 사용한다. 마지막 클릭 직전 GET·팝업까지 통신을 끊는다.
    # 앱 내부에서 대화상자를 그리는 동작만 관찰하고 양식의 기본 제출은 취소한다.
    await page.context.set_offline(True)
    await page.context.route("**/*", lambda route: route.abort("blockedbyclient"))
    await page.evaluate("""() => {
      document.addEventListener('submit', event => event.preventDefault(), true);
    }""")

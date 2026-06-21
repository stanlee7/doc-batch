"""한국 문서 민감정보(PII) 검출·마스킹.

설계 원칙(프라이버시 우선): 애매하면 가린다. 다만 주민등록번호는 체크섬으로
오탐을 줄인다. 마스킹된 텍스트를 LLM에 넘겨 요약문에 PII가 섞이지 않게 한다.
"""
import re
from collections import Counter

# 순서 중요: 더 구체적/긴 패턴을 먼저 적용해 부분매칭을 막는다.
# (label, compiled regex, masker)
_RRN = re.compile(r"(?<!\d)(\d{6})[-\s]?([1-4]\d{6})(?!\d)")
_BIZNO = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{5}(?!\d)")
_CARD = re.compile(r"(?<!\d)\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4}(?!\d)")
_MOBILE = re.compile(r"(?<!\d)01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}(?!\d)")
_TEL = re.compile(r"(?<!\d)0\d{1,2}[-\s.]?\d{3,4}[-\s.]?\d{4}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def _valid_rrn(s: str) -> bool:
    """주민등록번호 체크섬(가중치 합 mod 11). 형식만 맞고 체크섬 틀리면 오탐 가능성."""
    digits = re.sub(r"\D", "", s)
    if len(digits) != 13:
        return False
    weights = [2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5]
    total = sum(int(d) * w for d, w in zip(digits[:12], weights))
    check = (11 - (total % 11)) % 10
    return check == int(digits[12])


def _mask_keep_edges(s: str) -> str:
    """숫자 부분을 *로 가리되 식별 불가능하게. 형식 문자(-, 공백)는 유지."""
    return re.sub(r"\d", "*", s)


def mask_text(text: str):
    """text에서 PII를 검출·마스킹.

    Returns:
        (masked_text, findings) where findings = Counter{label: count}
    """
    findings = Counter()

    def repl(label):
        def _r(m):
            findings[label] += 1
            return f"[{label}]"
        return _r

    # 주민등록번호: 프라이버시 우선 — 패턴 매칭되면 모두 가린다.
    # (체크섬 게이트를 쓰면 '무효 체크섬인 실제 번호'를 흘릴 위험. 누락 > 오탐 위험)
    # 체크섬 통과분은 '주민등록번호', 그 외는 '주민등록번호(의심)'으로 구분 표기.
    def rrn_repl(m):
        label = "주민등록번호" if _valid_rrn(m.group(0)) else "주민등록번호(의심)"
        findings[label] += 1
        return f"[{label}]"

    masked = _RRN.sub(rrn_repl, text)
    masked = _BIZNO.sub(repl("사업자등록번호"), masked)
    masked = _CARD.sub(repl("카드번호"), masked)
    masked = _MOBILE.sub(repl("휴대폰번호"), masked)
    masked = _TEL.sub(repl("전화번호"), masked)
    masked = _EMAIL.sub(repl("이메일"), masked)
    return masked, findings


def summary_str(findings: Counter) -> str:
    """엑셀 셀용 요약: '휴대폰번호 2, 이메일 1' 또는 '없음'."""
    if not findings:
        return "없음"
    return ", ".join(f"{k} {v}" for k, v in findings.most_common())

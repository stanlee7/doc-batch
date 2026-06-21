"""Ollama 추론 엔진 래퍼: 서버 보장 + keep-warm + 공문 분석."""
import os
import re
import subprocess
import time

import requests

from . import config

PROMPT_TMPL = """다음은 한국 공공기관/협회의 공문입니다. 아래 형식으로만 답하세요. 다른 말 붙이지 마세요.

[한줄요약]: (공문 핵심을 35자 이내 한 문장으로)
[카테고리]: (다음 중 하나만 고르기 - {cats})
[핵심마감일]: (가장 중요한 신청/납부/회신 마감 기한 날짜. 단순 행사일/공사기간이면 '없음')
[담당부서]: (공문 발신 부서 또는 문의처)

--- 공문 시작 ---
{doc}
--- 공문 끝 ---
"""


def _server_up() -> bool:
    try:
        requests.get(config.OLLAMA_URL, timeout=2)
        return True
    except requests.RequestException:
        return False


def ensure_server() -> None:
    """서버가 없으면 ASCII 모델 경로로 띄운다."""
    if _server_up():
        return
    os.makedirs(config.ASCII_MODELS_DIR, exist_ok=True)
    env = dict(os.environ, OLLAMA_MODELS=config.ASCII_MODELS_DIR)
    subprocess.Popen(
        [config.ollama_exe(), "serve"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    for _ in range(30):
        if _server_up():
            return
        time.sleep(1)
    raise RuntimeError("Ollama 서버를 시작하지 못했습니다.")


def keep_warm(model: str) -> None:
    """모델을 메모리에 상주시켜 콜드스타트(첫 건 수십 초)를 제거한다."""
    requests.post(
        f"{config.OLLAMA_URL}/api/generate",
        json={"model": model, "prompt": "안녕", "stream": False,
              "keep_alive": "30m", "options": {"num_predict": 1}},
        timeout=config.REQUEST_TIMEOUT,
    )


_FIELD_RE = {
    "summary": re.compile(r"\[한줄요약\]\s*[:：]\s*(.+)"),
    "category": re.compile(r"\[카테고리\]\s*[:：]\s*(.+)"),
    "deadline": re.compile(r"\[핵심마감일\]\s*[:：]\s*(.+)"),
    "dept": re.compile(r"\[담당부서\]\s*[:：]\s*(.+)"),
}


def _parse(text: str) -> dict:
    out = {}
    for key, rx in _FIELD_RE.items():
        m = rx.search(text)
        out[key] = m.group(1).strip() if m else ""
    # 카테고리 정규화: 허용 목록 밖이면 '기타'
    cat = out.get("category", "")
    if cat not in config.CATEGORIES:
        match = next((c for c in config.CATEGORIES if c in cat), None)
        out["category"] = match or "기타"
    return out


def analyze(doc_text: str, model: str) -> dict:
    prompt = PROMPT_TMPL.format(cats=", ".join(config.CATEGORIES), doc=doc_text.strip())
    resp = requests.post(
        f"{config.OLLAMA_URL}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False,
              "keep_alive": "30m", "options": config.GEN_OPTIONS},
        timeout=config.REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    raw = resp.json().get("response", "")
    parsed = _parse(raw)
    parsed["_raw"] = raw
    return parsed

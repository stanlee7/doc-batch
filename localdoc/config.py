"""LocalDoc AI - 설정 한 곳에 모음."""
import os

# --- 모델 ---
MODEL_FULL = "gemma3:4b-it-qat"   # 분류/추출 정확도용 기본값
MODEL_FAST = "gemma3:1b-it-qat"   # 순수 요약/속도용 빠른 모드

OLLAMA_URL = "http://localhost:11434"

# --- 모델 저장 경로 (한글 계정명 회피: 반드시 ASCII 경로) ---
# 검증에서 확인된 버그: C:\Users\<한글>\.ollama 경로면 llama-server 로딩 실패.
ASCII_MODELS_DIR = r"C:\ProgramData\LocalDocAI\models"

# --- 분류 카테고리 (고정) ---
CATEGORIES = ["교육/모집", "회의/총회", "공사/시설", "행사/안내", "재정/회비", "기타"]

# --- 처리 대상 확장자 ---
SUPPORTED_EXT = {".txt", ".pdf", ".hwp", ".hwpx"}

# --- 생성 옵션 ---
GEN_OPTIONS = {"temperature": 0.2, "num_ctx": 4096}
REQUEST_TIMEOUT = 300

# --- 민감정보 마스킹 ---
ENABLE_MASKING = True          # 추출 텍스트의 PII를 가린 뒤 LLM에 전달
SAVE_MASKED_COPIES = False     # 비식별화 사본(.txt)을 _비식별화/ 폴더에 저장
MASKED_DIR_NAME = "_비식별화"


def ollama_exe() -> str:
    """설치된 ollama.exe 경로를 찾는다."""
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"),
        os.path.expandvars(r"%ProgramFiles%\Ollama\ollama.exe"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return "ollama"  # PATH에 있다고 가정

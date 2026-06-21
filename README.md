# 문서 배치 (DocBatch)

온디바이스(젬마 + Ollama) **문서 일괄 요약·분류 도구**. 폴더를 통째로 넣으면 각 공문을
요약·카테고리·핵심마감일·담당부서로 정리해 엑셀로 뽑아준다. **데이터가 기기 밖으로 안 나간다.**

## 핵심 가치
- **무료·무제한** — API 과금 0 (로컬 추론)
- **오프라인** — 네트워크 없이 동작
- **프라이버시** — 민감 행정 문서가 외부로 전송되지 않음 (정보보안 규정 대응)

## 요구 사항
- Windows + Python 3.10+
- [Ollama](https://ollama.com) 설치 후 모델 받기:
  ```
  ollama pull gemma3:4b-it-qat   # 기본(정확도)
  ollama pull gemma3:1b-it-qat   # 빠른 모드
  ```
- HWP 처리 시 한글(HWP) 설치 필요 (pyhwpx COM)

> ⚠️ **한글 윈도우 계정 주의**: 모델이 한글 경로(`C:\Users\<한글>\.ollama`)에 있으면
> llama-server 로딩이 실패한다. 모델 폴더를 **ASCII 경로**로 옮기고 `OLLAMA_MODELS`를 지정하라.
> 예: `setx OLLAMA_MODELS C:\ollama\models` (이 저장소의 `실행.bat`이 자동 설정)

## 설치
```
pip install -r requirements.txt
```

## 실행
- GUI: `실행.bat` 더블클릭 (또는 `python app.py`)
- CLI: `python cli.py <폴더> [--fast] [--no-mask] [--save-masked] [--out 결과.xlsx]`

## 배포용 단일 실행파일 (PyInstaller)
```
powershell -ExecutionPolicy Bypass -File build.ps1   # → dist\DocBatch.exe (약 50MB)
```
- 같은 exe가 **이중 모드**: 인자 없이 실행=GUI, 폴더 인자 주면=CLI (`DocBatch.exe C:\docs --fast`).
- ⚠️ `pyhwpx`가 pandas/numpy를 import → 빌드 시 pandas 제외 금지(HWP 추출 깨짐).
- frozen exe end-to-end 검증됨: txt·HWP(win32com COM)·ollama·마스킹·엑셀 전부 동작.

### 첫 실행 온보딩 (자동화됨)
GUI 첫 실행 시 환경을 점검하고, 준비 안 됐으면 **'환경 준비'** 다이얼로그가 자동으로 뜬다
([setup_env.py](localdoc/setup_env.py)). '자동 준비 시작' 한 번으로:
1. Ollama 설치 확인 → 없으면 winget 무인설치(불가 시 다운로드 페이지)
2. 모델 경로를 ASCII(`C:\ProgramData\LocalDocAI\models`)로 **영구 고정**(setx)
3. 기존 서버 종료 후 ASCII 경로로 **재기동** (트레이 앱이 한글 경로로 띄운 서버를 교체)
4. 모델 다운로드(스트리밍 진행률 표시)

> ⚠️ 핵심 함정: Ollama 설치 시 트레이 앱이 기본(한글 계정) 경로로 서버를 자동 기동한다.
> 그래서 단순 pull이 아니라 env 영구설정 + 서버 재기동이 필요하다.

## 구조
```
localdoc/
  config.py    모델·경로·카테고리 설정
  extract.py   txt/pdf/hwp → 텍스트
  engine.py    Ollama 서버 보장 + keep-warm + 공문 분석/파싱
  pipeline.py  폴더 일괄 처리 → 엑셀
  gui.py       Tkinter UI
app.py / cli.py  진입점
```

## 검증 메모
- (06-21) gemma3:4b-qat: 한국어 공문 요약·날짜추출 실무 수준. 워밍업 후 txt 4~6초/건.
- (06-21) gemma3:1b-qat: 1.2초/건으로 빠르나 분류/형식 준수 불안정 → "빠른 모드"로만.
- (06-21) 콜드스타트(첫 건 ~49초)는 `keep_warm()`으로 제거.
- (06-22) **실제 HWP/HWPX 추출 end-to-end 통과.** 표 포함 공문도 텍스트로 풀림. HWP는 COM
  오픈 오버헤드로 7~9초/건. ⚠️ `get_text_file` 기본옵션 `saveblock:true`는 선택블록만 반환 →
  전체 문서는 `option=""` + `"UNICODE"`(표/특수문자 보존) 사용.
- (06-22) 추출 텍스트에 연락처/실명 노출 확인 → **민감정보 마스킹 기능의 실수요 실증됨.**

## 민감정보 마스킹 (구현됨)
추출 → **마스킹** → LLM 분석 순서라 요약문에 PII가 섞이지 않는다.
- 검출 6종: 주민등록번호(+의심), 사업자등록번호, 카드번호, 휴대폰, 전화, 이메일
- 프라이버시 우선: RRN은 패턴 매칭 시 모두 가림(체크섬은 '주민등록번호' vs '주민등록번호(의심)' 구분 표기용)
- 오탐 0 확인: 금액·인원·날짜는 안 가림
- 엑셀 `민감정보` 컬럼에 검출 건수 리포트
- `비식별화 사본 저장` 옵션 → `_비식별화/*.txt` (관공서 데모용 킬러 기능)
- 한계: 이름(인명)은 regex로 못 잡음 → NER 필요(v1.1+)

## 로드맵
- [x] 단일 실행파일 패키징(PyInstaller) — `build.ps1`
- [x] 첫 실행 모델 자동설치 온보딩 — `setup_env.py`
- [ ] 인명(이름) 마스킹 — 경량 NER 또는 사전 기반
- [ ] 자동 분류 정확도 향상(프롬프트/few-shot)
- [ ] 명단 엑셀 → 개인별 맞춤 문구 생성
- [ ] HWP 배치 속도 최적화(한글 인스턴스 재사용)
- [ ] 드래그앤드롭 UI

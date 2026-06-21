"""폴더 일괄 처리 → 엑셀 출력."""
import os
import time

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

from . import config, engine, extract, masking


def list_documents(folder: str):
    files = []
    for root, dirs, names in os.walk(folder):
        # 출력/비식별화 폴더는 스캔에서 제외 (재처리 방지)
        dirs[:] = [d for d in dirs if d != config.MASKED_DIR_NAME]
        for n in names:
            if os.path.splitext(n)[1].lower() in config.SUPPORTED_EXT:
                files.append(os.path.join(root, n))
    return sorted(files)


def process_folder(folder: str, model: str = None, progress=None,
                   mask: bool = None, save_masked: bool = None):
    """progress(done, total, filename) 콜백 옵션. 결과 행 리스트 반환.

    mask=True면 PII를 가린 텍스트로 LLM 분석(요약문에 개인정보 미포함).
    save_masked=True면 비식별화 사본(.txt)을 _비식별화/ 폴더에 저장.
    """
    model = model or config.MODEL_FULL
    mask = config.ENABLE_MASKING if mask is None else mask
    save_masked = config.SAVE_MASKED_COPIES if save_masked is None else save_masked
    engine.ensure_server()
    engine.keep_warm(model)

    masked_dir = os.path.join(folder, config.MASKED_DIR_NAME)
    if save_masked:
        os.makedirs(masked_dir, exist_ok=True)

    docs = list_documents(folder)
    rows = []
    for i, path in enumerate(docs, 1):
        name = os.path.basename(path)
        if progress:
            progress(i - 1, len(docs), name)
        row = {"파일명": name, "경로": path}
        t0 = time.time()
        try:
            text = extract.extract_text(path)
            if not text.strip():
                raise ValueError("본문 추출 실패(빈 텍스트)")
            if mask:
                text_for_llm, findings = masking.mask_text(text)
                row["민감정보"] = masking.summary_str(findings)
                if save_masked:
                    base = os.path.splitext(name)[0]
                    with open(os.path.join(masked_dir, base + ".txt"), "w",
                              encoding="utf-8") as f:
                        f.write(text_for_llm)
            else:
                text_for_llm = text
                row["민감정보"] = "(미검사)"
            res = engine.analyze(text_for_llm, model)
            row.update({
                "한줄요약": res["summary"],
                "카테고리": res["category"],
                "핵심마감일": res["deadline"],
                "담당부서": res["dept"],
                "상태": "완료",
            })
        except Exception as e:  # noqa: BLE001 - 한 건 실패가 배치 전체를 막지 않게
            row.update({"한줄요약": "", "카테고리": "", "핵심마감일": "",
                        "담당부서": "", "민감정보": row.get("민감정보", ""),
                        "상태": f"오류: {e}"})
        row["소요(초)"] = round(time.time() - t0, 1)
        rows.append(row)
    if progress:
        progress(len(docs), len(docs), "완료")
    return rows


COLUMNS = ["파일명", "한줄요약", "카테고리", "핵심마감일", "담당부서", "민감정보", "상태", "소요(초)", "경로"]
WIDTHS = [26, 44, 12, 16, 24, 22, 14, 10, 50]


def write_excel(rows, out_path: str):
    wb = Workbook()
    ws = wb.active
    ws.title = "문서요약"
    ws.append(COLUMNS)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="center")
    for r in rows:
        ws.append([r.get(c, "") for c in COLUMNS])
    for idx, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[chr(64 + idx)].width = w
    ws.freeze_panes = "A2"
    wb.save(out_path)
    return out_path

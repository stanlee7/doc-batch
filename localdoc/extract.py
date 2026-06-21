"""문서 → 텍스트 추출. txt / pdf / hwp(x) 지원."""
import os


def extract_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        return _from_txt(path)
    if ext == ".pdf":
        return _from_pdf(path)
    if ext in (".hwp", ".hwpx"):
        return _from_hwp(path)
    raise ValueError(f"지원하지 않는 형식: {ext}")


def _from_txt(path: str) -> str:
    for enc in ("utf-8", "cp949", "utf-16"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _from_pdf(path: str) -> str:
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(path)
    chunks = []
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            tp = page.get_textpage()
            chunks.append(tp.get_text_range())
            tp.close()
            page.close()
    finally:
        pdf.close()
    return "\n".join(chunks)


def _from_hwp(path: str) -> str:
    """pyhwpx COM 자동화 (한글 설치 필요). 백그라운드로 열어 텍스트만 회수.

    주의: get_text_file 기본 option='saveblock:true'는 '선택 블록'만 반환한다.
    전체 문서를 받으려면 option=''. 'UNICODE'는 표/특수문자를 보존해 공문에 적합.
    """
    from pyhwpx import Hwp
    hwp = Hwp(visible=False)
    try:
        hwp.open(os.path.abspath(path))
        text = hwp.get_text_file("UNICODE", option="")
        return text or ""
    finally:
        hwp.clear()
        hwp.quit()

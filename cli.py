"""CLI 진입점 - 폴더 일괄 처리 테스트용.
사용: python cli.py <폴더> [--fast] [--out 결과.xlsx]
"""
import argparse
import os
import sys

from localdoc import config, pipeline


def main():
    ap = argparse.ArgumentParser(description="LocalDoc AI 일괄 처리")
    ap.add_argument("folder", help="문서가 있는 폴더")
    ap.add_argument("--fast", action="store_true", help="1b 빠른 모드")
    ap.add_argument("--no-mask", action="store_true", help="민감정보 마스킹 끄기")
    ap.add_argument("--save-masked", action="store_true", help="비식별화 사본 저장")
    ap.add_argument("--out", default=None, help="엑셀 출력 경로")
    args = ap.parse_args()

    if not os.path.isdir(args.folder):
        print(f"폴더 없음: {args.folder}")
        sys.exit(1)

    model = config.MODEL_FAST if args.fast else config.MODEL_FULL
    out = args.out or os.path.join(args.folder, "_요약결과.xlsx")

    def prog(done, total, name):
        print(f"[{done}/{total}] {name}")

    print(f"모델: {model}")
    rows = pipeline.process_folder(
        args.folder, model=model, progress=prog,
        mask=not args.no_mask, save_masked=args.save_masked)
    pipeline.write_excel(rows, out)
    print(f"\n완료 -> {out}")
    for r in rows:
        print(f"  - {r['파일명']}: {r['카테고리']} | {r['핵심마감일']} | "
              f"PII[{r.get('민감정보','')}] | {r['한줄요약']}")


if __name__ == "__main__":
    main()

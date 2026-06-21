"""진입점.
- 인자 없이 실행: GUI
- 폴더 인자 주면: CLI 모드 (frozen exe에서도 동작) — 예) LocalDocAI.exe C:\\docs --fast
"""
import sys


def main():
    if len(sys.argv) > 1:
        # windowed(=no console) 빌드에서 stdout/stderr가 None이면 print가 깨진다.
        import os
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = sys.stdout
        from cli import main as cli_main
        cli_main()
    else:
        from localdoc.gui import main as gui_main
        gui_main()


if __name__ == "__main__":
    main()

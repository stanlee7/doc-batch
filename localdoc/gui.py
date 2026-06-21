"""LocalDoc AI - Tkinter GUI (드래그 대신 폴더 선택 버튼 방식 v0)."""
import os
import threading
import traceback
import webbrowser
from datetime import datetime
from tkinter import (Tk, Toplevel, StringVar, BooleanVar, filedialog, messagebox,
                     N, S, E, W)
from tkinter import ttk

from . import config, pipeline, setup_env


class App:
    def __init__(self, root: Tk):
        self.root = root
        root.title("문서 배치 — 온디바이스 AI 문서 일괄 요약")
        root.geometry("680x440")
        root.minsize(620, 400)

        self.folder = StringVar()
        self.fast = BooleanVar(value=False)
        self.mask = BooleanVar(value=config.ENABLE_MASKING)
        self.save_masked = BooleanVar(value=config.SAVE_MASKED_COPIES)
        self.status = StringVar(value="문서 폴더를 선택하세요.")
        self.last_out = None

        frm = ttk.Frame(root, padding=16)
        frm.grid(sticky=(N, S, E, W))
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="대상 폴더").grid(row=0, column=0, sticky=W, pady=4)
        ttk.Entry(frm, textvariable=self.folder).grid(row=0, column=1, sticky=(E, W), padx=8)
        ttk.Button(frm, text="찾아보기…", command=self.pick).grid(row=0, column=2)

        opts = ttk.Frame(frm)
        opts.grid(row=1, column=1, columnspan=2, sticky=W, pady=4)
        ttk.Checkbutton(opts, text="빠른 모드 (1b)", variable=self.fast).grid(
            row=0, column=0, sticky=W, padx=(0, 14))
        ttk.Checkbutton(opts, text="민감정보 마스킹", variable=self.mask).grid(
            row=0, column=1, sticky=W, padx=(0, 14))
        ttk.Checkbutton(opts, text="비식별화 사본 저장", variable=self.save_masked).grid(
            row=0, column=2, sticky=W)

        runrow = ttk.Frame(frm)
        runrow.grid(row=2, column=1, columnspan=2, sticky=W, pady=8)
        self.run_btn = ttk.Button(runrow, text="일괄 요약 실행", command=self.run)
        self.run_btn.grid(row=0, column=0)
        self.ready_lbl = ttk.Label(runrow, text="환경 확인 중…", foreground="#888")
        self.ready_lbl.grid(row=0, column=1, padx=12)
        self.setup_btn = ttk.Button(runrow, text="환경 준비", command=self.open_setup)
        self.setup_btn.grid(row=0, column=2)

        self.bar = ttk.Progressbar(frm, mode="determinate")
        self.bar.grid(row=3, column=0, columnspan=3, sticky=(E, W), pady=4)

        ttk.Label(frm, textvariable=self.status, foreground="#444").grid(
            row=4, column=0, columnspan=3, sticky=W, pady=4)

        self.log = ttk.Treeview(
            frm, columns=("cat", "due", "pii"), show="tree headings", height=10)
        self.log.heading("#0", text="파일")
        self.log.heading("cat", text="카테고리")
        self.log.heading("due", text="마감일")
        self.log.heading("pii", text="민감정보")
        self.log.column("#0", width=240)
        self.log.column("cat", width=100)
        self.log.column("due", width=110)
        self.log.column("pii", width=160)
        self.log.grid(row=5, column=0, columnspan=3, sticky=(N, S, E, W), pady=6)
        frm.rowconfigure(5, weight=1)

        self.open_btn = ttk.Button(frm, text="결과 엑셀 열기", command=self.open_result,
                                   state="disabled")
        self.open_btn.grid(row=6, column=1, sticky=W)

        self.refresh_ready(auto_open=True)

    # ---------- 환경 준비(온보딩) ----------
    def refresh_ready(self, auto_open=False):
        def work():
            st = setup_env.check_readiness()
            self.root.after(0, self._apply_ready, st, auto_open)
        threading.Thread(target=work, daemon=True).start()

    def _apply_ready(self, st, auto_open):
        if st["ready"]:
            self.ready_lbl.config(text="● 준비 완료", foreground="#1a7f37")
            self.run_btn.config(state="normal")
            self.setup_btn.config(state="disabled")
        else:
            if not st["installed"]:
                msg = "Ollama 미설치"
            elif not st["server"]:
                msg = "Ollama 서버 꺼짐"
            else:
                msg = "모델 미설치"
            self.ready_lbl.config(text=f"● {msg} — '환경 준비' 필요", foreground="#cf222e")
            self.run_btn.config(state="disabled")
            self.setup_btn.config(state="normal")
            if auto_open:
                self.open_setup()

    def open_setup(self):
        SetupDialog(self.root, on_done=lambda: self.refresh_ready())

    def pick(self):
        d = filedialog.askdirectory(title="문서 폴더 선택")
        if d:
            self.folder.set(d)
            self.status.set(f"선택됨: {d}")

    def run(self):
        folder = self.folder.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("폴더 확인", "유효한 폴더를 선택하세요.")
            return
        self.run_btn.config(state="disabled")
        self.open_btn.config(state="disabled")
        self.log.delete(*self.log.get_children())
        threading.Thread(target=self._work, args=(folder,), daemon=True).start()

    def _work(self, folder):
        model = config.MODEL_FAST if self.fast.get() else config.MODEL_FULL
        try:
            self._set_status(f"모델 준비 중… ({model})")

            def prog(done, total, name):
                self.root.after(0, self._on_prog, done, total, name)

            rows = pipeline.process_folder(
                folder, model=model, progress=prog,
                mask=self.mask.get(), save_masked=self.save_masked.get())
            out = os.path.join(
                folder, f"_요약결과_{datetime.now():%Y%m%d_%H%M}.xlsx")
            pipeline.write_excel(rows, out)
            self.last_out = out
            self.root.after(0, self._on_done, rows, out)
        except Exception:
            err = traceback.format_exc()
            self.root.after(0, self._on_error, err)

    def _on_prog(self, done, total, name):
        self.bar.config(maximum=max(total, 1), value=done)
        self.status.set(f"[{done}/{total}] 처리 중… {name}")

    def _on_done(self, rows, out):
        for r in rows:
            self.log.insert("", "end", text=r["파일명"],
                            values=(r.get("카테고리", ""), r.get("핵심마감일", ""),
                                    r.get("민감정보", "")))
        ok = sum(1 for r in rows if r["상태"] == "완료")
        self.status.set(f"완료: {ok}/{len(rows)}건 성공  →  {os.path.basename(out)}")
        self.run_btn.config(state="normal")
        self.open_btn.config(state="normal")

    def _on_error(self, err):
        self.run_btn.config(state="normal")
        self.status.set("오류 발생")
        messagebox.showerror("오류", err[-1500:])

    def _set_status(self, msg):
        self.root.after(0, self.status.set, msg)

    def open_result(self):
        if self.last_out and os.path.exists(self.last_out):
            os.startfile(self.last_out)


class SetupDialog(Toplevel):
    """첫 실행 온보딩: 설치 → ASCII 경로 → 서버 재기동 → 모델 pull."""

    def __init__(self, parent, on_done=None):
        super().__init__(parent)
        self.on_done = on_done
        self.title("환경 준비")
        self.geometry("560x360")
        self.transient(parent)
        self.grab_set()

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="온디바이스 실행에 필요한 환경을 자동으로 준비합니다.",
                  font=("", 10, "bold")).pack(anchor=W)
        ttk.Label(frm, text=f"· Ollama 설치 확인\n· 모델 경로 ASCII 고정 ({config.ASCII_MODELS_DIR})\n"
                            f"· 서버 재기동\n· 모델 다운로드 ({config.MODEL_FULL}, 약 4GB)",
                  foreground="#444", justify="left").pack(anchor=W, pady=8)

        self.bar = ttk.Progressbar(frm, mode="determinate")
        self.bar.pack(fill="x", pady=6)
        self.msg = StringVar(value="준비되면 아래 버튼을 누르세요.")
        ttk.Label(frm, textvariable=self.msg, foreground="#444").pack(anchor=W)

        btns = ttk.Frame(frm)
        btns.pack(side="bottom", anchor=E, pady=8)
        self.start_btn = ttk.Button(btns, text="자동 준비 시작", command=self.start)
        self.start_btn.grid(row=0, column=0, padx=4)
        self.close_btn = ttk.Button(btns, text="닫기", command=self.destroy)
        self.close_btn.grid(row=0, column=1, padx=4)

    def _set(self, pct, text):
        if pct is not None and pct >= 0:
            self.bar.config(value=pct)
        self.msg.set(text)

    def start(self):
        self.start_btn.config(state="disabled")
        self.close_btn.config(state="disabled")
        threading.Thread(target=self._flow, daemon=True).start()

    def _ui(self, pct, text):
        self.after(0, self._set, pct, text)

    def _flow(self):
        try:
            # 1) 설치
            if not setup_env.is_installed():
                if setup_env.winget_available():
                    self._ui(0, "Ollama 설치 중… (winget, 수 분 소요)")
                    ok, m = setup_env.install_ollama_winget()
                    if not ok:
                        self._ui(-1, f"{m}. 다운로드 페이지를 엽니다.")
                        webbrowser.open(setup_env.OLLAMA_DOWNLOAD_URL)
                        return self._fail("Ollama 설치 후 다시 시도하세요.")
                else:
                    webbrowser.open(setup_env.OLLAMA_DOWNLOAD_URL)
                    return self._fail("Ollama를 수동 설치한 뒤 다시 시도하세요.")

            # 2) ASCII 경로 + 3) 서버 재기동
            self._ui(0, "모델 경로 고정 및 서버 재기동 중…")
            if not setup_env.restart_server_ascii():
                return self._fail("Ollama 서버 기동 실패.")

            # 4) 모델
            if not setup_env.has_model(config.MODEL_FULL):
                self._ui(0, f"모델 다운로드 중… {config.MODEL_FULL}")
                ok = setup_env.pull_model(
                    config.MODEL_FULL,
                    progress=lambda p, s: self._ui(p, f"다운로드 {p}% · {s}" if p >= 0 else f"오류: {s}"))
                if not ok:
                    return self._fail("모델 다운로드 실패.")

            self._ui(100, "준비 완료!")
            self.after(0, self._success)
        except Exception:
            self._fail(traceback.format_exc()[-600:])

    def _success(self):
        self.bar.config(value=100)
        if self.on_done:
            self.on_done()
        messagebox.showinfo("완료", "환경 준비가 끝났습니다.", parent=self)
        self.destroy()

    def _fail(self, text):
        self.after(0, lambda: (self._set(-1, text),
                               self.start_btn.config(state="normal"),
                               self.close_btn.config(state="normal")))


def main():
    root = Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()

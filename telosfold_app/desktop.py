"""Small optional Tk front end. The implementation and checks are shared with the CLI."""
from __future__ import annotations

import locale
import os
from pathlib import Path
from queue import Empty, Queue
from threading import Thread

from . import __version__
from .catalog import choose, MODULES
from .loader import attach, detach, ENTRIES
from .project import read
from .runner import apply_run, directory, history, inputs, install, lookup, resolve_protocols, undo_run

CREAM, INK, PAPER, MUTED, ORANGE = "#f6f5ed", "#113d36", "#fffefa", "#4d635c", "#e46938"


def language():
    return os.environ.get("TELOSFOLD_LANG") or locale.getlocale()[0] or "en"


def notes(record, zh=True):
    """Keep the model's estimates separate from checks observed by the host."""
    def tr(cn, en):
        return cn if zh else en

    state = record["status"]
    labels = {
        "review": tr("验收通过，等待写回", "Checked, ready to apply"),
        "applied": tr("已写回项目", "Applied to project"),
        "undone": tr("已撤回改动", "Reverted changes"),
        "blocked": tr("缺少条件，未写回", "Blocked, no changes applied"),
        "failed": tr("验收未通过，未写回", "Checks failed, no changes applied"),
        "interrupted": tr("运行中断", "Interrupted"),
        "preparing": tr("尚无完成记录", "No final result yet"),
    }
    result = [labels.get(state, state), record["idea"], ""]
    if record["attempts"]:
        last = record["attempts"][-1]
        info = last.get("reply", {})
        checks = last.get("checks", {})
        if checks:
            result.append(tr("同契实测", "Host checks"))
            for phase, rows in checks.items():
                phase = tr("原版", "Before") if phase == "before" else tr("改后", "After")
                for row in rows:
                    status = tr("通过", "pass") if row["passed"] else tr("未通过", "fail")
                    result.append(f"{phase} · {status}    {row['command']}")
        if last.get("failure"):
            result.append(last["failure"][-900:])
        if info:
            result.extend(["", tr("AI 给出的用法和约定", "Usage and criteria from the agent"),
                           *[info[k] for k in ("outcome", "acceptance", "approach", "limitations") if info.get(k)]])
    if record.get("error"):
        result.append(record["error"])
    if record.get("changed"):
        result.extend(["", tr("涉及文件", "Affected files"), *record["changed"]])
    return "\n".join([*result, "", record["id"]])


class Window:
    def __init__(self, win, root: Path, model=None, *, lang=None):
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        from tkinter.scrolledtext import ScrolledText

        self.win, self.model, self.project = win, model, root
        self.files, self.dialogs = filedialog, messagebox
        self.zh = (lang or language()).lower().startswith(("zh", "chinese"))
        tr = self.tr
        self.queue = Queue()
        self.busy, self.record, self.idea = False, None, tk.StringVar()
        self.auto = tk.BooleanVar(value=True)
        self.entry = tk.StringVar(value=ENTRIES[0])
        self.location, self.status = tk.StringVar(), tk.StringVar()
        win.title(tr("同契 · Telosfold", "Telosfold"))
        win.configure(bg=CREAM)
        win.minsize(690, 540)
        win.geometry(f"{min(920, win.winfo_screenwidth()-60)}x{min(760, win.winfo_screenheight()-94)}")
        win.protocol("WM_DELETE_WINDOW", self.close)
        font = "Microsoft YaHei UI" if os.name == "nt" else "TkDefaultFont"
        base = (font, 10)
        frame = tk.Frame(win, bg=CREAM, padx=26, pady=19)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(6, weight=1)

        def line(i, **kwargs):
            f = tk.Frame(frame, bg=CREAM)
            f.grid(row=i, column=0, sticky="ew", **kwargs)
            return f

        self.controls = []

        def button(area, text, fn, primary=False, side="left"):
            b = tk.Button(area, text=text, command=fn, font=(font, 10, "bold" if primary else "normal"),
                          padx=13, pady=7, fg="white" if primary else INK, bg=INK if primary else "#e3eae2",
                          activebackground="#c7dace", activeforeground=INK, relief="flat", bd=0,
                          highlightthickness=0, cursor="hand2")
            b.pack(side=side, padx=(0, 7) if side == "left" else (7, 0))
            self.controls.append(b)
            return b

        top = line(0, pady=(0, 12))
        logo = tk.Canvas(top, height=32, width=38, bg=CREAM, highlightthickness=0)
        logo.pack(side="left")
        logo.create_polygon(1, 4, 33, 4, 12, 16, fill=ORANGE)
        logo.create_polygon(12, 16, 33, 4, 18, 30, fill=INK)
        tk.Label(top, text=tr("同契  /  Telosfold", "Telosfold"), font=(font, 16, "bold"),
                 bg=CREAM, fg=INK).pack(side="left")
        tk.Label(top, text=f"v{__version__}    ·    {model or 'Codex'}",
                 font=base, bg=CREAM, fg=MUTED).pack(side="right")

        bar = line(1)
        button(bar, tr("选择项目", "Choose project"), self.pick)
        tk.Entry(bar, textvariable=self.location, state="readonly", readonlybackground=CREAM, fg=INK,
                 bd=0, font=base).pack(side="left", fill="x", expand=True, padx=5)
        header = line(2, pady=(16, 6))
        tk.Label(header, text=tr("想让项目多一项什么能力？", "What should this project be able to do?"),
                 font=(font, 13, "bold"), fg=INK, bg=CREAM).pack(side="left")
        toggle = tk.Checkbutton(header, text=tr("通过后自动写回", "Apply on success"), font=base, bg=CREAM,
                                activebackground=CREAM, fg=INK, variable=self.auto)
        toggle.pack(side="right")
        self.controls.append(toggle)
        ask = line(3)
        button(ask, tr("开始适配", "Build and test"), self.start, True, "right")
        self.box = tk.Entry(ask, textvariable=self.idea, bg=PAPER, fg=INK, insertbackground=INK, font=(font, 11),
                            bd=0, highlightthickness=1, highlightcolor=INK, highlightbackground="#becbc1")
        self.box.pack(side="left", fill="x", expand=True, ipady=8)
        self.box.bind("<Return>", lambda event: self.start())
        self.controls.append(self.box)
        actions = line(4, pady=(11, 4))
        button(actions, tr("查看输入", "Inputs"), self.plan)
        button(actions, tr("最近一次", "Latest"), self.latest)
        self.diff_button = button(actions, tr("看改动", "Diff"), self.diff)
        self.apply_button = button(actions, tr("写回", "Apply"), self.apply, True)
        button(actions, tr("撤回上次改动", "Undo last change"), self.undo, side="right")
        tk.Label(frame, textvariable=self.status, font=base, width=1, anchor="w", bg=CREAM,
                 fg=MUTED).grid(row=5, column=0, sticky="ew", pady=(6, 8))
        self.output = ScrolledText(frame, bg=PAPER, fg=INK, relief="flat", bd=0, padx=14, pady=10,
                                   width=1, height=4, font=base, wrap="word", spacing3=4, state="disabled")
        self.output.grid(row=6, column=0, sticky="nsew")
        foot = line(7, pady=(14, 0))
        tk.Label(foot, text=tr("已有编程 AI", "Your existing agent"), font=base, bg=CREAM, fg=INK).pack(side="left")
        self.picker = ttk.Combobox(foot, textvariable=self.entry, values=ENTRIES, state="readonly", width=13)
        self.picker.pack(side="left", padx=10)
        button(foot, tr("接入同契", "Connect"), self.connect)
        button(foot, tr("撤下同契", "Disconnect"), self.disconnect)
        self.change(root)
        self.poll()

    def tr(self, cn, en):
        return cn if self.zh else en

    def change(self, root):
        self.project = root
        self.location.set(str(root))
        self.idea.set("")
        self.record = None
        self.status.set(self.tr("只在你信任并允许交给模型的项目中使用。", "Use trusted projects you can share with the model."))
        self.show(self.tr(
            "独立适配\n选择一个小型 Python 或 Node 项目，输入一句话。例如“给这个工具加个预览”。"
            "可以先查看输入文件。开始后会把筛选的文本交给本机 Codex 所用的模型，"
            "在临时副本里运行代码与测试，并保留本地记录。取消勾选自动写回可以先看差异。"
            "\n\n使用已有的编程 AI\n下方选择项目说明文件，点“接入同契”。新开一个项目会话直接说需求。"
            "接入过程只在本地写入协议和说明。撤下同契会保留已交付的功能。"
            "\n\n现有协议\n同契、集群、执行预览、断点续跑、撤销、离线可用、增量更新。也可以提新点子。",
            "Standalone\nChoose a small Python or Node project and enter an idea, such as “Add a dry run”. "
            "Inspect the inputs first if needed. Build sends eligible text to your Codex model, runs code "
            "and tests in disposable copies and saves local history. Uncheck Apply on success to review first."
            "\n\nYour existing coding assistant\nSelect the project instructions file below and click Connect. "
            "Ask for the feature in a new project session. Connection is local. Disconnect keeps delivered features."
            "\n\nProtocols\nTelosfold, swarm, preview, resume, undo, offline and incremental. New ideas work too."))
        self.lock(False)
        self.box.focus_set()

    def show(self, text, append=False):
        self.output.configure(state="normal")
        if not append:
            self.output.delete("1.0", "end")
        self.output.insert("end", text + "\n")
        self.output.see("end" if append else "1.0")
        self.output.configure(state="disabled")

    def pick(self):
        selected = self.files.askdirectory(parent=self.win, mustexist=True, initialdir=str(self.project))
        if selected:
            self.change(Path(selected).resolve())

    def lock(self, busy):
        self.busy = busy
        for button in self.controls:
            button.configure(state="disabled" if busy else "normal")
        self.picker.configure(state="disabled" if busy else "readonly")
        if not busy:
            if not self.record or self.record["status"] != "review":
                self.apply_button.configure(state="disabled")
            if not self.record or not self.record.get("changed"):
                self.diff_button.configure(state="disabled")

    def act(self, fn):
        if self.busy:
            return
        self.lock(True)
        self.status.set(self.tr("正在处理，请稍候…", "Working…"))
        self.show("")

        def work():
            try:
                self.queue.put(("done", fn()))
            except Exception as exc:
                self.queue.put(("error", str(exc)))
        Thread(target=work, daemon=False).start()

    def poll(self):
        try:
            while True:
                event, result = self.queue.get_nowait()
                if event == "progress":
                    self.show(result, append=True)
                    continue
                if isinstance(result, dict):
                    self.record = result
                    result = notes(result, self.zh)
                self.show(result)
                if event == "error":
                    self.status.set(self.tr("未完成，请看下方说明", "Could not finish. See details below."))
                else:
                    self.status.set(result.splitlines()[0][:70] if result else "")
                self.lock(False)
        except Empty:
            pass
        self.win.after(90, self.poll)

    def plan(self):
        goal = self.idea.get().strip()
        def show_inputs():
            names, custom = resolve_protocols(self.project, goal) if goal else ((), {})
            selected = " + ".join([*(MODULES[k][0] if self.zh else k for k in names), *custom])
            title = self.tr("将交给模型的项目文件", "Project files for the model")
            return f"{title}   {selected}\n\n" + "\n".join(inputs(self.project))
        self.act(show_inputs)

    def start(self):
        goal = self.idea.get().strip()
        if self.busy:
            return
        if not goal:
            self.status.set(self.tr("先输入一个功能点子。", "Enter an idea first."))
            self.box.focus_set()
            return
        if choose(goal) == ("telosfold",):
            self.connect()
            return
        auto = self.auto.get()
        self.record = None
        self.act(lambda: install(self.project, goal, model=self.model, preview=not auto,
                                 notify=lambda msg: self.queue.put(("progress", msg))))

    def latest(self):
        def last():
            paths = history(self.project)
            return read(paths[0]) if paths else self.tr("此项目暂无记录。", "No runs here yet.")
        self.act(last)

    def apply(self):
        if self.record and self.record["status"] == "review":
            ident = self.record["id"]
            self.act(lambda: apply_run(self.project, ident))

    def diff(self):
        if self.record:
            path = directory(self.project) / self.record["id"] / "changes.diff"
            self.act(lambda: path.read_text(encoding="utf-8"))

    def undo(self):
        try:
            _, last = lookup(self.project, "undo")
        except (OSError, ValueError) as exc:
            self.show(str(exc))
            return
        if self.dialogs.askyesno(self.tr("撤回这次改动？", "Undo these changes?"),
                                "\n".join([last["idea"], "", *last["changed"]]), parent=self.win):
            self.act(lambda: undo_run(self.project, last["id"]))

    def connect(self):
        entry = self.entry.get()
        self.act(lambda: attach(self.project, entry))

    def disconnect(self):
        self.act(lambda: detach(self.project))

    def close(self):
        if self.busy:
            self.status.set(self.tr("正在处理，请结束后再关闭。", "Please wait for the current operation to finish."))
        else:
            self.win.destroy()


def launch(root, model=None):
    import tkinter as tk
    try:
        win = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(f"Cannot start the Tk desktop. Use the command line instead. {exc}") from exc
    Window(win, root, model)
    win.mainloop()
    return 0

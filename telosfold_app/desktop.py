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
from .independent import describe
from .file_effects import summary as file_summary
from .runner import (apply_run, can_answer, directory, history, inputs, install, lookup, recheck,
                     resolve_protocols, undo_run)

CREAM, INK, PAPER, MUTED, ORANGE = "#f6f5ed", "#113d36", "#fffefa", "#4d635c", "#e46938"


def language():
    return os.environ.get("TELOSFOLD_LANG") or locale.getlocale()[0] or "en"


def notes(record, zh=True):
    """Keep the model's estimates separate from checks observed by the host."""
    def tr(cn, en):
        return cn if zh else en

    state = record["status"]
    labels = {
        "confirmed": tr("本次观察符合预期，未改动项目", "Observations match, no edits"),
        "mismatch": tr("实测与预期不同，未改动项目", "Observations differ, no edits"),
        "review": tr("验收通过，等待写回", "Checked, ready to apply"),
        "applied": tr("已写回项目", "Applied to project"),
        "undone": tr("已撤回改动", "Reverted changes"),
        "blocked": tr("缺少条件，未写回", "Blocked, no changes applied"),
        "failed": tr("验收未通过，未写回", "Checks failed, no changes applied"),
        "interrupted": tr("运行中断", "Interrupted"),
        "preparing": tr("尚无完成记录", "No final result yet"),
    }
    result = [labels.get(state, state), record["idea"], ""]
    after = record["attempts"][-1].get("independent") if record["attempts"] else None
    if record.get("audit_only"):
        after = record.get("independent", {}).get("before")
    result.extend(describe(record.get("independent"), after, zh))
    if can_answer(record):
        result.append(tr("点“回答问题”即可接着做，无需重述原始想法。", "Use Answer to continue this request."))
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


def ask_one(parent, question, zh):
    """A user can type a decision or inspect the structure of an example before sending."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    from tkinter.scrolledtext import ScrolledText
    from .layout import example_answer

    def tr(cn, en):
        return cn if zh else en

    class Decision(simpledialog.Dialog):
        def body(self, body):
            tk.Label(body, text=question, wraplength=500, justify="left").pack(anchor="w", pady=6)
            self.text = ScrolledText(body, width=57, height=7, wrap="word", undo=True)
            self.text.pack(fill="both", expand=True)
            tk.Button(body, text=tr("从 JSON 提取结构…", "Read JSON layout…"),
                      command=self.select).pack(anchor="w", pady=6)
            note = tr("只提取字段名和类型，每个数组只看第一项。字段名也可能含隐私，请先检查、编辑。"
                      "点继续后将把上面的文字和原项目输入交给模型。项目内原有文件不会因此脱敏。",
                      "Only field names and types, first item per array. Keys may be private. "
                      "Review or edit before continuing. The model gets this text and the usual "
                      "project inputs. Files already in the project are unchanged.")
            tk.Label(body, text=note, justify="left", wraplength=500).pack(anchor="w", pady=3)
            return self.text

        def select(self):
            chosen = filedialog.askopenfilename(parent=self, filetypes=[("JSON", "*.json")])
            if not chosen:
                return
            try:
                sample = example_answer(Path(chosen), zh)
            except (OSError, ValueError) as exc:
                messagebox.showerror(tr("无法读取结构", "Cannot read layout"), str(exc), parent=self)
                return
            if self.text.get("1.0", "end-1c").strip():
                self.text.insert("end", "\n")
            self.text.insert("end", sample)
            self.text.see("end")

        def buttonbox(self):
            actions = tk.Frame(self)
            tk.Button(actions, text=tr("取消", "Cancel"), command=self.cancel).pack(side="left", padx=5)
            tk.Button(actions, text=tr("继续", "Continue"), command=self.ok).pack(side="left", padx=5)
            actions.pack(pady=6)
            self.bind("<Escape>", self.cancel)

        def apply(self):
            self.result = self.text.get("1.0", "end-1c").strip()

    return Decision(parent, tr("补充一个决定", "One decision")).result


class Window:
    def __init__(self, win, root: Path, model=None, *, lang=None, independent_check=False):
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        from tkinter.scrolledtext import ScrolledText

        self.win, self.model, self.project = win, model, root
        self.files, self.dialogs = filedialog, messagebox
        self.zh = (lang or language()).lower().startswith(("zh", "chinese"))
        tr = self.tr
        self.queue = Queue()
        self.busy, self.record, self.idea = False, None, tk.StringVar()
        self.auto = tk.BooleanVar(value=not independent_check)
        self.independent = tk.BooleanVar(value=independent_check)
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

        button(top, tr("离线体验", "Offline demo"), self.demo, side="right")

        bar = line(1)
        button(bar, tr("选择项目", "Choose project"), self.pick)
        tk.Entry(bar, textvariable=self.location, state="readonly", readonlybackground=CREAM, fg=INK,
                 bd=0, font=base).pack(side="left", fill="x", expand=True, padx=5)
        header = line(2, pady=(16, 6))
        tk.Label(header, text=tr("想让项目多一项什么能力？", "What would you like to add?"),
                 font=(font, 13, "bold"), fg=INK, bg=CREAM).pack(side="left")
        toggle = tk.Checkbutton(header, text=tr("通过后自动写回", "Apply on success"), font=base, bg=CREAM,
                                activebackground=CREAM, fg=INK, variable=self.auto)
        toggle.pack(side="right")
        self.controls.append(toggle)
        separate = tk.Checkbutton(header, text=tr("独立验收（多调一次 AI）", "Independent (+1 AI call)"),
                                  font=base, bg=CREAM, activebackground=CREAM, fg=INK,
                                  variable=self.independent)
        separate.pack(side="right", padx=(0, 7))
        self.controls.append(separate)
        ask = line(3)
        button(ask, tr("开始适配", "Build and test"), self.start, True, "right")
        button(ask, tr("只验收", "Audit"), lambda: self.start(audit_only=True), side="right")
        self.box = tk.Entry(ask, textvariable=self.idea, bg=PAPER, fg=INK, insertbackground=INK, font=(font, 11),
                            bd=0, highlightthickness=1, highlightcolor=INK, highlightbackground="#becbc1")
        self.box.pack(side="left", fill="x", expand=True, ipady=8)
        self.box.bind("<Return>", lambda event: self.start())
        self.controls.append(self.box)
        actions = line(4, pady=(11, 4))
        button(actions, tr("查看输入", "Inputs"), self.plan)
        button(actions, tr("最近一次", "Latest"), self.latest)
        button(actions, tr("复验已写回", "Recheck"), self.replay)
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
        self.answer_button = button(foot, tr("回答问题", "Answer"), self.answer, True, "right")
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
            "\n\n只验收\n用一次 AI 调用拟定检查，在副本中验证现有能力，不写回。独立验收会在实现前先做这一步。"
            "点“复验已写回”可在当前项目副本上重跑最近写回的独立检查，不调用 AI。"
            "\n\n使用已有的编程 AI\n下方选择项目说明文件，点“接入同契”。新开一个项目会话直接说需求。"
            "接入过程只在本地写入协议和说明。撤下同契会保留已交付的功能。"
            "\n\n现有协议\n同契、集群、执行预览、断点续跑、撤销、离线可用、增量更新。也可以提新点子。",
            "Standalone\nChoose a small Python or Node project and enter an idea, such as “Add a dry run”. "
            "Inspect the inputs first if needed. Build sends eligible text to your Codex model, runs code "
            "and tests in disposable copies and saves local history. Uncheck Apply on success to review first."
            "\n\nAudit\nCheck the existing project on a copy with one AI call. Independent mode does this before "
            "implementation. Recheck replays the last applied independent observer without an AI call."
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
            if not self.record or not can_answer(self.record):
                self.answer_button.configure(state="disabled")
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
        self.poll_id = self.win.after(90, self.poll)

    def demo(self):
        from . import demo
        self.record = None
        self.act(lambda: demo.display(demo.run(), self.zh))

    def plan(self):
        goal = self.idea.get().strip()
        def show_inputs():
            names, custom = resolve_protocols(self.project, goal) if goal else ((), {})
            selected = " + ".join([*(MODULES[k][0] if self.zh else k for k in names), *custom])
            title = self.tr("将交给模型的项目文件", "Project files for the model")
            return f"{title}   {selected}\n\n" + "\n".join(inputs(self.project))
        self.act(show_inputs)

    def answer(self):
        if not self.record or not can_answer(self.record):
            return
        text = ask_one(self.win, self.record["independent"]["question"], self.zh)
        if text and text.strip():
            self.start(audit_only=self.record.get("audit_only", False),
                       answer_to=self.record["id"], answer=text.strip())

    def start(self, *, audit_only=False, answer_to=None, answer=None):
        goal = answer or self.idea.get().strip()
        if self.busy:
            return
        if not goal:
            self.status.set(self.tr("先输入一个功能点子。", "Enter an idea first."))
            self.box.focus_set()
            return
        if not answer_to and choose(goal) == ("telosfold",):
            if audit_only:
                self.status.set(self.tr("请说明要验收的能力。", "Specify a capability to check."))
                return
            self.connect()
            return
        auto, separate = self.auto.get(), self.independent.get()
        self.record = None
        self.act(lambda: install(self.project, goal, model=self.model, preview=not (auto or audit_only),
                                 independent_check=separate, answer_to=answer_to, audit_only=audit_only,
                                 notify=lambda msg: self.queue.put(("progress", msg))))

    def replay(self):
        def run():
            result = recheck(self.project)
            label = self.tr("复验通过", "Recheck passed") if result["passed"] else self.tr("复验未通过", "Recheck failed")
            rows = [label, result["idea"], result["subject"], result["id"]]
            if result.get("file_effects"):
                rows.append(file_summary(result["file_effects"], self.zh))
            for key, ok in result["match"].items():
                rows.append(("✓ " if ok else "× ") + key)
                if not ok:
                    rows += [self.tr("预期 ", "Expected ") + str(result["expected"][key]),
                             self.tr("实测 ", "Observed ") + str(result["actual"][key])]
            return "\n".join(rows)
        self.act(run)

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
            self.win.after_cancel(self.poll_id)
            self.win.destroy()


def launch(root, model=None, *, independent_check=False):
    import tkinter as tk
    try:
        win = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(f"Cannot start the Tk desktop. Use the command line instead. {exc}") from exc
    Window(win, root, model, independent_check=independent_check)
    win.mainloop()
    return 0

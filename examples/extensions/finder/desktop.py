"""Read-only desktop wrapper for the generated file inventory. No model or network."""
from __future__ import annotations

from collections import defaultdict
import locale
import os
from pathlib import Path
from queue import Empty, Queue
import stat
import sys
from threading import Event, Thread

if __package__:
    from .catalog import deduplicate, describe
else:
    from catalog import deduplicate, describe


def file_key(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("Link or reparse point")
    return info.st_mode, info.st_size, info.st_mtime_ns, info.st_dev, info.st_ino, info.st_ctime_ns


def find_groups(folder: Path, progress=lambda *args: None, cancelled=lambda: False):
    """Preselect equal-size files, then use the original inventory's hashing and grouping."""
    by_size = defaultdict(list)
    skipped, records, stamps = [], {}, {}
    total = 0

    def unreadable(error):
        skipped.append(str(error.filename or folder))

    for current, dirs, files in os.walk(folder, onerror=unreadable):
        if cancelled():
            return None
        root = Path(current)
        for name in tuple(dirs):
            try:
                file_key(root / name)
            except (ValueError, OSError):
                dirs.remove(name)
                skipped.append(str(root / name))
        for name in files:
            if cancelled():
                return None
            path = root / name
            try:
                entry = file_key(path)
            except (ValueError, OSError):
                skipped.append(str(path))
                continue
            if not stat.S_ISREG(entry[0]):
                skipped.append(str(path))
                continue
            total += 1
            by_size[entry[1]].append((path, entry))
            if total % 250 == 0:
                progress(total, 0, 0)
    candidates = [item for batch in by_size.values() if len(batch) > 1 for item in batch]
    progress(total, 0, len(candidates))
    for index, (path, stamp) in enumerate(candidates, 1):
        if cancelled():
            return None
        try:
            if file_key(path) != stamp:
                skipped.append(str(path))
                continue
            record = describe(path)
            if file_key(path) != stamp:
                skipped.append(str(path))
                continue
        except (ValueError, OSError):
            skipped.append(str(path))
            continue
        name = path.relative_to(folder).as_posix()
        records[name], stamps[name] = record, stamp
        if index % 16 == 0 or stamp[1] > 4_000_000:
            progress(total, index, len(candidates))
    for name, stamp in stamps.items():
        if cancelled():
            return None
        try:
            if file_key(folder / name) == stamp:
                continue
        except (OSError, ValueError):
            pass
        skipped.append(str(folder / name))
        del records[name]
    groups = [(item["bytes"], [name, *item["duplicates"]]) for name, item in deduplicate(records).items()
              if item.get("duplicates")]
    return total, sorted(groups, key=lambda g: (-g[0], g[1])), skipped


class Finder:
    def __init__(self, window, zh):
        import tkinter as tk
        from tkinter import filedialog
        from tkinter.scrolledtext import ScrolledText
        from tkinter import ttk

        self.tr = tr = lambda cn, en: cn if zh else en
        self.window, self.ask = window, filedialog.askdirectory
        self.queue = Queue()
        self.stop = Event()
        self.busy = False
        window.title(tr("同契 · 查找重复文件", "Telosfold · Duplicate finder"))
        window.geometry("840x610")
        window.minsize(570, 450)
        bg, ink = "#f6f5ee", "#123e35"
        window.configure(bg=bg, padx=22, pady=18)
        font = "Microsoft YaHei UI" if os.name == "nt" else "TkDefaultFont"
        header = tk.Frame(window, bg=bg)
        header.pack(fill="x")
        tk.Label(header, text=tr("查找重复文件", "Duplicate finder"), bg=bg, fg=ink,
                 font=(font, 17, "bold")).pack(side="left")
        self.choose = tk.Button(header, text=tr("选择文件夹并查找", "Choose folder and scan"),
                                bg=ink, fg="white", font=(font, 10, "bold"), padx=14, pady=8,
                                relief="flat", command=self.pick)
        self.choose.pack(side="right")
        self.where = tk.StringVar(value=tr("仅在本机读取。不会移动、删除或上传文件。",
                                           "Local read-only scan. No moves, deletions or uploads."))
        tk.Label(window, textvariable=self.where, anchor="w", bg=bg, fg=ink, font=(font, 10)).pack(
            fill="x", pady=(12, 9))
        self.bar = ttk.Progressbar(window, maximum=100)
        self.bar.pack(fill="x")
        self.summary = tk.StringVar(value=tr("按文件长度和完整 SHA-256 分组。不同路径也可能指向同一份数据。",
                                             "Groups by size and SHA-256. Several paths can refer to the same data."))
        tk.Label(window, textvariable=self.summary, anchor="w", font=(font, 10),
                 bg=bg, fg=ink).pack(fill="x", pady=(9, 11))
        self.output = ScrolledText(window, font=(font, 10), bg="#fffefa", fg=ink, bd=0,
                                   padx=15, pady=12, wrap="word", spacing3=5, width=1, height=4)
        self.output.pack(fill="both", expand=True)
        self.output.tag_configure("header", foreground="#9a3c17", font=(font, 11, "bold"))
        self.output.insert("end", tr(
            "选一个有权限读取的本地文件夹。同一内容的文件会列在一组。不同路径都保留。\n\n"
            "先按长度筛选，只读取可能重复的文件内容。权限不足、链接和扫描时发生变化的对象会单独列出。"
            "结果供人工复核，不表示可释放的磁盘空间。",
            "Choose a local folder you may read. Files with matching content appear together. "
            "Only files with a size match need a content hash. Skipped paths include links, "
            "read errors and observed changes. Review results before acting."))
        self.output.configure(state="disabled")
        foot = tk.Frame(window, bg=bg)
        foot.pack(fill="x", pady=(12, 0))
        tk.Label(foot, text="Telosfold  /  SHA-256", bg=bg, fg=ink, font=(font, 10)).pack(side="left")
        self.cancel = tk.Button(foot, text=tr("停止", "Cancel"), state="disabled", command=self.stop.set)
        self.cancel.pack(side="right")
        self.copy = tk.Button(foot, text=tr("复制结果", "Copy results"), state="disabled", command=self.copy_results)
        self.copy.pack(side="right", padx=10)
        self.timer = window.after(100, self.poll)
        window.protocol("WM_DELETE_WINDOW", self.close)

    def close(self):
        self.stop.set()
        self.window.after_cancel(self.timer)
        self.window.destroy()

    def copy_results(self):
        self.window.clipboard_clear()
        self.window.clipboard_append(self.where.get() + "\n" + self.output.get("1.0", "end-1c"))
        self.copy.configure(text=self.tr("已复制", "Copied"))

    def pick(self):
        if self.busy:
            return
        selected = self.ask(parent=self.window, mustexist=True)
        if not selected:
            return
        folder = Path(selected).resolve()
        self.busy = True
        self.stop.clear()
        self.where.set(str(folder))
        self.choose.configure(state="disabled")
        self.cancel.configure(state="normal")
        self.copy.configure(state="disabled", text=self.tr("复制结果", "Copy results"))
        self.summary.set(self.tr("正在列出文件…", "Listing files…"))
        self.bar.configure(mode="indeterminate")
        self.bar.start(15)
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

        def work():
            try:
                report = find_groups(folder, lambda *s: self.queue.put(("progress", s)), self.stop.is_set)
                self.queue.put(("done", report))
            except Exception as error:
                self.queue.put(("error", str(error)))
        Thread(target=work, daemon=True).start()

    def poll(self):
        tr = self.tr
        try:
            while True:
                kind, data = self.queue.get_nowait()
                if kind == "progress":
                    total, done, possible = data
                    self.summary.set(tr(f"发现 {total} 个文件，正在核对 {done} / {possible}",
                                        f"{total} files found. Checking {done} / {possible}"))
                    if possible:
                        self.bar.stop()
                        self.bar.configure(mode="determinate", value=100 * done / possible)
                    continue
                self.busy = False
                self.bar.stop()
                self.choose.configure(state="normal")
                self.cancel.configure(state="disabled")
                self.bar.configure(mode="determinate", value=0)
                if kind == "error" or data is None or self.stop.is_set():
                    self.summary.set(str(data) if kind == "error" else tr("已停止", "Stopped"))
                    continue
                self.bar.configure(value=100)
                total, groups, skipped = data
                count = sum(len(names) for _, names in groups)
                self.summary.set(tr(f"{total} 个文件 · {len(groups)} 组重复 · 涉及 {count} 个路径 · 跳过 {len(skipped)} 项",
                                    f"{total} files · {len(groups)} duplicate groups · {count} paths · {len(skipped)} skipped"))
                self.output.configure(state="normal")
                for i, (size, names) in enumerate(groups, 1):
                    label = tr(f"第 {i} 组   ·   {len(names)} 份   ·   每份 {size:,} 字节",
                               f"Group {i}   ·   {len(names)} paths   ·   {size:,} bytes each")
                    self.output.insert("end", label + "\n", "header")
                    self.output.insert("end", "\n".join(names) + "\n\n")
                if not groups:
                    self.output.insert("end", tr("核对范围内没有发现重复文件。\n", "No matches among checked files.\n"))
                if skipped:
                    self.output.insert("end", tr("\n跳过的路径\n", "\nSkipped paths\n"), "header")
                    self.output.insert("end", "\n".join(skipped))
                self.output.configure(state="disabled")
                self.copy.configure(state="normal")
        except Empty:
            pass
        self.timer = self.window.after(100, self.poll)


def main():
    import tkinter as tk
    window = tk.Tk()
    language = (locale.getlocale()[0] or "en").lower()
    Finder(window, "--zh" in sys.argv or ("--en" not in sys.argv and language.startswith(("zh", "chinese"))))
    window.mainloop()


if __name__ == "__main__":
    main()

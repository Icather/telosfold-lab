# 把同契接入项目

**[体验独立验收](INDEPENDENT.zh-CN.md)**　当前源码可运行 `python -m telosfold_app --demo`。三份实现都能撤销，只有一份在文件冲突时保护了数据并正确报告失败。无需模型。

[English](GUIDE.md) · [一句话网页入口](https://icather.github.io/telosfold-lab/zh/start/) · [实际案例与错误版本](CASES.md)

同契把一个功能点子变成对项目结果的约定。**000 同契**负责找入口、适配、检查和修正。其余六份分别约束一种能力。没有匹配项时，AI 应为当前项目写出完成条件、一个容易误判的反例，以及哪些旧行为必须保留。局部约定不会自动加入公共协议。

## 我已在用编程 AI

最短的试用办法是打开[网页](https://icather.github.io/telosfold-lab/zh/start/)，输入需求，检查选中的协议，点「复制给 AI」，粘贴到项目会话。也可以把[完整单文件](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.md)作为项目参考。中英文页面使用同一份中文原文。

要在项目中保留接入关系，下载 [telosfold.pyz](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.pyz)。需要 Python 3.10+，无需安装 Python 包。在项目根目录运行，按实际位置替换工具路径。

```sh
python telosfold.pyz init
```

同契添加 `.telosfold/` 和一个有起止标记的说明段。默认写入 `AGENTS.md`。已接入同一配置时再次执行会保持原样。打开一个会读取该文件的新项目会话，直接说「给这个工具加个执行预览」。具体实现、工具权限、测试和写回由当前编程 AI 执行。很大的工程、有特殊依赖的项目或其他语言的项目适合这种方式。

以下命令是可选用法。每个项目选择一种接入配置。

```sh
python telosfold.pyz init --entry CLAUDE.md
python telosfold.pyz init --entry GEMINI.md --protocol preview --protocol undo
python telosfold.pyz detach
```

按需接入仍保留 000 和本项目约定模板。改变组合时，先运行 `detach` 再按需接入。撤下会清理同契管理的引用和未修改原文，保留其他说明、用户修改的文件及已做好的功能。若说明段本身有修改，工具会停止，留给你核对。已启动会话可能还保留之前的内容。

### 加一份自己写的协议

接入后，把可信的 UTF-8 Markdown 原文放进 `.telosfold/custom/`。例如放入 `多后缀.md`，直接说「给清单工具装上多后缀」。独立模式只读需求中提到文件名的自定义协议，每份最多 32,000 字节，合计最多 64,000 字节。用 `--plan` 可看到选中的文件及原文哈希。明确指定 `--protocol` 时只带选中的内置协议。移动自定义文件即可停用。撤下同契也会保留你写的原文。自定义协议只描述验收条件，不能授予额外权限。

## 我希望一句话后同契自己动手

独立模式用于**可运行、可信、能交给模型的小型 Python 或 Node 项目**。需要已登录的 Codex CLI，且其 `exec` 和 `sandbox` 能正常工作。桌面窗口另需 Tk。我们用 Windows、Python 3.12 / 3.13 和 Codex CLI 0.177.1 / 0.177.3 测过实际调用。其他系统的隔离环境需自行确认可用。模型调用会使用你的额度。

解压[试用包](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-starter.zip)，从解压目录打开窗口。

```sh
python telosfold.pyz -C starter gui
```

也可以直接执行一句话。`-C` 指项目目录，省略时使用当前目录。`--plan` 只匹配协议并列出会用到的文件，不调用模型。

```sh
python telosfold.pyz -C starter --plan "给清单工具加上增量更新"
python telosfold.pyz -C starter "给清单工具加上增量更新"
python starter/catalog.py --help
```

模型选择具体用法，以本次返回的说明为准。独立模式向模型发送需求、原文和筛选后的文本。它请求结构化的精确编辑，模型没有项目终端。宿主在两个临时副本中通过 Codex 沙箱运行检查。新功能应至少有一个新检查能在原版识别缺口，改后新检查和识别到的回归检查均需通过。若模型判断功能已有，只允许补充验证且原版也应通过。失败默认带着错误再试一次。没有满足门槛就不写回。

### 先看改动再写回

```sh
python telosfold.pyz -C starter --preview "给清单工具加上执行预览"
python telosfold.pyz -C starter diff
python telosfold.pyz -C starter apply
python telosfold.pyz -C starter history
python telosfold.pyz -C starter undo
```

这里的 `--preview` 决定是否把 AI 的代码写回项目。引号里的「执行预览」是希望项目获得的功能。默认会在检查通过后写回。`status` 和 `diff` 查看最近一次运行，`apply` 选择最近一次待写回版本，`undo` 撤回最近一次已写回的改动，都可以加运行编号。写回前校验输入和改动记录。撤回前逐个检查目标内容，冲突时保留现状。它只能撤回同契独立模式记录的文件改动，无法撤回其他 AI、数据库、外部服务或用户自行执行产生的影响。

### 检查与限制

- `list` 列出原文版本，`--json` 可读哈希。支持中英文关键词，可能误判。用 `--protocol preview --protocol undo` 明确选择多份。想让目标项目本身获得撤销功能时说「给项目加撤销」，单独的 `undo` 是工具命令。
- Git 项目只取已跟踪文件的当前工作区内容，以及同契创建且未再改动的文件。其他未跟踪文件不会自动加入。普通目录遍历非排除项。限制为 400 个 UTF-8 文本文件、合计 220,000 字节。跳过常见环境文件、凭证名、项目说明、依赖及二进制格式。筛选无法识别所有秘密。先看 `--plan`，检查内容和分享权限。传给模型的失败反馈也可能包含测试输出。
- 模型不能直接指定测试命令。自动识别 `test_*.py` 的标准库 unittest 和 `*.test.cjs` 等 Node 测试。副本里不会自动安装依赖。可以重复传入自己审过的 `--check "python verify.py"` 加入额外检查，命令按参数运行。独立检查脚本也应在快照中。请保留外部验收，模型可能漏写反例。[资料架第一次就漏掉了来源不一致](CASES.md)。
- 运行会执行生成的程序和测试。即使使用沙箱，仍须信任项目和运行环境。独立模式不处理需要联网的端到端测试、硬件或生产部署。工具没有自动提交、推送或安装依赖的步骤。
- 历史记录默认在用户主目录的 `.telosfold-state`，含需求、检查、变更前后文本和模型记录。将其视作源代码保管。`TELOSFOLD_HOME` 可指向项目外的其他目录。删除记录后将失去相应的撤回能力。
- `--model` 或 `TELOSFOLD_MODEL` 选择可用模型。`TELOSFOLD_CODEX` 可指定本机命令行程序，`TELOSFOLD_PYTHON` 可指定沙箱能读到的 Python 解释器。Windows 上若出现启动失败，请确认解释器可被工作区沙箱访问。不能执行时也可以用本地 `init`。`--attempts` 控制总尝试次数，`--timeout` 控制每次模型调用的秒数。

[回到项目](README.zh-CN.md) · [下载无需模型的复验包](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-cases.zip)

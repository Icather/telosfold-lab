# 同契 · Telosfold

[![自动复验](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml/badge.svg)](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml) · [English](README.md) · [网页体验](https://icather.github.io/telosfold-lab/zh/start/) · [使用指南](GUIDE.zh-CN.md) · [下载](https://github.com/Icather/telosfold-lab/releases/latest) · [MIT](LICENSE)

> 给资料架加上断点续跑，断网也能读，导入错了能撤销。

[26 秒看实测](https://icather.github.io/telosfold-lab/zh/start/#watch) · [下载短片](https://icather.github.io/telosfold-lab/media/lesson-zh.mp4)

这就是交给编程 AI 的全部需求。**同契让你说想加什么能力，把具体怎么做留给项目里的 AI。** 每份协议约定怎样算做完、有哪些容易误判的情况。AI 找到已有入口，实现功能，运行检查，失败再修正。

我们在第 3 篇课件开始前强制结束导入，让前 2 篇源文件不可用。重启后，4 篇课件和一次完整导入逐字节一致。还有一次，AI 自己写的测试全过了，独立验收却读出了另一个班的课件。[查看这次失败和协议修改后的复验](CASES.md)。

## 现在试一下

**已有编程 AI**　[输入一句话，复制给 AI](https://icather.github.io/telosfold-lab/zh/start/)，或把[完整协议文件](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.md)交给它。希望以后在这个项目里直接说需求，就下载 [telosfold.pyz](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.pyz)，在项目根目录接入一次，重新打开项目会话。

```sh
python telosfold.pyz init
```

**希望同契自己动手**　解压[试用包](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-starter.zip)，从包内打开窗口，或用第二条命令直接提需求。

```sh
python telosfold.pyz -C starter gui
python telosfold.pyz -C starter "给清单工具加增量更新，没改过的文件不要再读了"
```

工具需要 Python 3.10+。独立适配另需已登录、沙箱可用的 Codex CLI，窗口需要 Tk。只选择允许交给模型的可信小型 Python 或 Node 项目。独立模式发送筛选后的文本，执行生成的代码，通过检查后默认写回。可先用 `--plan` 查看输入，`--preview` 暂存待审。`undo` 撤回一次写回，`detach` 撤下接入关系。[完整用法和限制](GUIDE.zh-CN.md)

**不调用模型也能复验**　解压[案例包](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-cases.zip)，运行 `python -B evidence/reproduce.py`。程序会重跑两轮资料架、清单工具和筛选案例，逐项核对公开观测值。

自写协议也能加载。接入后将可信的 Markdown 文件放入 `.telosfold/custom/`，提需求时说出文件名，省略 `.md` 即可。想停用时移走文件。

**拿一个实用成品试试。** [查找重复文件](examples/extensions/README.md#给清单工具装上去重)来自一份外部 Markdown 原文和一句需求。可以不调用模型直接用，也能把同一份去重协议装到其他项目。

**可选研究草稿。** [记忆](examples/extensions/memory.md#记忆草稿)问的是谁的经历能用在这次请求里。可以离线复现一次跨班误取课件，再检查清单工具什么时候能少读文件。两个样例都早于草稿。

## 七份协议

[同一份预览协议的两种实现](TRIALS.md#同一份预览协议的两种实现)和 7 份候选实现的独立验收。

| 原文 | 同一个成熟条件在项目里的表现 |
| --- | --- |
| [000 同契](docs/protocol/telosfold.zh-CN.md) | 只给一句意图，能从已有入口实现、验证和修正 |
| [001 集群](docs/protocol/swarm.zh-CN.md) | 成员对同一结果有可检验的贡献，重复领取任务会被发现 |
| [002 执行预览](docs/protocol/preview.zh-CN.md) | 能提前知道改动，查看本身不写入 |
| [003 断点续跑](docs/protocol/resume.zh-CN.md) | 真正中断后复用可信进度，结果与完整运行一致 |
| [004 撤销](docs/protocol/undo.zh-CN.md) | 只撤回指定影响，保留独立工作，明确冲突 |
| [005 离线可用](docs/protocol/offline.zh-CN.md) | 失联后仍可做事，并能区分不同来源的同名内容 |
| [006 增量更新](docs/protocol/incremental.zh-CN.md) | 只重做受影响部分，结果与全量重算一致 |

清单工具第一次读了 100 份文件，原样重跑读了 **0 份**，改 1 份后只读 **1 份**。同一项目接着装了执行预览。目录之外的「多后缀筛选」通过[项目内约定](docs/protocol/local.zh-CN.md)完成。[这些结果可以重跑](CASES.md)，不能据此推算所有项目的成功率。

用两个项目和一个反例[提议新协议](https://github.com/Icather/telosfold-lab/issues/new?template=protocol.yml)，也可以[贡献一次复验](CONTRIBUTING.md)。

## 第一个协议的实验室

**如果一个智能体改变了主意，其他成员会发现吗？**

[亲手做实验](https://icather.github.io/telosfold-lab/zh/) · [26 秒短片](https://icather.github.io/telosfold-lab/zh/film/) · [English](README.md) · [集群协议](docs/protocol/swarm.zh-CN.md) · [实验与局限](EXPERIMENTS.zh-CN.md) · [自动复验](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml)

[![两群鸟同时起飞。让橙色小鸟转弯，实时组中偏离原路径的同伴变为金色，回放组的同伴仍沿原轨迹飞行。](docs/media/preview.gif)](https://icather.github.io/telosfold-lab/zh/?v=1&s=31&t=45&b=23&a=110&run=1)

给 AI 写出的鸟群做验收时，我们发现一段回放也能通过。于是我们只改变一个邻居的朝向，观察另一只鸟。实时鸟群的响应变了，回放仍然一样。[复现动图这一轮](https://icather.github.io/telosfold-lab/zh/?v=1&s=31&t=45&b=23&a=110&run=1)，或[自己挑一只鸟](https://icather.github.io/telosfold-lab/zh/)。

**换到智能体工作流里试试。** [两份审核日志都写着退回，哪套流程仍然把稿子放进发布队列？](https://icather.github.io/telosfold-lab/zh/review/) 我们固定模型回复，用同一个案例检查了 JavaScript、LangGraph 和 OpenAI Agents SDK 三种实现。[复验全部 48 次运行](WORKFLOWS.zh-CN.md)。

同契让你把同一份能力定义交给不同项目里的 AI。第一份协议叫**集群**。它要求项目说明共同结果、成员怎样协作，以及日常使用时能否再次做到。一群鸟可以根据邻居调整方向，一支车队可以跟随领航车。两者用同一套标准解释何时算成熟。

## 用 30 秒跑一次检查

使用 Python 3.10 或更新版本，只依赖标准库。可[下载入门包](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-kit.zip)，解压后在包内运行 `python telosfold.py`，也可以克隆仓库。

```sh
git clone https://github.com/Icather/telosfold-lab.git
cd telosfold-lab
python telosfold.py
```

```text
editor   published -> drafts  [observed]
replay   published -> published  [unchanged]
```

两套流程都会发布审核通过的稿子。只把审核意见改成“退回修改”，只有第一套流程把稿子留在了草稿箱。

再试试 `python -m examples.word_count`。两个进程重复读了第一行，合并的词频却**完全正确**。查一下每个进程实际分到了哪一行，才发现第二行从未被处理。

## 接入自己的项目

### 任何能读写 JSON 的语言

下面的例子使用 Node.js 22 或更新版本。第二条命令预期以退出码 1 失败。它的日志记录了新审核意见，但稿子仍然进入发布队列。

```sh
python telosfold.py check examples/review.json -- node examples/editor.cjs
python telosfold.py check examples/review.json -- node examples/editor.cjs --replay
```

改写 [review.json](examples/review.json)，将 `--` 后面的内容换成可信的项目测试命令。每次启动一个新进程，从标准输入读一个 UTF-8 JSON 对象，向标准输出写一个 JSON 值。运行日志请写到标准错误。`observe` 数组按对象键或数组下标定位要观察的值，空数组 `[]` 表示检查完整输出。

在分隔符前加 `--json` 可输出机器可读的报告。每次调用默认超时 30 秒，可用 `--timeout 60` 调整。退出码 `0` 表示符合预期，`1` 表示检查未通过，`2` 表示参数或执行错误。请在测试环境使用，工具会以你的权限执行四次指定的命令。

### Python 函数

把 [telosfold.py](telosfold.py) 放进测试目录。选一个能独立观察的后果，先写下两种情况下各自应该看到什么。

```python
from telosfold import probe

def run(messages):
    # 换成从同一个初始状态启动的项目测试入口。
    return {"queue": "published" if messages["reviewer"] == "approved" else "drafts"}

result = probe(
    run,
    inputs={"author": "ready", "reviewer": "approved"},
    member="reviewer",
    replace_with="revise",
    observe=lambda output: output["queue"],
    expect=("published", "drafts"),
)
result.require()
```

`probe` 按 A、B、B、A 的顺序调用入口**四次**。A 是原始输入，B 只替换一个成员的贡献。每次调用拿到独立的输入副本。请使用 JSON 能表示的数据，固定随机性，并在每次调用前重置项目状态。真实发布、扣费、发信等外部动作请换成测试替身，工具不会撤销副作用。

| 返回值 | 观察结果 |
| --- | --- |
| `observed` | 两种结果都符合预期，重复运行也一致。 |
| `unchanged` | 原始结果符合预期，替换后没有可见变化。检查是否有人接替，或干预太弱。 |
| `unexpected` | 结果改变了，变化与预测不符。 |
| `baseline_mismatch` | 原始结果就与预测不符。 |
| `unstable` | 相同条件下的两次观察不一致。 |

`result.as_dict()` 给出预测和四次观察。只有 `observed` 能通过 `require()`，程序本身抛出的异常会继续传给调用者。遇到冗余接替，除了查看成品，还要查**最后是谁完成了工作**。单凭成员间有影响，仍然无法证明协作有用。

## 把协议交给 AI

将[集群协议 v0.1.2 原文](docs/protocol/swarm.zh-CN.md)或[英译本](docs/protocol/swarm.md)附给项目里的编程智能体，只需发出一句委托。

> 为本项目加载《集群协议》，按原文推进到可验证的结论。

项目自己保存实现决定。一方选择领航者，不会让另一方也必须有领航者。撤掉活动引用即可停止继续应用协议，已交付功能由项目自行决定去留。

## 证据到哪里为止

四次独立试验使用完全相同的中文协议，分别做出两套鸟群、一个三成员编队和一个双进程词频程序。**两次未加载协议的对照也成功了。** [八次试验记录](EXPERIMENTS.zh-CN.md)展示了同一份定义如何跨项目使用，样本量不足以估计它对成功率的提升。

[网页实验](https://icather.github.io/telosfold-lab/zh/#method)使用另外编写的确定性模拟。可以在网页上运行全部 576 次实验，也可以使用 Node.js 22 或更新版本在本地复验。

```sh
node verify.cjs examples/telosfold.json
node evidence/sweep.cjs --check
node --test tests/engine.test.cjs
python -m unittest discover -s tests
```

## 欢迎带着反例来

有没有项目能通过检查，成员却互不理睬？有没有团队真的在协作，因为接替得太好，最后看不出任何变化？欢迎[提交一个最小反例](https://github.com/Icather/telosfold-lab/issues/new?template=case.yml)或[补一条测试](CONTRIBUTING.md)，中文、英文都可以。

原创代码、协议和图像采用 [MIT 许可](LICENSE)。[随附字体](docs/fonts)各自遵循 SIL 开放字体许可。[引用项目](CITATION.cff)。

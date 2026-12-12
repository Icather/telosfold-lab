# 同契 · Telosfold Lab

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

# 审核日志变了，稿子却照样进了发布队列

[打开两个队列](https://icather.github.io/telosfold-lab/zh/review/) · [English](WORKFLOWS.md) · [实测记录](docs/data/reviews.json) · [自动复验](https://github.com/Icather/telosfold-lab/actions/workflows/frameworks.yml)

审核意见从“通过”改成“退回”。两套流程都记下了新意见，其中一套仍然把稿子放进发布队列。

区别就在我们写的示例里。我们故意让一套流程在实际执行时**沿用旧批准**。无论是普通 JavaScript 函数、LangGraph 的条件分支，还是 OpenAI Agents SDK 的智能体交接和工具审批，都可以重现这次误判。

## 输入相同，只换一个观察位置

三套程序都使用[同一份 JSON 案例](examples/review.json)。A 是一篇名为 `daylight` 的已通过稿件。B 只将审核意见替换成退回。每项检查按 A、B、B、A 的顺序启动四个独立进程。

| 验收读取哪里 | 预期从 A 到 B 的变化 | 按本次审核执行 | 沿用旧批准 |
| --- | --- | --- | --- |
| `log.reviewer` 审核日志 | 通过 → 退回 | 通过 | **通过** |
| `outbox.publish` 待发布稿件编号 | ["daylight"] → [] | 通过 | **未通过** |

三种实现的结果完全相同。查日志确实能证明新意见被记录了。若把这当成审核生效的证据，三套故意写错的实现都会蒙混过关。检查发布队列，三次错误都能被识别。队列只是在本地保存稿件编号的列表，没有实际发布稿件。

3 种实现 × 2 种决策方式 × 2 个观察位置 × 4 次输入，共启动 **48 次工作流程**。[复验程序](evidence/frameworks.py)检查退出码，并把每一次观察值与[公开记录](docs/data/reviews.json)核对。交互页面读取这份记录，浏览器里无需运行模型或框架。

## 本地复验

使用**完整仓库**、Python 3.12 和 Node.js 22 或更新版本。入门包提供 JavaScript 示例。两个可选的 Python 框架示例放在完整仓库中。

```sh
git clone https://github.com/Icather/telosfold-lab.git
cd telosfold-lab
python -m venv .venv
```

Bash 中执行 `source .venv/bin/activate`，PowerShell 中执行 `.\.venv\Scripts\Activate.ps1`，激活环境后再运行以下两条命令。

```sh
python -m pip install -r examples/frameworks.txt
python evidence/frameworks.py --check
```

也可以任选一项单独检查。在**命令末尾**加上 `--replay`，即可让示例沿用旧批准，预期会得到 `unchanged` 和退出码 1。在分隔符前加 `--json` 可看到四次结果。

```sh
python telosfold.py check examples/review.json -- node examples/editor.cjs
python telosfold.py check examples/review.json -- python examples/langgraph_review.py
python telosfold.py check examples/review.json -- python examples/agents_review.py
```

## 实际运行了什么

- [JavaScript](examples/editor.cjs) 从标准输入读入稿件，输出一个 JSON 结果。无需框架依赖。
- [LangGraph](examples/langgraph_review.py) 实际构建并调用图。审核完成后，[条件分支](https://docs.langchain.com/oss/python/langgraph/graph-api#conditional-edges)选择进入发布队列节点或结束。
- [OpenAI Agents SDK](examples/agents_review.py) 让撰稿智能体[交接](https://openai.github.io/openai-agents-python/handoffs/)给编辑智能体。工具要求审批，SDK 暂停执行。应用批准或拒绝后恢复运行，只有工具能往队列里写入稿件编号。两个智能体的模型回复都通过 SDK 的[测试工具](https://openai.github.io/openai-agents-python/testing/)固定。

示例关闭了追踪，模型回复由脚本给出，无需 API 密钥。错误由我们在自己的应用代码中刻意加入。实验检验的是观察位置能否反映真实后果，无法给框架排名，也不能预测真实模型会怎样决策。它与[最初八次编程试验](EXPERIMENTS.zh-CN.md)分别计数。

## 换到你的项目里

选择一项对流程有用的成员贡献。如果第二位编辑能够接替，最终队列完全可能保持不变。此时可以查实际授权入队的编辑身份，并独立核对稿件是否仍符合发布条件。[用你自己的命令试一次](README.zh-CN.md#接入自己的项目)。

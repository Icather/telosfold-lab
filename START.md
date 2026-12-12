# Telosfold Lab · 同契入门包

[中文交互实验](https://icather.github.io/telosfold-lab/zh/) · [Interactive experiment](https://icather.github.io/telosfold-lab/) · [GitHub](https://github.com/Icather/telosfold-lab)

## 把一条协议交给 AI

将 [集群协议](docs/protocol/swarm.zh-CN.md) 原文作为附件交给正在处理项目的 AI，再发一句委托。

> 为本项目加载《集群协议》，按原文推进到可验证的结论。

它需要说明成员共同完成什么、彼此怎样协作，以及怎样从项目平常的入口重做一次。各项目自行选择实现。移除活动引用或明确结束委托即可撤下协议。

## 把一项检查接入项目

解压后在本文件所在的目录打开终端。仅需 Python 3.10 或更新版本，免安装额外依赖。

```sh
python telosfold.py
python -m examples.word_count
```

第一条命令会对比两套稿件发布流程。第二条展示两进程重复处理同一行，即使总词频正确也可能遗漏工作。检查时先写下预期，A 使用原始输入，B 只改一项贡献，按 A、B、B、A 各运行一次。

若你有 Node.js 22 或更新版本，可以用 JavaScript 示例测试跨语言接入。第二条命令会故意触发检查失败（退出码 1）。

```sh
python telosfold.py check examples/review.json -- node examples/editor.cjs
python telosfold.py check examples/review.json -- node examples/editor.cjs --replay
```

[改成你的案例](https://github.com/Icather/telosfold-lab/blob/main/README.zh-CN.md#接入自己的项目)。请使用可以重置的测试环境。每次检查会调用指定命令四次，外部副作用不会自动撤销。

## Give an agent the protocol

Attach the [Swarm Protocol](docs/protocol/swarm.md) to your project and send this request.

> Load the Swarm Protocol for this project and work toward a verifiable outcome.

The agent should explain the shared outcome, how the members contribute and how to repeat the result through normal use. Each project chooses its own implementation. Remove the active reference or end the assignment to stop applying the protocol.

## Try the checks

Unzip the kit. Open a terminal in the directory containing this file. With Python 3.10+ run `python telosfold.py` for the review demo, then `python -m examples.word_count` to test two processes that can get the right total even if both receive the same line. No dependencies to install.

With Node.js 22+, run `python telosfold.py check examples/review.json -- node examples/editor.cjs`. Append `--replay` to reproduce the expected failure (exit 1).

[Use your own workflow](https://github.com/Icather/telosfold-lab#try-it-on-your-own-workflow). Predict the effect first. The command runs four times in the order original, changed, changed, original. Use resettable test workflows. External side effects are not undone.

[Swarm v0.1.2 in the study](https://github.com/Icather/telosfold-lab/blob/main/EXPERIMENTS.md) · [实验记录](https://github.com/Icather/telosfold-lab/blob/main/EXPERIMENTS.zh-CN.md) · [MIT](LICENSE)

# Contributing to Telosfold Lab · 参与同契

[English](#start-with-a-counterexample) · [简体中文](#从一个反例开始)

## Start with a counterexample

The most useful contribution is a small case where a plausible test draws the wrong conclusion. A few lines of text are enough. [Open the case form](https://github.com/Icather/telosfold-lab/issues/new?template=case.yml) in English or Chinese.

- What shared outcome matters, and how would you judge success?
- Which single contribution can you change while keeping the rest of the setup fixed?
- What did you predict? What actually happened in each run?
- How could a recording, a duplicate assignment, a fallback or an unrelated change fool the test?

A single case may reveal a limitation. Keep any proposed fix separate from the observation. Name the protocol version used and distinguish project choices from requirements that could apply elsewhere.

## Run locally

For a new capability, [propose a protocol](https://github.com/Icather/telosfold-lab/issues/new?template=protocol.yml) with two different projects, one shared meaning of success and a way a plausible solution can fail. A specific implementation may illustrate the criteria. Keep its local choices out of the shared definition.

The runner, starter, offline comparison and site catalog can be checked without model credentials.

```sh
python build_app.py
python -B evidence/reproduce.py
python -m unittest discover -s tests
node --test tests/sweep-workers.test.cjs
```

After an intentional protocol revision, preserve the original used in published trials, update its version and refresh the site data with `python build_app.py --sync-site`. Keep the [English](https://icather.github.io/telosfold-lab/start/) and [Chinese](https://icather.github.io/telosfold-lab/zh/start/) pages consistent.

Use Python 3.10+ and Node.js 22+. From the repository root, run the commands below. No package installation or model calls are needed.

```sh
python -m unittest discover -s tests -v
node --test tests/engine.test.cjs
node verify.cjs examples/telosfold.json
node evidence/sweep.cjs --check
python build_kit.py
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [English](http://127.0.0.1:8000/) and [中文](http://127.0.0.1:8000/zh/). Try a turn, export JSON and verify it. Run all trials and check the totals. For UI changes also test a narrow screen and keyboard input.

## Pull requests

Add a regression test with any behavioral fix. Preserve old records and state when an equation or protocol change requires a new version. Keep the two language entries in sync. Historical claims refer to the frozen Chinese text. Propose revisions separately so the version used in those trials stays available.

Use small synthetic data you have the right to share. Remove private messages, credentials, session identifiers, machine paths and proprietary code. Contributions are offered under the [MIT license](LICENSE). The bundled fonts use their own licenses.

## 从一个反例开始

也可以直接[提议一份协议](https://github.com/Icather/telosfold-lab/issues/new?template=protocol.yml)。给出一句需求、两个不同的项目、共同的完成条件和一个足以误判的反例。请说明哪些实现选择应由各项目自己决定。修改已有协议时保留历史实验使用的原文，更新版本并用 `python build_app.py --sync-site` 同步网页数据。

最有帮助的贡献，是一个能让看似合理的验收得出错误结论的小例子。欢迎用中英文[填写反例](https://github.com/Icather/telosfold-lab/issues/new?template=case.yml)。几句话也可以。

- 项目要实现什么共同结果，怎样判断达成？
- 保持其他条件相同，你能单独改变哪一项贡献？
- 开始前你预期看到什么，各次运行实际上看到了什么？
- 回放、重复分工、别人接替或无关变化怎样让验收看走眼？

请分开记录观察和修改建议。注明协议版本，区分本项目选择与适合跨项目复用的要求。

用 Python 3.10+ 和 Node.js 22+ 在仓库根目录执行[上方命令](#run-locally)。无需安装依赖或调用模型。打开中英文页面，各做一次转向、导出 JSON 并核验，再跑整组实验。改动网页时也请检查窄屏和键盘操作。

修改行为时请附带回归测试。保留已有的实验数据和冻结的中文协议。方程或协议有变时，说明版本和兼容性，另行提出修订。同步中英文入口。请使用有权分享的最小样例，移除私信、密钥、会话编号、本机路径和非公开代码。贡献内容按 [MIT 许可](LICENSE) 提供，随附字体另有许可。

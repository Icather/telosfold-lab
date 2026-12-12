# One sentence, two implementations · 一句话，两种实现

[简体中文](#同一份预览协议的两种实现) · [Try a request](https://icather.github.io/telosfold-lab/start/) · [Published cases](CASES.md) · [Earlier Swarm study](EXPERIMENTS.md)

## Same text, different behavior

Give a ZIP builder and a file inventory the same [Preview 002](docs/protocol/preview.zh-CN.md). Both have to predict the outcome of the normal operation without committing its changes. One lists nine archive members. The other predicts two writes, including whether a blocked cache prevents the inventory from being written.

| Observation | [ZIP builder](build_kit.py) | [Inventory](examples/capabilities/inventory/catalog.py) |
| --- | --- | --- |
| New target | Names the archive and its ordered contents | Names the output and optional cache |
| Existing target | Predicts an overwrite | Predicts two modifications |
| Blocked target | Reports the blocked parent and returns a nonzero status | Labels the cache as blocked and the subsequent output as skipped |
| Effect of the preview | No directory created and no file changed | No directory created and no file changed |

The different exit conventions are local decisions. Neither becomes a requirement for another project. The [independent acceptance test](tests/test_shared_preview.py) records file contents and modification times, previews a request, checks for side effects, performs the actual operation and compares predictions. It also checks each program’s own way of reporting a blocked operation.

```sh
python -B -m unittest discover -s tests -p test_shared_preview.py -v
```

The Chinese 002 original used in both trials has SHA-256 `b499e57513d4f8f4e71becc54849f271bc7ae9252775a82f1567d5783f11d248`. The two programs can be checked again without an agent.

## What ran

The seven development runs below preceded a separate [test of a custom definition in the released desktop app](examples/extensions/README.md). That later trial added deduplication to a fresh inventory without changing the runner.

The cases below produced seven candidates for four tools. **Two tools came from this repository.** The other two are small original examples. We requested `gpt-6.2-sol` through a signed-in Codex CLI. The requested model name is recorded locally. We have no independent attestation of server-side model identity. Two earlier attempts stopped at command approval without producing edits. We then separated model generation from host execution. These are development trials across runner revisions.

| Starting point | Request, translated | Selected definitions alongside 000 | Independent observation |
| --- | --- | --- | --- |
| [Sweep](https://github.com/Icather/telosfold-lab/tree/4163e4028a65cb214ae12d0d91ab598f95d06a92) · four source files | Add swarm to this batch experiment. | 001 | Two, three and five workers produced the serial result. A substituted duplicate row was rejected with no result printed. |
| ZIP builder · ten files from the same commit | Let me preview which files will go in the package. | 002 | Entries matched the ZIP. An earlier archive survived preview unchanged. |
| [Inventory](starter/catalog.py) | Add incremental updates so a single edit does not trigger a full rehash. | 006 | Content opens were 100, 0, 1 across three runs. Every digest matched full recomputation. |
| Same inventory after the previous change | Add a preview so I can see what would change. | 002 | The inventory and cache predictions matched the intended writes. Undo restored the incremental version. |
| Fresh copy of the original inventory | Filter by several file extensions at once. | Project-local | Exactly four of nine files matched. Omitting the filter kept all nine. |
| [Original shelf](examples/capabilities/library-base/shelf.py) | Resume imports, read offline, undo a mistaken import. | 003 + 004 + 005 v0.1.0 | Its tests passed. A second missing source received a lesson belonging to the first. |
| Fresh copy of the same shelf | Same request | 003 + 004 + 005 v0.1.1 | The mismatched request failed safely. Partial progress was reused and undo preserved an unrelated edit. |

The first two adaptations used the development runner on selected source snapshots. The remaining five used the command line. Each candidate included new tests that failed on the original and passed on its implementation. The shelf exposes the limit of this evidence. An agent can miss a counterexample even when its tests run correctly. Both shelf programs, including the known-bad one, are preserved for comparison. See [reproduction details](CASES.md).

The inputs to the first two trials were subsets of the [same public revision](https://github.com/Icather/telosfold-lab/commit/4163e4028a65cb214ae12d0d91ab598f95d06a92). The sweep used `docs/engine.js`, `docs/sweep.js`, `evidence/sweep.cjs` and `evidence/sweep.json`. The builder used `build_kit.py` and the nine files it packages. We did not give the agent our independent outcome checks. The inventory measured file opens, not elapsed-time speedups. The shelf used a local stand-in for a mounted share. No study here estimates a causal improvement in agent success.

## 同一份预览协议的两种实现

同一份 [002 执行预览](docs/protocol/preview.zh-CN.md) 分别交给打包器和文件清单工具。共同要求是能预告这次操作的后果，看完直接退出时不留下实际写入。打包器选择列出压缩包路径和 9 个条目。清单工具选择指出缓存和清单哪些会新建、哪些会改写。

遇到阻碍时，打包器用非零状态报告父目录被占用。清单工具则指出缓存写入受阻、后续清单会被跳过。两者通过[同一组独立检查](tests/test_shared_preview.py)。其中一方的退出码约定不会变成另一方的义务。这也是 000 同契对自身提出的验收要求。

### 实验输入与范围

下列 7 份候选实现来自开发期。发布后还用正式桌面入口做了[一次外部去重协议实测](examples/extensions/README.md#给清单工具装上去重)，未修改同契程序。

前两项取自同契公开仓库同一个提交的两个工具，另两项是自写的小型样例。用本机 Codex CLI 请求 Sol。早期有两次启动在命令审批阶段中止，没有生成改动。改为让模型返回结构化编辑、宿主独立执行检查后，一共得到 7 份候选实现。开发过程中调整过运行器。以下是交给 AI 的功能要求。

- 批量复验工具「给这个批量实验装上集群。」分别用 2、3、5 个工作线程复验，结果与串行版一致。把一个成员的任务替换成另一成员已做的任务，程序拒绝输出。
- 打包器「给打包器加个预览，先看看会装进哪些文件。」实际压缩包与预览一致。
- 清单工具「给这个清单工具加上增量更新，目录里只改了一个文件时别全部重算。」随后在同一个项目说「再给这个工具装个执行预览，先让我看看会改哪些文件。」撤回第二次改动后，第一次留下的功能仍能用。
- 清单工具的初始副本「给这个工具加个按后缀筛选文件的功能，能一次选多种后缀。」通过项目内约定完成，未向公共协议新增限制。
- 资料架的两份初始副本都收到「给资料架加上断点续跑，断网也能读，导入错了能撤销。」两轮分别加载离线协议 v0.1.0 和 v0.1.1。[对照程序和实测结果](CASES.md)保留了第一次测试全过却读错资料的问题。

这组实验检验协议能否被实现、能否在同一项目叠加、能否用一份标准验收不同实现。不能把同仓库里的两个工具算成两个外部仓库，也不能从这组小样本判断成功率提高了多少。实际使用时仍要为关键后果保留独立的检验方式。

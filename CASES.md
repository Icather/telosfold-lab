# 同契实测 · Telosfold cases

在解压目录运行 `python -B evidence/reproduce.py`。需要 Python 3.10 或更新版本。程序在临时文件夹里生成数据，运行已经保存的实现和测试，并与 [公开观测值](docs/data/adaptations.json) 核对。无需联网、登录或模型额度。这里复现的是程序行为，每次重新让 AI 编程都可能得到不同实现。

## 先看一次自动验收漏掉的错误

> 给资料架加上断点续跑，断网也能读，导入错了能撤销。

[原版](examples/capabilities/library-base/shelf.py)从模拟的挂载目录导入 Markdown 课件。先给甲班同步第 3 篇，断开来源，再让乙班读同名课件。两个版本都通过了各自编写的测试。独立检查给出了不同结果。

| 加载的离线协议 | 已准备的甲班 | 没准备过的乙班 |
| --- | --- | --- |
| [v0.1.0](evidence/revisions/offline-0.1.0.zh-CN.md) | 返回第 3 篇 | [错误返回甲班内容](evidence/revisions/library/shelf.py) |
| [v0.1.1](docs/protocol/offline.zh-CN.md) | 返回第 3 篇 | [拒绝读取](examples/capabilities/library/shelf.py) |

新版要求结果属于当前请求的来源与范围。两轮从相同原版、相同一句话开始，同时加载 000、003、004、005。第二轮换了 005 的原文，独立重新生成实现。样本只有一对，无法排除生成差异。`evidence/revisions/library` 专门保留错误实现用于复查，勿用于实际资料。

[独立检查](evidence/check_library.py)还强制中止一个单独的导入进程。重新启动时，前两篇源文件已经不可用。它能接着完成剩余两篇，四篇结果和一次完整导入逐字节一致。改动索引会阻止误用旧进度。撤销遇到事后编辑会拒绝覆盖，恢复后仍保留个人笔记。这里用临时目录模拟共享资料源，未测试物理断电或真实网络文件系统。新版只保留最近一批导入的撤销记录，适合串行操作。

## 在一个项目上接着加能力

[初始清单工具](starter/catalog.py)先加了增量更新，再加了执行预览。运行 [独立检查](evidence/check_inventory.py) 会统计打开输入文件读取内容的次数，并逐一与全量 SHA-256 结果核对。

| 运行条件 | 首次 | 未改动 | 改一份 | 增删改名 | 缓存损坏 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100 份文件 | 100 | 0 | 1 | 2 | 100 |

[生成的实现](examples/capabilities/inventory/catalog.py)仍然枚举文件并检查元数据。依赖可信缓存和能反映变化的文件标记。避免把它用作防篡改检查。预览通过文件内容、修改时间与实际目标核对。

另一次从原版开始的委托是“给这个工具加个按后缀筛选文件的功能，能一次选多种后缀”。目录中没有这份协议。AI 用项目内约定[完成筛选](examples/capabilities/filter/catalog.py)。测试中 9 份文件有 4 份符合条件，`foo.md.bak` 被排除，省略参数则保留全部 9 份。

## Reproduce locally

Run `python -B evidence/reproduce.py` from the extracted directory with Python 3.10+. The checks use synthetic files, no network and no model. They replay saved implementations and compare the results with published observations. Generating new implementations is a separate, nondeterministic experiment.

The same request for resumable imports, offline reading and undo went to two fresh copies of the lesson shelf. Both candidates passed their own tests. Our independent check asks for a same-named lesson from a second, unavailable source. With offline protocol v0.1.0, the program silently returned the first source's lesson. The v0.1.1 text requires offline results to match the requested scope. The next candidate rejected the mismatched source. One pair cannot establish causality. The intentionally failing fixture in `evidence/revisions/library` exists only to reproduce this error.

The checks also interrupt a child process after two lessons, withhold those two source files, resume and compare all four lessons with a clean import. They cover index changes and undo conflicts. The share is a local directory. Power loss and production network filesystems were outside the test.

The inventory replay counts input opens on a set of 100 files. With a warm cache it reads zero unchanged files and just one after one change. Every output must match full SHA-256 recomputation. Directory enumeration and metadata checks still occur. The cache and filesystem metadata must be trustworthy. A separate request outside the protocol catalog added multi-suffix filtering and retained the original behavior when no filter was supplied.

All included original work is available under the [MIT license](LICENSE).

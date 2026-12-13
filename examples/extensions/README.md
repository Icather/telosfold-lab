# An add-on made from one Markdown file · 去重

Another experiment · 另一份研究草稿　[Memory · 记忆](memory.md)

[中文说明](#给清单工具装上去重) · [Protocol](去重.md) · [Desktop and CLI download](https://github.com/Icather/telosfold-lab/releases/download/dedup-v0.1.0/telosfold-finder.pyz) · [Run the checks](../../tests/test_extension.py)

The request was “给这个清单工具装上去重。” In English, “Give this inventory tool deduplication.” We added a Markdown file to a fresh copy of the [starter](../../starter/catalog.py) connected to Telosfold. Deduplication is **outside the seven built-ins**.

We drove the desktop controls in an isolated example using the downloaded v0.2.0 app. The runner requested `gpt-6.2-sol` from the signed-in Codex CLI. It produced [the inventory change](finder/catalog.py) and [regression tests](finder/tests/test_deduplication.py). Removing the definition and disconnecting the loader left the code intact. A [read-only window](finder/desktop.py) was added afterwards so the result can be used without a model. The window preselects files of equal length and uses the generated grouping function.

## Use the result

Download [telosfold-finder.pyz](https://github.com/Icather/telosfold-lab/releases/download/dedup-v0.1.0/telosfold-finder.pyz). Use Python 3.10+ with Tk to open the window. Choose a local folder you may read. This program uses no model or remote service. The command-line variant writes only to the report path you specify. Pick a new output path outside the input tree.

```sh
python telosfold-finder.pyz --en
python telosfold-finder.pyz documents -o report.json --deduplicate
```

The result groups matching sizes and full SHA-256 digests. The first sorted path represents each group, and `duplicates` lists the remaining paths. Omitting `--deduplicate` preserves the original one-row-per-path inventory. The window only shows duplicate groups and skipped paths. Links, observed changes and access errors can leave parts unexamined. Use a stable folder. Matching paths can refer to one underlying file, so counts do not imply recoverable space. The app offers no deletion action.

## Load the definition into another project

1. Run `python telosfold.pyz init` in that project or click Connect in the desktop tool.
2. Save [dedup.md](https://github.com/Icather/telosfold-lab/releases/download/dedup-v0.1.0/dedup.md) under `.telosfold/custom/`.
3. Ask “Add dedup to this project.” In standalone mode, `--plan` should list `custom/dedup.md`. Keep the stem in your request or rename the file to a term you use.
4. Move the file out to stop matching it. You may keep the capability. `undo` refers only to file changes applied by the standalone runner.

## 给清单工具装上去重

同契发布时没有把去重编进目录。我们用发布版窗口打开原始清单样例，接入同契，放入 [去重.md](去重.md)，只说了一句「给这个清单工具装上去重。」独立模式调用 Sol 生成了清单代码和回归测试。拿走协议后，界面不再命中它。撤下同契后，已经实现的 `--deduplicate` 仍能工作。

独立验收用了 7 个文件。3 份内容相同但名字不同，2 份为空，另有同名同长度但内容不同的文件。清单得到 4 个不同内容组，7 条路径都能追溯。改变一份副本后变成 5 组。换一个创建顺序重跑，结果不变。

为了让这份结果拿来就能用，我们另加了[本地查找窗口](finder/desktop.py)。下载[单文件工具](https://github.com/Icather/telosfold-lab/releases/download/dedup-v0.1.0/telosfold-finder.pyz)，用 Python 3.10 以上版本和 Tk 运行 `python telosfold-finder.pyz --zh`。选择有权读取的本地文件夹，它只显示重复组和跳过的路径，不修改原文件，不使用模型额度。文件大小和完整 SHA-256 相同视为内容相同。多条路径可能指向同一份数据，不能从数量直接推算能腾出多少空间。

想在自己的项目里用同一份定义，将 [dedup.md](https://github.com/Icather/telosfold-lab/releases/download/dedup-v0.1.0/dedup.md) 改名为「去重.md」，放入接入后的 `.telosfold/custom/`。说出「去重」即可匹配。这份定义允许其他项目按自己的实际用途选择等价标准，保留每个来源的证据。

## Reproduce · 复验

Run from the repository root. 在仓库根目录运行。

```sh
python -m examples.extensions.build_finder
python -B -m unittest discover -s tests -p test_extension.py -v
python -B -m unittest discover -s examples/extensions/finder/tests -v
```

Protocol SHA-256 · `69804e2baa4f6008ce4a672d346b7956e3ceea1bd14785336eeb01a26de8eed0`

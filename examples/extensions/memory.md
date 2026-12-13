# Memory · 记忆

[简体中文](#记忆草稿) · [Original draft in Chinese](记忆.md) · [Replay tests](../../tests/test_memory_draft.py)

If two classes ask for the same filename, whose lesson should the shelf return? Try that question again with two folders and a cached file inventory.

## What the draft asks

A project can use a past experience when it becomes relevant again. Change the experience, hold the later request fixed and observe what changes. Try an unrelated subject, then correct the original information. The project decides how long the information remains useful and how to retain it.

Name the subject in the request. “Give each cart memory” and “Give the fleet memory” make different claims about whose past matters. The two samples below use a class and a folder respectively. They do not test fleet identity, group splits, automatic intent recognition or a particular storage architecture.

This is an **optional research draft** outside the built-in catalog. Its original text is preserved so the loading check is reproducible. Both programs already existed when the draft was written. This replay does not measure what a model would build from the draft.

## Reproduce locally

Run from the repository root with Python 3.10 or newer. The checks use temporary copies and run offline without a model.

```sh
python -B -m unittest discover -s tests -p test_memory_draft.py -v
```

| Check | Observation |
| --- | --- |
| Selection | With the draft in a project's `.telosfold/custom/`, a request naming 记忆 selects the same bytes in both projects. Naming 集群 as well selects both. Negating, omitting or removing 记忆 leaves it out. |
| [Archived shelf](../../evidence/revisions/library/shelf.py) | Offline reads track class A's two successive lessons. A request from class B for the same filename returns A's second lesson. The test passes when it reproduces this **known failure**. |
| [Revised shelf](../capabilities/library/shelf.py) | The same two reads work for A. B receives no lesson and the command exits with an error. |
| [Inventory](../capabilities/inventory/catalog.py) | Two input files are opened initially, zero on a repeat, one after one edit, and two in a different folder. All four inventories match independent full checksums. |

The shelf needs the right lesson. The inventory needs the same correct output with less work. Neither example dictates how another project stores its history.

## 记忆草稿

[协议原文](记忆.md)是一份可选研究草稿，保留首次核对的文字，未编入七份内置协议。给每辆车装上记忆，与给车队整体装上记忆，指向的对象不同。使用时在请求里点明对象。车队分裂后谁延续原身份，留给具体项目判断。

想在已接入同契的项目中看它如何被选中，可将原文按原名放入项目的 `.telosfold/custom/`。在仓库根目录运行 `python -m telosfold_app -C "项目目录" --plan "给这个资料架装上记忆"`，把「项目目录」换成实际路径。计划只列出输入和选中的协议，不调用模型。移走「记忆.md」后，后续请求不再选中它。

### 四项检查分别说明什么

直接运行上方的离线复验命令即可。测试使用临时目录，不需要模型密钥。

1. **加载。** 在资料架和清单工具里分别试单独点名、与集群合用、明确排除、不点名和移走原文。两边选中的「记忆」均与同一份原文字节一致。
2. **旧资料架。** 甲班先后同步两版课件。断开来源后，同一个请求能依次取回两版。换成乙班请求同名文件，旧版却交出了甲班第二版课件。这个测试变绿表示成功复现了错误。
3. **修订版资料架。** 甲班仍能取回自己的课件。乙班收到错误状态，没有收到甲班的内容。
4. **文件清单。** 首次、重复、只改一份、换到另一个同名文件目录，打开输入文件的次数依次为 2、0、1、2。四次输出都与逐文件重新算出的校验值一致。

前一个项目的证据是取回了谁的内容，后一个项目的证据是结果正确时能省下哪些读取。二者都可以检验过去的经历在何时适用。两个程序都早于草稿。本次只核实了加载与已有行为，尚未用草稿指挥模型生成新实现，也未检验模型能否正确理解个体和集群的指向。

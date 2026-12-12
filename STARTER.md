# 同契 · Telosfold starter

这是一个用 SHA-256 为文件夹生成清单的小工具。先解压整个包，在解压目录执行以下命令。需要 Python 3.10 或更高版本。先运行 `python telosfold.pyz list` 可以离线查看七份协议。

```sh
python starter/catalog.py starter -o before.json
python telosfold.pyz -C starter gui
```

选择解压后的 `starter` 目录，输入「给文件清单加上增量更新，没变的文件别再读了」。也可以用下面的命令。独立适配需要已登录的 Codex CLI 和可运行的 Codex 沙箱。它会把筛选后的文本发给你的编程模型，并在临时副本中运行代码。只用于你信任、可提交给模型的项目。

```sh
python telosfold.pyz -C starter --plan "给文件清单加上增量更新，没变的文件别再读了"
python telosfold.pyz -C starter "给文件清单加上增量更新，没变的文件别再读了"
python starter/catalog.py --help
```

模型自行选择接口，具体用法以你的结果为准。`python telosfold.pyz -C starter undo` 可以撤回最近一次写回。想用现有项目里的 AI，在项目根目录执行 `python /path/to/telosfold.pyz init`，打开新的项目会话说出需求。

## English

Extract the whole archive. Python 3.10+ runs the included SHA-256 inventory tool and the offline protocol loader. The standalone agent also needs a signed-in Codex CLI with working sandbox support. It sends eligible project text to your model and runs tests in disposable copies. Use trusted, shareable projects only.

```sh
python telosfold.pyz -C starter --plan "Add incremental updates so unchanged files do not have to be read again."
python telosfold.pyz -C starter "Add incremental updates so unchanged files do not have to be read again."
python starter/catalog.py --help
python telosfold.pyz -C starter history
```

See the returned usage instructions. Your agent chooses the interface. To revert the last change, run `python telosfold.pyz -C starter undo`. To use the coding assistant already in your project, run `python /path/to/telosfold.pyz init` in the project root, start a new project session and request a capability.

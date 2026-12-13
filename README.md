# Telosfold · 同契

[![Reproduce](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml/badge.svg)](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml) · [简体中文](README.zh-CN.md) · [Try it online](https://icather.github.io/telosfold-lab/start/) · [Guide](GUIDE.md) · [Downloads](https://github.com/Icather/telosfold-lab/releases/latest) · [MIT](LICENSE)

> Let me resume a lesson import, read offline and undo the last import.

[Watch the 26-second case](https://icather.github.io/telosfold-lab/start/#watch) · [Download the film](https://icather.github.io/telosfold-lab/media/lesson-en.mp4)

That was the whole request, translated from Chinese. **Say what capability you want. Let your coding agent decide how to build it in your project.** Telosfold provides portable definitions of success and counterexamples. The agent works through the existing interface, runs checks and corrects failures.

We killed the import before lesson three, then made the first two source files unavailable. On restart, all four lessons matched a clean import byte for byte. The agent’s own tests also missed a bug that served another class’s lesson. [See the failure and the next attempt](CASES.md).

## Try it now

**Already have a coding agent?** [Compose and copy a brief](https://icather.github.io/telosfold-lab/start/) or attach [the complete reference](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.md). For ongoing use, download [telosfold.pyz](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.pyz), connect once at your project root and open a new project session.

```sh
python telosfold.pyz init
```

**Want Telosfold to implement it?** Extract the [starter kit](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-starter.zip). Open the desktop window with the first command or run your request directly with the second.

```sh
python telosfold.pyz -C starter gui
python telosfold.pyz -C starter "Add incremental updates. Skip unchanged files."
```

The tool uses Python 3.10+. Standalone adaptation also needs a signed-in Codex CLI with a working sandbox. The window uses Tk. Use small, trusted Python or Node projects you may share with the model. Standalone mode sends eligible text, executes generated code and applies passing changes by default. Use `--plan` to inspect inputs, `--preview` to review before applying, `undo` to revert a change and `detach` to remove the project connection. [Usage and limits](GUIDE.md)

**No model needed to replay the results.** Extract the [case archive](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-cases.zip) and run `python -B evidence/reproduce.py`. It checks both lesson shelves, the inventory and the file filter against the published observations.

Have your own protocol? Put a trusted Markdown file in `.telosfold/custom/` after connecting. Mention its filename without `.md` in the request. Move it out to deactivate it.

**Try a finished tool.** [Duplicate finder](examples/extensions/README.md) came from an external Markdown definition and one sentence. Use it locally without a model, or bring the same definition to a different project.

**Explore a draft.** [Memory](examples/extensions/memory.md) asks whose past experience belongs in a later request. Reproduce a wrong-class lesson and check when an inventory can safely reuse earlier work. Both examples predate the draft.

## Seven protocols

[Compare two implementations of the same preview protocol](TRIALS.md) and inspect the seven development trials.

| Original | What a project must demonstrate |
| --- | --- |
| [000 Telosfold](docs/protocol/telosfold.zh-CN.md) | Turn one request into a working, verified change through the existing interface |
| [001 Swarm](docs/protocol/swarm.zh-CN.md) | Show how members contribute to a shared result and detect misleading coordination |
| [002 Preview](docs/protocol/preview.zh-CN.md) | Predict changes without performing them |
| [003 Resume](docs/protocol/resume.zh-CN.md) | Reuse valid progress after interruption and match a clean run |
| [004 Undo](docs/protocol/undo.zh-CN.md) | Reverse an operation, preserve unrelated work and flag conflicts |
| [005 Offline](docs/protocol/offline.zh-CN.md) | Complete a task offline and keep same-named resources in the correct scope |
| [006 Incremental](docs/protocol/incremental.zh-CN.md) | Recompute only affected work and match a full run |

The inventory opened 100 inputs on its first run, **zero** on an unchanged rerun and **one** after one edit. We added preview to the same tool. A separate request for multi-suffix filtering used the [project-local fallback](docs/protocol/local.zh-CN.md). [Replay these observations](CASES.md). These small trials cannot estimate a general success rate.

[Propose a protocol](https://github.com/Icather/telosfold-lab/issues/new?template=protocol.yml) with two projects and one counterexample. [Contribute a replay](CONTRIBUTING.md).

## Inside the first protocol

**If one agent changed its mind, would the others notice?**

[Try the experiment](https://icather.github.io/telosfold-lab/) · [26-second film](https://icather.github.io/telosfold-lab/film/) · [简体中文](README.zh-CN.md) · [Swarm Protocol](docs/protocol/swarm.md) · [Results and limits](EXPERIMENTS.md) · [Reproduce](https://github.com/Icather/telosfold-lab/actions/workflows/check.yml)

[![Two flocks start together. Turn one orange bird. Its neighbors turn gold in the live flock while the recorded neighbors stay on course.](docs/media/preview.gif)](https://icather.github.io/telosfold-lab/?v=1&s=31&t=45&b=23&a=110&run=1)

A test we wrote for an AI-built flock passed a recording. We changed **one neighbor's heading** and measured another bird. Only the live flock responded. [Replay the run above](https://icather.github.io/telosfold-lab/?v=1&s=31&t=45&b=23&a=110&run=1) or [pick your own bird](https://icather.github.io/telosfold-lab/).

**Try the same idea on an AI workflow.** [Both logs say “revise”. Which workflow still queued the draft?](https://icather.github.io/telosfold-lab/review/) We ran the same case in JavaScript, LangGraph and the OpenAI Agents SDK with fixed model replies. [Reproduce all 48 runs](WORKFLOWS.md).

Telosfold gives coding agents a reusable definition of a capability. The first protocol, **Swarm**, asks for a shared outcome, evidence of how members contribute and a way to repeat the result in normal use. A flock can use local neighbors. A formation can follow a leader. Both answer the same three questions.

## Run a check in 30 seconds

Use Python 3.10+ with the standard library. [Download the starter kit](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-kit.zip) and run `python telosfold.py` inside it, or clone the repository.

```sh
git clone https://github.com/Icather/telosfold-lab.git
cd telosfold-lab
python telosfold.py
```

```text
editor   published -> drafts  [observed]
replay   published -> published  [unchanged]
```

Both workflows publish an approved draft. Now the reviewer asks for a revision. Only the first workflow keeps the draft out of the publishing queue.

Try `python -m examples.word_count` for a harder case. Two processes read line 1 twice. The final word counts are **exactly right**. Checking which lines were dispatched catches the missing work.

## Try it on your own workflow

### Any language with JSON input and output

Run the included JavaScript example with Node.js 22+. The second command deliberately fails with exit code 1. Its log records a new review, but the same draft is still queued.

```sh
python telosfold.py check examples/review.json -- node examples/editor.cjs
python telosfold.py check examples/review.json -- node examples/editor.cjs --replay
```

Adapt [review.json](examples/review.json) and replace everything after `--` with your trusted test command. Each fresh process receives one UTF-8 JSON object on standard input. Write one JSON value to standard output and send diagnostics to standard error. The `observe` array selects a path through object keys or array indices. Use `[]` for the entire output.

Add `--json` before the separator to get a machine-readable report. Each call has a 30-second timeout by default, adjustable with `--timeout 60`. Exit codes are `0` for the predicted effect, `1` for a failed check and `2` for invalid input or execution errors. Run in a test environment. The tool invokes your command four times with your permissions.

### Python function

Copy [telosfold.py](telosfold.py) into your tests. Choose an outcome you can observe independently of what the agent says. Predict both answers before running the check.

```python
from telosfold import probe

def run(messages):
    # Replace this function with a fresh, isolated run of your workflow.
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

`probe` calls your function **four times**. A is the original input. B changes a single member's contribution. Each call gets a fresh copy, in A, B, B, A order. Use JSON values, a resettable fixture and fixed randomness. Stub external actions such as publishing, billing and email. The probe does not roll back application state.

| Status | What happened |
| --- | --- |
| `observed` | Both predicted observations repeated. |
| `unchanged` | The baseline matched and changing the contribution had no visible effect. Check for redundancy or a weak intervention. |
| `unexpected` | The observation changed in a different way. |
| `baseline_mismatch` | Even the original case missed its prediction. |
| `unstable` | Repeating the same case gave different observations. |

`result.as_dict()` reports the prediction and four observations. `require()` raises on every status except `observed`. Exceptions in the workflow propagate. With failover, check **who completed the work** as well as the final answer. A response alone cannot establish useful cooperation.

## Give your coding agent a goal

Attach the [Swarm Protocol v0.1.2](docs/protocol/swarm.md) or the [tested Chinese original](docs/protocol/swarm.zh-CN.md) and send one request.

> Load the Swarm Protocol for this project and work toward a verifiable outcome.

Keep local decisions in your project. Choosing a leader here creates no requirement for another project. Remove the active reference to stop applying the protocol. You decide which changes to keep.

## What we tested

Four independent runs with the same Chinese protocol produced two flocks, a three-member formation and a two-process counter. **Both no-protocol controls also worked.** The [eight-session study](EXPERIMENTS.md) shows how one definition traveled across three codebases. It cannot estimate a success-rate improvement.

The [browser experiment](https://icather.github.io/telosfold-lab/#method) is a new, deterministic simulation. Run all 576 trials there or use Node.js 22+ in this checkout.

```sh
node verify.cjs examples/telosfold.json
node evidence/sweep.cjs --check
node --test tests/engine.test.cjs
python -m unittest discover -s tests
```

## Find a case we missed

Can a system pass this check while members ignore each other? Can a real team compensate so well that nothing appears to change? [Share a small counterexample](https://github.com/Icather/telosfold-lab/issues/new?template=case.yml) or [contribute a test](CONTRIBUTING.md). English and Chinese are welcome.

[MIT](LICENSE) for original code, protocol and artwork. The [bundled fonts](docs/fonts) have their own SIL Open Font Licenses. [Cite the lab](CITATION.cff).

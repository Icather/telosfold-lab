# The review log changed. The draft was still queued.

[Open the queues](https://icather.github.io/telosfold-lab/review/) · [简体中文](WORKFLOWS.zh-CN.md) · [Measurements](docs/data/reviews.json) · [Reproduction runs](https://github.com/Icather/telosfold-lab/actions/workflows/frameworks.yml)

A review changes from `approved` to `revise`. Both versions of the application log the new decision. One still puts the draft in its publishing queue.

The difference is one line in our application examples. The faulty version deliberately **uses a previous approval** when acting on the draft. You can reproduce the same false positive with a JavaScript function, a LangGraph conditional edge or an OpenAI Agents SDK handoff and approval.

## One input, two checks

The [same JSON case](examples/review.json) drives all three programs. A is an approved draft called `daylight`. B changes only the review. Each check starts four fresh processes in A, B, B, A order.

| Which output did the test read? | Predicted A → B | Current decision | Stale approval |
| --- | --- | --- | --- |
| `log.reviewer` | approved → revise | Pass | **Pass** |
| `outbox.publish` | ["daylight"] → [] | Pass | **Fail** |

All three examples produced this pattern. The log check accurately measured what it asked about. That measurement alone would let all three stale variants through. Reading the queue caught each fault. The queue is a local list of draft IDs. Nothing is published.

We ran three implementations × two decision rules × two observations × four inputs = **48 process executions**. The [measurement script](evidence/frameworks.py) checks the command exit codes and compares the recorded values to the [published data](docs/data/reviews.json). The interactive page reads that file. It runs no model or framework in the browser.

## Run it

Use the **full repository**, Python 3.12 and Node.js 22+. The small starter kit includes the JavaScript example. The optional Python integrations live in this checkout.

```sh
git clone https://github.com/Icather/telosfold-lab.git
cd telosfold-lab
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` in Bash or `.\.venv\Scripts\Activate.ps1` in PowerShell. Then run the following.

```sh
python -m pip install -r examples/frameworks.txt
python evidence/frameworks.py --check
```

To inspect one workflow at a time, use any command below. Add `--replay` **after the program name** to reuse the stale approval. That variant should return `unchanged` and exit 1. Put `--json` before the separator to see the four observations.

```sh
python telosfold.py check examples/review.json -- node examples/editor.cjs
python telosfold.py check examples/review.json -- python examples/langgraph_review.py
python telosfold.py check examples/review.json -- python examples/agents_review.py
```

## What actually ran

- [JavaScript](examples/editor.cjs) reads the draft on standard input and writes one JSON result. It has no framework dependencies.
- [LangGraph](examples/langgraph_review.py) builds and invokes a graph. A [conditional edge](https://docs.langchain.com/oss/python/langgraph/graph-api#conditional-edges) after review selects a queue node or ends the run.
- [OpenAI Agents SDK](examples/agents_review.py) runs a [handoff](https://openai.github.io/openai-agents-python/handoffs/) from Writer to Editor. A tool requests approval and the SDK pauses. The application approves or rejects the request and resumes the run. Only the tool can append to the outbox. Both model scripts are held fixed with the SDK's [testing utilities](https://openai.github.io/openai-agents-python/testing/).

Model replies are scripted. Tracing is disabled in the examples. The checks require no API key. These are faults planted in our own application code. The experiment measures the choice of observation and cannot rank frameworks or predict what a model would decide. It is separate from the [eight initial coding sessions](EXPERIMENTS.md).

## Adapt the test

Choose one contribution that matters to your workflow. If a second editor can take over, the queue may legitimately remain unchanged. Measure the identity of the editor who authorized the entry, then independently verify that the resulting draft still meets its requirements. [Try it with your own command](README.md#try-it-on-your-own-workflow).

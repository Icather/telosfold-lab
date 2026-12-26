# Does the change actually work?

[简体中文](INDEPENDENT.zh-CN.md) · [Project guide](GUIDE.md) · [Shared definition](docs/protocol/telosfold.zh-CN.md)

> Add undo to my list formatter.

Three implementations can format a list and restore it byte for byte. What happens when someone already has a file where the formatter plans to save its undo record?

[Interactive example · When should it ask you?](https://icather.github.io/telosfold-lab/decide/) Change the inventory layout or give two teams the same name. This runs in your browser without a model.

## Run a local example

From this checkout, run the following with Python 3.10 or later. It only runs the bundled, hand-written examples in temporary folders. It needs no model, network, Node.js or project of your own.

```sh
python -m telosfold_app --demo
```

| Implementation | Ordinary undo | When another file already exists |
| --- | --- | --- |
| Write directly | Pass | Overwrites someone else's work |
| Skip silently | Pass | Leaves the file alone and reports success without formatting |
| Report the conflict | Pass | Leaves the file alone and returns failure |

The desktop app has an **Offline demo** button. For a single-file build, run `python build_app.py` at the repository root and replace `-m telosfold_app` with `dist/telosfold.pyz` below. Older downloads may lack these options.

## Try a change in a project

Choose a small, trusted Python or Node.js project whose text you may share with the model. Use a signed-in Codex CLI with a working workspace sandbox. Node projects also need Node.js. Replace the path and run identifiers below.

```sh
python -m telosfold_app -C ./project --plan --independent "Add undo to the formatter."
python -m telosfold_app -C ./project gui --independent
python -m telosfold_app -C ./project --independent --preview "Add undo to the formatter."
```

The first command lists the selected files. Choose the GUI or the final command for the actual preview. Independent mode adds one model call before implementation. Each attempt also uses a model call.

1. **Set the scope.** If two choices would give different people access to the same history, the examiner can ask who owns it. A short answer keeps the original protocol selection and preserves a preview. For a [Memory draft](examples/extensions/memory.md), place the optional file in `.telosfold/custom/` in a connected project and name it in your request.
2. **Freeze the checks.** The examiner sees the original project, request and applicable definitions. It prepares observations for normal use, a counterexample and an existing behavior to preserve. The existing behavior must work on the original. The first implementation gets only the necessary interface agreement from the examiner. A retry can get failure evidence. Separate contexts may use the same model and share blind spots.
3. **Try a collision.** The host checks whether the change overwrites or deletes input files the old command left intact. It then preloads an unrelated file at each new output path in a fresh copy. Damage blocks acceptance. So does reporting success after skipping the ordinary edit to an input.
4. **Review the change.** The independent GUI starts in preview. The CLI requires `--preview` to stop before applying. Existing users can keep the original workflow by omitting `--independent`.

```sh
python -m telosfold_app -C ./project --answer-to QUESTION_ID --preview "The fleet."
python -m telosfold_app -C ./project diff RUN_ID
python -m telosfold_app -C ./project apply RUN_ID
python -m telosfold_app -C ./project recheck RUN_ID
python -m telosfold_app -C ./project undo RUN_ID
```

The last command reverses Telosfold's code change. Use your application's own interface for its newly implemented undo. File drift can prevent safe application or reversal.

## Check an existing capability

```sh
python -m telosfold_app -C ./project --audit "Check whether the formatter can undo a change."
python -m telosfold_app -C ./project --audit --answer-to QUESTION_ID "Just the latest edit."
python -m telosfold_app -C ./project recheck RUN_ID --json
```

An audit uses one examiner call and no implementation. There is no before-and-after file comparison in an audit. Rechecking executes the saved observer without a model call. Give an audit ID explicitly. Without an ID, recheck selects the latest applied change with independent observations. Exit codes are 0 for a match, 1 for an unmet or pending check and 2 for a command or runtime error.

## When a collision should stop the whole job

A request to skip one item and finish the rest needs a different check from a request to cancel the whole operation. An examiner can specify the working `original_args` separately from the proposed `args`. Supply `expected_exit` only for an explicit status requirement. Add `keep_all: true` with that status only when this input requires a complete cancellation. All inputs must then stay intact and no new file may appear. Partial completion still needs a check of the actual work.

On three synthetic tasks used during development, the old file check caught none of eight defective variants. Checking existing inputs caught four. Recovering the invocation and completion conditions from the requests brought this to eight and left all four correct variants unblocked. On two new tasks from a separate author, all three conditions were inconclusive for all ten variants. The original commands only printed results and the check required an existing write. These counts describe one component. They do not measure end-to-end delivery or human effort.

## The first write

As of 0.3.0rc3 the old command may only display information. The examiner can commit to a small example of what the user should find after the new operation. This is an examiner-generated `file_trial` for a hypothetical note viewer that gains a save option.

```json
{
  "entry": "notes.py",
  "args": ["in.txt", "--save", "out.txt"],
  "original_args": ["in.txt"],
  "files": {"in.txt": "oak\nash\n"},
  "expected_files": {"out.txt": {"copy_from": "in.txt"}}
}
```

Use one rule per path. Choose `copy_from` for a byte copy of an input, `text` for exact UTF-8, `lines` for line contents, or `json` for a complete value with unordered object members and ordered arrays. An input can be an explicit target. If the old command makes no changes and already satisfies the expectations, the trial stops because it cannot distinguish the requested effect.

On two fresh synthetic tasks, checking paths and collisions caught one of four bad variants. Comparing the file contents caught all four. Both checks let all four correct variants through. The task author provided the inputs for this component test.

**What if the agent has to invent the examples?** We ran both modes once on these two tasks and the two previous ones with just the request and starting code. Each mode delivered three of four. Independent checks took about 354 seconds in total versus 170 seconds for the default. Both assumed the outer structure of an unseen, existing file was an array. The external example used an object. An examiner and an implementer can share a mistaken assumption. This small pilot establishes neither a relative benefit nor savings in human effort.

## Where did the file layout come from?

If a new option must update a file the old code never read, the examiner looks for evidence before inventing an example. A project sample, an existing parser, or an explicit user decision can support the choice. If an essential fact is missing the examiner can ask one focused question at a time. A generated test cannot supply independent evidence of the user's existing layout.

When the examiner links a project JSON example to a test input, the host checks both paths and their top-level JSON types. A mismatch stops the run. The examiner chooses whether to declare a link. A matching type alone cannot prove the relevance of the file or the meaning of its fields.

The desktop Answer dialog offers **Read JSON layout**. Choose an example outside the project and edit the proposed reply before continuing. To see the same local preview in the CLI, run

~~~sh
python -m telosfold_app --json-shape example.json
~~~

This command makes no model call. It shows field names and types and samples only the first item in each array. **Field names can be sensitive.** The preview may omit optional fields or alternative formats. Do not send private keys or records. Example selection does not change the files already included in the project snapshot.

In a follow-up on the failed pilot task, the same request with a small project example produced a working change for that layout. With no example, a short simulated answer describing the outer container also led to a proposal that passed the external task. These are development replays. The earlier prototype asked a second question and once failed to parse its own file trial. The current examiner uses structured file entries and keeps previously saved observations readable.

## Decisions that can wait until use

A developer cannot see the next inventory file. If the project supports two layouts and the program can distinguish them before a write, cover both at the normal entry point. A single file can also hold two stores. Reading it does not tell us which store the user intended. If a specified store disappears, the other store remains out of scope.

The [acceptance addendum](docs/decide/acceptance.md) fits inside an existing project protocol. It grants no permissions and leaves built-in definitions unchanged. The interactive example uses a [hand-written decision rule](docs/decide/resolve.js) and [two adapters](docs/decide/projects.js). The project supplies eligible targets. Simple branches can implement the same rule. This preview does not measure a model's ability to infer the rules. Run `node --test tests/decide.test.cjs` at the repository root with Node.js 22.

## Limits

Evidence covers the actual operations exercised. If there is no suitable file trial, there is no collision check. A run that finds no new paths gives weaker evidence than a successful challenge. More than six additional file paths stop approval. Existing outputs, random paths, concurrency, remote services, other flags and temporary files gone by exit need separate tests. A conservative check can reject an intentional replacement in a directory already owned by the application.

Only use projects and saved records you trust. Selected source text, definitions, requests and failure feedback go to the model used by your local Codex CLI. File filtering and local-path redaction have limits. Generated tests and observers execute in temporary copies with workspace sandbox permissions. Missing dependencies or services can prevent verification. Local state includes proposals, tests and logs that may contain sensitive material. Keep it private.

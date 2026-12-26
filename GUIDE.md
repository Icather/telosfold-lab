# Use Telosfold in a project

**[Try independent checks](INDEPENDENT.md)** with `python -m telosfold_app --demo` in this checkout. Three implementations can undo a change. Only one preserves an unrelated file and reports the conflict correctly. No model required.

[简体中文](GUIDE.zh-CN.md) · [Compose a brief](https://icather.github.io/telosfold-lab/start/) · [Replay the experiments](CASES.md)

**Protocol 000, Telosfold**, asks a coding agent to inspect the project, implement through its existing interface, run checks and fix failures. Six other protocols describe capabilities. When none fits, the agent defines observable success, a counterexample and behavior to preserve for this project. Local choices stay out of the shared definitions.

## Use an existing coding agent

Open the [brief builder](https://icather.github.io/telosfold-lab/start/), enter a request and inspect the matches. Copy the result into your project session, or attach the [complete Markdown reference](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.md). Both language editions use the same Chinese protocol originals.

For an ongoing connection, download [telosfold.pyz](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold.pyz). Run this from the project root with Python 3.10+, substituting the actual path to your download. The loader uses the standard library.

```sh
python telosfold.pyz init
```

This local step writes `.telosfold/` and a marked reference in `AGENTS.md`. Connecting twice with the same settings keeps one copy. Open a new session with an agent that reads that file and say “Add a preview to this tool.” Your agent handles implementation, permissions, testing and delivery. This is the preferred route for large repositories, complex dependencies and other languages.

Choose one instruction file and one set of protocols per project. For example, to load only preview and undo into a project with Claude instructions, run the first command below. To remove that connection, run the second.

```sh
python telosfold.pyz init --entry CLAUDE.md --protocol preview --protocol undo
python telosfold.pyz detach
```

`GEMINI.md` is also supported. Each subset includes 000 and the local template. Detach before changing the set. Disconnecting removes the managed reference and unmodified protocol files, keeping unrelated instructions, edited definitions and delivered features. It stops if the reference itself was edited. An open session may retain earlier instructions.

### Bring your own protocol

After connecting, put trusted UTF-8 Markdown originals in `.telosfold/custom/`. Drop in `redaction.md` and ask “Add redaction.” Standalone mode reads only matching filenames, up to 32,000 bytes each and 64,000 total. Use `--plan` to see selected names and hashes. An explicit `--protocol` selection uses only built-ins. Move a file out to deactivate it. Detaching preserves your originals. A custom definition can specify acceptance criteria and grants no additional permissions.

## Ask Telosfold to implement a feature

Standalone mode is for **small, trusted Python or Node projects you may share with your model**. It requires a signed-in Codex CLI with working `exec` and `sandbox` commands. The desktop window also requires Tk. Live trials used Windows, Python 3.12 / 3.13 and Codex CLI 0.177.1 / 0.177.3. Sandbox availability on other systems is unverified. Model calls use your account quota.

Extract the [starter kit](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-starter.zip) and run this in its top-level directory to open the desktop window.

```sh
python telosfold.pyz -C starter gui
```

Or use one sentence from the command line. `-C` selects a project, defaulting to your current directory. `--plan` lists the matching protocols and input files without a model call.

```sh
python telosfold.pyz -C starter --plan "Add incremental updates to this inventory."
python telosfold.pyz -C starter "Add incremental updates to this inventory."
python starter/catalog.py --help
```

Follow the usage instructions for your generated interface. The agent receives the request, original definitions and eligible text. It returns exact edits without a project shell. The host runs checks on two disposable copies using Codex sandbox. At least one new check should expose a gap in the original. The candidate must pass the new checks and detected regressions. If the feature already exists, an agent can add evidence that passes on both versions. Failed checks get one retry by default. Changes are applied only after the checks pass.

### Review before applying

```sh
python telosfold.pyz -C starter --preview "Give the inventory a dry run."
python telosfold.pyz -C starter diff
python telosfold.pyz -C starter apply
python telosfold.pyz -C starter history
python telosfold.pyz -C starter undo
```

The flag `--preview` holds the proposed edits for review. The quoted request asks the inventory to gain its own preview capability. Without the flag, passing changes are applied automatically. `status` and `diff` show the most recent run, `apply` selects the newest waiting proposal, and `undo` reverts the last applied change. A run ID can follow any of these commands.

Telosfold checks the input manifest and saved proposal before applying it and compares affected file contents before undoing. A conflict stops the operation. Undo covers only recorded file changes from this standalone runner. It cannot reverse actions by another coding agent, database changes or external side effects.

### Boundaries and controls

- `list --json` shows versions and hashes. Matching uses English and Chinese phrases and can be wrong. Repeat `--protocol preview --protocol undo` to choose explicitly. Say “Add undo to my project” to request the capability. Plain `undo` is a runner command.
- In Git projects, the runner uses working copies of tracked files and unchanged files created by earlier runs. Other untracked files are excluded. In ordinary directories it walks the eligible tree. The limits are 400 UTF-8 text files and 220,000 bytes in total. Common environment files, credential names, project instructions, dependencies and binary formats are excluded. Filters can miss secrets. Inspect `--plan` and check your files before sharing. Test output can enter retry feedback.
- The agent cannot specify shell commands. The host discovers standard-library unittest files named `test_*.py` and Node tests such as `*.test.cjs`. No dependencies are installed in the disposable copies. Repeat `--check "python verify.py"` to add trusted checks run as argument lists. Include the script in the snapshot. Keep independent acceptance tests. The [first lesson shelf](CASES.md) passed its own tests while returning material from the wrong source.
- Running the checks executes generated code. Use trusted projects and environments even with a sandbox. Standalone verification does not cover online services, hardware or deployment. The runner has no automatic commit, push or package installation step.
- Treat the history under `.telosfold-state` in your home directory as private source material. It includes requests, checks, before and after text and agent records. Set `TELOSFOLD_HOME` to relocate it outside your project. Removing a record removes the corresponding undo information.
- Use `--model` or `TELOSFOLD_MODEL` to select an available model. Set `TELOSFOLD_CODEX` for a specific CLI executable and `TELOSFOLD_PYTHON` for a sandbox-readable Python executable. If process startup fails on Windows, check the executable location or use `init` with your existing agent. Use `--attempts` for the total attempt limit and `--timeout` for seconds per model call.

[Project home](README.md) · [Download the offline replay](https://github.com/Icather/telosfold-lab/releases/latest/download/telosfold-cases.zip)

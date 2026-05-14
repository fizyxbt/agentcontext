# agentcontext

`agentcontext` keeps one canonical AI-agent context file and renders thin instruction files for common coding agents. It is for developers who switch between Codex, Claude Code, GitHub Copilot, Cursor, Gemini-style agents, Hermes-style workflows and Kimi-style review prompts without maintaining the same project rules in six places.

The tool is dependency-free, local-only and read-only unless you run an explicit generation command.

## Why this exists

AI coding tools now rely on repository context files. The useful pattern is clear: keep project rules close to the code. The painful part is duplication. `agentcontext` lets a repo keep one source of truth in `.agentcontext/context.md`, then generate tool-specific files when needed.

## Install

Run directly from this repository:

```sh
PYTHONPATH=src python3 -m agentcontext status /path/to/repo
```

For local development:

```sh
python3 -m venv .venv
python3 -m pip install -e .
agentcontext status .
```

## Usage

Inspect context coverage without changing files:

```sh
agentcontext status .
```

Create the canonical context file:

```sh
agentcontext init .
```

Render tool-specific instruction files:

```sh
agentcontext render . --tools codex,claude,copilot,cursor,gemini,hermes,kimi
```

Check whether generated files match the canonical file:

```sh
agentcontext check .
```

`init` and `render` do not overwrite existing files unless `--force` is passed.

## Privacy

`agentcontext` runs locally. It does not collect user data, read browser profiles, inspect cloud accounts or access directories outside the path you provide.

## Security

`agentcontext` only copies local text from the canonical context file into generated instruction files. Do not place secrets, customer data, private screenshots or credentials in agent context files.

## No telemetry

`agentcontext` has no telemetry, analytics, tracking, crash reporting or usage reporting.

## Local-only behavior

`agentcontext` makes no network requests and sends no repository content anywhere. The `status` and `check` commands only read local files. The `init` and `render` commands write only the documented generated files.

## What files are generated

`agentcontext init` can generate:

- `.agentcontext/context.md`

`agentcontext render` can generate:

- `AGENTS.md`
- `CLAUDE.md`
- `.github/copilot-instructions.md`
- `.cursor/rules/agentcontext.mdc`
- `GEMINI.md`
- `.hermes.md`
- `KIMI.md`

No `.env` file is generated. No build folder, cache folder, log folder, dependency folder or analytics file is generated.

## Safe usage before running in a real repo

Run `agentcontext status .` before generating files. Review `.agentcontext/context.md` and remove any sensitive material before rendering. Commit or stash unrelated work before running `init` or `render`. Run `git status --short` after generation and inspect every generated file before committing. Use `--force` only after reviewing what will be replaced.

## Development

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
```


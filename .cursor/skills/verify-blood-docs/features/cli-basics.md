# CLI Basics

The `blood-docs` CLI is the user-facing entrypoint for Blood Docs. It reports its version banner, prints command usage help, and rejects unrecognized commands with a clear stderr diagnostic and exit code `2`.

## Sub-features

- Version reporting via `--version`, `-V`, or `version` (exits `0` with `blood-docs <semver>`).
- Usage help via `--help`, `-h`, `help`, or no arguments (exits `0` with `Usage: blood-docs <command> [options]`).
- Unknown command rejection (exits `2`, writes error and usage to stderr, writes nothing to stdout).

## How to get to it (user POV)

Invoke the compiled `blood-docs` binary directly from a terminal with `--version`, `--help`, no arguments, or an unrecognized subcommand name.

## Driving it with verify-blood-docs.sh

```sh
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh

"$SCRIPT" drive cli-version -- blood-docs --version
grep -Eq '^blood-docs [0-9]+\.[0-9]+\.[0-9]+' "/tmp/blood-docs-verify-evidence-${RUN_ID}/cli-version.stdout"

"$SCRIPT" drive cli-help -- blood-docs --help
grep -Fq 'Usage: blood-docs' "/tmp/blood-docs-verify-evidence-${RUN_ID}/cli-help.stdout"

"$SCRIPT" drive --expect-exit 2 cli-unknown -- blood-docs __verify_unknown__
grep -Fq "unknown command '__verify_unknown__'" "/tmp/blood-docs-verify-evidence-${RUN_ID}/cli-unknown.stderr"
test ! -s "/tmp/blood-docs-verify-evidence-${RUN_ID}/cli-unknown.stdout"
```

## Gotchas

- `blood-docs` prints error diagnostics to stderr (not stdout) on invalid commands and returns exit status `2`, not `1`.
- Passing no arguments prints help and exits `0`; always test an explicit unknown token to verify the exit-`2` error path.

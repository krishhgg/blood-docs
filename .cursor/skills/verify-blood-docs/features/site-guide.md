# Site Guide And Reference

Go from an empty folder to a configured site with several pages, and look up every setting and frontmatter field.

## Sub-features

- `docs/site-guide.md`: pages, order and badges, link checks, configuration, a sidebar of your own, drafts and publishing.
- `docs/reference.md`: every setting of `blood-docs.toml` and every frontmatter field that has an effect, with default and example, and the names that do nothing yet.
- Both pages build as a site together with the Quickstart, so their links are checked.

## How to get to it (user POV)

Follow the link under "Build a site" in the README.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root. The script runs each `sh` block of the guide in order in an empty folder and compares its output with the `text` block below it.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
ROOT="/tmp/blood-docs-verify-scratch-$RUN_ID"
EV="/tmp/blood-docs-verify-evidence-$RUN_ID"
mkdir "$ROOT/own"
cp -R docs "$ROOT/own/docs"
"$SCRIPT" drive guide -- python3 "$PWD/.cursor/skills/verify-blood-docs/scripts/check-site-guide.py" "$PWD/docs/site-guide.md" guide
grep -q '^PASS ' "$EV/guide.stdout"
"$SCRIPT" drive guide-own-docs -- blood-docs build own
test ! -s "$EV/guide-own-docs.stderr"
)
```

A test in `pkg/core` fails when a working setting is missing from the reference, or when one of its examples gives a warning: `blood test pkg/core/src/config_check_tests.blood`.

## Gotchas

- A `text` block is the whole output of the block above it. A block without one must succeed without a warning.
- The guide stays in the folder of its last `cd`, as a reader's terminal does. Variables do not carry over between blocks.
- Whether a setting works is recorded in `pkg/core/src/config_check.blood`. Change it there and in the reference in the same pull request.
- The defaults and the frontmatter table are not covered by a test. Compare them with `pkg/core/src/config.blood` and `frontmatter.blood` when those change.

# Site Guide And Reference

Go from an empty folder to a configured site with several pages, and look up every setting and frontmatter field.

## Sub-features

- `docs/site-guide.md`: pages, order and badges, links and images (also from an old version and to a page with a slug), link checks, configuration, a sidebar of your own, drafts, versions, languages, publishing under a path, and what does not work yet.
- `docs/reference.md`: every setting of `blood-docs.toml` and every frontmatter field, with type, default and effect, and an example for all that work.
- Both pages build as a site together with the Quickstart, so their links are checked.

## How to get to it (user POV)

Follow the link under "Build a site" in the README.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root. The script runs each `sh` block of the guide in order in an empty folder and compares its output with the `text` block below it. It checks every address of the site that the guide publishes under a path, and builds each example of the reference.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
ROOT="/tmp/blood-docs-verify-scratch-$RUN_ID"
EV="/tmp/blood-docs-verify-evidence-$RUN_ID"
mkdir "$ROOT/own"
cp -R docs "$ROOT/own/docs"
"$SCRIPT" drive guide -- python3 "$PWD/.cursor/skills/verify-blood-docs/scripts/check-site-guide.py" "$PWD/docs" guide
grep -q '^PASS ' "$EV/guide.stdout"
"$SCRIPT" drive guide-own-docs -- blood-docs build own
test ! -s "$EV/guide-own-docs.stderr"
)
```

A test in `pkg/core` compares the reference with the table of keys and with the fields and defaults of `SiteConfig` and `Frontmatter`. It fails for a missing name, a wrong default, or a wrong "No effect yet": `blood test pkg/core/src/config_check_tests.blood`.

## Gotchas

- A `text` block is the whole output of the block above it. A block without one must succeed without a warning.
- The guide stays in the folder of its last `cd`, as a reader's terminal does. Variables do not carry over between blocks.
- Whether a setting works is recorded in `pkg/core/src/config_check.blood`. Change it there and in the reference in the same pull request.
- The test does not see what a setting does, defaults that are written in words, the "No effect yet" of frontmatter fields, and the names from Mintlify. Check those by hand when they change.

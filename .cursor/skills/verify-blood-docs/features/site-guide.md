# Site Guide And Reference

Go from an empty folder to a configured site with several pages, and look up every setting and frontmatter field.

## Sub-features

- `docs/site-guide.md`: pages, order and badges, links and images (also from an old version and to a page with a slug), link checks, configuration, a sidebar of your own, drafts, versions, languages, publishing under a path, and what does not work yet.
- `docs/reference.md`: every setting of `blood-docs.toml` and every frontmatter field, with type, default and effect, and an example for all that work.
- Both pages build as a site together with the Quickstart, so their links are checked.

## How to get to it (user POV)

Follow the link under "Build a site" in the README.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root. The script runs each `sh` block of the guide in order in an empty folder and compares its output with the `text` block below it, if there is one. In the site that the guide publishes under a path, every address must lead to a file, and one with a `#` to an id in that page. The script also builds each example of the reference, and a site with broken links with `strict_links` on and off.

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

A test in `pkg/core` compares the reference with the table of keys and with the fields and defaults of `SiteConfig` and `Frontmatter`: `blood test pkg/core/src/config_check_tests.blood`. It fails for a name that is missing or made up, a wrong "No effect yet", or a wrong default in code style, such as `true`. It goes into every table wherever it can stand. `SAME_TABLE` in the test names the places that share their rows with another, such as footer links with header links.

## Gotchas

- A `text` block is the whole output of the block above it. A block without one must succeed without a warning.
- The guide stays in the folder of its last `cd`, as a reader's terminal does. Variables do not carry over between blocks.
- Whether a setting works is recorded in `pkg/core/src/config_check.blood`. Change it there and in the reference in the same pull request.
- The test does not see what a setting does, defaults that are written in words, such as "none", "required" or "the `id`", or name another setting, the "No effect yet" of frontmatter fields, and what the names from Mintlify stand for. It checks defaults with TOML only. Check those by hand when they change.

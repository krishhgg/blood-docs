# Build A Site

Run `blood-docs build` in a project folder and get a finished static site: linked pages, a stylesheet and copied assets. Problems are printed with file, line and column, and a failed build leaves the last site in place.

## Sub-features

- Finds `blood-docs.toml`, `blood-docs.json` or `docs.json`, in that order, or works without one.
- Reads `docs` and writes `dist`. `src_dir`, `out_dir` and `--out` change that.
- Prints each problem as `file:line:column: severity: CODE message`, then one summary line. Exits with `1` on errors and `2` on bad arguments.
- Leaves the output folder as it was when anything fails.
- Never replaces or deletes a file it did not write, even one that appears or changes while the build runs. It stops, names the file and says what to do. It says that the output folder was not changed, still has the old site, has the new one or is mixed, and that is true. An output folder that is a link, that holds the content, or that would be read back as content is refused.
- Refuses links out of the content folder or to hidden files, link loops, pipes, sockets, devices, file names that are not UTF-8, output names that Windows cannot store, and output folders whose names differ only in letter case.
- Repairs what a killed or half undone build left behind. What it does not know in there stays, with the warning `BD_BUILD_LEFTOVER`, and the build finishes.
- Writes the search index to `assets/bdocs-search/`, unless `[search]` has `enabled = false`. Drafts and hidden pages are not in it. A page or an asset that wants a path in that folder is refused. The build warns with `BD_BUILD_SEARCH_LARGE` when a site has so many different words that some searches will be cut short.
- `--timings` prints the time spent in each stage.

## How to get to it (user POV)

Put Markdown in `docs/` and run `blood-docs build`, or `blood-docs build website --out public` for a project elsewhere. Serve the output folder at `base_path`. `dist/.blood-docs-files` lists the files the build wrote, and the next build uses it to tell them from yours. Keep it.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root as an unprivileged user with Python 3.8+ on Linux or macOS. The site driver writes the same site without the CLI, so the two folders must hold the same bytes, except for the search index.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
ROOT="/tmp/blood-docs-verify-scratch-$RUN_ID"
EV="/tmp/blood-docs-verify-evidence-$RUN_ID"
test -x "$ROOT/bin/site-driver" || "$SKILL/scripts/build-site-driver.sh" "$ROOT/bin/site-driver"
cp -R "$SKILL/fixtures/site" "$ROOT/kestrel"
cp -R "$SKILL/fixtures/broken-site" "$ROOT/broken"

"$SCRIPT" drive build-site -- blood-docs build kestrel
echo 'Built 13 pages and 1 asset in kestrel/dist: 19 files written, 0 unchanged, 0 removed.' | diff - "$EV/build-site.stdout"
test ! -s "$EV/build-site.stderr"
"$SCRIPT" drive build-site-driver -- site-driver build "$SKILL/fixtures/site" "$EV/build-site-expected"
mkdir -p "$EV/build-site-expected/guides/deploy/images"
cp "$SKILL/fixtures/site/docs/guides/deploy/images/topology.svg" "$EV/build-site-expected/guides/deploy/images/"
diff -r --exclude=.blood-docs-files --exclude=bdocs-search "$EV/build-site-expected" "$ROOT/kestrel/dist"

"$SCRIPT" drive build-site-again -- blood-docs build kestrel
echo 'Built 13 pages and 1 asset in kestrel/dist: 0 files written, 19 unchanged, 0 removed.' | diff - "$EV/build-site-again.stdout"

"$SCRIPT" drive --expect-exit 1 build-site-broken -- blood-docs build broken
diff "$SKILL/fixtures/broken-site/expected/build.txt" "$EV/build-site-broken.stderr"
test ! -e "$ROOT/broken/dist"

"$SCRIPT" drive build-site-cases -- python3 "$SKILL/scripts/check-build-site.py"
)
```

`check-build-site.py` runs the release binary for each case: permissions, configuration order, refused output folders, foreign and edited files, links, pipes, stages that are not ours, builds that start together, and 40 builds killed at random moments. After every killed build, the next one must leave the same bytes as a clean build into an empty folder.

To measure a large site, write one with `bdocs-bench` or your own generator and run `blood-docs build DIR --timings`.

`blood test pkg/cli -k search` checks the index of a built site: answers from the written files alone, versions and languages, no trace of drafts and hidden pages, the refused folder, and turning it off. [search.md](search.md) has the rest.

## Gotchas

- Every file name of the search index but `search.bin` changes when anything that search can see changes. An open page that asks for a missing one must load `search.bin` again. An edit that search can't see, such as a link target, replaces none of them.

- Files are not synced one by one. After a power loss, delete the output folder and build again.
- A folder with no Markdown is an error, so a wrong path cannot empty a site.
- A build works in `dist/.blood-docs-stage`. The next build deletes from it every file with the contents that `.blood-docs-files` names for its path. During a build that list names the files of both sites. `new/` mirrors the site. In `swap/` and `old/` a file has the first 32 hex digits of the BLAKE3 digest of its path as its name. Anything else stays with a warning, and the build works in `dist/.blood-docs-stage-2`, or the next free number.
- A file that a killed build left half written is known only while it is empty or its source is the same. If the page changed since, it stays with a warning.
- The rules are at the top of `pkg/cli/src/output_folder.blood`. `blood test pkg/cli -k 'whatever somebody'` checks them with a second person who creates, edits, replaces, links and deletes files at random steps while builds fail or are killed, with `/proc` and without. A failure prints its seed. `RULES_SEEDS=SEED:1` in front of the command repeats it, and `RULES_SEEDS=5000000:800` tries 800 others in each of the four tests, which takes about a minute.
- All changes to the output folder are in `pkg/cli/src/output_folder.blood`. On Linux they go through open folders in `/proc/self/fd`. Elsewhere, and without `/proc`, each folder is checked right before it is used. The tests in `output_tests.blood` take both ways on Linux.
- The build hashes the files already in the output folder, so a second build can take longer in `write` than the first.
- `blood test pkg/cli -k 'a build killed'` and `-k 'a failed change'` fail or stop the build at every single change to the disk, with and without a system call that swaps two files.
- Reading and compiling share one pass. `--timings` splits it by the time its workers spent on either half. Every page is rendered before the output folder changes, so the finished site is held in memory once.

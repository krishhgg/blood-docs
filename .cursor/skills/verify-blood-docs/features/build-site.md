# Build A Site

Run `blood-docs build` in a project folder and get a finished static site: linked pages, a stylesheet and copied assets. Problems are printed with file, line and column, and a failed build leaves the last site in place.

## Sub-features

- Finds `blood-docs.toml`, `blood-docs.json` or `docs.json`, in that order, or works without one.
- Reads `docs` and writes `dist`. `src_dir`, `out_dir` and `--out` change that.
- Prints each problem as `file:line:column: severity: CODE message`, then one summary line. Exits with `1` on errors and `2` on bad arguments.
- Leaves the output folder as it was when anything fails.
- Never replaces or deletes a file it did not write, even one that appears or changes while the build runs. It stops, names the file and says what to do. An output folder that is a link, that holds the content, or that would be read back as content is refused.
- Refuses links out of the content folder or to hidden files, link loops, pipes, sockets, devices, file names that are not UTF-8, output names that Windows cannot store, and output folders whose names differ only in letter case.
- Repairs what a killed build left behind.
- `--timings` prints the time spent in each stage.

## How to get to it (user POV)

Put Markdown in `docs/` and run `blood-docs build`, or `blood-docs build website --out public` for a project elsewhere. Serve the output folder at `base_path`. `dist/.blood-docs-files` lists the files the build wrote, and the next build uses it to tell them from yours. Keep it.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root as an unprivileged user with Python 3.8+ on Linux or macOS. The site driver writes the same site without the CLI, so the two folders must hold the same bytes.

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
echo 'Built 13 pages and 1 asset in kestrel/dist: 15 files written, 0 unchanged, 0 removed.' | diff - "$EV/build-site.stdout"
test ! -s "$EV/build-site.stderr"
"$SCRIPT" drive build-site-driver -- site-driver build "$SKILL/fixtures/site" "$EV/build-site-expected"
mkdir -p "$EV/build-site-expected/guides/deploy/images"
cp "$SKILL/fixtures/site/docs/guides/deploy/images/topology.svg" "$EV/build-site-expected/guides/deploy/images/"
diff -r --exclude=.blood-docs-files "$EV/build-site-expected" "$ROOT/kestrel/dist"

"$SCRIPT" drive build-site-again -- blood-docs build kestrel
echo 'Built 13 pages and 1 asset in kestrel/dist: 0 files written, 15 unchanged, 0 removed.' | diff - "$EV/build-site-again.stdout"

"$SCRIPT" drive --expect-exit 1 build-site-broken -- blood-docs build broken
diff "$SKILL/fixtures/broken-site/expected/build.txt" "$EV/build-site-broken.stderr"
test ! -e "$ROOT/broken/dist"

"$SCRIPT" drive build-site-cases -- python3 "$SKILL/scripts/check-build-site.py"
)
```

`check-build-site.py` runs the release binary for each case: permissions, configuration order, refused output folders, foreign and edited files, links, pipes, stages that are not ours, builds that start together, and 40 builds killed at random moments. After every killed build, the next one must leave the same bytes as a clean build into an empty folder.

To measure a large site, write one with `bdocs-bench` or your own generator and run `blood-docs build DIR --timings`.

## Gotchas

- Files are not synced one by one. After a power loss, delete the output folder and build again.
- A folder with no Markdown is an error, so a wrong path cannot empty a site.
- A build works in `dist/.blood-docs-stage`. The next build deletes one that a killed build left, but only when it knows everything in it. Move out what the message names, then build again.
- All changes to the output folder are in `pkg/cli/src/output_folder.blood`. On Linux they go through open folders in `/proc/self/fd`. Elsewhere, and without `/proc`, each folder is checked right before it is used. The tests in `output_tests.blood` take both ways on Linux.
- The build hashes the files already in the output folder, so a second build can take longer in `write` than the first.
- `blood test pkg/cli -k 'a build killed'` and `-k 'a failed change'` fail or stop the build at every single change to the disk, with and without a system call that swaps two files.
- Reading and compiling share one pass, as do rendering and writing. `--timings` splits each pass by the time its workers spent on either half.

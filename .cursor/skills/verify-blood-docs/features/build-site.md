# Build A Site

Run `blood-docs build` in a project folder and get a finished static site: linked pages, a stylesheet and copied assets. Problems are printed with file, line and column, and a failed build leaves the last site in place.

## Sub-features

- Finds `blood-docs.toml`, `blood-docs.json` or `docs.json`, in that order, or works without one.
- Warns about every key in the configuration that it does not know, with its place, its full name and the key that was probably meant. A setting from Mintlify's `docs.json` that is not supported gets a warning too. Settings that are read but do nothing yet get one warning per section. None of these change the exit status, and they come again on every build.
- Reads `docs` and writes `dist`. `src_dir`, `out_dir` and `--out` change that.
- Prints each problem as `file:line:column: severity: CODE message`, then one summary line. Exits with `1` on errors and `2` on bad arguments.
- Leaves the output folder as it was when anything fails.
- Never replaces or deletes a file it did not write, even one that appears or changes while the build runs. It stops, names the file and says what to do. It says that the output folder was not changed, still has the old site, has the new one or is mixed, and that is true. An output folder that is a link, that holds the content, or that would be read back as content is refused.
- Refuses links out of the content folder or to hidden files, link loops, pipes, sockets, devices, file names that are not UTF-8, output names that Windows cannot store, and output folders whose names differ only in letter case.
- Repairs what a killed or half undone build left behind. What it does not know in there stays, with the warning `BD_BUILD_LEFTOVER`, and the build finishes.
- Compiles and writes only what changed since the last build, and leaves the same files and reports the same problems as a build that starts from nothing.
- Does without its cache when that is missing, damaged, from another version or in use, and warns when it is somebody else's folder, a link, below a link to nowhere, or touches the content or the output. The cache is never a reason to fail, and files in it that are not ours stay as they are.
- Writes a search index of the site to `assets/bdocs-search/`, without drafts and hidden pages. `enabled = false` under `[search]` leaves it out. A page or an asset that wants a path in that folder is refused. When the index takes so much of a search's download limit that some searches show only the best matches, the build says so with `BD_BUILD_SEARCH_LARGE`.
- `--timings` prints the time spent in each stage.

## How to get to it (user POV)

Put Markdown in `docs/` and run `blood-docs build`, or `blood-docs build website --out public` for a project elsewhere. Serve the output folder at `base_path`. `dist/.blood-docs-files` lists the files the build wrote, and the next build uses it to tell them from yours. Keep it. `.blood-docs/cache` in the project makes the next build fast. It can be deleted.

What a change costs:

| Change | Compiled | Links checked | Rendered | Search index |
| --- | --- | --- | --- | --- |
| Text of a page | that page | that page | that page | new |
| Text of a hidden page or a draft, or where a link leads | that page | that page | that page | kept |
| A heading's id | that page | every page | that page | new |
| A title, route or the draft flag, or a page added, renamed or deleted | that page | every page | every page | new |
| A sidebar field, or an asset added, renamed or deleted | that page | every page | every page | kept |
| A setting that is not a compile option | none | every page | every page | new if it changes an address, version or language |
| A compile option | every page | every page | every page | new if it changes what a page says |
| A new version of `blood-docs` | every page | every page | every page | new |

A new search index is made from every page and gives all its files but `search.bin` new names, so all of them are written and the old ones removed. An index that is kept is not made at all.

A rendered page that comes out as before is not written. So a new page of one version writes that version's pages, whose sidebar names it, and its counterparts in other versions and languages, whose lists lead to it.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root as an unprivileged user with Python 3.8+ on Linux or macOS. The site driver writes the same site without the CLI, so the two folders must hold the same bytes, except for the search index, which the driver does not make.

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

echo 'One more sentence.' >> "$ROOT/kestrel/docs/index.md"
"$SCRIPT" drive build-site-edit -- blood-docs build kestrel
echo 'Built 13 pages and 1 asset in kestrel/dist: 5 files written, 14 unchanged, 3 removed.' | diff - "$EV/build-site-edit.stdout"
cp -R "$ROOT/kestrel" "$ROOT/kestrel-fresh"
rm -r -- "$ROOT/kestrel-fresh/dist" "$ROOT/kestrel-fresh/.blood-docs"
"$SCRIPT" drive build-site-fresh -- blood-docs build kestrel-fresh
diff -r "$ROOT/kestrel-fresh/dist" "$ROOT/kestrel/dist"

# A page of the old version is hidden, so its counterpart no longer leads to it. Pages that show neither stay.
cp -R "$SKILL/fixtures/scoped-site" "$ROOT/scoped"
"$SCRIPT" drive build-scoped -- blood-docs build scoped
test ! -s "$EV/build-scoped.stderr"
grep -q 'href="/kestrel/v1/quickstart/"' "$ROOT/scoped/dist/quickstart/index.html"
sed -i.bak '1s/^/---\nhidden: true\n---\n/' "$ROOT/scoped/docs/v1/quickstart.md" && rm "$ROOT/scoped/docs/v1/quickstart.md.bak"
"$SCRIPT" drive build-scoped-hide -- blood-docs build scoped
test -z "$(grep 'href="/kestrel/v1/quickstart/"' "$ROOT/scoped/dist/quickstart/index.html")"
cp -R "$ROOT/scoped" "$ROOT/scoped-fresh"
rm -r -- "$ROOT/scoped-fresh/dist" "$ROOT/scoped-fresh/.blood-docs"
"$SCRIPT" drive build-scoped-fresh -- blood-docs build scoped-fresh
diff -r "$ROOT/scoped-fresh/dist" "$ROOT/scoped/dist"

"$SCRIPT" drive --expect-exit 1 build-site-broken -- blood-docs build broken
diff "$SKILL/fixtures/broken-site/expected/build.txt" "$EV/build-site-broken.stderr"
test ! -e "$ROOT/broken/dist"

"$SCRIPT" drive build-site-cases -- python3 "$SKILL/scripts/check-build-site.py"
)
```

`check-build-site.py` runs the release binary for each case: permissions, configuration order, refused output folders, foreign and edited files, links, pipes, stages that are not ours, builds that start together, typing mistakes in the configuration, a cache that is old, missing, damaged, huge, behind a link or from another program, edits right after a build, and 40 builds killed at random moments. After each of these the next build must leave the same bytes as a build of a fresh copy of the project, which has no cache.

To measure a large site, run `blood-docs build DIR --timings` on it: once without `.blood-docs` and the output folder, then after an edit. A build that starts within two seconds of an edit reads the edited files again next time, so wait before you measure one without changes.

## Gotchas

- The keys of the configuration are listed in `keys_of` in `pkg/core/src/config_check.blood`. A new key goes there too, and a key that starts to work loses its `!`. `blood test pkg/core/src/config_check_tests.blood` compares the list with both decoders and with the fields of `SiteConfig` and its parts, so a new field fails there until the list has it.
- Versions count as soon as `[[versions.versions]]` has an entry. Only `enabled = false` turns them off.
- Files are not synced one by one. After a power loss, delete the output folder and build again.
- A folder with no Markdown is an error, so a wrong path cannot empty a site.
- A content file counts as unchanged when its size, times and file number are what they were when it was read. If something changed it less than two seconds before that, or the disk has no such data, the next build reads it again. Windows always reads everything, because the time of the last change is not certain there.
- The same rule holds for files in the output folder, which are read to find edits. Files that a build wrote are always read by the next one. A file that is about to be replaced or removed is always read first, so a wrong answer can hide an edit but never delete it. To read everything again, delete `.blood-docs/cache`. The list of our files is in the output folder and stays.
- Every file in the cache starts with a mark, `blood-docs state` or `blood-docs pages`. Only files with the mark are replaced, added to or deleted.
- The digests in the cache find damage, not forgery. Whoever can write into the cache folder can put any page into the next build, so do not take a cache from somebody you do not trust.
- The cache belongs to one program file, by its version, size, times and file number. The system says which file is running, also on macOS, which was not tested. Where it cannot say, such as on Linux without `/proc`, there is no cache and every build does all the work.
- The cache holds each compiled page and, apart from it, a small record of the page's headings and links. When links are checked again, only these records are read. The compiled page is read to render it, and its text then also goes into a new search index, so no build reads it twice for that. `blood test pkg/cli -k 'links are checked again'` counts the bytes.
- The cache only holds statements about files with a digest, so it is saved once, at the end. A build that is killed learns nothing, and the next one repeats its work.
- `blood test pkg/cli -k 'random edits'` changes text, headings, titles, addresses, order, the hidden and draft flags, tags, navigation, settings, theme and assets and turns search off and on at random, makes builds fail or kills them, damages the cache or puts an old or foreign one in its place, and compares every build with one that has no cache, byte for byte. It also writes the project folder in different ways, builds into two output folders and moves the same settings to another file. A third test does the same to a site with two versions and two languages. A failure prints its seed. `EDIT_SEEDS=SEED:1` in front of the command repeats it, and `EDIT_SEEDS=5000:10` tries 10 others.
- `blood test pkg/cli -k search` searches the written files as a browser would, compares the index of a site with that of the same site without its drafts and hidden pages, and shows for each kind of change whether the index is made again. For that it puts a size into the cache that no index has: a build that keeps the index warns with that size.
- A build works in `dist/.blood-docs-stage`. The next build deletes from it every file with the contents that `.blood-docs-files` names for its path. During a build that list names the files of both sites. `new/` mirrors the site. In `swap/` and `old/` a file has the first 32 hex digits of the BLAKE3 digest of its path as its name. Anything else stays with a warning, and the build works in `dist/.blood-docs-stage-2`, or the next free number.
- A new folder moves from the stage into the site as a whole. Then the build lists it: it must hold the files that were written and nothing else. If somebody changed `new/` during the build, it stops with an error, the old site stays, and what is not from Blood Docs stays in the stage and is named. `blood test pkg/cli -k 'changed stage'` moves, replaces and links these folders and puts things into them in the middle of a build.
- Some disks give a name back in another Unicode form than the one it was written in, such as `é` as `e` and an accent. A listed name that is not in our list counts as ours when a name of ours that was not listed leads to the same file. `blood test pkg/cli -k 'form of a name'` builds six times on such a disk and puts a foreign file there.
- A file that a killed build left half written is known only while it is empty or its source is the same. If the page changed since, it stays with a warning.
- The rules are at the top of `pkg/cli/src/output_folder.blood`. `blood test pkg/cli -k 'whatever somebody'` checks them with a second person who creates, edits, replaces, links and deletes files at random steps while builds fail or are killed, with `/proc` and without. A failure prints its seed. `RULES_SEEDS=SEED:1` in front of the command repeats it, and `RULES_SEEDS=5000000:800` tries 800 others in each of the four tests, which takes about a minute.
- All changes to the output folder are in `pkg/cli/src/output_folder.blood`. On Linux they go through open folders in `/proc/self/fd`. Elsewhere, and without `/proc`, each folder is checked right before it is used. The tests in `output_tests.blood` take both ways on Linux.
- `blood test pkg/cli -k 'a build killed'` and `-k 'a failed change'` fail or stop the build at every single change to the disk, with and without a system call that swaps two files.
- `find` includes reading the last build's plan, which happens at the same time. Reading and compiling share one pass. `--timings` splits it by the time its workers spent on either half. Every page that needs it is rendered before the output folder changes, and only files that differ stay in memory.

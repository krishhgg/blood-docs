# JavaScript Parser

Read a JavaScript module or script into a syntax tree with exact source ranges, or get one located error. `bdocs.js` never guesses: code it does not understand is refused. The `blood-docs` CLI does not call it yet, so a small driver stands in for the CLI here.

## Sub-features

- Current ECMAScript in modules and scripts: classes with private members, destructuring, async and generator functions, optional chains, templates, `using`, import attributes and `import defer`.
- JSX elements, fragments, attributes and text, when the `jsx` option is on.
- Early errors, such as a bad assignment target, `await` in the wrong place, an unknown label or an undeclared private name.
- One flat list of nodes with integer IDs and byte ranges. Operators, modifiers and missing semicolons are recorded on the node.
- `BD_JS_SYNTAX` for errors and `BD_JS_LIMIT` for input over 4 MiB or nested more than 512 deep. Both limits are options.

| Accepted without a check | Refused |
| --- | --- |
| Names declared twice | Decorators |
| Patterns inside regular expressions | `import source` |
| Exports that repeat a name or name nothing | TypeScript |
| | JSX spread children, `{...items}` between tags |

## How to get to it (user POV)

Call `bdocs.js.parse(path, src, ParseOptions { module: true })`. Add `jsx: true` for a file with JSX. `path` only labels the diagnostics. When `result.diagnostics` is empty, walk `result.tree` from `tree.root` with `first_child` and `next_sibling`. `NodeKind` lists the children of each kind in order, and an `Absent` node marks an optional child that is missing.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this from the repository root. It needs Node 22, npm and git, and downloads about 60 MB into the scratch directory. The comparison uses Acorn, Babel, three TypeScript releases and the Test262 suite at fixed versions. Nothing from Test262 is executed. Set `JOBS` to change the number of processes from 4.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
SCRATCH="/tmp/blood-docs-verify-scratch-${RUN_ID}"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
"$SKILL/scripts/build-js-driver.sh" "$SCRATCH/bin/js-driver"

mkdir -p "$SCRATCH/npm"
npm install --prefix "$SCRATCH/npm" --ignore-scripts --no-audit --no-fund acorn@8.19.2 acorn-jsx@5.3.2 @babel/parser@8.1.9 \
  ts58@npm:typescript@5.8.3 ts59@npm:typescript@5.9.3 ts60@npm:typescript@6.0.2
git init -q "$SCRATCH/test262"
git -C "$SCRATCH/test262" fetch -q --depth 1 https://github.com/tc39/test262 3bdf15a6e251c469fea90cc613486b84272785a7
git -C "$SCRATCH/test262" checkout -q FETCH_HEAD

export NODE_MODULES="$SCRATCH/npm/node_modules"
"$SCRIPT" drive js-test262 -- node "$SKILL/scripts/js/test262.mjs" "$SCRATCH/bin/js-driver" "$SCRATCH/test262" "$EV/js-test262.json"
"$SCRIPT" drive js-fuzz -- node "$SKILL/scripts/js/fuzz.mjs" "$SCRATCH/bin/js-driver" 1 40000
"$SCRIPT" drive js-hostile -- node "$SKILL/scripts/js/hostile.mjs" "$SCRATCH/bin/js-driver"
)
```

- `js-test262` compares each verdict with what the test expects and each tree with Acorn's: node kinds, operators, flags, ranges and order. `wronglyRejected`, `wronglyAccepted` and `differentTree` must be 0. `outOfScope` counts the rows of the table above.
- `js-fuzz` parses random programs and broken versions of them. One program in four is short and holds one awkward construct, such as an escaped key or a function inside a parameter default, so that no other error hides it. A failure prints its seed. `node fuzz.mjs <driver> <seed> 1` repeats it. A third of the programs use JSX. V8, or Babel for JSX, decides when only Acorn disagrees, and `acornAlone` counts those programs. Every tree is also damaged once to prove that the comparison notices, so `damageMissed` must be 0.
- `js-hostile` nests 44 constructs up to 100,000 deep, on the main thread and on worker tasks, and doubles 34 long inputs. A crash, or a doubling that takes over three times as long, fails.

## Gotchas

- JSX text and attribute strings keep their entities, such as `&lt;`, undecoded.
- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- Offsets are UTF-8 bytes. The scripts convert them to UTF-16 to compare with Acorn. Diagnostic columns count Unicode characters from 1.
- A long operator or member chain makes a deep tree without counting as nesting. Walk trees with a loop, not with recursion.
- `ID_START` and `ID_EXTRA` in `unicode.blood` hold the Unicode 18 tables of Acorn 8.19.2.
- Sloppy scripts accept what browsers do, such as `f() = 1` and HTML comments.

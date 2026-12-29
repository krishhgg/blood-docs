# JavaScript Parser

Read a JavaScript module or script into a syntax tree with exact source ranges, or get one located error. `bdocs.js` never guesses: code it does not understand is refused. The `blood-docs` CLI does not call it yet, so a small driver stands in for the CLI here.

## Sub-features

- Expressions, arrow functions, destructuring, functions, object methods, blocks and `return`. Classes and all other statements are refused as "not supported yet".
- Early errors, such as a bad assignment target, `await` in the wrong place or a repeated `__proto__`.
- One flat list of nodes with integer IDs and byte ranges. Operators, modifiers and missing semicolons are recorded on the node.
- `BD_JS_SYNTAX` for errors and `BD_JS_LIMIT` for input over 4 MiB or nested more than 512 deep. Both limits are options.

Names declared twice and patterns inside regular expressions are accepted without a check. Decorators and `import.source` are refused.

## How to get to it (user POV)

Call `bdocs.js.parse(path, src, ParseOptions { module: true })`. `path` only labels the diagnostics. When `result.diagnostics` is empty, walk `result.tree` from `tree.root()` with `first_child` and `next_sibling`. `NodeKind` lists the children of each kind in order, and an `Absent` node marks an optional child that is missing.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this from the repository root. It needs Node 22. The driver reads frames of a mode, a byte length and the source. `m` parses a module and `s` a script. It answers each frame with one line: the nodes as `kind,operator,flags,start,end,first child,next sibling`, or `!` and the error.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
SCRATCH="/tmp/blood-docs-verify-scratch-${RUN_ID}"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
"$SKILL/scripts/build-js-driver.sh" "$SCRATCH/bin/js-driver"

frame() { printf '%s %s\n%s\n' "$1" "$(printf '%s' "$2" | wc -c)" "$2"; }
repeat() { head -c "$2" /dev/zero | tr '\0' "$1"; }
{
  frame m 'π = b * c'
  frame m '(a, { b = 1 }) => a'
  frame m '(a, { b = 1 })'
  frame m "$(printf 'a\nawait = 1')"
  frame s 'await = 1'
  frame m "$(repeat '(' 600)1$(repeat ')' 600)"
  frame m "({$(yes 'a({' | head -n 5000 | tr -d '\n')"
} > "$SCRATCH/js-small.txt"
{ printf 'm 4194305\n'; repeat ' ' 4194305; printf '\n'; } > "$SCRATCH/js-large.txt"

"$SCRIPT" drive js-parse -- sh -c '"$1" < "$2" && "$1" < "$3"' sh "$SCRATCH/bin/js-driver" "$SCRATCH/js-small.txt" "$SCRATCH/js-large.txt"
diff - "$EV/js-parse.stdout" <<'EXPECTED'
7;NodeKind.Ident,TokenKind.None,0,0,2,0,4;NodeKind.Ident,TokenKind.None,0,5,6,0,3;NodeKind.Ident,TokenKind.None,0,9,10,0,0;NodeKind.Binary,TokenKind.Star,0,5,10,2,0;NodeKind.Assign,TokenKind.Eq,0,0,10,1,0;NodeKind.ExpressionStatement,TokenKind.None,2048,0,10,5,0;NodeKind.Program,TokenKind.None,0,0,10,6,0
12;NodeKind.Ident,TokenKind.None,0,1,2,0,6;NodeKind.Ident,TokenKind.None,0,6,7,0,3;NodeKind.Number,TokenKind.None,0,10,11,0,0;NodeKind.AssignPattern,TokenKind.None,0,6,11,2,0;NodeKind.Property,TokenKind.None,128,6,11,4,0;NodeKind.ObjectPattern,TokenKind.None,0,4,13,5,0;NodeKind.Params,TokenKind.None,0,0,14,1,9;NodeKind.Absent,TokenKind.None,0,0,0,0,7;NodeKind.Ident,TokenKind.None,0,18,19,0,0;NodeKind.Arrow,TokenKind.None,0,0,19,8,0;NodeKind.ExpressionStatement,TokenKind.None,2048,0,19,10,0;NodeKind.Program,TokenKind.None,0,0,19,11,0
!BD_JS_SYNTAX 1:9 Only a destructuring pattern allows this in an object literal
!BD_JS_SYNTAX 2:7 Unexpected `=`
5;NodeKind.Ident,TokenKind.None,0,0,5,0,2;NodeKind.Number,TokenKind.None,0,8,9,0,0;NodeKind.Assign,TokenKind.Eq,0,0,9,1,0;NodeKind.ExpressionStatement,TokenKind.None,2048,0,9,3,0;NodeKind.Program,TokenKind.None,0,0,9,4,0
!BD_JS_LIMIT 1:256 Code is nested too deeply
!BD_JS_LIMIT 1:1525 Code is nested too deeply
!BD_JS_LIMIT 1:1 Input exceeds the byte limit
EXPECTED

"$SCRIPT" drive js-recursion -- node "$SKILL/scripts/js/recursion.mjs" "$PWD/pkg/js/src"
)
```

The first line is the tree of `π = b * c`, whose ranges count UTF-8 bytes. The next two show that the token after `)` decides between parameters and a group. `await` is a name in a script but not in a module, and the error is on line 2. The last three exceed the nesting and size limits. One of them nests methods inside parameters.

`js-recursion` reads the parser's source and lists every way in which its functions call each other in a circle without counting a level of nesting. There must be none, because such a circle lets input overflow the stack.

## Gotchas

- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- Diagnostic columns count Unicode characters from 1. U+2028 and U+2029 do not begin a new line there, as in editors, although JavaScript ends a line at them. Node offsets count UTF-8 bytes from 0.
- One pair of parentheses counts as two levels of nesting.
- A long operator or member chain makes a deep tree without counting as nesting. Walk trees with a loop, not with recursion.
- Sloppy scripts accept what browsers do, such as `f() = 1` and HTML comments.

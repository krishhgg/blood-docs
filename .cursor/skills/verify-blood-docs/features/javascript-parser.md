# JavaScript Parser

Read a JavaScript module or script into a syntax tree with exact source ranges, or get one located error. `bdocs.js` never guesses: code it does not understand is refused. The `blood-docs` CLI does not call it yet, so a small driver stands in for the CLI here.

## Sub-features

- Current ECMAScript in modules and scripts: classes with private members, destructuring, async and generator functions, optional chains, templates, `using`, import attributes and `import defer`.
- JSX elements, fragments, attributes and text, when the `jsx` option is on.
- TypeScript types when the `typescript` option is on: annotations on parameters, return values and variables, `as`, `satisfies`, `!`, `<T>value`, type arguments, generic functions, interfaces and type aliases. One parser reads every type.
- Early errors, such as a bad assignment target, `await` in the wrong place, an unknown label or an undeclared private name.
- One flat list of nodes with integer IDs and byte ranges. Operators, modifiers and missing semicolons are recorded on the node.
- `BD_JS_SYNTAX` for errors and `BD_JS_LIMIT` for input over 4 MiB or nested more than 512 deep. Both limits are options. A third limit is fixed: where TypeScript can be read in two ways, the parser goes back at most 16 times the input plus 1 MiB in total. It remembers what it tried, so flat code takes linear time at any length. Only dozens of such places inside each other, around much other code, reach the limit. One list of more than 512 comparisons, such as `a < b, a < b`, also gives `BD_JS_LIMIT` when something in it is or could be JSX or a regular expression.

| Accepted without a check | Refused |
| --- | --- |
| Names declared twice | Decorators |
| Patterns inside regular expressions | `import source` |
| Exports that repeat a name or name nothing | JSX elements followed by `(`, `[`, `.`, `?.`, `!` or a template in TypeScript, which JavaScript reads differently |
| | `declare`, `enum`, `namespace`, `import type`, `export type`, functions without a body, and in classes field types, `?`, `!`, modifiers, index signatures, `implements`, type parameters of the class and type arguments of its base |
| Type errors, and rules about where a type modifier or a reserved word can stand in a type | `<//` in TSX, where JavaScript begins a comment and TypeScript closes a tag |
| | An arrow function with a return type at the end of the first branch of a condition, as in `a ? (b): c => d : e` or `a ? (b): c => (d) : e => f`, because its `:` could also belong to the condition. Parentheses around it help. So does a list that can only be parameters: an empty one, or one that begins with `...`, `b: T` or `b?` |
| | `as const` before `\|`, `&`, `.` or `[`, and `await as T` or `await satisfies T` in scripts and the same after `yield` where an expression begins, which JavaScript and TypeScript read differently |
| | JSX spread children, `{...items}` between tags |

## How to get to it (user POV)

Call `bdocs.js.parse(path, src, ParseOptions { module: true })`. Add `jsx: true` for a file with JSX and `typescript: true` for one with types. `path` only labels the diagnostics. When `result.diagnostics` is empty, walk `result.tree` from `tree.root()` with `first_child` and `next_sibling`. `NodeKind` lists the children of each kind in order, and an `Absent` node marks an optional child that is missing.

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

frame() { printf '%s %s\n%s\n' "$1" "$(printf '%s' "$2" | wc -c)" "$2"; }
repeat() { head -c "$2" /dev/zero | tr '\0' "$1"; }
{
  frame m 'π = b * c'
  frame m '(a, { b = 1 }) => a'
  frame m '(a, { b = 1 })'
  frame m "$(printf 'a\nawait = 1')"
  frame s 'await = 1'
  frame tm 'a<b>(c as d)'
  frame tm 'a ? (b) : c => d'
  frame tm 'a as const | b'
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
12;NodeKind.Ident,TokenKind.None,0,0,1,0,4;NodeKind.Ident,TokenKind.None,0,2,3,0,0;NodeKind.TypeRef,TokenKind.None,0,2,3,2,0;NodeKind.TypeArgs,TokenKind.None,0,1,4,3,0;NodeKind.Instantiation,TokenKind.None,0,0,4,1,9;NodeKind.Ident,TokenKind.None,0,5,6,0,8;NodeKind.Ident,TokenKind.None,0,10,11,0,0;NodeKind.TypeRef,TokenKind.None,0,10,11,7,0;NodeKind.As,TokenKind.None,0,5,11,6,0;NodeKind.Call,TokenKind.None,0,0,12,5,0;NodeKind.ExpressionStatement,TokenKind.None,2048,0,12,10,0;NodeKind.Program,TokenKind.None,0,0,12,11,0
11;NodeKind.Ident,TokenKind.None,0,0,1,0,3;NodeKind.Ident,TokenKind.None,0,5,6,0,0;NodeKind.Paren,TokenKind.None,0,4,7,2,8;NodeKind.Ident,TokenKind.None,0,10,11,0,0;NodeKind.Params,TokenKind.None,0,10,11,4,7;NodeKind.Absent,TokenKind.None,0,10,10,0,5;NodeKind.Ident,TokenKind.None,0,15,16,0,0;NodeKind.Arrow,TokenKind.None,0,10,16,6,0;NodeKind.Conditional,TokenKind.None,0,0,16,1,0;NodeKind.ExpressionStatement,TokenKind.None,2048,0,16,9,0;NodeKind.Program,TokenKind.None,0,0,16,10,0
!BD_JS_SYNTAX 1:12 Put parentheses around the `as const` expression before this operator
!BD_JS_LIMIT 1:256 Code is nested too deeply
!BD_JS_LIMIT 1:1525 Code is nested too deeply
!BD_JS_LIMIT 1:1 Input exceeds the byte limit
EXPECTED

mkdir -p "$SCRATCH/npm"
npm install --prefix "$SCRATCH/npm" --ignore-scripts --no-audit --no-fund acorn@8.19.2 acorn-jsx@5.3.2 @babel/parser@8.1.9 \
  ts58@npm:typescript@5.8.3 ts59@npm:typescript@5.9.3 ts60@npm:typescript@6.0.2
git init -q "$SCRATCH/test262"
git -C "$SCRATCH/test262" fetch -q --depth 1 https://github.com/tc39/test262 3bdf15a6e251c469fea90cc613486b84272785a7
git -C "$SCRATCH/test262" checkout -q FETCH_HEAD

export NODE_MODULES="$SCRATCH/npm/node_modules"
"$SCRIPT" drive js-test262 -- node "$SKILL/scripts/js/test262.mjs" "$SCRATCH/bin/js-driver" "$SCRATCH/test262" "$EV/js-test262.json"
"$SCRIPT" drive js-fuzz -- node "$SKILL/scripts/js/fuzz.mjs" "$SCRATCH/bin/js-driver" 1 40000
"$SCRIPT" drive js-recursion -- node "$SKILL/scripts/js/recursion.mjs" "$PWD/pkg/js/src"
"$SCRIPT" drive js-nesting -- node "$SKILL/scripts/js/nesting.mjs" "$SCRATCH/bin/js-driver" m
"$SCRIPT" drive js-nesting-jsx -- node "$SKILL/scripts/js/nesting.mjs" "$SCRATCH/bin/js-driver" mx
"$SCRIPT" drive js-nesting-ts -- node "$SKILL/scripts/js/nesting.mjs" "$SCRATCH/bin/js-driver" tm
"$SCRIPT" drive js-nesting-tsx -- node "$SKILL/scripts/js/nesting.mjs" "$SCRATCH/bin/js-driver" tmx
"$SCRIPT" drive js-hostile -- node "$SKILL/scripts/js/hostile.mjs" "$SCRATCH/bin/js-driver"
)
```

The driver reads frames of a mode, a byte length and the source, and answers each with one line: the nodes as `kind,operator,flags,start,end,first child,next sibling`, or `!` and the error.

The letter `g` in a mode, as in `tmg`, makes the parser forget its guesses. The answer must stay the same.

- `js-parse` checks eleven answers word for word. The first line is the tree of `π = b * c`, whose ranges count UTF-8 bytes. The next two show that the token after `)` decides between parameters and a group. `await` is a name in a script but not in a module, and the error is on line 2. The next three use TypeScript: type arguments of a call, a colon that belongs to the condition rather than to a return type, and a union type that looks like an operator, which is refused. The last three exceed the nesting and size limits. One of them nests methods inside parameters.
- `js-test262` compares each verdict with what the test expects and each tree with Acorn's: node kinds, operators, flags, ranges and order. Children must also lie inside their parents, one after another. `wronglyRejected`, `wronglyAccepted` and `differentTree` must be 0. `outOfScope` counts the rows of the table above.
- `js-fuzz` parses random programs and broken versions of them. One program in four is short and holds one awkward construct, such as an escaped key or a function inside a parameter default, so that no other error hides it. A failure prints its seed. `node fuzz.mjs <driver> <seed> 1` repeats it. A third of the programs use JSX. V8 decides when only Acorn disagrees, or Babel for JSX and `using`, which this V8 does not know, and `acornAlone` counts those programs. Every tree is also damaged once to prove that the comparison notices, so `damageMissed` must be 0.
- `js-recursion` reads the parser's source and lists every way in which its functions call each other in a circle without counting a level of nesting. There must be none, because such a circle lets input overflow the stack. A mention of a function counts as a call, and code the script cannot follow, such as a function value, is an error. It first proves itself on 18 short samples.
- `js-nesting` and its three variants for JSX, TypeScript and TSX nest every construct inside every place that can hold it, and random mixes of them, 3,000 deep on the main thread and on worker tasks. Every input must give `BD_JS_LIMIT`, except chains such as `a = a = a =`, which do not count as nesting. The script closes every bracket, so that the depth is the only fault.
- `js-hostile` nests 64 constructs up to 100,000 deep, on the main thread and on worker tasks, and doubles 68 long inputs. 18 of those are flat lists in which every `<` or `:` could begin a type. A crash, or a doubling that takes over three times the time or memory, fails. It needs GNU time at `/usr/bin/time`.

## Gotchas

- JSX text and attribute strings keep their entities, such as `&lt;`, undecoded.
- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- Offsets are UTF-8 bytes. The scripts convert them to UTF-16 to compare with Acorn. Diagnostic columns count Unicode characters from 1. U+2028 and U+2029 do not begin a new line there, as in editors, although JavaScript ends a line at them.
- Nodes with `FLAG_TYPE_ONLY` mean nothing at run time.
- An expression in brackets, such as `(a)`, `[a]` or `f(a)`, counts as two levels of nesting, and an arrow function with a block body as three.
- Chains of operators, members, `else if`, `? :` and `=` make a deep tree without counting as nesting. Walk trees with a loop, not with recursion. Only `a ** b ** c` and chained conditional types still count each link, so they stop after about 500.
- `ID_START` and `ID_EXTRA` in `unicode.blood` hold the Unicode 18 tables of Acorn 8.19.2.
- Sloppy scripts accept what browsers do, such as `f() = 1` and HTML comments.

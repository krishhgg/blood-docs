# JSX Transformation

Compile JSX into JavaScript that imports React’s automatic runtime, then render the generated module on the server.

## Sub-features

- Preserve JavaScript comparisons, division and regular expressions inside methods named `class`.
- Distinguish prefix updates on a new line from postfix updates followed by division.
- Keep directives ahead of imports and select helpers for elements, fragments, repeated keys and keys after a spread.
- Pass up to 128 children positionally to `createElement`. Put wider sibling lists in a final `children` array so JavaScript calls stay small. Earlier `children` attributes still run before the array overrides them.
- Report mismatched closing tags with their source location and return no partial module.

## How to get to it (user POV)

Call `bdocs.compiler.transform_jsx(path, source, bdocs.compiler.JsxTransformOptions {})`. Inspect `diagnostics` before using `code`. With `auto_import: false`, supply the runtime bindings indicated by the `used_*` flags yourself.

Blood accepts repeated explicit `key` attributes. It uses React’s `createElement` for these elements so each expression runs once in source order and the last assignment wins, including a key supplied by a later spread. A single key before any spread still uses the automatic runtime.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this block from the repository root with Node 22 on `PATH`. Export `JSX_NODE_MODULES` as the absolute path to an existing `node_modules` containing matching `react` and `react-dom` 19 packages and their dependencies. This journey uses them only to execute the result offline.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "/tmp/blood-docs-verify-scratch-${RUN_ID}/jsx.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/pkg/bench/src"
cp workspace.blood package.lock "$stage/"
cp -R pkg/core pkg/compiler pkg/cli "$stage/pkg/"
cp pkg/bench/package.blood "$stage/pkg/bench/"
cat > "$stage/pkg/bench/src/verify_jsx.blood" <<'BLOOD'
namespace bdocs.bench

pub fn main() -> u8 {
    let path = "view.jsx"
    let opts = bdocs.compiler.JsxTransformOptions {}
    let plain = r#"export const matched = {class(){return /[<x/>]/.test("j")}}.class(); export const smaller = 8 / 2 < 5;
let n = 8
++/[<x/>]/.exec("jx").index === 1 && n++;
export const half = n-- / 2;"#
    let keep = bdocs.compiler.transform_jsx(path, plain, opts)
    if !keep.diagnostics.is_empty() || keep.code != plain || keep.used_jsx
        || keep.used_jsxs || keep.used_fragment || keep.used_create_element { return 1u8 }
    let body = r#"export const box = {n:0}
--<i box={box}/>.props.box.n;
const empty = {}, keyed = {key:"spread"};
export const trace = [];
function mark(label, value) { trace.push(label); return value; }
export const cases = [
  [<i key="early" key="late"/>, "late"],
  [<i key="early" key="middle" key="late"/>, "late"],
  [<i {...empty} key="early" key="late"/>, "late"],
  [<i key="early" {...empty} key="late"/>, "late"],
  [<i key="early" key="late" {...empty}/>, "late"],
  [<i {...keyed} key="early" key="late"/>, "late"],
  [<i key="early" {...keyed} key="late"/>, "late"],
  [<i key="early" key="late" {...keyed}/>, "spread"],
  [<i key="only"/>, "only"], [<i/>, null]
];
export const ordered = <i key={mark("first", "a")} title={mark("prop", "ok")}
  key={mark("last", "b")} {...mark("spread", empty)}>{mark("child", "text")}<b>!</b></i>;
const view = {class(name,props){return <><b key="label">{name}</b><i {...props} key="note">!</i></>}};"#
    let helpers = r#"import { Component } from "react";
class C extends Component {
  static defaultProps = {children: "fallback"};
  render() { return this.props.children; }
}
const meta = {__self: "self", __source: "source"};
export const automatic = [<C {...meta}/>, <C key="same" {...meta}/>];
export const classic = [<C key="same" key="same" {...meta}/>, <C {...meta} key="same"/>];
export const steps = [];
function step(value) { steps.push(value); return value; }"#
    let ones = std.text.repeat("{1}", 65_532u64)
    let wide = "export const wide = <i key='b' children={step(0)} key='b'>{step(1)}$ones{step(2)}</i>;"
    let src = "'use client';\n$plain\n$body\n$helpers\n$wide\nexport default view.class(\"Ada\", {title:\"ok\"});"
    let out = bdocs.compiler.transform_jsx(path, src, opts)
    if !out.diagnostics.is_empty() || !out.used_jsx || !out.used_jsxs
        || !out.used_fragment || !out.used_create_element { return 2u8 }
    if !out.code.starts_with("'use client';\nimport ") || !out.code.contains(plain) { return 3u8 }
    let bad = bdocs.compiler.transform_jsx(path, "<p>\n</b>", opts)
    if !bad.code.is_empty() || bad.diagnostics.len() != 1u64 { return 4u8 }
    let d = bad.diagnostics[0u64]
    if d.code != "BD_JSX_MISMATCHED_TAG" || d.severity != .Error
        || d.file != path || d.line != 2u64 || d.col != 1u64 { return 5u8 }
    provide { std.sys.Host } {
        let write = try std.sys.Stdio.write_out(out.code)
        if write is .Err(_) { return 6u8 }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-jsx)
"$SCRIPT" drive jsx-transform -- "$stage/verify-jsx"
cp "$EV/jsx-transform.stdout" "$stage/view.mjs"
ln -s "${JSX_NODE_MODULES:?set JSX_NODE_MODULES}" "$stage/node_modules"
cat > "$stage/check.mjs" <<'JS'
import assert from 'node:assert/strict';
import { Fragment } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import view, { matched, smaller, half, box, cases, ordered, trace,
  automatic, classic, steps, wide } from './view.mjs';

assert.equal(matched, false);
assert.equal(smaller, true);
assert.equal(half, 4);
assert.equal(box.n, -1);
for (const [element, expected] of cases) assert.equal(element.key, expected);
assert.equal(ordered.key, 'b');
assert.deepEqual(trace, ['first', 'prop', 'last', 'spread', 'child']);
assert.equal(renderToStaticMarkup(ordered), '<i title="ok">text<b>!</b></i>');
for (const element of automatic) {
  assert.deepEqual(element.props, {__self: 'self', __source: 'source'});
  assert.equal(renderToStaticMarkup(element), 'fallback');
}
for (const element of classic) {
  assert.deepEqual(element.props, {children: 'fallback'});
  assert.equal(renderToStaticMarkup(element), 'fallback');
}
assert.deepEqual(steps, [0, 1, 2]);
assert.equal(wide.key, 'b');
assert.equal(wide.props.children.length, 65534);
assert.ok(wide.props.children.every((v, i) => v === (i === 65533 ? 2 : 1)));
assert.equal(view.type, Fragment);
assert.deepEqual(view.props.children.map(child => child.key), ['label', 'note']);
const html = renderToStaticMarkup(view);
assert.equal(html, '<b>Ada</b><i title="ok">!</i>');
console.log(html);
JS
"$SCRIPT" drive jsx-runtime -- node "$stage/check.mjs"
grep -Fxq '<b>Ada</b><i title="ok">!</i>' "$EV/jsx-runtime.stdout"
)
```

Expect both exits to be zero. Inspect `jsx-transform.stdout` for the complete module and `jsx-runtime.stdout` for the rendered HTML. The release binary exits 4 or 5 if the malformed source produces partial code or fails to identify `</b>` at line 2, column 1 of `view.jsx`.

## Gotchas

- Inspect `element.key` directly because server-rendered HTML omits keys. Transpilers differ on duplicates. Bun 1.5.0 can drop earlier key expressions and TypeScript 5.9.3 can reorder them. TypeScript checking can also reject duplicates with TS17001.
- In React 19, `createElement` applies class `defaultProps` at element construction and filters `__self` and `__source`. The automatic runtime retains those fields and leaves missing defaults for the class renderer. Both render the same fallback here.
- React 19 development builds treat a wide `createElement` array as a list. They leave the array unfrozen and can warn about unkeyed elements. Give list items stable keys and treat all children as immutable.
- Pass JavaScript with JSX after stripping any TypeScript syntax. The transformer scans JavaScript context and does not validate the entire JavaScript grammar.
- Execute only trusted fixtures. The compiler emits source without running it.

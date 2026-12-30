# TypeScript erasure

Use the compiler API to remove erasable TypeScript syntax from a script or component while keeping physical source lines aligned for diagnostics and JSX lowering.

## Sub-features

- Remove annotations, type arguments and assertions while preserving JavaScript statement boundaries and regex literals.
- Preserve JSX tags, text and spread expressions. Strip types inside expression holes.
- Lower the stripped component with the JSX compiler and render it with React.
- Distinguish flat comparisons from nested generic types at 127, 128, 129 and 1,000 levels.
- Report unsupported runtime syntax at the original source location and enforce byte limits.

## How to get to it (user POV)

Call `bdocs.compiler.strip_typescript(path, source, options)` and check the returned diagnostics before using `code`. Set `allow_jsx` to false for plain TypeScript. JavaScript paths pass through unchanged. This API has no CLI command.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this block from the repository root with Node 22 and the same offline `JSX_NODE_MODULES` as the [JSX journey](jsx.md). It compiles a disposable release entry point using the benchmark package's compiler dependency.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
BIN="/tmp/blood-docs-verify-scratch-${RUN_ID}/bin"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "/tmp/blood-docs-verify-scratch-${RUN_ID}/typescript.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/pkg/bench/src"
cp workspace.blood package.lock "$stage/"
cp -R pkg/core pkg/compiler pkg/cli "$stage/pkg/"
cp pkg/bench/package.blood "$stage/pkg/bench/"
cat > "$stage/pkg/bench/src/verify_typescript.blood" <<'BLOOD'
namespace bdocs.bench

priv fn repeated(piece: str, n: u64) -> str {
    let text = ""
    for _ in 0u64..n { text.push(piece) }
    text
}

priv fn stable(src: str, expected: str, jsx: bool) -> bool {
    let opts = bdocs.compiler.TsStripOptions { allow_jsx: jsx }
    let a = bdocs.compiler.strip_typescript("fixture", src, opts)
    let b = bdocs.compiler.strip_typescript("fixture", a.code, opts)
    a.diagnostics.is_empty() && a.code == expected && a.changed == (src != expected)
        && b.diagnostics.is_empty() && !b.changed && b.code == expected
}

pub fn main() -> u8 {
    for n in [127u64, 128u64, 129u64, 1000u64] {
        let left = repeated("1 < 2,", n)
        let right = repeated("2 > [1],", n)
        let flat = "const a=[$left${right}false];"
        let chain = "const a=${repeated("1 < ", n)}2;"
        if !stable(flat, flat, true) || !stable(chain, chain, false)
            || !stable("const a=[$left${right}f<A,B>(42)];", "const a=[$left${right}f     (42)];", false) { return 8u8 }
        let nested = "type T=${repeated("A<", n)}U${repeated(">", n)};"
        if n <= 128u64 {
            if !stable(nested, repeated(" ", nested.len()), false) { return 9u8 }
        } else {
            let deep = bdocs.compiler.strip_typescript("a.ts", nested, bdocs.compiler.TsStripOptions { allow_jsx: false })
            if !deep.code.is_empty() || deep.diagnostics.len() != 1u64
                || deep.diagnostics[0u64].code != "BD_TS_DEPTH_LIMIT" { return 10u8 }
        }
    }
    let plain = bdocs.compiler.TsStripOptions { allow_jsx: false }
    let src = "const f: Fn = run as Fn\n(log(1));\n!!/foo!/.test(s);"
    let js = bdocs.compiler.strip_typescript("demo.ts", src, plain)
    if !js.changed || !js.diagnostics.is_empty()
        || js.code != "const f     = run ;    \n(log(1));\n!!/foo!/.test(s);" { return 1u8 }
    let jsx = bdocs.compiler.TsStripOptions {}
    let view = "const v=<List<Item> {...!ready && props}>Hi! {x as T}</List>;"
    let out = bdocs.compiler.strip_typescript("view.tsx", view, jsx)
    if !out.changed || !out.diagnostics.is_empty()
        || out.code != "const v=<List       {...!ready && props}>Hi! {x     }</List>;" { return 2u8 }
    let again = bdocs.compiler.strip_typescript("view.tsx", out.code, jsx)
    if again.changed || again.code != out.code || !again.diagnostics.is_empty() { return 3u8 }
    let bad = bdocs.compiler.strip_typescript("bad.ts", "// demo\n  enum Color { Red }", plain)
    if bad.diagnostics.len() != 1u64 { return 4u8 }
    let d = bad.diagnostics[0u64]
    if d.code != "BD_TS_UNSUPPORTED_SYNTAX" || d.severity != .Error
        || d.file != "bad.ts" || d.line != 2u64 || d.col != 3u64 { return 5u8 }
    let limit = bdocs.compiler.strip_typescript("demo.ts", src, bdocs.compiler.TsStripOptions {
        limits: bdocs.compiler.CompileLimits { max_output_bytes: 8u64 },
    })
    if !limit.code.is_empty() || limit.changed || limit.diagnostics.len() != 1u64
        || limit.diagnostics[0u64].code != "BD_CMP_OUTPUT_TOO_LARGE" { return 6u8 }
    provide { std.sys.Host } {
        if !std.os.args().is_empty() {
            let component = r#"function echo<T>(x:T){return x}
let view:unknown = null
{ if (/foo!/.test("foo!")) view=<div>Hi! {echo?.<number>(2)}</div> }
export default view;"#
            let stripped = bdocs.compiler.strip_typescript("card.tsx", component, jsx)
            if !stripped.changed || !stripped.diagnostics.is_empty() { return 11u8 }
            let module = bdocs.compiler.transform_jsx("card.jsx", stripped.code, bdocs.compiler.JsxTransformOptions {})
            if !module.diagnostics.is_empty() || !module.used_jsxs { return 12u8 }
            let write = try std.sys.Stdio.write_out(module.code)
            if write is .Err(_) { return 7u8 }
            return 0u8
        }
        let result = try std.sys.Stdio.write_out("${js.code}\n${out.code}\n${d.code} ${d.line} ${d.col}\n")
        if result is .Err(_) { return 7u8 }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-typescript)
mv "$stage/verify-typescript" "$BIN/"
"$SCRIPT" drive typescript -- verify-typescript
grep -Fxq '!!/foo!/.test(s);' "$EV/typescript.stdout"
grep -Fxq 'const v=<List       {...!ready && props}>Hi! {x     }</List>;' "$EV/typescript.stdout"
grep -Fxq 'BD_TS_UNSUPPORTED_SYNTAX 2 3' "$EV/typescript.stdout"
"$SCRIPT" drive typescript-jsx -- verify-typescript --render
cp "$EV/typescript-jsx.stdout" "$stage/card.mjs"
ln -s "${JSX_NODE_MODULES:?set JSX_NODE_MODULES}" "$stage/node_modules"
cat > "$stage/check.mjs" <<'JS'
import assert from 'node:assert/strict';
import { renderToStaticMarkup } from 'react-dom/server';
import view from './card.mjs';
const html = renderToStaticMarkup(view);
assert.equal(html, '<div>Hi! 2</div>');
console.log(html);
JS
"$SCRIPT" drive typescript-runtime -- node "$stage/check.mjs"
grep -Fxq '<div>Hi! 2</div>' "$EV/typescript-runtime.stdout"
)
```

## Gotchas

- Expect exit zero. Failures identify plain erasure (1), JSX (2), a changed second pass (3), diagnostic count or location (4–5), limits (6), proof output (7), flat comparisons (8), generic nesting (9–10) or component erasure and lowering (11–12).
- Treat error diagnostics as blocking. JSX still needs lowering, and erasure does not type-check a program.

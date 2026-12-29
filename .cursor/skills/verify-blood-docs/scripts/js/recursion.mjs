// Shows that no input can recurse without limit: every cycle of calls in pkg/js must pass a call
// made between `enter(mut p)` and `p.depth -= 1u64`, which counts the nesting and stops at the limit.
// Reads the source, so it covers calls that no test reaches. Any mention of a function counts as a
// call of it, and a call or a count that this script cannot follow is an error. It does not notice
// a callback parameter written as `f: A -> B`, or a local function value with a capital name.
// Usage: node recursion.mjs <pkg/js/src>
import fs from 'node:fs';
import path from 'node:path';

// Blanks comments, characters and strings, but keeps the code inside `${}`.
function codeOf(source) {
  let out = '';
  const braces = [];
  let inString = false;
  for (let i = 0; i < source.length;) {
    const rest = source.slice(i, i + 12);
    if (inString) {
      if (rest.startsWith('${')) { braces.push(0); inString = false; out += ' ('; i += 2; }
      else if (rest[0] === '"') { inString = false; out += '"'; i++; }
      else i += rest[0] === '\\' || rest.startsWith('$$') ? 2 : 1;
      continue;
    }
    const skip = /^'(?:\\x..|\\u\{\w+\}|\\.|[^'\\])'/u.exec(rest) ?? (rest.startsWith('//') ? /^.*/.exec(source.slice(i)) : null);
    if (skip) { out += skip[0][0] === "'" ? '0' : ''; i += skip[0].length; continue; }
    const c = rest[0];
    if (c === '"') inString = true;
    if (c === '{' && braces.length) braces[braces.length - 1]++;
    if (c === '}' && braces.length && braces[braces.length - 1]-- === 0) { braces.pop(); inString = true; out += ')'; i++; continue; }
    out += c;
    i++;
  }
  if (inString || braces.length) throw new Error('a string does not end');
  return out;
}

const WORDS = new Set(['if', 'while', 'for', 'in', 'is', 'match', 'return', 'fail', 'try', 'else', 'let', 'move', 'mut', 'assert']);

// Where the block around `from` ends.
function blockEnd(text, from) {
  let level = 0;
  for (let i = from; i < text.length; i++) {
    if (text[i] === '{') level++;
    if (text[i] === '}' && level-- === 0) return i;
  }
  return text.length;
}

// Tells which places in a function run between `enter` and the end of that level. Null if it has
// none, false if this script cannot tell. A block inside may leave early if it then returns.
function countedPart(body) {
  const uses = [...body.matchAll(/\benter\b|\bdepth\b/g)];
  if (!uses.length) return null;
  const enters = [...body.matchAll(/^ *enter\(mut p\)\?\n/gm)];
  const leaves = [...body.matchAll(/^ *p\.depth -= 1u64\n/gm)];
  if (enters.length !== 1 || uses.length !== enters.length + leaves.length || /\btry\s*\{/.test(body)) return false;
  const from = enters[0].index;
  const end = blockEnd(body, from);
  const early = [];
  let to = -1;
  for (const { index } of leaves) {
    const stop = blockEnd(body, index);
    if (to >= 0 || index < from || index > end) return false;
    if (stop === end) to = index;
    else if (/\n *return\b[^\n]*\n *$/.test(body.slice(index, stop)) && !/\b(?:break|continue)\b/.test(body.slice(index, stop))) early.push([index, stop]);
    else return false;
  }
  return to >= 0 && (at => at > from && at < to && !early.some(([a, b]) => at > a && at < b));
}

/** Returns what is wrong with the sources, and counts. */
function check(sources) {
  const problems = [];
  const functions = new Map();
  for (const source of sources) {
    const text = codeOf(source);
    const heads = [...text.matchAll(/^(?:pub |priv )?fn (?:(\w+)\.)?(\w+)/gm)];
    if (text.match(/\bfn\b/g)?.length !== (heads.length || undefined)) problems.push('a function inside a function, or a function type');
    for (const [i, head] of heads.entries()) {
      // Methods of different types that share a name count as one, which can only add cycles.
      const name = (head[1] ? '.' : '') + head[2];
      if (functions.has(name) && !head[1]) problems.push(`two functions are named ${name}`);
      const whole = text.slice(head.index + head[0].length, heads[i + 1]?.index).replace(/\bfails \{[^{}]*\}/, '');
      const end = blockEnd(whole, whole.indexOf('{') + 1);
      if (/^\}\s*[^\s@a-z]/.test(whole.slice(end))) problems.push(`the body of ${name} does not end where it should`);
      functions.set(name, (functions.get(name) ?? '') + whole.slice(whole.indexOf('{'), end));
    }
  }

  const calls = new Map();
  let guarded = 0;
  for (const [name, body] of functions) {
    // A guess goes back to the level at which the same function set out. `settle` gets that level from its caller.
    const guess = { checkpoint: 'depth: p.depth,', rewind: 'p.depth = c.depth' }[name];
    const count = name === 'enter' ? null : countedPart(guess ? body.replace(guess, '') : body);
    const back = [...body.matchAll(/\b(?:rewind|settle)\b/g)].length;
    if (back && name !== 'settle' && (!/\blet c = checkpoint\(p\)/.test(body) || body.match(/\b(?:rewind|settle)\(mut p, c\b/g)?.length !== back)) problems.push(`${name} goes back to another level`);
    if (count === false) problems.push(`${name} does not leave its level in the block that enters it`);
    if (name !== 'parse' && /\bParser\s*\{/.test(body)) problems.push(`${name} makes a parser, which counts from zero`);
    const open = new Set();
    for (const { 0: word, index } of body.matchAll(/\b[A-Za-z_]\w*\b/g)) {
      const before = body.slice(0, index);
      const after = body.slice(index + word.length);
      const known = [word, `.${word}`].filter(f => functions.has(f));
      const called = /^\s*(?:<[^(){};=]*>)?\s*\(/.test(after);
      // A field, or a variable that has the name of a function.
      if (known.length && !called && (/^:(?!:)/.test(after) || /\.$/.test(before) && !/[a-z]\.js\.$/.test(before))) continue;
      // `Tree.len` asks its list.
      if (name === '.len' && /\btree\.nodes\.$/.test(before)) continue;
      if (!known.length) {
        const plain = called && !/^[A-Z]/.test(word) && !WORDS.has(word) && !/\.$/.test(before);
        if (plain && !/^\s+\(/.test(after)) problems.push(`${name} calls ${word}, which is not a function of this package`);
        continue;
      }
      if (count && word !== 'enter' && count(index)) guarded++;
      else for (const f of known) open.add(f);
    }
    if (/[)\]}]\(/.test(body)) problems.push(`${name} calls the result of an expression`);
    calls.set(name, open);
  }

  // Removes functions that call nothing left, until only cycles and what leads to them remain.
  for (let changed = true; changed;) {
    changed = false;
    for (const [name, open] of calls) {
      for (const callee of open) if (!calls.has(callee)) open.delete(callee);
      if (open.size === 0) changed = calls.delete(name);
    }
  }
  // Shows the shortest way from each function back to itself.
  const shown = new Set();
  for (const start of calls.keys()) {
    const from = new Map();
    const queue = [start];
    for (const name of queue) for (const callee of calls.get(name)) if (!from.has(callee)) { from.set(callee, name); queue.push(callee); }
    if (!from.has(start)) continue;
    const cycle = [start];
    for (let name = from.get(start); name !== start; name = from.get(name)) cycle.unshift(name);
    const key = [...cycle].sort().join();
    if (!shown.has(key)) problems.push(`no limit: ${start} -> ${cycle.join(' -> ')}`);
    shown.add(key);
  }
  return { problems, functions: functions.size, guarded };
}

// Recursion that a careless reader of the source would miss. Each must be refused, except the last.
const counted = 'enter(mut p)?\n    leaf(mut p)\n    p.depth -= 1u64\n';
const SAMPLES = [
  'fn b(mut p: P) {\n    b(mut p)\n}',
  'fn b(mut p: P) -> u64 fails { E } {\n    let f = b\n    f(mut p)\n}',
  'fn b(mut p: P) {\n    b<T>(mut p)\n}',
  'fn b(mut p: P) {\n    bdocs.js.b(mut p)\n}',
  'fn b(mut p: P) {\n    b (mut p)\n}',
  'fn b(f: F, mut p: P) {\n    f(mut p)\n}',
  'fn b(mut p: P) {\n    p.list[0u64](mut p)\n}',
  'fn b(f: fn(P) -> u64, mut p: P) {\n    p.go(f)\n}',
  'fn b(mut p: P) {\n    let s = "${b(mut p)}"\n}',
  'fn b(mut p: P) {\n    let s = "enter(mut p)?\n"\n    b(mut p)\n    let t = "p.depth -= 1u64\n"\n}',
  'fn Foo.len(x: Foo) -> u64 { x.len() }',
  `fn b(mut p: P, flag: bool) {\n    if flag {\n    ${counted}    }\n    b(mut p, flag)\n    if flag {\n    ${counted}    }\n}`,
  'fn b(mut p: P, flag: bool) {\n    if flag {\n        enter(mut p)?\n    }\n    b(mut p, flag)\n    p.depth -= 1u64\n}',
  'fn b(mut p: P) {\n    enter(mut p)?\n    if a {\n        p.depth -= 1u64\n        b(mut p)\n    }\n    p.depth -= 1u64\n}',
  'fn b(mut p: P) {\n    enter(mut p)?\n    if a {\n        p.depth -= 1u64\n        return b(mut p)\n    }\n    p.depth -= 1u64\n}',
  'fn b(mut p: P) {\n    enter(mut p)?\n    b(mut Parser\n    { })\n    p.depth -= 1u64\n}',
  'fn b(mut p: P) {\n    enter(mut p)?\n    try {\n        p.depth -= 1u64\n        fail E\n        return\n    } catch e { }\n    b(mut p)\n    p.depth -= 1u64\n}',
  'fn b(mut p: P) {\n    enter(mut p)?\n    if a {\n        p.depth -= 1u64\n        return\n    }\n    b(mut p)\n    p.depth -= 1u64\n}',
];
for (const [i, sample] of SAMPLES.entries()) {
  const { problems } = check([`fn enter(mut p: P) { p.depth += 1u64 }\nfn leaf(mut p: P) { }\n${sample}\n`]);
  if (problems.length > 0 !== i < SAMPLES.length - 1) throw new Error(`this script misjudges:\n${sample}\n${problems}`);
}

const root = process.argv[2];
const files = fs.readdirSync(root).filter(f => f.endsWith('.blood') && !f.endsWith('_tests.blood'));
const { problems, functions, guarded } = check(files.map(f => fs.readFileSync(path.join(root, f), 'utf8')));
for (const problem of problems) console.log(`FAIL ${problem}`);
console.log(`${functions} functions, ${guarded} counted calls, ${problems.length} problems`);
if (problems.length || guarded === 0) process.exitCode = 1;

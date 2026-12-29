// Shows that no input can recurse without limit: every cycle of calls in pkg/js must pass a call
// made between `enter(mut p)` and `p.depth -= 1u64`, which counts the nesting and stops at the limit.
// Reads the source, so it covers calls that no test reaches.
// Usage: node recursion.mjs <pkg/js/src>
import fs from 'node:fs';
import path from 'node:path';

const root = process.argv[2];
const functions = new Map();
for (const file of fs.readdirSync(root).filter(f => f.endsWith('.blood') && !f.endsWith('_tests.blood'))) {
  // Drops comments, characters and strings, except strings that hold code.
  const text = fs.readFileSync(path.join(root, file), 'utf8').replace(/'(?:\\.|[^'\\])'|"(?:\\.|[^"\\])*"|\/\/.*/g, m => (m[0] === '"' && m.includes('${') ? m : ''));
  const heads = [...text.matchAll(/^(?:pub |priv )?fn (?:(\w+)\.)?(\w+)/gm)];
  for (const [i, head] of heads.entries()) {
    // Methods of different types that share a name count as one, which can only add cycles.
    const name = (head[1] ? '.' : '') + head[2];
    if (functions.has(name) && !head[1]) throw new Error(`two functions are named ${name}`);
    functions.set(name, (functions.get(name) ?? '') + text.slice(head.index + head[0].length, heads[i + 1]?.index));
  }
}

const calls = new Map();
let guarded = 0;
for (const [name, body] of functions) {
  const from = body.indexOf('enter(mut p)');
  const to = body.lastIndexOf('p.depth -= 1u64');
  if (from >= 0 !== to >= 0 && name !== 'enter') throw new Error(`${name} does not leave the level it enters`);
  const open = new Set();
  for (const { 1: callee, index } of body.matchAll(/(\.?\b\w+)\(/g)) {
    // `Tree.len` calls the one of `Vec`.
    if (!functions.has(callee) || callee === '.len') continue;
    if (from >= 0 && index > from && index < to) guarded++;
    else open.add(callee);
  }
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
  if (!shown.has(key)) console.log(`FAIL no limit: ${start} -> ${cycle.join(' -> ')}`);
  shown.add(key);
}
console.log(`${functions.size} functions, ${guarded} counted calls, ${shown.size} cycles without a count`);
if (shown.size || guarded === 0) process.exitCode = 1;

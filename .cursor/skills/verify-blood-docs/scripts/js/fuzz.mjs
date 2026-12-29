// Compares bdocs.js with Acorn on random programs. Prints the seed of every mismatch. V8,
// or Babel for JSX and `using`, settles programs that only one of them accepts. Where it sides
// with bdocs.js, `acornAlone` counts them.
// Every tree is then damaged once, to prove that the comparison notices.
// Usage: node fuzz.mjs <driver> [first seed] [seeds]
// Each seed gives six inputs: a program as a module, as a script and as a module with JSX, and a
// mutation of each.
import { createRequire } from 'node:module';
import vm from 'node:vm';
import path from 'node:path';
import { readTree, run } from './driver.mjs';
import { mutate, program, random } from './generate.mjs';
import { sharded } from './shards.mjs';
import { damage, difference, shape } from './shape.mjs';
import { uncheckedBy } from './unchecked.mjs';

const require = createRequire(path.resolve(process.env.NODE_MODULES, 'x.js'));
const acorn = require('acorn');
const babel = require('@babel/parser');
const withJsx = acorn.Parser.extend(require('acorn-jsx')());
const [binary, first = '1', seeds = '20000'] = process.argv.slice(2);

// This V8 cannot read JSX or `using`, so Babel judges those. Babel and Acorn refuse characters above
// U+FFFF in a JSX name, which the specification allows, so similar ones stand in for them.
function secondOpinion({ mode, src }) {
  try {
    if (mode === 'mx' || /\busing\b/.test(src)) return !!babel.parse(mode === 'mx' ? src.replaceAll('\u{20bb7}', '\u5409').replaceAll('\u{e0100}', '\u0300') : src, { sourceType: mode === 's' ? 'script' : 'module', plugins: mode === 'mx' ? ['jsx'] : [] });
    return !!(mode === 'm' ? new vm.SourceTextModule(src) : new vm.Script(src));
  } catch {
    return false;
  }
}

function check(index, total) {
  const counts = { inputs: 0, bothAccept: 0, bothReject: 0, unchecked: 0, acornAlone: 0, damageMissed: 0, mismatches: 0 };
  const problems = [];
  const inputs = [];
  for (let seed = +first + index; seed < +first + +seeds; seed += total) {
    for (const mode of ['m', 's', 'mx']) {
      const src = program(seed, mode !== 's', mode === 'mx');
      inputs.push({ seed, mode, src }, { seed, mode, src: mutate(src, seed), mutated: true });
    }
  }
  run(binary, inputs).forEach((line, i) => {
    const input = inputs[i];
    const accepted = !line.startsWith('!');
    const sourceType = input.mode === 's' ? 'script' : 'module';
    let ast, error;
    try {
      ast = (input.mode === 'mx' ? withJsx : acorn.Parser).parse(input.src, { ecmaVersion: 'latest', sourceType, preserveParens: true });
    } catch (e) { error = e.message; }
    counts.inputs++;
    let found = null;
    if (accepted && ast) {
      const ours = readTree(line, input.src);
      const theirs = shape(ast, input.src);
      found = difference(ours, theirs);
      const what = damage(ours, theirs, random(input.seed).next);
      if (!found && !difference(ours, theirs)) {
        counts.damageMissed++;
        problems.push({ ...input, found: `damage went unnoticed: ${what}` });
      }
    }
    else if (accepted && uncheckedBy(error)) return counts.unchecked++;
    else if (accepted !== !!ast && accepted === secondOpinion(input)) return counts.acornAlone++;
    else if (accepted !== !!ast) found = `ours: ${accepted ? 'accepted' : line} | acorn: ${error ?? 'accepted'}`;
    if (found) {
      counts.mismatches++;
      problems.push({ ...input, found });
    } else counts[ast ? 'bothAccept' : 'bothReject']++;
  });
  return { counts, problems };
}

const result = await sharded(import.meta, check);
if (result) {
  console.log(JSON.stringify(result.counts));
  result.problems.sort((a, b) => a.src.length - b.src.length);
  // Shows the shortest three programs for each kind of mismatch.
  const shown = {};
  for (const p of result.problems) {
    const kind = p.found.replace(/\d+/g, '').replace(/`[^`]*`/g, '');
    shown[kind] = (shown[kind] ?? 0) + 1;
    if (shown[kind] > 3) continue;
    console.log(`seed ${p.seed} ${p.mode}${p.mutated ? ' mutated' : ''}: ${p.found}\n    ${JSON.stringify(p.src).slice(0, 400)}`);
  }
  if (result.counts.mismatches + result.counts.damageMissed) process.exitCode = 1;
}

// Compares bdocs.js with Acorn and three TypeScript releases over a Test262 checkout.
// Usage: node test262.mjs <driver> <test262 dir> <report.json>
// Resolve acorn, ts58, ts59 and ts60 through NODE_MODULES.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { readTree, run } from './driver.mjs';
import { sharded } from './shards.mjs';
import { difference, shape } from './shape.mjs';
import { uncheckedBy } from './unchecked.mjs';

const require = createRequire(path.resolve(process.env.NODE_MODULES, 'x.js'));
const acorn = require('acorn');
const typescripts = ['ts58', 'ts59', 'ts60'].map(name => require(name));
const [binary, root, report] = process.argv.slice(2);

// Reads `key: [a, b]` or a block list from Test262 front matter.
function list(meta, key) {
  const inline = new RegExp(`^\\s*${key}:\\s*\\[([^\\]]*)\\]`, 'm').exec(meta);
  if (inline) return inline[1].split(',').map(item => item.trim());
  const block = new RegExp(`^${key}:\\s*\\n((?:\\s*- .*\\n?)+)`, 'm').exec(meta);
  return block ? block[1].trim().split('\n').map(item => item.replace(/^\s*- /, '').trim()) : [];
}

function load(index, total) {
  const inputs = [];
  let seen = 0;
  const dir = path.join(root, 'test');
  for (const file of fs.readdirSync(dir, { recursive: true }).sort()) {
    if (!file.endsWith('.js') || file.includes('_FIXTURE') || seen++ % total !== index) continue;
    const bytes = fs.readFileSync(path.join(dir, file));
    const src = bytes.toString();
    const meta = /\/\*---([^]*?)---\*\//.exec(src)?.[1] ?? '';
    const flags = list(meta, 'flags');
    const features = list(meta, 'features');
    const negative = /negative:[^]*?phase:\s*(\w+)/.exec(meta)?.[1];
    const base = { file, features, valid: negative !== 'parse', utf8: Buffer.from(src).equals(bytes) };
    if (flags.includes('module')) {
      inputs.push({ ...base, mode: 'm', src });
      continue;
    }
    if (!flags.includes('onlyStrict')) inputs.push({ ...base, mode: 's', src });
    if (!flags.includes('noStrict') && !flags.includes('raw')) inputs.push({ ...base, mode: 's', src: `"use strict";\n${src}` });
  }
  return inputs;
}

function parseAcorn({ mode, src }) {
  try {
    const sourceType = mode === 'm' ? 'module' : 'script';
    return { ast: acorn.parse(src, { ecmaVersion: 'latest', sourceType, preserveParens: true, allowHashBang: true }) };
  } catch (e) {
    return { error: e.message };
  }
}

const inTypeScript = (ts, { mode, src }) =>
  ts.createSourceFile(mode === 'm' ? 'a.mjs' : 'a.cjs', src, ts.ScriptTarget.ESNext, false, ts.ScriptKind.JS).parseDiagnostics.length === 0;

const UNSUPPORTED = ['decorators', 'source-phase-imports'];

function check(index, total) {
  const inputs = load(index, total);
  const lines = run(binary, inputs);
  const counts = {
    inputs: inputs.length, agreedAccept: 0, agreedReject: 0, wronglyRejected: 0, wronglyAccepted: 0,
    outOfScope: {}, sameTree: 0, differentTree: 0, noReferenceTree: 0,
    everyReferenceAccepts: 0, everyReferenceAcceptsWronglyRejected: 0, acornDisagreesWithTest262: 0,
  };
  const problems = [];
  const skip = reason => { counts.outOfScope[reason] = (counts.outOfScope[reason] ?? 0) + 1; };

  inputs.forEach((input, i) => {
    const line = lines[i];
    const accepted = !line.startsWith('!');
    if (!input.utf8) return skip('file is not UTF-8');
    const reference = parseAcorn(input);
    const everyone = !!reference.ast && typescripts.every(ts => inTypeScript(ts, input));
    if (everyone) counts.everyReferenceAccepts++;
    if (everyone && !accepted) counts.everyReferenceAcceptsWronglyRejected++;
    if (!!reference.ast !== input.valid) counts.acornDisagreesWithTest262++;
    const unsupported = input.features.find(f => UNSUPPORTED.includes(f));
    const note = kind => problems.push({ kind, file: input.file, mode: input.mode, strict: input.src.startsWith('"use strict";\n'), ours: line.slice(0, 160), acorn: reference.error });
    if (input.valid && !accepted) {
      if (unsupported) return skip(`${unsupported} (reported, not parsed)`);
      counts.wronglyRejected++;
      return note('rejected');
    }
    if (!input.valid && accepted) {
      const reason = uncheckedBy(reference.error);
      if (reason) return skip(`${reason} (accepted, not checked)`);
      counts.wronglyAccepted++;
      return note('accepted');
    }
    counts[accepted ? 'agreedAccept' : 'agreedReject']++;
    if (!accepted) return;
    if (!reference.ast) { counts.noReferenceTree++; return; }
    const found = difference(readTree(line, input.src), shape(reference.ast, input.src));
    counts[found ? 'differentTree' : 'sameTree']++;
    if (found) problems.push({ kind: 'tree', file: input.file, mode: input.mode, found });
  });
  return { counts, problems };
}

const result = await sharded(import.meta, check);
if (result) {
  const { counts } = result;
  fs.writeFileSync(report, JSON.stringify(result, null, 1));
  console.log(JSON.stringify(counts, null, 1));
  if (counts.wronglyRejected + counts.wronglyAccepted + counts.differentTree > 0) process.exitCode = 1;
}

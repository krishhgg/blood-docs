// Runs the compiled js-driver over many sources at once.
import { spawnSync } from 'node:child_process';

const encoder = new TextEncoder();

export function run(binary, inputs) {
  const results = [];
  // Bound each process by bytes so that dumps stay well under Node's string limit.
  for (let from = 0; from < inputs.length;) {
    const frames = [];
    let size = 0;
    let to = from;
    while (to < inputs.length && (to === from || size < 2_000_000)) {
      const { mode, src } = inputs[to++];
      const bytes = encoder.encode(src);
      frames.push(encoder.encode(`${mode} ${bytes.length}\n`), bytes, encoder.encode('\n'));
      size += bytes.length;
    }
    const r = spawnSync(binary, { input: Buffer.concat(frames), maxBuffer: 2 ** 30 });
    if (r.status !== 0) throw new Error(`driver exit ${r.status ?? r.signal} on inputs ${from}..${to}: ${r.stderr}`);
    const lines = r.stdout.toString().split('\n');
    if (lines.length !== to - from + 1) throw new Error('driver answered the wrong number of inputs');
    for (const line of lines.slice(0, -1)) results.push(line);
    from = to;
  }
  return results;
}

// Rebuilds [kind, op, flags, start, end, children] with UTF-16 offsets.
export function readTree(line, src) {
  const [root, ...rows] = line.split(';');
  const nodes = [null];
  const offset = utf16Offsets(src);
  for (const row of rows) {
    const [kind, op, flags, start, end, first, next] = row.split(',');
    const children = [];
    for (let c = +first; c; c = nodes[c].next) children.push(nodes[c].node);
    const name = kind.replace('NodeKind.', '');
    nodes.push({ node: [name, op.replace('TokenKind.', ''), +flags, offset(+start), offset(+end), children], next: +next });
  }
  return nodes[+root].node;
}

export function utf16Offsets(src) {
  if (/^[\x00-\x7f]*$/.test(src)) return at => at;
  const map = [];
  for (let i = 0; i < src.length; i++) {
    const c = src.codePointAt(i);
    const len = c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
    for (let k = 0; k < len; k++) map.push(k ? NaN : i);
    if (c > 0xffff) i++;
  }
  map.push(src.length);
  return at => map[at];
}

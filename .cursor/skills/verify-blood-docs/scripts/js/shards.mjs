// Splits a check over JOBS processes (default 4) and adds up what they report.
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export function addCounts(into, from) {
  for (const [key, value] of Object.entries(from)) {
    if (typeof value === 'number') into[key] = (into[key] ?? 0) + value;
    else into[key] = addCounts(into[key] ?? {}, value);
  }
  return into;
}

// In the parent, starts the shards and returns their summed { counts, problems }. In a shard,
// calls work(index, total) and exits.
export async function sharded(meta, work) {
  if (process.env.SHARD) {
    const [index, total] = process.env.SHARD.split('/').map(Number);
    process.stdout.write(JSON.stringify(await work(index, total)));
    return null;
  }
  const total = Number(process.env.JOBS ?? 4);
  const args = ['--stack-size=4000', '--no-experimental-strip-types', '--experimental-vm-modules', '--no-warnings',
    fileURLToPath(meta.url), ...process.argv.slice(2)];
  const parts = await Promise.all(Array.from({ length: total }, (_, index) => new Promise((resolve, reject) => {
    const env = { ...process.env, SHARD: `${index}/${total}` };
    const child = spawn(process.execPath, args, { env, stdio: ['ignore', 'pipe', 'inherit'] });
    const chunks = [];
    child.stdout.on('data', chunk => chunks.push(chunk));
    child.on('close', code => (code ? reject(new Error(`shard ${index} exited ${code}`)) : resolve(JSON.parse(Buffer.concat(chunks)))));
  })));
  return { counts: parts.reduce((sum, part) => addCounts(sum, part.counts), {}), problems: parts.flatMap(part => part.problems) };
}
